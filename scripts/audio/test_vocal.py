# V1 (EXPERIMENT 2026-12-05): avaliador da VOZ a partir da MIX ESTEREO contra o stem Vocals (gabarito), 6 faixas, cache de test_vocal_feats.py.
# Metrica IGUAL a test_music_vocal.py (base music.vocal_env corr 0,43 / AUC 0,69): 10 qps, log1p(e/p95*10) suavizado 0,3 s; correlacao de Pearson
# e AUC de atividade (voz ativa = gabarito > 15% do p95). Fusao: regressao (ridge) e logistica com validacao DEIXA-UMA-FAIXA-FORA (teste) e
# ajuste em todas (ajuste). Uso: blender -b --factory-startup --python scripts/audio/test_vocal.py -- <pasta_cache> [modo]
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
ROOT = 'F:/Projetos_2/Visualizer_2027/'; OUT = ROOT + 'assets/audio/analysis/vocal_eval.json'
NAMES = ['Sweet', 'Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho']

def pool10(v):
    v = np.asarray(v, float); n = len(v) // 5 * 5; return np.sqrt((v[:n].reshape(-1, 5) ** 2).mean(1))
def env(e):
    e = np.log1p(np.maximum(e, 0) / (np.percentile(e, 95) + 1e-9) * 10); return np.convolve(e, np.ones(3) / 3, 'same')
def auc(score, lab):
    pos, neg = score[lab], score[~lab]
    if not len(pos) or not len(neg): return float('nan')
    r = np.argsort(np.argsort(np.r_[pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg)))
def score(pred10, gt10):
    """pred10 = curva ja a 10 qps (escala livre, >= 0) -> corr, auc pela mesma transformacao do avaliador base."""
    ge = env(gt10); lab = gt10 > 0.15 * np.percentile(gt10, 95); pe = env(pred10)
    return dict(corr=round(float(np.corrcoef(pe, ge)[0, 1]), 3), auc=round(auc(pe, lab), 3))
def score_lin(z10, gt10):
    """Para preditores ja no dominio log (z): corr direta com env(gt) e AUC."""
    ge = env(gt10); lab = gt10 > 0.15 * np.percentile(gt10, 95); z = np.convolve(z10, np.ones(3) / 3, 'same')
    return dict(corr=round(float(np.corrcoef(z, ge)[0, 1]), 3), auc=round(auc(z, lab), 3))

def load(cache):
    return {nm: dict(np.load(os.path.join(cache, nm + '.npz'))) for nm in NAMES if os.path.exists(os.path.join(cache, nm + '.npz'))}

def lg(v):
    """Atributo -> dominio log normalizado pela propria faixa (p95), como o produto faria (sem stems)."""
    return np.log1p(np.maximum(v, 0) / (np.percentile(v, 95) + 1e-9) * 10)
def sm(v, k): return np.convolve(v, np.ones(k) / k, 'same') if k > 1 else v

def design(D, keys, ctx=(1, 5)):
    """Matriz de atributos a 10 qps: cada chave em log normalizado, com suavizacoes 'ctx' (quadros a 10 qps)."""
    cols = []
    for k in keys:
        z = pool10(D[k]) if k.startswith('v_bp') else lg(pool10(D[k]))   # posteriores do Basic Pitch ja sao 0..1: ficam lineares
        for c in ctx: cols.append(sm(z, c))
    return np.array(cols).T

def ridge(X, y, lam=1.0):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd; A = np.c_[np.ones(len(Z)), Z]
    w = np.linalg.solve(A.T @ A + lam * np.diag(np.r_[0, np.ones(Z.shape[1])]), A.T @ y); return dict(mu=mu, sd=sd, w=w)
def ridge_pred(m, X): return np.c_[np.ones(len(X)), (X - m['mu']) / m['sd']] @ m['w']
def logit(X, y, lam=1.0, it=30):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd; A = np.c_[np.ones(len(Z)), Z]; w = np.zeros(A.shape[1]); R = lam * np.diag(np.r_[0, np.ones(Z.shape[1])])
    for _ in range(it):
        p = 1 / (1 + np.exp(-A @ w)); g = A.T @ (p - y) + R @ w; H = (A * (p * (1 - p))[:, None]).T @ A + R; w -= np.linalg.solve(H, g)
    return dict(mu=mu, sd=sd, w=w)
def logit_pred(m, X): return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), (X - m['mu']) / m['sd']] @ m['w'])))

def loto(DS, keys, ctx=(1, 5), lam=10.0, kind='ridge', balance=True):
    """Validacao deixa-uma-faixa-fora. Alvo ridge = env(gt) (log); logistica = gt ativo. Cada faixa pesa igual no treino (balance)."""
    X = {nm: design(D, keys, ctx) for nm, D in DS.items()}; G = {nm: pool10(D['gt_voc'])[:len(X[nm])] for nm, D in DS.items()}
    res = {}; fit_all = {}
    for test in list(DS) + ['ALL']:
        tr = [nm for nm in DS if nm != test]
        if balance:
            nmin = min(len(X[nm]) for nm in tr); idx = {nm: np.linspace(0, len(X[nm]) - 1, nmin).astype(int) for nm in tr}
        else: idx = {nm: np.arange(len(X[nm])) for nm in tr}
        Xt = np.vstack([X[nm][idx[nm]] for nm in tr])
        if kind == 'ridge': m = ridge(Xt, np.concatenate([env(G[nm])[idx[nm]] for nm in tr]), lam)
        else: m = logit(Xt, np.concatenate([(G[nm] > 0.15 * np.percentile(G[nm], 95))[idx[nm]].astype(float) for nm in tr]), lam)
        if test == 'ALL': fit_all = m; continue
        p = ridge_pred(m, X[test]) if kind == 'ridge' else logit_pred(m, X[test]); res[test] = score_lin(p, G[test])
    adj = {nm: score_lin(ridge_pred(fit_all, X[nm]) if kind == 'ridge' else logit_pred(fit_all, X[nm]), G[nm]) for nm in DS}
    mean = lambda r, k: round(float(np.nanmean([r[n][k] for n in r])), 3)
    return dict(teste=res, ajuste=adj, teste_media=dict(corr=mean(res, 'corr'), auc=mean(res, 'auc')), ajuste_media=dict(corr=mean(adj, 'corr'), auc=mean(adj, 'auc')), model=fit_all)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; cache = a[0]; mode = a[1] if len(a) > 1 else 'single'
    DS = load(cache); out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if mode == 'single':
        keys = [k for k in next(iter(DS.values())) if k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')]; R = {}
        for k in keys:
            if 'midi' in k: continue
            r = {nm: score(pool10(D[k]), pool10(D['gt_voc'])) for nm, D in DS.items()}
            R[k] = dict(media=dict(corr=round(float(np.mean([v['corr'] for v in r.values()])), 3), auc=round(float(np.mean([v['auc'] for v in r.values()])), 3)), **r)
            print('%-14s corr %.3f auc %.3f | ' % (k, R[k]['media']['corr'], R[k]['media']['auc']) + ' '.join('%s %.2f/%.2f' % (nm[:5], v['corr'], v['auc']) for nm, v in r.items()), flush=True)
        out['single'] = R
    json.dump(out, open(OUT, 'w'), indent=1)
    if mode == 'fuse':
        SETS = {'cen2+2s_m': ['v_cen2', 'v_2s_m'], 'cen2+2s_m+2s_c': ['v_cen2', 'v_2s_m', 'v_2s_c', 'v_2s_lo_m'],
                'energia': ['v_ms', 'v_cen2', 'v_cen8', 'v_2s_m', 'v_2s_c', 'v_2s_lo_m', 'v_repet_m', 'v_repet_c', 'l_h1_m', 'ctx_mid', 'ctx_side', 'ctx_all'],
                'energia+bp': ['v_ms', 'v_cen2', 'v_cen8', 'v_2s_m', 'v_2s_c', 'v_2s_lo_m', 'v_repet_m', 'v_repet_c', 'l_h1_m', 'ctx_mid', 'ctx_side', 'ctx_all', 'v_bp_off_c', 'v_bp_glide_c', 'v_bp_cmax_c']}
        E2 = ['v_ms', 'v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'v_repet_m', 'l_h1_m', 'l_h1_s', 'ctx_mid', 'ctx_side', 'ctx_all']
        SETS.update({'e2': E2, 'e2_min': ['v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'ctx_mid', 'ctx_side'], 'e2+lo': E2 + ['v_2s_lo_m', 'v_2s_lo_c1', 'v_2s_hi_m'],
                     'e2+bp': E2 + ['v_bp_off_c', 'v_bp_glide_m', 'v_bp_cmax_c']})
        if len(a) > 2: SETS = {k: v for k, v in SETS.items() if k in a[2].split(',')}
        R = out.setdefault('fuse', {})
        for nmk, keys in SETS.items():
            for kind in ('ridge', 'logit'):
                r = loto(DS, keys, kind=kind); r.pop('model'); R['%s|%s' % (nmk, kind)] = r
                print('%-16s %-5s teste %.3f/%.3f ajuste %.3f/%.3f | ' % (nmk, kind, r['teste_media']['corr'], r['teste_media']['auc'], r['ajuste_media']['corr'], r['ajuste_media']['auc'])
                      + ' '.join('%s %.2f/%.2f' % (n[:5], v['corr'], v['auc']) for n, v in r['teste'].items()), flush=True)
    json.dump(out, open(OUT, 'w'), indent=1)
