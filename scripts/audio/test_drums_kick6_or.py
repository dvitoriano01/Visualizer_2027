# KICK6: 3o modelo C (logistico) em OU com A (tuned8) e B (tuned9 lr2) usando atributos de pulso grave sem ataque (lab/kick6/extra.json, test_drums_kick6_feat.py).
# Treino SO em ajuste (Sweet, Candy, Love Missile) + k808_tr; teste/Mambo so reportados. Uso: blender ... --python test_drums_kick6_or.py -- <rotulo> <extras csv> [l2] [rotulo_gt: v2|st]
import sys, json, itertools
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
exec(open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick5_diag.py', encoding='utf-8').read().split("for nm, e in R.items():\n    gt = np.array")[0])
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; EXTRA = [s for s in a[1].split(',') if s]; L2 = float(a[2]) if len(a) > 2 else 1.0; LAB = a[3] if len(a) > 3 else 'v2'; SNM = float(a[4]) if len(a) > 4 else 99.; CKM = float(a[5]) if len(a) > 5 else 99.
X6 = json.load(open(ROOT + '/lab/kick6/extra.json'))
CL = dict(res=(-5, 30, 15), slow=(-5, 30, 15), resb=(-5, 30, 15), tflux=(0, 20, 10), sl=(-5, 30, 15))
for nm, e in R.items():
    for k in CL: lo, hi, s = CL[k]; e['d'][k] = np.clip(np.array(X6[nm][k]), lo, hi) / s
FB = P9['lr2']['feats']; FC = FB + EXTRA
def keep0(e):
    keep = (e['pA'] >= P9['th']) | (e['pB'] >= P9['lr2']['th']); p = np.where(e['pA'] >= P9['th'], e['pA'], e['pB']); return keep, p
# ---- gabarito estrito: v2 e (aceito pelo tuned9 OU subida >= 12 dB no sub)
def nsel(t, p, keep, W=.2, Rr=1.1):
    idx = np.where(keep)[0]; tt, ss = t[idx], p[idx]; drop = []
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop.append(idx[k])
    keep = keep.copy(); keep[drop] = False; return keep
for nm, e in R.items():
    t = e['t']; k, p = keep0(e); e['k9'] = nsel(t, p, k); gt = np.array(sorted(e['gt'])); rise = np.array(e['f']['rise']); st = []
    for g in gt:
        j = int(np.argmin(np.abs(t - g)))
        st.append(bool(np.abs(t[j] - g) <= .05 and (e['k9'][j] or rise[j] >= 12)))
    e['strict'] = gt[np.array(st, bool)] if len(gt) else gt; e['y'] = np.array([np.abs(gt - x).min() <= .05 if len(gt) else False for x in t], float)
    e['ydc'] = np.array([(np.abs(e['strict'] - x).min() <= .05 if len(e['strict']) else False) for x in t]); e['dc'] = np.array([(np.abs(gt - x).min() <= .05 and not e['ydc'][i]) if len(gt) else False for i, x in enumerate(t)])
    if e['grupo'] == 'ajuste': print('K6S', nm, 'v2', len(gt), 'estrito', len(e['strict']), flush=True)
def fit(es, FS, w8=1.0):
    X = np.vstack([np.stack([e['d'][k] for k in FS], 1) for e in es]); y = np.concatenate([(e['ydc'] if LAB == 'st' else e['y']) for e in es]).astype(float); X1 = np.hstack([X, np.ones((len(X), 1))]); w = np.zeros(X1.shape[1])
    sw = np.concatenate([np.where((e['ydc'] if LAB == 'st' else e['y']) > 0, 1.0, 0.35) * (0 if (LAB == 'st' and False) else 1) * (np.where(e['dc'], 0.0, 1.0) if LAB == 'st' else 1.0) for e in es])
    for it in range(60):
        p = 1 / (1 + np.exp(-X1 @ w)); g = X1.T @ (sw * (p - y)) + L2 * np.r_[w[:-1], 0]; Hh = (X1 * (sw * p * (1 - p))[:, None]).T @ X1 + L2 * np.eye(len(w)); w -= np.linalg.solve(Hh, g)
    return w
tr = [e for e in R.values() if e['grupo'] in ('ajuste', 'k808_tr')]; wC = fit(tr, FC); print('K6 pesos', dict(zip(FC + ['bias'], np.round(wC, 2))), flush=True)
for e in R.values(): e['pC'] = 1 / (1 + np.exp(-(np.stack([e['d'][k] for k in FC], 1) @ wC[:-1] + wC[-1])))
def sel(e, thC):
    t = e['t']; kA = e['pA'] >= P9['th']; kB = e['pB'] >= P9['lr2']['th']; kC = (e['pC'] >= thC) & (e['d']['sn'] <= SNM) & (e['d']['clk'] <= CKM); keep = kA | kB | kC; p = np.where(kA, e['pA'], np.where(kB, e['pB'], e['pC'])); return nsel(t, p, keep)
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste', 'k808_tr', 'k808_va', 'kout_va'); res = {}
def f1s(thC):
    agg = {g: [0, 0, 0] for g in GROUPS}; per = {}; ag_st = {}
    for nm, e in R.items():
        k = sel(e, thC) if thC <= 1 else e['k9']; t = e['t'][k]; gt = sorted(e['gt']); tp = len(match(gt, list(t), .05)); fp = len(t) - tp; fn = len(gt) - tp; g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn; per[nm] = round(2 * tp / max(1, 2 * tp + fp + fn), 3)
        if nm in ('Sweet', 'Love_Missile', 'Candy_Shop'):
            gs = list(e['strict']); tp2 = len(match(gs, list(t), .05)); fp2 = len(t) - tp2; fn2 = len(gs) - tp2
            dcm = np.array([np.abs(np.array(gt) - x).min() <= .05 for x in t]) & ~np.array([np.abs(np.array(gs) - x).min() <= .05 if len(gs) else False for x in t]); fp3 = int(fp2 - dcm.sum())
            per[nm + '_st'] = round(2 * tp2 / max(1, 2 * tp2 + fp2 + fn2), 3); per[nm + '_stdc'] = round(2 * tp2 / max(1, 2 * tp2 + fp3 + fn2), 3)
        if nm == 'Mambo':
            gg = np.array(gt); sec = gg[(gg >= 10.4) & (gg <= 21.6)]; hit = len(match(sorted(sec), list(t), .05)); per['Mambo_sec'] = f'{hit}/{len(sec)}'; per['Mambo_fp_sec'] = int(((t >= 10.4) & (t <= 21.6)).sum()) - hit
    return {g: round(2 * tp / max(1, 2 * tp + fp + fn), 4) for g, (tp, fp, fn) in agg.items()}, per
for th in [9, .95, .9, .85, .8, .75, .7, .65, .6, .55, .5]:
    f1, per = f1s(th); res[th] = dict(f1=f1, per=per)
    print('K6', label, 'thC', th, ' '.join(f"{g[:8]} {f1[g]:.3f}" for g in GROUPS), '| Mambo', per['Mambo'], per['Mambo_sec'], 'fpsec', per['Mambo_fp_sec'], '| st/stdc Sw', per['Sweet_st'], per['Sweet_stdc'], 'LM', per['Love_Missile_st'], per['Love_Missile_stdc'], 'Cd', per['Candy_Shop_st'], flush=True)
json.dump(dict(feats=FC, w=[float(v) for v in wC], l2=L2, lab=LAB, res={str(k): v for k, v in res.items()}), open(f'{ROOT}/lab/kick6/or_{label}.json', 'w'), indent=1)
