# Roda um detector no benchmark sintetico e imprime F1 por classe, conjunto (treino/teste) e nivel de acompanhamento. EXPERIMENT.
# Uso: blender -b --factory-startup --python bench_run.py -- <pasta_bench> [saida.json] [padroes_filtro]
import sys, os, json, glob, wave, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--') - 1] if False else __file__)) if '__file__' in globals() else r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import detect_drums, DEFAULT
a = sys.argv[sys.argv.index('--') + 1:]; DIR = a[0]; OUT = a[1] if len(a) > 1 else None
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
def run(params=None, quiet=False, lat_report=False):
    rows = {}; errs = {c: [] for c in ('kick', 'snare', 'hat')}; tt = 0; td = 0
    for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
        m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); t0 = time.time(); P = detect_drums(x, sr, params); tt += time.time() - t0; td += m['dur_s']
        r = evaluate(m['verdade'], {c: [t for t, _ in P[c]] for c in P}, m['dur_s'], .05)
        for c in r:
            rows.setdefault((m['conjunto'], m['nivel'], c), []).append(r[c])
            T = np.array(m['verdade'][c]); p = np.array([t for t, _ in P[c]])
            for t in T:
                if len(p): d = p[np.argmin(abs(p - t))] - t; errs[c].append(d * 1000) if abs(d) <= .05 else None
    summ = {}
    for (cj, nv, c), L in rows.items():
        tp, fp, fn = sum(r['tp'] for r in L), sum(r['fp'] for r in L), sum(r['fn'] for r in L)
        pr = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); summ[(cj, nv, c)] = (round(pr, 2), round(rc, 2), round(2 * pr * rc / max(1e-9, pr + rc), 2))
    if not quiet:
        print('conjunto nivel        ' + '   '.join(f'{c:>16s}' for c in ('kick', 'snare', 'hat')) + '   (prec/rec/F1)')
        for cj in ('treino', 'teste'):
            for nv in ('solo', 'acc_m6dB', 'acc_0dB', 'acc_p6dB'):
                print(f'{cj:8s} {nv:11s} ' + '   '.join('%5.2f/%4.2f/%4.2f  ' % summ[(cj, nv, c)] for c in ('kick', 'snare', 'hat')))
        print('mediana do erro de tempo (ms):', {c: round(float(np.median(e)), 1) if e else None for c, e in errs.items()}, '| tempo de proc/duracao: %.3f' % (tt / td))
    return summ, {c: float(np.median(e)) if e else 0.0 for c, e in errs.items()}
if __name__ == '__main__':
    s, lat = run()
    if OUT: json.dump({'|'.join(k): v for k, v in s.items()}, open(OUT, 'w'))
