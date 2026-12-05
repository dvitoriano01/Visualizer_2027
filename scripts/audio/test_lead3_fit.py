# LEAD3: ajusta o modelo final (ridge lam 300, 23 atributos x suavizacoes 1/3/9/25/75, mistura 1/3 novo + 2/3 padrao no dominio bruto) e grava JSON.
import sys, json; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_lead3_exp import *
CTX = (1, 3, 9, 25, 75); LAM = 300; WB = 2 / 3
out = dict(keys=ALL, ctx=list(CTX), lam=LAM, wbase=WB)
for tag, trn in (('lead3', ADJ), ('lead3all', list(DS))):
    m = fit(ALL, CTX, LAM, 'ridge', trn); out[tag] = dict(mu=[round(float(x), 6) for x in m['mu']], sd=[round(float(x), 6) for x in m['sd']], w=[round(float(x), 6) for x in m['w']])
    comb = lambda D, n: (1 - WB) * T.ridge_pred(m, X_(D, ALL, CTX))[:n] + WB * base_pred(D)[:n]
    r = {nm: T.score_lin(comb(D, len(T.pool10(D['gt_oth']))), T.pool10(D['gt_oth'])) for nm, D in DS.items()}; a = lambda L, k: np.mean([r[n][k] for n in L])
    s = []
    for i, (F, t) in SYN.items():
        g = p100(t['gt_lead']); z = comb(F, len(g)); g = g[:len(z)]; zz = np.convolve(z, np.ones(3) / 3, 'same'); s.append((np.corrcoef(zz, T.env(g))[0, 1], T.auc(zz, p100(t['pres_lead'])[:len(z)] > .5)))
    print(tag, 'ADJ %.3f TST %.3f REAL %.3f/%.3f SYN %.3f/%.3f |' % (a(ADJ, 'corr'), a(TST, 'corr'), a(list(DS), 'corr'), a(list(DS), 'auc'), *np.mean(s, 0)), ' '.join('%s %.3f' % (n[:4], r[n]['corr']) for n in r), flush=True)
json.dump(out, open(r'F:/Projetos_2/Visualizer_2027/assets/audio/analysis/lead3_coefs.json', 'w'))
