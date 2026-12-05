# SNARE1b: regressao logistica (treino SO no ajuste: Sweet, Candy, Love Missile; rotulos = gt_snare_<Nome>_v2) sobre o pool da caixa; varre feats/L2/th/ns; reporta F1 vs v2 e vs v1, bench.
# Escolha pelo ajuste com restricao do bench (treino >= 0,83 e teste >= 0,78). Grava lab/snare1/lr_best.json. Uso: blender ... --python test_drums_snare1_lr.py
import sys, json, itertools
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import match
R = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/pool.json'))
FS = {'A': ['act', 'gv', 'body', 'babs', 'tilt', 'sus', 'nb', 'kk', 'hh', 'gridc'], 'B': ['act', 'gv', 'body', 'babs', 'tilt', 'nb', 'kk', 'hh'], 'C': ['act', 'gv', 'body', 'babs', 'tilt', 'sus', 'nb', 'kk', 'hh', 'gridc', 'bodyXact']}
for e in R.values():
    e['t'] = np.array(e['f']['t']); gt = np.array(sorted(e['gt'])); e['y'] = np.array([np.abs(gt - x).min() <= .05 for x in e['t']], float)
def X(e, fe): return np.stack([np.array(e['f'][k]) for k in fe], 1)
def fit(es, fe, L2):
    Xa = np.vstack([X(e, fe) for e in es]); y = np.concatenate([e['y'] for e in es]); X1 = np.hstack([Xa, np.ones((len(Xa), 1))]); w = np.zeros(X1.shape[1]); sw = np.where(y > 0, 1.0, 0.35)
    for it in range(60):
        p = 1 / (1 + np.exp(-X1 @ w)); g = X1.T @ (sw * (p - y)) + L2 * np.r_[w[:-1], 0]; Hh = (X1 * (sw * p * (1 - p))[:, None]).T @ X1 + L2 * np.eye(len(w)); w -= np.linalg.solve(Hh, g)
    return w
def sel(e, fe, w, th, W, Rr):
    p = 1 / (1 + np.exp(-np.hstack([X(e, fe), np.ones((len(e['t']), 1))]) @ w)); keep = p >= th; idx = np.where(keep)[0]; tt, ss = e['t'][idx], p[idx]; drop = np.zeros(len(idx), bool)
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
    keep[idx[drop]] = False; return e['t'][keep]
def score(es, fe, w, th, W, Rr, key='gt'):
    a = {}
    for nm, e in es.items():
        t = list(sel(e, fe, w, th, W, Rr)); tp = len(match(sorted(e[key]), t, .05)); g = a.setdefault(e['grupo'], [0, 0, 0]); g[0] += tp; g[1] += len(t) - tp; g[2] += len(e[key]) - tp
    return {k: round(2 * v[0] / max(1, 2 * v[0] + v[1] + v[2]), 3) for k, v in a.items()}
tr = [e for e in R.values() if e['grupo'] == 'ajuste']; out = []
for fn, L2 in itertools.product(FS, [1, 3, 10]):
    fe = FS[fn]; w = fit(tr, fe, L2)
    for th, ns in itertools.product([.4, .5, .6, .7, .8], [(.2, 1.1), (.25, 1.1), (.3, 1.1), (.25, 1.3)]):
        s = score(R, fe, w, th, *ns); out.append((s['ajuste'], fn, L2, th, ns, s, w))
ok = [o for o in out if o[5]['bench_treino'] >= 0.83 and o[5]['bench_teste'] >= 0.78]
for o in sorted(out, key=lambda z: -z[0])[:5]: print('S1L top geral', o[1:6], flush=True)
best = sorted(ok, key=lambda z: -z[0])[0]; print('S1L ESCOLHIDO (ajuste, bench ok)', best[1:6], flush=True)
_, fn, L2, th, ns, s, w = best; fe = FS[fn]
# v1 e por faixa
v1 = {nm: dict(R[nm], gt=R[nm]['gt1']) for nm in R if not nm.startswith('B_')}; print('S1L vs v1', score(v1, fe, w, th, *ns), flush=True)
for nm in R:
    if nm.startswith('B_'): continue
    t = list(sel(R[nm], fe, w, th, *ns)); tp = len(match(sorted(R[nm]['gt']), t, .05)); print('S1L faixa', nm, 'F1 v2', round(2 * tp / max(1, len(t) + len(R[nm]['gt'])), 3), 'n det', len(t), 'n v2', len(R[nm]['gt']))
names = [n for n in R if R[n]['grupo'] == 'ajuste']; tp = fp = fn_ = 0
for n in names:
    wl = fit([R[m] for m in names if m != n], fe, L2); t = list(sel(R[n], fe, wl, th, *ns)); m = len(match(sorted(R[n]['gt']), t, .05)); tp += m; fp += len(t) - m; fn_ += len(R[n]['gt']) - m
print('S1L LOFO ajuste', round(2 * tp / (2 * tp + fp + fn_), 3))
json.dump(dict(feats=fe, w=[float(v) for v in w], th=th, ns=list(ns), L2=L2, score=s), open('F:/Projetos_2/Visualizer_2027/lab/snare1/lr_best.json', 'w'), indent=1)
