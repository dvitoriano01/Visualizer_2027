# Varredura da competicao assimetrica (rmat). Objetivo = media de (F1 sintetico TREINO) e (F1 Sweet real, gabarito circular). Reporta tambem TESTE sintetico.
# Uso: blender -b --factory-startup --python tune3.py -- <bench> <mix_sweet> <stems_analysis.json> <tuned2.json> <saida.json>
import sys, os, json, glob, wave, itertools, copy
import numpy as np, aud
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import DEFAULT, curves, candidates, compete, to_events
a = sys.argv[sys.argv.index('--') + 1:]; DIR, MIX, GT, T2, OUT = a
base = json.load(open(T2)); P0 = copy.deepcopy(DEFAULT)
for c in ('kick', 'snare', 'hat'): P0[c]['floor'] = base[c]['floor']; P0[c]['k'] = base[c]['k']
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
items = []
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); cur = curves(x, sr, P0); pk, nm = candidates(cur, sr, P0); items.append((m['conjunto'], m['verdade'], m['dur_s'], cur, pk, nm, sr))
x = aud.Sound(MIX).resample(44100, False).data().astype(np.float32).mean(1); g = json.load(open(GT))['onsets']
cur = curves(x, 44100, P0); pk, nm = candidates(cur, 44100, P0); real = ('real', {c: [e['t'] for e in g[c]] for c in ('kick', 'snare', 'hat')}, len(x) / 44100, cur, pk, nm, 44100)
def f1s(sel, rmat):
    tot = {c: [0, 0, 0] for c in ('kick', 'snare', 'hat')}
    for cj, truth, dur, cur, pk, nm, sr in items + [real]:
        if cj != sel: continue
        o = to_events(compete(pk, nm, rmat), cur, sr, P0); r = evaluate(truth, {c: [t for t, _ in o[c]] for c in o}, dur, .05)
        for c in r:
            for i, k in enumerate(('tp', 'fp', 'fn')): tot[c][i] += r[c][k]
    f = {}
    for c, (tp, fp, fn) in tot.items(): p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); f[c] = 2 * p * rc / max(1e-9, p + rc)
    return f
best = None
for rks, rsk, rsh, rhk, rhs in itertools.product([0, .3, .6], [.3, .6, 1, 1.6, 2.5], [0, .5], [.3, .6, 1, 1.6, 2.5], [0, .5, 1]):
    rm = {'kick': {'snare': rks}, 'snare': {'kick': rsk, 'hat': rsh}, 'hat': {'kick': rhk, 'snare': rhs}}
    ft, fr = f1s('treino', rm), f1s('real', rm); sc = (sum(ft.values()) + sum(fr.values())) / 6
    if best is None or sc > best[0]: best = (sc, rm, ft, fr)
rm = best[1]; fte = f1s('teste', rm)
print('melhor rmat', json.dumps(rm)); fm = lambda d: {c: round(v, 3) for c, v in d.items()}
print('treino sintetico', fm(best[2]), '| Sweet real', fm(best[3]), '| TESTE sintetico', fm(fte))
P0['rmat'] = rm; json.dump(P0, open(OUT, 'w'), indent=1)
