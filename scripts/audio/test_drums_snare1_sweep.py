import sys, json, itertools
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import match
R = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/gtpool.json')); AUD = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/audit_v1.json'))
def sel(f, fm, body, tilt, sus, kkmax, gap=.09, W=.25, Rr=1.25):
    a = {k: np.array(v) for k, v in f.items()}; ok = (a['fm'] >= fm) & (a['body'] >= body) & (a['tilt'] >= tilt) & (a['sus'] >= sus) & (a['kk'] <= kkmax); idx = np.where(ok)[0]; t = a['t'][idx]; s = a['fm'][idx] + 0.002 * a['body'][idx]
    o = np.argsort(-s); keep = []
    for j in o:
        if all(abs(t[j] - t[q]) >= gap for q in keep): keep.append(j)
    keep = [j for j in keep if not any(q != j and abs(t[q] - t[j]) < W and s[q] >= Rr * s[j] for q in keep)]
    return np.sort(t[keep])
def bench(par):
    tp = fp = fn = 0
    for nm, e in R.items():
        if not nm.startswith('B_'): continue
        t = sel(e['f'], *par); m = len(match(sorted(e['gt']), list(t), .05)); tp += m; fp += len(t) - m; fn += len(e['gt']) - m
    return 2 * tp / (2 * tp + fp + fn), tp / max(1, tp + fp), tp / max(1, tp + fn)
def real(par):
    o = {}
    for nm, e in R.items():
        if nm.startswith('B_'): continue
        t = sel(e['f'], *par); bt = AUD[nm]['batida_s']; d = np.diff(t); o[nm] = (len(t), round(len(t) / e['dur'], 2), round(float(np.median(d)) / bt, 2) if len(d) else 0)
    return o

res = []
for fm, body, tilt, sus, kk in itertools.product([.4, .6], [10, 15, 20, 30, 40], [-3, 0, 3], [-60, -30, -20], [1.0]):
    par = (fm, body, tilt, sus, kk); b = bench(par); r = real(par); res.append((b[0], par, b, r))
for b0, par, b, r in sorted(res, key=lambda z: -z[0])[:14]: print('SW', par, [round(v, 3) for v in b], r, flush=True)
