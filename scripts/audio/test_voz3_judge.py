# VOZ3: harness ajuste/teste (cache real) + juiz VOZ2 (8 misturas sinteticas com verdade). Ajuste (treino) = Sweet, Candy, Love; teste = Freaky, Mambo, Idaho.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, test_vocal as T
ADJ = ['Sweet', 'Candy_Shop', 'Love_Missile']; TST = ['Freaky_1', 'Mambo', 'Private_Idaho']
CA = 'F:/Projetos_2/Visualizer_2027/lab/v2/cache'; SY = 'F:/Projetos_2/Visualizer_2027/lab/voz3/synth'; V2 = 'F:/Projetos_2/Visualizer_2027/lab/voz2/'
DS = T.load(CA)
SYN = {}
for i in range(8):
    p = os.path.join(SY, 'mix_%02d.npz' % i)
    if os.path.exists(p):
        F = dict(np.load(p)); t = np.load(V2 + 'truth_%02d.npz' % i); g = T.pool10(t['gt_voz'] if 'gt_voz' in t else t['gt_voc']) if False else None
        SYN[i] = (F, t)
def pool100_10(v): v = np.asarray(v, float); n = len(v) // 10 * 10; return np.sqrt((v[:n].reshape(-1, 10) ** 2).mean(1))
def feats(D, keys, ctx):  # ctx>0: suavizacao; ctx<0: contraste local z - media movel(-ctx)
    return np.array([(T.sm(T.lg(T.pool10(D[k])), c) if c > 0 else T.lg(T.pool10(D[k])) - T.sm(T.lg(T.pool10(D[k])), -c)) for k in keys for c in ctx]).T
def fit(keys, ctx, lam, kind):
    X = {n: feats(DS[n], keys, ctx) for n in ADJ}; G = {n: T.pool10(DS[n]['gt_voc'])[:len(X[n])] for n in ADJ}
    nmin = min(len(X[n]) for n in ADJ); ix = {n: np.linspace(0, len(X[n]) - 1, nmin).astype(int) for n in ADJ}; Xt = np.vstack([X[n][ix[n]] for n in ADJ])
    if kind == 'ridge': return T.ridge(Xt, np.concatenate([T.env(G[n])[ix[n]] for n in ADJ]), lam)
    return T.logit(Xt, np.concatenate([(G[n] > .15 * np.percentile(G[n], 95))[ix[n]].astype(float) for n in ADJ]), lam)
def predict(m, X, kind): return T.ridge_pred(m, X) if kind == 'ridge' else T.logit_pred(m, X)
def zs(z): return (z - z.mean()) / (z.std() + 1e-9)
def evaluate(label, specs, verbose=True):
    """specs = lista de (keys, ctx, lam, kind); a predicao e a media dos z-scores (por faixa) dos modelos."""
    ms = [fit(k, c, l, kd) for k, c, l, kd in specs]
    def pred(D, n10):
        zs_ = []
        for m, (k, c, l, kd) in zip(ms, specs):
            p = predict(m, feats(D, k, c), kd); p = np.log(p / (1 - p + 1e-9) + 1e-9) if kd == 'logit' else p; zs_.append(zs(p[:n10]))
        return np.mean(zs_, 0)
    r = {}
    for n, D in DS.items(): g = T.pool10(D['gt_voc']); r[n] = T.score_lin(pred(D, len(g))[:len(g)] if len(specs) == 1 and specs[0][3] == 'ridge' and False else pred(D, len(g)), g)
    # para um unico ridge o score_lin usa o z direto; z-score e monotono (nao muda corr/auc)
    s = {}
    for i, (F, t) in SYN.items():
        g = pool100_10(t['gt_voz']); pr = pool100_10(t['pres_voz'])[:len(g)] > 0.5; z = pred(F, len(g)); z = z[:len(g)]; g = g[:len(z)]; pr = pr[:len(z)]
        ge = T.env(g); zz = np.convolve(z, np.ones(3) / 3, 'same'); s[i] = dict(corr=float(np.corrcoef(zz, ge)[0, 1]), auc=T.auc(zz, pr))
    a = lambda L, k: float(np.mean([r[n][k] for n in L])); real = list(DS)
    out = dict(adj=(a(ADJ, 'corr'), a(ADJ, 'auc')), tst=(a(TST, 'corr'), a(TST, 'auc')), real=(a(real, 'corr'), a(real, 'auc')),
               syn=(float(np.mean([v['corr'] for v in s.values()])), float(np.mean([v['auc'] for v in s.values()]))) if s else None, pt={n: (r[n]['corr'], r[n]['auc']) for n in r})
    if verbose:
        print('%-34s ADJ %.3f/%.3f TST %.3f/%.3f REAL %.3f/%.3f SYN %s | ' % (label, *out['adj'], *out['tst'], *out['real'], '%.3f/%.3f' % out['syn'] if out['syn'] else '-') + ' '.join('%s %.2f' % (n[:4], r[n]['corr']) for n in r), flush=True)
    return out, ms
