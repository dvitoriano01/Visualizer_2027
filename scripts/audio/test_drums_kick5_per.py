# KICK5: atributo/passo de PERIODICIDADE offline (caches kick3/kick4): kick rejeitado com escore >= per_th e a distancia de uma batida (m x periodo local do tempo.track, m em ms) de um kick ACEITO e aceito;
# repete ate n_it vezes. Varre parametros; escolha por LOFO-ajuste (3 arquivos), teste so reportado. Uso: blender ... --python test_drums_kick5_per.py
import sys, json, itertools
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
exec(open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick5_diag.py', encoding='utf-8').read().split('def run(e):')[0].split("src = open")[0] + "\n" + "ROOT = 'F:/Projetos_2/Visualizer_2027'" + open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick5_diag.py', encoding='utf-8').read().split("ROOT = 'F:/Projetos_2/Visualizer_2027'")[1].split('def run(e):')[0])
BT = json.load(open(ROOT + '/lab/kick5/beats.json')); [BT.setdefault(k, v['beats']) for k, v in R.items() if 'beats' in v]; nm_of = {id(v): k for k, v in R.items()}
def nsel(t, p, keep, W=.2, Rr=1.1):
    idx = np.where(keep)[0]; tt, ss = t[idx], p[idx]; drop = []
    for k in range(len(idx)):
        lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
        if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop.append(idx[k])
    keep = keep.copy(); keep[drop] = False; return keep
def sel(e, per=None):
    t = e['t']; keep = (e['pA'] >= P9['th']) | (e['pB'] >= P9['lr2']['th']); p = np.where(e['pA'] >= P9['th'], e['pA'], e['pB']); pm = np.maximum(e['pA'], e['pB'])
    k0 = nsel(t, p, keep)
    if not per: return k0
    pth, tol, ms, nit = per; b = np.array(BT[nm_of[id(e)]]); T = np.diff(b); bm = (b[:-1] + b[1:]) / 2
    if len(T) < 4: return k0
    Tl = T[np.clip(np.searchsorted(bm, t), 0, len(T) - 1)]; cur = k0; pp = np.where(keep, p, pm)
    for it in range(nit):
        a = t[cur]; add = np.zeros(len(t), bool)
        for i in np.where(~cur & (pm >= pth))[0]:
            d = np.abs(a - t[i]); d = d[d > .1]
            if len(d) and any((np.abs(d - m * Tl[i]) <= tol).any() for m in ms): add[i] = True
        if not add.any(): break
        kk = cur | add; cur = nsel(t, np.where(cur, p, pm), kk)
    return cur
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste', 'k808_tr', 'k808_va', 'kout_va')
def stats(per, names=None):
    agg = {g: [0, 0, 0] for g in GROUPS}; pf = {}
    for nm, e in R.items():
        if names is not None and nm not in names: continue
        k = sel(e, per); t = list(e['t'][k]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp; g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn; pf[nm] = round(2 * tp / max(1, 2 * tp + fp + fn), 3)
    return {g: round(2 * a / max(1, 2 * a + b + c), 4) for g, (a, b, c) in agg.items()}, pf
base, pfb = stats(None); print('K5P base', base, {k: v for k, v in pfb.items() if k in ('Sweet', 'Candy_Shop', 'Love_Missile', 'Freaky_1', 'Mambo', 'Private_Idaho')}, flush=True)
aj = ['Sweet', 'Candy_Shop', 'Love_Missile']; out = {}
grid = list(itertools.product([.3, .35, .4, .45, .5, .55], [.03, .05], [(1,), (1, 2), (1, 2, 4), (.5, 1, 2)], [1, 2, 3]))
for per in grid:
    f1, pf = stats(per); out[str(per)] = dict(f1=f1, pf=pf)
    print('K5P', per, ' '.join(f"{g[:8]} {f1[g]:.3f}" for g in GROUPS), flush=True)
json.dump(dict(base=base, out=out), open(ROOT + '/lab/kick5_per.json', 'w'), indent=1)
# ---- variante CADEIA: candidato (pm >= pth) com vizinhos em S = {aceitos} U {pm >= pth} a +-T (ambos os lados, ou 2 consecutivos do mesmo lado)
def sel_chain(e, nm, pth, tol, mode):
    t = e['t']; keep = (e['pA'] >= P9['th']) | (e['pB'] >= P9['lr2']['th']); p = np.where(e['pA'] >= P9['th'], e['pA'], e['pB']); pm = np.maximum(e['pA'], e['pB']); k0 = nsel(t, p, keep)
    b = np.array(BT[nm]); T = np.diff(b)
    if len(T) < 4: return k0
    bm = (b[:-1] + b[1:]) / 2; Tl = T[np.clip(np.searchsorted(bm, t), 0, len(T) - 1)]; S = k0 | (pm >= pth); ts = t[S]; add = np.zeros(len(t), bool)
    has = lambda x, Tv: (np.abs(ts - x) <= tol).any()
    for i in np.where(~k0 & (pm >= pth))[0]:
        T_ = Tl[i]; L1, R1, L2, R2 = has(t[i] - T_, T_), has(t[i] + T_, T_), has(t[i] - 2 * T_, T_), has(t[i] + 2 * T_, T_)
        if (L1 and R1) or (mode >= 2 and ((L1 and L2) or (R1 and R2))): add[i] = True
    return nsel(t, np.where(k0, p, pm), k0 | add)
def stats2(f):
    agg = {g: [0, 0, 0] for g in GROUPS}; pf = {}
    for nm, e in R.items():
        k = f(e, nm); t = list(e['t'][k]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp; g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn; pf[nm] = round(2 * tp / max(1, 2 * tp + fp + fn), 3)
    return {g: round(2 * a / max(1, 2 * a + b + c), 4) for g, (a, b, c) in agg.items()}, pf
for pth, tol, mode in itertools.product([.3, .35, .4, .45, .5], [.03, .05, .08], [1, 2]):
    f1, pf = stats2(lambda e, nm: sel_chain(e, nm, pth, tol, mode)); print('K5C', (pth, tol, mode), ' '.join(f"{g[:8]} {f1[g]:.3f}" for g in GROUPS), 'Mambo', pf['Mambo'], 'LM', pf['Love_Missile'], flush=True)
