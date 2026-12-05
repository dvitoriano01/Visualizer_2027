# V1 (EXPERIMENT 2026-12-05): avaliador de LEADS/OUTROS a partir da MIX ESTEREO contra o stem Other (Sweet: Leads), 6 faixas, cache de test_vocal_feats.py.
# Envelope: mesma metrica da voz (10 qps, log, corr + AUC; ativo = gabarito > 15% do p95); base = lead_env da frente B (HPSS harmonico 300-4000 Hz, mono).
# Melodia/harmonia: classe de altura dominante por quadro (argmax do chroma) contra o chroma do stem Other (HPSS harmonico, CQT a partir de C3),
# so nos quadros com Other ativo; tambem a similaridade de cosseno media dos vetores. Uso: blender -b --factory-startup --python scripts/audio/test_vocal_leads.py -- <cache> [modo]
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import test_vocal as T
OUT = T.ROOT + 'assets/audio/analysis/vocal_leads_eval.json'

def loto_l(DS, keys, ctx=(1, 5), lam=10.0):
    X = {nm: T.design(D, keys, ctx) for nm, D in DS.items()}; G = {nm: T.pool10(D['gt_oth'])[:len(X[nm])] for nm, D in DS.items()}; res = {}; fa = None
    for test in list(DS) + ['ALL']:
        tr = [nm for nm in DS if nm != test]; nmin = min(len(X[nm]) for nm in tr); idx = {nm: np.linspace(0, len(X[nm]) - 1, nmin).astype(int) for nm in tr}
        m = T.ridge(np.vstack([X[nm][idx[nm]] for nm in tr]), np.concatenate([T.env(G[nm])[idx[nm]] for nm in tr]), lam)
        if test == 'ALL': fa = m; continue
        res[test] = T.score_lin(T.ridge_pred(m, X[test]), G[test])
    adj = {nm: T.score_lin(T.ridge_pred(fa, X[nm]), G[nm]) for nm in DS}; mean = lambda r, k: round(float(np.nanmean([r[n][k] for n in r])), 3)
    return dict(teste=res, ajuste=adj, teste_media=dict(corr=mean(res, 'corr'), auc=mean(res, 'auc')), ajuste_media=dict(corr=mean(adj, 'corr'), auc=mean(adj, 'auc')), model=fa)

def chroma_score(C, D, step=5):
    """C 12 x n (50 qps) -> acerto da classe dominante e cosseno, nos quadros (a 10 qps) com Other ativo e chroma do stem com pico claro."""
    G = D['gt_oth_chroma'][:, ::step]; C = C[:, ::step]; m = min(G.shape[1], C.shape[1]); G, C = G[:, :m], C[:, :m]
    go = T.pool10(D['gt_oth'])[:m] if len(T.pool10(D['gt_oth'])) >= m else np.r_[T.pool10(D['gt_oth']), np.zeros(m)][:m]
    act = go > 0.15 * np.percentile(go, 95); pk = G.max(0) / (G.sum(0) + 1e-9) > 0.15; sel = act & pk
    acc = float(np.mean(C[:, sel].argmax(0) == G[:, sel].argmax(0))); top3 = float(np.mean([g in np.argsort(-c)[:3] for c, g in zip(C[:, sel].T, G[:, sel].argmax(0))]))
    cos = float(np.mean((C[:, sel] * G[:, sel]).sum(0) / (np.linalg.norm(C[:, sel], axis=0) * np.linalg.norm(G[:, sel], axis=0) + 1e-9)))
    return dict(acc=round(acc, 3), top3=round(top3, 3), cos=round(cos, 3), frames=int(sel.sum()))

def voice_suppressed(D, C, w=0.7):
    """Chroma sem a classe de altura da VOZ (Basic Pitch no centro), onde ha voz provavel: tira w do peso daquela classe."""
    C = C.copy(); vm = D['v_bp_midi_c'].astype(int)[:C.shape[1]]
    for i in np.where(vm > 0)[0]: C[vm[i] % 12, i] *= (1 - w)
    return C

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; cache = a[0]; mode = a[1] if len(a) > 1 else 'all'
    DS = T.load(cache); out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    keys = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'midi' not in k]; R = {}
    for k in keys:
        r = {nm: T.score(T.pool10(D[k]), T.pool10(D['gt_oth'])) for nm, D in DS.items()}
        R[k] = dict(media=dict(corr=round(float(np.mean([v['corr'] for v in r.values()])), 3), auc=round(float(np.mean([v['auc'] for v in r.values()])), 3)), **r)
        print('ENV %-14s corr %.3f auc %.3f | ' % (k, R[k]['media']['corr'], R[k]['media']['auc']) + ' '.join('%s %.2f/%.2f' % (nm[:5], v['corr'], v['auc']) for nm, v in r.items()), flush=True)
    out['single'] = R
    SETS = {'l_h1': ['l_h1_m', 'l_h1_c', 'l_base'], 'l_todos': ['l_base', 'l_h1_m', 'l_h1_c', 'l_side_h', 'l_mid_h', 'ctx_all', 'ctx_side'],
            'l_side': ['l_side_h', 'l_h1_s'], 'l_side+mid': ['l_side_h', 'l_h1_s', 'l_h1_m', 'l_base', 'ctx_side', 'ctx_all'],
            'l_todos+voz': ['l_base', 'l_h1_m', 'l_h1_c', 'l_side_h', 'l_mid_h', 'ctx_all', 'ctx_side', 'v_cen2', 'v_2s_m', 'v_2s_c']}
    F = out.setdefault('fuse', {})
    for nmk, ks in SETS.items():
        r = loto_l(DS, ks); r.pop('model'); F[nmk] = r
        print('FUSE %-12s teste %.3f/%.3f ajuste %.3f/%.3f | ' % (nmk, r['teste_media']['corr'], r['teste_media']['auc'], r['ajuste_media']['corr'], r['ajuste_media']['auc'])
              + ' '.join('%s %.2f/%.2f' % (n[:5], v['corr'], v['auc']) for n, v in r['teste'].items()), flush=True)
    CH = {}
    for ck in [c for c in ('chroma_base', 'chroma_h1', 'chroma_h1s', 'chroma_hs', 'chroma_hm', 'chroma_bp_m') if c in next(iter(DS.values()))]:
        r = {nm: chroma_score(D[ck], D) for nm, D in DS.items()}; r2 = {nm: chroma_score(voice_suppressed(D, D[ck]), D) for nm, D in DS.items()}
        for tag, rr in ((ck, r), (ck + '-voz', r2)):
            CH[tag] = dict(media={m: round(float(np.mean([v[m] for v in rr.values()])), 3) for m in ('acc', 'top3', 'cos')}, **rr)
            print('CHR %-18s acc %.3f top3 %.3f cos %.3f | ' % (tag, CH[tag]['media']['acc'], CH[tag]['media']['top3'], CH[tag]['media']['cos']) + ' '.join('%s %.2f' % (nm[:5], v['acc']) for nm, v in rr.items()), flush=True)
    out['chroma'] = CH; json.dump(out, open(OUT, 'w'), indent=1)
