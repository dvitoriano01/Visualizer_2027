# Varredura de limiar (k, piso) por classe SOMENTE no conjunto de treino; reporta tambem o teste com o par escolhido. EXPERIMENT.
# Uso: blender -b --factory-startup --python tune.py -- <pasta_bench> <saida_params.json>
import sys, os, json, glob, wave, itertools
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.dsp import local_thresh, pick_peaks
from analyser.onsets import DEFAULT, detect_drums
a = sys.argv[sys.argv.index('--') + 1:]; DIR, OUT = a[0], a[1]
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
data = []
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); P = dict(DEFAULT)
    for c in ('kick', 'snare', 'hat'): P[c] = dict(P[c], k=1e9)     # so as curvas
    _, cur = detect_drums(x, sr, P, True); data.append((m, cur, sr))
fps = 44100 / DEFAULT['hop']; best = {}
KS = [2, 3, 5, 8]; FL = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
for c in ('kick', 'snare', 'hat'):
    res = {}
    for k, fl in itertools.product(KS, FL):
        tot = {'treino': [0, 0, 0], 'teste': [0, 0, 0]}
        for m, cur, sr in data:
            f = cur[c]; thr = np.maximum(local_thresh(f, fps, k), fl * np.percentile(f, 99.5)); pk = pick_peaks(f, thr, fps, DEFAULT[c]['gap'])
            t = (pk * DEFAULT['hop'] + DEFAULT[c]['n'] / 2) / sr; r = evaluate({c: m['verdade'][c]}, {c: list(t)}, m['dur_s'], .05)[c]
            for i, key in enumerate(('tp', 'fp', 'fn')): tot[m['conjunto']][i] += r[key]
        def f1(v): tp, fp, fn = v; p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); return 2 * p * rc / max(1e-9, p + rc)
        res[(k, fl)] = (f1(tot['treino']), f1(tot['teste']))
    kb = max(res, key=lambda q: res[q][0]); best[c] = dict(k=kb[0], floor=kb[1]); print(c, 'melhor no TREINO k=%s piso=%s  F1 treino %.3f | teste %.3f' % (kb[0], kb[1], *res[kb]))
json.dump(best, open(OUT, 'w'))
