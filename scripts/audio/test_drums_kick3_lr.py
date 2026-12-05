# KICK3: regressao logistica (treino SO no ajuste: Sweet, Candy, Love Missile) sobre o pool frouxo; escore p = P(candidato casa o gabarito v2, tol. 50 ms).
# Selecao: p >= theta + supressao por vizinho mais forte (ns) usando p. Mede ajuste/teste/bench; grava lab/kick3/lr_<rotulo>.json com os coeficientes.
# Uso: blender ... --python test_drums_kick3_lr.py -- <rotulo> <lista de features separadas por virgula> [l2]
import sys, json, itertools
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import match
ROOT = 'F:/Projetos_2/Visualizer_2027'; R = json.load(open(ROOT + '/lab/kick3/pool.json'))
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; FEATS = a[1].split(','); L2 = float(a[2]) if len(a) > 2 else 1.0
i_ = lambda o: (o + 4) // 2
def feats(e):
    cen = np.array(e['cen']); en = np.array(e['en']); f = {k: np.array(v) for k, v in e['f'].items()}
    d = dict(act=np.clip(f['act'], 0, 2), gv=np.clip(f['gv'], 0, 2), clk=np.clip(f['clk'], 0, 20) / 10, rise=np.clip(f['rise'], 0, 40) / 20, rel=np.clip(f['pkdb'] - f['lm'], -10, 30) / 15,
             dcen=np.clip(cen[:, i_(0):i_(4) + 1].mean(1) - cen[:, i_(10):i_(20) + 1].mean(1), -0.5, 1.5), cvar=np.clip(cen[:, i_(6):i_(24) + 1].std(1), 0, 0.6) * 3,
             grid=f['grid'] * 4, dec=np.clip(f['dec'], 0, 1.5), sn=np.clip(f['sn'], 0, 1.5), dec20=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(20)], -20, 30) / 15,
             dec36=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(36)], -20, 30) / 15, c0=cen[:, i_(0)] - 6.5, t7=f['t7'])
    d['gridc'] = np.clip(d['grid'], 0, 0.3); d['gridd'] = np.clip(d['grid'], 0, 0.15); d['act2'] = d['act'] ** 2; d['dcenXact'] = d['dcen'] * d['act']
    return np.stack([d[k] for k in FEATS], 1), f['t']
for nm, e in R.items():
    e['X'], e['t'] = feats(e); gt = np.array(sorted(e['gt'])); e['y'] = np.array([np.abs(gt - x).min() <= .05 for x in e['t']], float)
tr = [e for e in R.values() if e['grupo'] == 'ajuste']; X = np.vstack([e['X'] for e in tr]); y = np.concatenate([e['y'] for e in tr])
X1 = np.hstack([X, np.ones((len(X), 1))]); w = np.zeros(X1.shape[1]); sw = np.where(y > 0, 1.0, 0.35)    # peso menor nos negativos (muito mais numerosos)
for it in range(60):
    p = 1 / (1 + np.exp(-X1 @ w)); g = X1.T @ (sw * (p - y)) + L2 * np.r_[w[:-1], 0]; Hh = (X1 * (sw * p * (1 - p))[:, None]).T @ X1 + L2 * np.eye(len(w)); w -= np.linalg.solve(Hh, g)
print('K3L pesos', dict(zip(FEATS + ['bias'], np.round(w, 2))))
for e in R.values(): e['p'] = 1 / (1 + np.exp(-np.hstack([e['X'], np.ones((len(e['X']), 1))]) @ w))

def sel(e, th, W, Rr):
    p = e['p']; t = e['t']; keep = p >= th; idx = np.where(keep)[0]; tt, ss = t[idx], p[idx]; drop = np.zeros(len(idx), bool)
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
    keep[idx[drop]] = False; return keep
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste'); res = {}
for th, (W, Rr) in itertools.product([.5, .6, .65, .7, .75, .8, .85, .9], [(.25, 1.1), (.2, 1.1), (.3, 1.1), (.25, 1.2)]):
    agg = {g: [0, 0, 0] for g in GROUPS}; per = {}
    for nm, e in R.items():
        k = sel(e, th, W, Rr); t = list(e['t'][k]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp; g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn
        if not e['grupo'].startswith('bench'): per[nm] = [round(2 * tp / max(1, 2 * tp + fp + fn), 2), round(tp / max(1, tp + fp), 2), round(tp / max(1, tp + fn), 2)]
    f1 = {g: round(2 * tp / max(1, 2 * tp + fp + fn), 4) for g, (tp, fp, fn) in agg.items()}; res[f'th{th} ns{W},{Rr}'] = dict(f1=f1, faixa=per, th=th, ns=[W, Rr])
json.dump(dict(feats=FEATS, w=[float(v) for v in w], res=res), open(f'{ROOT}/lab/kick3/lr_{label}.json', 'w'), indent=1)
for vn, o in sorted(res.items(), key=lambda kv: -kv[1]['f1']['ajuste'])[:6]: print('K3L', vn, ' '.join(f"{g[:8]} {o['f1'][g]:.3f}" for g in GROUPS), o['faixa'], flush=True)
# LOFO dentro do ajuste (treina nos outros 2 arquivos do ajuste, prediz o terceiro): estimativa honesta do ajuste por (theta, ns)
def fit(es):
    X = np.vstack([e['X'] for e in es]); y = np.concatenate([e['y'] for e in es]); X1 = np.hstack([X, np.ones((len(X), 1))]); w = np.zeros(X1.shape[1]); sw = np.where(y > 0, 1.0, 0.35)
    for it in range(60):
        p = 1 / (1 + np.exp(-X1 @ w)); g = X1.T @ (sw * (p - y)) + L2 * np.r_[w[:-1], 0]; Hh = (X1 * (sw * p * (1 - p))[:, None]).T @ X1 + L2 * np.eye(len(w)); w -= np.linalg.solve(Hh, g)
    return w
names = [n for n, e in R.items() if e['grupo'] == 'ajuste']; W_ = {n: fit([R[m] for m in names if m != n]) for n in names}
lo = {}
for th, (W, Rr) in itertools.product([.5, .6, .65, .7, .75, .8, .85, .9], [(.25, 1.1), (.2, 1.1), (.3, 1.1), (.25, 1.2)]):
    tp = fp = fn = 0
    for n in names:
        e = R[n]; saved = e['p']; e['p'] = 1 / (1 + np.exp(-np.hstack([e['X'], np.ones((len(e['X']), 1))]) @ W_[n])); k = sel(e, th, W, Rr); e['p'] = saved
        t = list(e['t'][k]); m = len(match(sorted(e['gt']), t, .05)); tp += m; fp += len(t) - m; fn += len(e['gt']) - m
    lo[f'th{th} ns{W},{Rr}'] = round(2 * tp / (2 * tp + fp + fn), 4)
print('K3L LOFO-ajuste top', sorted(lo.items(), key=lambda kv: -kv[1])[:6], flush=True)
json.dump(dict(feats=FEATS, w=[float(v) for v in w], res=res, lofo=lo), open(f'{ROOT}/lab/kick3/lr_{label}.json', 'w'), indent=1)
