# KICK4: regressao logistica do kick (como KICK3) treinada em ajuste (3 mixes reais) + k808_tr (808 sinteticos *_0 do bench BAIXO2). Validacao 808 = *_1; regressao = kout_va.
# Uso: blender ... --python test_drums_kick4_lr.py -- <rotulo> <feats> [l2] [peso808]   (peso808 = peso de amostra extra dos candidatos de k808_tr; 0 = so ajuste = tuned8)
import sys, json, itertools
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import match
ROOT = 'F:/Projetos_2/Visualizer_2027'; R = json.load(open(ROOT + '/lab/kick3/pool.json')); R.update(json.load(open(ROOT + '/lab/kick4/pool808.json')))
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; FEATS = a[1].split(','); L2 = float(a[2]) if len(a) > 2 else 1.0; W8 = float(a[3]) if len(a) > 3 else 1.0
i_ = lambda o: (o + 4) // 2
def feats(e):
    cen = np.array(e['cen']); en = np.array(e['en']); f = {k: np.array(v) for k, v in e['f'].items()}
    d = dict(act=np.clip(f['act'], 0, 2), gv=np.clip(f['gv'], 0, 2), clk=np.clip(f['clk'], 0, 20) / 10, rise=np.clip(f['rise'], 0, 40) / 20, rel=np.clip(f['pkdb'] - f['lm'], -10, 30) / 15,
             dcen=np.clip(cen[:, i_(0):i_(4) + 1].mean(1) - cen[:, i_(10):i_(20) + 1].mean(1), -0.5, 1.5), cvar=np.clip(cen[:, i_(6):i_(24) + 1].std(1), 0, 0.6) * 3,
             grid=f['grid'] * 4, dec=np.clip(f['dec'], 0, 1.5), sn=np.clip(f['sn'], 0, 1.5), dec20=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(20)], -20, 30) / 15,
             dec36=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(36)], -20, 30) / 15, c0=cen[:, i_(0)] - 6.5, t7=f['t7'])
    d['gridc'] = np.clip(d['grid'], 0, 0.3); d['act2'] = d['act'] ** 2; d['dcenXact'] = d['dcen'] * d['act']; d['jump'] = np.clip(en[:, i_(0):i_(8) + 1].max(1) - en[:, i_(-4)], -5, 25) / 10; d['jump2'] = np.clip(en[:, i_(0):i_(4) + 1].max(1) - en[:, i_(-4):i_(-2) + 1].mean(1), -5, 25) / 10; d['jx'] = d['jump'] * d['act']; d['risec'] = np.minimum(d['rise'], 0.6); d['relc'] = np.minimum(d['rel'], 1.0)
    return np.stack([d[k] for k in FEATS], 1), f['t']
for nm, e in R.items():
    e['X'], e['t'] = feats(e); gt = np.array(sorted(e['gt'])); e['y'] = np.array([np.abs(gt - x).min() <= .05 for x in e['t']], float)
    if e['grupo'].startswith('k808') or e['grupo'] == 'kout_va': print('K4 recall do pool', nm, round(float(sum(np.abs(e['t'] - g).min() <= .05 for g in gt)) / len(gt), 3), flush=True)
def fit(es, w8):
    X = np.vstack([e['X'] for e in es]); y = np.concatenate([e['y'] for e in es]); X1 = np.hstack([X, np.ones((len(X), 1))]); w = np.zeros(X1.shape[1])
    sw = np.concatenate([np.where(e['y'] > 0, 1.0, 0.35) * (w8 if e['grupo'] == 'k808_tr' else 1.0) for e in es])
    for it in range(60):
        p = 1 / (1 + np.exp(-X1 @ w)); g = X1.T @ (sw * (p - y)) + L2 * np.r_[w[:-1], 0]; Hh = (X1 * (sw * p * (1 - p))[:, None]).T @ X1 + L2 * np.eye(len(w)); w -= np.linalg.solve(Hh, g)
    return w
tr = [e for e in R.values() if e['grupo'] == 'ajuste' or (W8 > 0 and e['grupo'] == 'k808_tr')]; w = fit(tr, W8)
print('K4 pesos', dict(zip(FEATS + ['bias'], np.round(w, 2))), flush=True)
for e in R.values(): e['p'] = 1 / (1 + np.exp(-np.hstack([e['X'], np.ones((len(e['X']), 1))]) @ w))
def sel(e, th, W, Rr):
    p = e['p']; t = e['t']; keep = p >= th; idx = np.where(keep)[0]; tt, ss = t[idx], p[idx]; drop = np.zeros(len(idx), bool)
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
    keep[idx[drop]] = False; return keep
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste', 'k808_tr', 'k808_va', 'kout_va'); res = {}
for th, (W, Rr) in itertools.product([.4, .5, .55, .6, .65, .7, .75, .8], [(.25, 1.1), (.2, 1.1), (.3, 1.1)]):
    agg = {g: [0, 0, 0] for g in GROUPS}; per = {}
    for nm, e in R.items():
        k = sel(e, th, W, Rr); t = list(e['t'][k]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp; g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn
        per[nm] = round(2 * tp / max(1, 2 * tp + fp + fn), 2)
    f1 = {g: round(2 * tp / max(1, 2 * tp + fp + fn), 4) for g, (tp, fp, fn) in agg.items()}; res[f'th{th} ns{W},{Rr}'] = dict(f1=f1, faixa=per, th=th, ns=[W, Rr])
json.dump(dict(feats=FEATS, w=[float(v) for v in w], l2=L2, w808=W8, res=res), open(f'{ROOT}/lab/kick4/lr_{label}.json', 'w'), indent=1)
ok = lambda o: o['f1']['ajuste'] >= .833 and o['f1']['bench_treino'] >= .958 and o['f1']['bench_teste'] >= .90
for vn, o in sorted(res.items(), key=lambda kv: -(kv[1]['f1']['ajuste'] + kv[1]['f1']['k808_va'] + (0 if ok(kv[1]) else -9)))[:5]:
    print('K4', label, vn, ' '.join(f"{g[:8]} {o['f1'][g]:.3f}" for g in GROUPS), 'OK' if ok(o) else '--', flush=True)
vn0 = 'th0.65 ns0.2,1.1'; print('K4', label, 'REF', vn0, ' '.join(f"{g[:8]} {res[vn0]['f1'][g]:.3f}" for g in GROUPS), flush=True)
