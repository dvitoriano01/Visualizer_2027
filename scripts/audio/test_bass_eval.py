# B3 (EXPERIMENT 2026-12-05): avalia candidatos de envelope de baixo (cache lab/b3/*.npz) contra o stem Bass: corr/AUC/lag (mesmas funcoes do B2,
# copiadas de test_export_envelopes.py) + ridge deixa-uma-faixa-fora. blender -b --factory-startup --python scripts/audio/test_bass_eval.py -- [single|fuse]
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
ROOT = 'F:/Projetos_2/Visualizer_2027/'; OUT = ROOT + 'assets/audio/analysis/bass_eval.json'
NAMES = ['Sweet', 'Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho']
def smooth(v, k=5): return np.convolve(v, np.ones(k) / k, mode='same')
def lg(v): v = smooth(v); v = v / (np.percentile(v, 99.5) + 1e-12); return np.log(v + 1e-3)
def auc(score, lab):
    lab = np.asarray(lab, bool); n1 = lab.sum(); n0 = len(lab) - n1
    if n1 == 0 or n0 == 0: return float('nan')
    r = np.argsort(np.argsort(score)) + 1.0; return float((r[lab].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
def comp_z(z, g, maxlag=5):
    """z ja no dominio log (ou qualquer escala monotona); mesma metrica do B2 (corr de log-suavizados, lag, AUC com limiar 15% do p95 do gabarito)."""
    n = min(len(z), len(g)); z = np.asarray(z[:n], float); g = np.asarray(g[:n], float); G = lg(g); res = {}
    for k in range(-maxlag, maxlag + 1):
        a = z[max(0, k):n + min(0, k)]; b = G[max(0, -k):n - max(0, k)]; res[k] = float(np.corrcoef(a, b)[0, 1])
    lag = max(res, key=res.get); gs = smooth(g); thr = 0.15 * np.percentile(gs, 95)
    return dict(corr=round(res[0], 3), auc=round(auc(z, gs > thr), 3), lag=lag, corr_lag=round(res[lag], 3))
def zlin(v): return lg(np.maximum(v, 0))                    # feature linear -> log suavizado (como comp do B2)
def floor_adapt(v, fps=100, win_s=3.0, q=10):
    """(c) piso adaptativo: subtrai o percentil q da janela deslizante (win_s) -> remove o 'pedestal' de graves sustentados"""
    w = int(win_s * fps); v = np.asarray(v, float); pad = np.pad(v, (w // 2, w // 2), mode='edge')
    ch = np.lib.stride_tricks.sliding_window_view(pad, w + 1)[:, ::10]; fl = np.percentile(ch, q, axis=1); return np.maximum(v - fl[:len(v)], 0)
def decay(k, tau_frames=15):
    """curva de ativacao do kick -> energia esperada do corpo do kick (convolucao causal com exp)"""
    ker = np.exp(-np.arange(int(tau_frames * 5)) / tau_frames); return np.convolve(k, ker)[:len(k)]
def load(): return {nm: dict(np.load(ROOT + 'lab/b3/%s.npz' % nm)) for nm in NAMES if os.path.exists(ROOT + 'lab/b3/%s.npz' % nm)}
def mean(r, k): return round(float(np.nanmean([v[k] for v in r.values()])), 3)
def summ(r): return dict(corr=mean(r, 'corr'), auc=mean(r, 'auc'), corr_lag=mean(r, 'corr_lag'), lags=[v['lag'] for v in r.values()])
def ridge(X, y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd; A = np.c_[np.ones(len(Z)), Z]
    w = np.linalg.solve(A.T @ A + lam * np.diag(np.r_[0, np.ones(Z.shape[1])]), A.T @ y); return dict(mu=mu, sd=sd, w=w)
def rpred(m, X): return np.c_[np.ones(len(X)), (X - m['mu']) / m['sd']] @ m['w']
def design(D, keys, kick_tau=None, ctx=(1, 15), floor=()):
    cols = []
    for k in keys:
        v = D[k]; v = floor_adapt(v) if k in floor else v; z = zlin(v)
        for c in ctx: cols.append(np.convolve(z, np.ones(c) / c, 'same') if c > 1 else z)
    if kick_tau:
        for tau in kick_tau: cols.append(np.log(decay(D['kick_act'] / (np.percentile(D['kick_act'], 99.5) + 1e-9), tau) + 1e-2))
    return np.array(cols).T
def loto(DS, keys, lam=30.0, **kw):
    X = {nm: design(D, keys, **kw) for nm, D in DS.items()}; Y = {nm: lg(D['gt'])[:len(X[nm])] for nm, D in DS.items()}; res = {}; fit = {}
    for test in list(DS) + ['ALL']:
        tr = [nm for nm in DS if nm != test]; Xt = np.vstack([X[nm][::5] for nm in tr]); Yt = np.concatenate([Y[nm][::5] for nm in tr]); m = ridge(Xt, Yt, lam)
        if test == 'ALL': fit = m; continue
        res[test] = comp_z(rpred(m, X[test]), DS[test]['gt'])
    adj = {nm: comp_z(rpred(fit, X[nm]), DS[nm]['gt']) for nm in DS}
    return dict(teste=res, teste_media=summ(res), ajuste_media=summ(adj), model=dict(mu=fit['mu'].tolist(), sd=fit['sd'].tolist(), w=fit['w'].tolist()))
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; mode = a[0] if a else 'single'; DS = load(); out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if mode == 'single':
        R = {}; keys = [k for k in next(iter(DS.values())) if k not in ('gt', 'kick_act')]
        for k in keys:
            for tag, fn in (('', lambda v: v), ('@floor', floor_adapt)):
                r = {nm: comp_z(zlin(fn(D[k])), D['gt']) for nm, D in DS.items()}; R[k + tag] = summ(r)
                print('%-24s corr %.3f auc %.3f clag %.3f lags %s' % (k + tag, R[k + tag]['corr'], R[k + tag]['auc'], R[k + tag]['corr_lag'], R[k + tag]['lags']), flush=True)
        out['single'] = R
    elif mode == 'fuse':
        SETS = {'a_centro': (['m_h31_all', 'c1_h31_all', 'c4_h31_all'], {}), 'b_h61_kick': (['m_h61_all', 'c1_h61_all'], dict(kick_tau=[5, 15, 40])),
                'c_bandas': (['m_h61_30_60', 'm_h61_60_100', 'm_h61_100_160', 'm_h61_160_250', 'c1_h61_60_100', 'c1_h61_100_160'], dict(floor=('m_h61_60_100',))),
                'd_tudo': (['base', 'm_h61_all', 'c1_h61_all', 'c4_h61_all', 's_h31_all', 'm_h61_30_60', 'm_h61_60_100', 'm_h61_100_160', 'm_h61_160_250', 'm_p_30_150', 'm_raw_40_200', 'ctx_hi', 'coh_bass'], dict(kick_tau=[5, 15, 40]))}
        if len(a) > 1: SETS = {k: v for k, v in SETS.items() if k in a[1:]}
        F = out.setdefault('fuse', {})
        for tag, (keys, kw) in SETS.items():
            for lam in (10.0, 100.0):
                r = loto(DS, keys, lam, **kw); mdl = r.pop('model'); F['%s_lam%g' % (tag, lam)] = dict(**r, model=mdl)
                print(tag, lam, 'teste', r['teste_media'], 'ajuste', r['ajuste_media'], {n: (v['corr'], v['auc']) for n, v in r['teste'].items()}, flush=True)
    json.dump(out, open(OUT, 'w'), indent=1)
