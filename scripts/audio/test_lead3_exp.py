# LEAD3: experimentos de fusao para leads sobre o cache real (gt_oth) e o bench VOZ2 (gt_lead). Ajuste = Sweet, Candy, Love; teste = Freaky, Mambo, Idaho.
import sys, os; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, test_vocal as T
from analyser import vocal as V
ADJ = ['Sweet', 'Candy_Shop', 'Love_Missile']; TST = ['Freaky_1', 'Mambo', 'Private_Idaho']
DS = T.load('F:/Projetos_2/Visualizer_2027/lab/v2/cache'); V2 = 'F:/Projetos_2/Visualizer_2027/lab/voz2/'; SY = 'F:/Projetos_2/Visualizer_2027/lab/voz3/synth/'
SYN = {i: (dict(np.load(SY + 'mix_%02d.npz' % i)), np.load(V2 + 'truth_%02d.npz' % i)) for i in range(8)}
def p100(v): v = np.asarray(v, float); n = len(v) // 10 * 10; return np.sqrt((v[:n].reshape(-1, 10) ** 2).mean(1))
ALL = list(V.VOZ3_KEYS)
def X_(D, keys, ctx=(1, 5)): return np.array([T.sm(T.lg(T.pool10(D[k])), c) for k in keys for c in ctx]).T
def zs(z): return (z - z.mean()) / (z.std() + 1e-9)
def fit(keys, ctx, lam, kind, trn, tgt='ridge'):
    X = {n: X_(DS[n], keys, ctx) for n in trn}; G = {n: T.pool10(DS[n]['gt_oth'])[:len(X[n])] for n in trn}
    m = min(len(X[n]) for n in trn); ix = {n: np.linspace(0, len(X[n]) - 1, m).astype(int) for n in trn}; Xt = np.vstack([X[n][ix[n]] for n in trn])
    if kind == 'ridge': return T.ridge(Xt, np.concatenate([T.env(G[n])[ix[n]] for n in trn]), lam)
    return T.logit(Xt, np.concatenate([(G[n] > .15 * np.percentile(G[n], 95))[ix[n]].astype(float) for n in trn]), lam)
def pr(m, X, kind):
    if kind == 'ridge': return T.ridge_pred(m, X)
    p = T.logit_pred(m, X); return np.log(p / (1 - p + 1e-9) + 1e-9)
def base_pred(D):
    X = np.array([T.sm(T.lg(T.pool10(D[k])), c) for k in V.LEAD_KEYS for c in (1, 5)]).T; return V._lin(V.LEAD_RIDGE, X)
def evaluate(label, specs, trn, mixbase=False, verbose=True):
    ms = [fit(k, c, l, kd, trn) for k, c, l, kd in specs]
    def pred(D, n):
        z = [zs(pr(m, X_(D, k, c), kd)[:n]) for m, (k, c, l, kd) in zip(ms, specs)]
        if mixbase: z += [zs(base_pred(D)[:n])] * int(mixbase)
        return np.mean(z, 0)
    r = {}
    for nm, D in DS.items(): g = T.pool10(D['gt_oth']); r[nm] = T.score_lin(pred(D, len(g)), g)
    s = []
    for i, (F, t) in SYN.items():
        g = p100(t['gt_lead']); pres = p100(t['pres_lead'])[:len(g)] > .5; z = pred(F, len(g)); g = g[:len(z)]; pres = pres[:len(z)]
        zz = np.convolve(z, np.ones(3) / 3, 'same'); s.append((float(np.corrcoef(zz, T.env(g))[0, 1]), T.auc(zz, pres)))
    a = lambda L, k: float(np.mean([r[n][k] for n in L])); s = np.mean(s, 0)
    out = dict(r=r, adj=(a(ADJ, 'corr'), a(ADJ, 'auc')), tst=(a(TST, 'corr'), a(TST, 'auc')), real=(a(list(DS), 'corr'), a(list(DS), 'auc')), syn=tuple(s))
    if verbose: print('%-38s ADJ %.3f TST %.3f REAL %.3f/%.3f SYN %.3f/%.3f | ' % (label, out['adj'][0], out['tst'][0], *out['real'], *out['syn']) + ' '.join('%s %.3f' % (n[:4], r[n]['corr']) for n in r), flush=True)
    return out
if __name__ == '__main__':
    # baseline (coef. atuais, 6 faixas)
    r = {}
    for nm, D in DS.items(): r[nm] = T.score_lin(base_pred(D)[:len(T.pool10(D['gt_oth']))], T.pool10(D['gt_oth']))
    print('BASE', ' '.join('%s %.3f/%.3f' % (n[:4], r[n]['corr'], r[n]['auc']) for n in r), 'media %.3f' % np.mean([v['corr'] for v in r.values()]))
    s = []
    for i, (F, t) in SYN.items():
        g = p100(t['gt_lead']); z = base_pred(F)[:len(g)]; zz = np.convolve(z, np.ones(3) / 3, 'same'); s.append((np.corrcoef(zz, T.env(g[:len(z)]))[0, 1], T.auc(zz, p100(t['pres_lead'])[:len(z)] > .5)))
    print('BASE synth', np.mean(s, 0))
    K0 = ALL; ldk = [k for k in ALL if k.startswith('l_')]; cx = [k for k in ALL if k.startswith('ctx_')]
    for lam in (30, 100, 300, 1000):
        for kind in ('ridge', 'logit'):
            evaluate('all23 %s lam%d adj' % (kind, lam), [(K0, (1, 5), lam, kind)], ADJ)
    for lam in (30, 100, 300):
        evaluate('all23 ridge lam%d adj +base' % lam, [(K0, (1, 5), lam, 'ridge')], ADJ, mixbase=True)
        evaluate('all23 ridge+logit lam%d adj' % lam, [(K0, (1, 5), lam, 'ridge'), (K0, (1, 5), lam, 'logit')], ADJ)
        evaluate('all23 ridge+logit lam%d adj +base' % lam, [(K0, (1, 5), lam, 'ridge'), (K0, (1, 5), lam, 'logit')], ADJ, mixbase=True)
    evaluate('all23 ridge lam100 ALL6', [(K0, (1, 5), 100, 'ridge')], list(DS))
    evaluate('all23 ridge lam100 ALL6 +base', [(K0, (1, 5), 100, 'ridge')], list(DS), mixbase=True)
    evaluate('lead+ctx ridge lam30 adj', [(ldk + cx, (1, 5), 30, 'ridge')], ADJ)
    evaluate('all23 ctx135 ridge lam100 adj', [(K0, (1, 3, 5), 100, 'ridge')], ADJ)
