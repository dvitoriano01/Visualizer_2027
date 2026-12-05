# KICK3: regras de selecao do kick SEM audio sobre o pool frouxo de test_drums_kick3_feat.py (lab/kick3/pool.json). Varredura em grade;
# escolha SO pelo ajuste (restricao: bench treino >= 0,93 e bench teste >= tuned7 - 0,01). Gabarito v2 (reais) / verdade exata (bench), tol. 50 ms.
# Uso: blender -b --factory-startup --python test_drums_kick3_rules.py -- <rotulo> <grade.json|@arquivo> [topN]
import sys, json, itertools
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import match
ROOT = 'F:/Projetos_2/Visualizer_2027'; R = json.load(open(ROOT + '/lab/kick3/pool.json'))
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; G = json.load(open(a[1][1:])) if a[1].startswith('@') else json.loads(a[1])
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste')
i_ = lambda o: (o + 4) // 2
for e in R.values():
    cen = np.array(e['cen']); en = np.array(e['en']); f = {k: np.array(v) for k, v in e['f'].items()}
    f['dcen'] = cen[:, i_(0):i_(4) + 1].mean(1) - cen[:, i_(10):i_(20) + 1].mean(1); f['cvar'] = cen[:, i_(6):i_(24) + 1].std(1)
    f['rel'] = f['pkdb'] - f['lm']; e['F'] = f
BASE = dict(act0=.2, gv0=.4, dv=[.35, .5], gp=[.06, .4], rise=12, dc=None, ns=[.25, 1.1], cb=[2, 6], dbonus=0, rel=None, rg=None)

def select(F, v):
    v = {**BASE, **v}; n = len(F['t']); t = F['t']; act = F['act']
    keep = (act >= v['act0']) & (F['gv'] >= v['gv0'])
    if v['dv']: keep &= ~((F['dec'] >= v['dv'][0]) & (act < v['dv'][1]))
    if v['gp']: keep &= (F['grid'] <= v['gp'][0]) | (act >= v['gp'][1])
    ok = np.ones(n, bool)
    if v['rise']: ok &= F['rise'] >= v['rise']
    if v['rel'] is not None: ok &= F['rel'] >= v['rel']
    if v.get('ro'): ok &= (F['rise'] >= v['ro'][0]) | (F['dcen'] >= v['ro'][1])
    if v['dc'] is not None: ok &= F['dcen'] >= v['dc']
    if v['rg']:      # recuperacao em posicao de grade: [g, rise, dcen, act]
        g, r2, d2, a2 = v['rg']; ok |= (F['grid'] <= g) & (F['rise'] >= r2) & (F['dcen'] >= d2) & (act >= a2)
    keep &= ok
    s = act.copy()
    if v['cb']: s = s * (1 + v['cb'][0] * np.clip(F['clk'], 0, v['cb'][1]) / v['cb'][1])
    if v['dbonus']: s = s * (1 + v['dbonus'] * np.clip(F['dcen'], 0, 1))
    if v['ns']:
        W, Rr = v['ns']; idx = np.where(keep)[0]; tt, ss = t[idx], s[idx]; drop = np.zeros(len(idx), bool)
        for k in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
            if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
        keep[idx[drop]] = False
    return keep

def run(v):
    agg = {g: [0, 0, 0] for g in GROUPS}; per = {}
    for nm, e in R.items():
        keep = select(e['F'], v); t = list(e['F']['t'][keep]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp
        g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn
        if not e['grupo'].startswith('bench'): per[nm] = [round(2 * tp / max(1, 2 * tp + fp + fn), 2), round(tp / max(1, tp + fp), 2), round(tp / max(1, tp + fn), 2)]
    f1 = {g: round(2 * tp / max(1, 2 * tp + fp + fn), 4) for g, (tp, fp, fn) in agg.items()}
    return f1, per

# G: {"fixo": {...}, "grade": {param: [valores]}} -> produto cartesiano
VARS = {}
keys = list(G['grade']); 
for combo in itertools.product(*[G['grade'][k] for k in keys]):
    v = {**G.get('fixo', {}), **dict(zip(keys, combo))}; VARS[json.dumps(dict(zip(keys, combo)), separators=(',', ':'))] = v
base = run({}); print('K3R BASE(t7 por regra)', base[0], base[1], flush=True)
out = {}
for vn, v in VARS.items():
    f1, per = run(v); out[vn] = dict(v=v, f1=f1, faixa=per, ok=f1['bench_treino'] >= 0.93 and f1['bench_teste'] >= base[0]['bench_teste'] - 0.01)
json.dump(out, open(f'{ROOT}/lab/kick3/rules_{label}.json', 'w'), indent=1)
for vn, o in sorted(out.items(), key=lambda kv: -kv[1]['f1']['ajuste'] if kv[1]['ok'] else 9)[:int(a[2]) if len(a) > 2 else 12]:
    print('K3R', vn, 'OK' if o['ok'] else 'XX', ' '.join(f"{g[:8]} {o['f1'][g]:.3f}" for g in GROUPS), o['faixa'], flush=True)
