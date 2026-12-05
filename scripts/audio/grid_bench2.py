# Perfil metrico por posicao no compasso como filtro de falsos positivos; theta escolhido no TREINO, reportado no TESTE. EXPERIMENT.
import sys, os, json, glob, wave
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import detect_drums
from analyser import tempo, grid
a = sys.argv[sys.argv.index('--') + 1:]; DIR, PAR = a[0], json.load(open(a[1]))
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
R = []
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); ev = detect_drums(x, sr, PAR); tr = tempo.track(x, sr); b = grid.extend_beats(tr['beats'], m['dur_s'])
    ev_ks = {c: (np.array([t for t, _ in ev[c]]), np.array([s for _, s in ev[c]])) for c in ev}
    ph, conf = grid.bar_phase(b, {'kick': ev_ks['kick'], 'snare': ev_ks['snare']})
    pos = {c: grid.position_index(ev_ks[c][0], b, ph) for c in ev}; R.append((m, ev_ks, pos))
print('fase estimada x confianca (amostra):', [(r[0]['padrao'], round(grid.bar_phase(grid.extend_beats(tempo.track(read(os.path.join(DIR, 'bench_%s_solo.wav' % r[0]['padrao']))[0], 44100)['beats'], 40), {'kick': r[1]['kick'], 'snare': r[1]['snare']})[1], 2)) for r in R if r[0]['nivel'] == 'solo'][:6])
def score(cj, th, shigh):
    agg = {c: [0, 0, 0] for c in ('kick', 'snare', 'hat')}
    for m, ev, pos in R:
        if m['conjunto'] != cj: continue
        out = {}
        for c in ev:
            t, s = ev[c]
            if len(t) == 0: out[c] = []; continue
            keep, _ = grid.profile_filter(s, pos[c], 16, th[c], shigh); out[c] = list(t[keep])
        r = evaluate(m['verdade'], out, m['dur_s'], .05)
        for c in r:
            for i, k in enumerate(('tp', 'fp', 'fn')): agg[c][i] += r[c][k]
    f = lambda v: (lambda p, r: 2 * p * r / max(1e-9, p + r))(v[0] / max(1, v[0] + v[1]), v[0] / max(1, v[0] + v[2]))
    return {c: round(f(v), 3) for c, v in agg.items()}
base = score('treino', {'kick': 0, 'snare': 0, 'hat': 0}, 1.0); print('sem filtro  treino', base, 'teste', score('teste', {'kick': 0, 'snare': 0, 'hat': 0}, 1.0))
best = {}
for c in ('kick', 'snare', 'hat'):
    res = {}
    for th in (0.05, 0.1, 0.2, 0.3, 0.5):
        for sh in (0.6, 0.8, 1.0):
            t = {'kick': 0, 'snare': 0, 'hat': 0}; t[c] = th; res[(th, sh)] = score('treino', t, sh)[c]
    kb = max(res, key=res.get); best[c] = kb; t = {'kick': 0, 'snare': 0, 'hat': 0}; t[c] = kb[0]
    print(c, 'melhor no TREINO theta=%s s_high=%s F1 %.3f | TESTE %.3f (sem filtro %.3f)' % (kb[0], kb[1], res[kb], score('teste', t, kb[1])[c], score('teste', {'kick': 0, 'snare': 0, 'hat': 0}, 1.0)[c]))
