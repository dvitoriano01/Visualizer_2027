# Avalia a grade metrica no benchmark sintetico: BPM/batidas rastreados do audio, fase do compasso, e efeito do 'empurrao' (snap) nos eventos. EXPERIMENT.
# Uso: blender -b --factory-startup --python grid_bench.py -- <bench> <params.json>
import sys, os, json, glob, wave
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import detect_drums
from analyser import tempo, grid
a = sys.argv[sys.argv.index('--') + 1:]; DIR, PAR = a[0], json.load(open(a[1]))
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
rows = []
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); ev = detect_drums(x, sr, PAR); tr = tempo.track(x, sr)
    T = 60 / m['bpm']; true_beats = np.arange(0, m['dur_s'], T); b = tr['beats']
    off = np.median([bb - true_beats[np.argmin(abs(true_beats - bb))] for bb in b])
    rows.append(dict(m=m, ev=ev, beats=b, off=off, bpm=tr['bpm'], x=x, sr=sr))
    print('%-28s bpm real %6.1f  estimado %7.2f  offset batida %6.1f ms' % (os.path.basename(jf)[6:-5], m['bpm'], tr['bpm'], off * 1000))
tr_off = np.median([r['off'] for r in rows if r['m']['conjunto'] == 'treino']); print('offset de batida (mediana TREINO): %.1f ms' % (tr_off * 1000))
def run(tol, alpha, per, cj):
    err0, err1, tp = [], [], {'antes': {}, 'depois': {}}; agg = {'antes': {c: [0, 0, 0] for c in ('kick', 'snare', 'hat')}, 'depois': {c: [0, 0, 0] for c in ('kick', 'snare', 'hat')}}
    for r in rows:
        if r['m']['conjunto'] != cj: continue
        b = grid.extend_beats(r['beats'] - tr_off, r['m']['dur_s']); out = {}
        for c in ('kick', 'snare', 'hat'):
            t = np.array([t for t, _ in r['ev'][c]]); s = np.array([s for _, s in r['ev'][c]])
            gt, _, _ = grid.subdivision_times(b, per[c]); t2, on, _ = grid.snap_events(t, s, gt, tol, alpha) if len(t) else (t, t, None)
            out[c] = (t, t2)
        for k, which in (('antes', 0), ('depois', 1)):
            res = evaluate(r['m']['verdade'], {c: list(out[c][which]) for c in out}, r['m']['dur_s'], .05)
            for c in res:
                for i, kk in enumerate(('tp', 'fp', 'fn')): agg[k][c][i] += res[c][kk]
        for c in out:
            T = np.array(r['m']['verdade'][c])
            for tt in T:
                for which, L in ((0, err0), (1, err1)):
                    d = out[c][which] - tt
                    if len(d) and np.min(abs(d)) <= .05: L.append(abs(d[np.argmin(abs(d))]) * 1000)
    f = lambda v: (lambda p, r: 2 * p * r / max(1e-9, p + r))(v[0] / max(1, v[0] + v[1]), v[0] / max(1, v[0] + v[2]))
    return {k: {c: round(f(v[c]), 3) for c in v} for k, v in agg.items()}, (round(float(np.mean(err0)), 1), round(float(np.mean(err1)), 1))
for per_name, per in (('16avos (hat 32avos)', {'kick': 4, 'snare': 4, 'hat': 8}), ('16avos', {'kick': 4, 'snare': 4, 'hat': 4}), ('tercinas', {'kick': 3, 'snare': 3, 'hat': 3})):
    for tol, alpha in ((0.03, 0.7), (0.03, 1.0), (0.05, 1.0)):
        for cj in ('treino', 'teste'):
            f, e = run(tol, alpha, per, cj)
            print('%-20s tol %.0f ms alpha %.1f %-6s F1 antes %s depois %s | erro abs medio (ms) antes %.1f depois %.1f' % (per_name, tol * 1000, alpha, cj, f['antes'], f['depois'], e[0], e[1]))
