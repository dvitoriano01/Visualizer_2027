# KICK5: diagnostico dos kicks PERDIDOS do tuned9 (offline, sobre os caches lab/kick3/pool.json e lab/kick4/pool808.json): fora do pool / escore baixo / supressao por vizinho.
# Uso: blender -b --factory-startup --python test_drums_kick5_diag.py
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import match
src = open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick4_or.py', encoding='utf-8').read()
ROOT = 'F:/Projetos_2/Visualizer_2027'; R = json.load(open(ROOT + '/lab/kick3/pool.json')); R.update(json.load(open(ROOT + '/lab/kick4/pool808.json')))
P9 = json.load(open(ROOT + '/assets/audio/bench/tuned9.json'))['kick']['lr']; i_ = lambda o: (o + 4) // 2
def feats(e):
    cen = np.array(e['cen']); en = np.array(e['en']); f = {k: np.array(v) for k, v in e['f'].items()}
    d = dict(act=np.clip(f['act'], 0, 2), gv=np.clip(f['gv'], 0, 2), clk=np.clip(f['clk'], 0, 20) / 10, rise=np.clip(f['rise'], 0, 40) / 20, rel=np.clip(f['pkdb'] - f['lm'], -10, 30) / 15,
             dcen=np.clip(cen[:, i_(0):i_(4) + 1].mean(1) - cen[:, i_(10):i_(20) + 1].mean(1), -0.5, 1.5), cvar=np.clip(cen[:, i_(6):i_(24) + 1].std(1), 0, 0.6) * 3,
             grid=f['grid'] * 4, dec=np.clip(f['dec'], 0, 1.5), sn=np.clip(f['sn'], 0, 1.5), dec20=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(20)], -20, 30) / 15,
             dec36=np.clip(en[:, i_(0):i_(2) + 1].max(1) - en[:, i_(36)], -20, 30) / 15, c0=cen[:, i_(0)] - 6.5)
    d['gridc'] = np.clip(d['grid'], 0, 0.3); d['risec'] = np.minimum(d['rise'], 0.6); d['relc'] = np.minimum(d['rel'], 1.0)
    d['jump'] = np.clip(en[:, i_(0):i_(8) + 1].max(1) - en[:, i_(-4)], -5, 25) / 10; d['jump2'] = np.clip(en[:, i_(0):i_(4) + 1].max(1) - en[:, i_(-4):i_(-2) + 1].mean(1), -5, 25) / 10
    return d, f['t']
def score(d, L): w = np.asarray(L['w']); return 1 / (1 + np.exp(-(np.stack([d[k] for k in L['feats']], 1) @ w[:-1] + w[-1])))
for nm, e in R.items():
    d, t = feats(e); e['d'] = d; e['t'] = t; e['pA'] = score(d, P9); e['pB'] = score(d, P9['lr2'])
def run(e):
    keep = (e['pA'] >= P9['th']) | (e['pB'] >= P9['lr2']['th']); p = np.where(e['pA'] >= P9['th'], e['pA'], e['pB']); idx = np.where(keep)[0]; tt, ss = e['t'][idx], p[idx]; drop = {}
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - .2), np.searchsorted(tt, tt[k] + .2); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= 1.1 * ss[k]).any(): drop[idx[k]] = idx[nb[np.argmax(ss[nb])]]
    for k in drop: keep[k] = False
    return keep, p, drop
for nm, e in R.items():
    gt = np.array(sorted(e['gt'])); keep, p, drop = run(e); t = e['t']; hits = {int(np.argmin(np.abs(t - g))) for g in gt if np.abs(t - g).min() <= .05 and keep[int(np.argmin(np.abs(t - g)))]}
    cats = dict(fora_pool=[], escore=[], supressao=[]); ok = 0
    for g in gt:
        j = int(np.argmin(np.abs(t - g)))
        if np.abs(t[j] - g) > .05: cats['fora_pool'].append(round(float(g), 2)); continue
        if keep[j]: ok += 1; continue
        if (e['pA'][j] >= P9['th']) or (e['pB'][j] >= P9['lr2']['th']): cats['supressao'].append((round(float(g), 2), round(float(t[drop[j]] - t[j]), 3), round(float(p[drop[j]] / p[j]), 2) if j in drop else None))
        else: cats['escore'].append((round(float(g), 2), round(float(e['pA'][j]), 2), round(float(e['pB'][j]), 2)))
    print('K5D', nm, e['grupo'], 'gt', len(gt), 'ok', ok, 'fora_pool', len(cats['fora_pool']), 'escore', len(cats['escore']), 'supressao', len(cats['supressao']), 'FP', int(keep.sum()) - ok, flush=True)
    if nm in ('Mambo',) or nm.endswith('_1') and e['grupo'] == 'k808_va':
        print('K5D  fora', cats['fora_pool'][:12]); print('K5D  escore(t,pA,pB)', cats['escore'][:25]); print('K5D  supr(t,dt,ratio)', cats['supressao'][:25], flush=True)
    if nm == 'Mambo':
        mis = [np.argmin(np.abs(t - g)) for g in gt if np.abs(t - g).min() <= .05 and not keep[int(np.argmin(np.abs(t - g)))]]; hit = list(hits)
        for k in e['d']: print('K5D   feat', k, 'perdidos med', round(float(np.median(e['d'][k][mis])), 2), 'acertos med', round(float(np.median(e['d'][k][hit])), 2), 'FP med', round(float(np.median(e['d'][k][[i for i in np.where(keep)[0] if i not in hits]])), 2))
