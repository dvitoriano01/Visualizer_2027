# VOZ3: experimentos de fusao sobre o cache v2 (lab/v2/cache). Ajuste = Sweet, Candy_Shop, Love_Missile; teste = Freaky_1, Mambo, Private_Idaho.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import test_vocal as T
DS = T.load('F:/Projetos_2/Visualizer_2027/lab/v2/cache'); ADJ = ['Sweet', 'Candy_Shop', 'Love_Missile']; TST = ['Freaky_1', 'Mambo', 'Private_Idaho']
print(sorted(k for k in next(iter(DS.values())) if not k.startswith('gt') and not k.startswith('chroma')))
def run(keys, ctx=(1, 5), lam=10.0, kind='ridge', label=''):
    X = {nm: T.design(D, keys, ctx) for nm, D in DS.items()}; G = {nm: T.pool10(D['gt_voc'])[:len(X[nm])] for nm, D in DS.items()}
    nmin = min(len(X[n]) for n in ADJ); idx = {n: np.linspace(0, len(X[n]) - 1, nmin).astype(int) for n in ADJ}
    Xt = np.vstack([X[n][idx[n]] for n in ADJ])
    m = T.ridge(Xt, np.concatenate([T.env(G[n])[idx[n]] for n in ADJ]), lam) if kind == 'ridge' else T.logit(Xt, np.concatenate([(G[n] > .15 * np.percentile(G[n], 95))[idx[n]].astype(float) for n in ADJ]), lam)
    P = T.ridge_pred if kind == 'ridge' else T.logit_pred; r = {n: T.score_lin(P(m, X[n]), G[n]) for n in DS}
    a = lambda L, k: np.mean([r[n][k] for n in L])
    print('%-30s %-5s ADJ %.3f/%.3f | TESTE %.3f/%.3f | ' % (label, kind, a(ADJ, 'corr'), a(ADJ, 'auc'), a(TST, 'corr'), a(TST, 'auc')) + ' '.join('%s %.2f/%.2f' % (n[:4], r[n]['corr'], r[n]['auc']) for n in DS), flush=True)
    return r
if __name__ == '__main__':
    base = ['v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'ctx_mid', 'ctx_side']
    run(base, label='base e2_min refit')
    run(base + ['v_cen_sib', 'ctx_hi'], label='+sib+hi')
    run(base + ['v_2s_lo_m', 'v_2s_hi_m', 'v_2s_lo_c1', 'v_2s_hi_c1'], label='+lo/hi formante')
    run(base + ['v_cen4', 'v_cen8', 'v_cen_h', 'v_cen_flux'], label='+centro variantes')
    run(base + ['v_ms', 'v_2s_c', 'l_h1_m', 'l_h1_s', 'l_side_h', 'l_base', 'ctx_all', 'ctx_low'], label='+lead/ctx')
    allk = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
    run(allk, label='todos(%d)' % len(allk)); run(allk, kind='logit', label='todos')
    run(allk, ctx=(1, 3, 5, 9), label='todos ctx1359')
    run(allk, lam=100.0, label='todos lam100')
