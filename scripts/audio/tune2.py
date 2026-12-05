# Varredura conjunta (piso por classe x r de competicao) SO NO TREINO; reporta teste. EXPERIMENT.
import sys, os, json, glob, wave, itertools, copy
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import DEFAULT, curves, peaks_from_curves
a = sys.argv[sys.argv.index('--') + 1:]; DIR, OUT = a[0], a[1]
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
data = []
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); data.append((m, curves(x, sr, DEFAULT), sr))
def score(P, cj):
    tot = {c: [0, 0, 0] for c in ('kick', 'snare', 'hat')}
    for m, cur, sr in data:
        if m['conjunto'] != cj: continue
        o = peaks_from_curves(cur, sr, P); r = evaluate(m['verdade'], {c: [t for t, _ in o[c]] for c in o}, m['dur_s'], .05)
        for c in r:
            for i, k in enumerate(('tp', 'fp', 'fn')): tot[c][i] += r[c][k]
    f = {}
    for c, (tp, fp, fn) in tot.items(): p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); f[c] = 2 * p * rc / max(1e-9, p + rc)
    return f
best = None
for fk, fs, fh, r in itertools.product([0.3, 0.5, 0.8], [0.1, 0.2, 0.3, 0.5], [0.2, 0.4, 0.8], [0.0, 0.5, 0.8, 1.2]):
    P = copy.deepcopy(DEFAULT); P['kick']['floor'], P['snare']['floor'], P['hat']['floor'], P['r'] = fk, fs, fh, r
    f = score(P, 'treino'); mean = sum(f.values()) / 3
    if best is None or mean > best[0]: best = (mean, (fk, fs, fh, r), f, P)
print('melhor (treino) pisos k/s/h + r =', best[1], '| F1 treino', {c: round(v, 3) for c, v in best[2].items()}, 'media %.3f' % best[0])
ft = score(best[3], 'teste'); print('TESTE com esses parametros:', {c: round(v, 3) for c, v in ft.items()}, 'media %.3f' % (sum(ft.values()) / 3))
json.dump(best[3], open(OUT, 'w'), indent=1)
