# VOZ3: selecao progressiva (forward) de atributos so com as faixas de AJUSTE, criterio = deixa-uma-fora DENTRO do ajuste (3 dobras).
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, test_vocal as T
import test_voz3_cache as C
DS, ADJ, TST = C.DS, C.ADJ, C.TST
pool = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
Z = {nm: {k: T.lg(T.pool10(D[k])) for k in pool} for nm, D in DS.items()}; G = {nm: T.pool10(D['gt_voc']) for nm, D in DS.items()}
def cols(nm, keys, ctx=(1, 5)): return np.array([T.sm(Z[nm][k][:len(G[nm])], c) for k in keys for c in ctx]).T
def cv(keys, kind='ridge', lam=10.0):
    sc = []
    for te in ADJ:
        tr = [n for n in ADJ if n != te]; nmin = min(len(G[n]) for n in tr); ix = {n: np.linspace(0, len(G[n]) - 1, nmin).astype(int) for n in tr}
        X = np.vstack([cols(n, keys)[ix[n]] for n in tr])
        if kind == 'ridge': m = T.ridge(X, np.concatenate([T.env(G[n])[ix[n]] for n in tr]), lam); p = T.ridge_pred(m, cols(te, keys))
        else: m = T.logit(X, np.concatenate([(G[n] > .15 * np.percentile(G[n], 95))[ix[n]].astype(float) for n in tr]), lam); p = T.logit_pred(m, cols(te, keys))
        r = T.score_lin(p, G[te]); sc.append(r['corr'] + r['auc'])
    return np.mean(sc)
if __name__ == '__main__':
    for kind in ('ridge', 'logit'):
        sel = []; best = -1
        for step in range(8):
            cand = [(cv(sel + [k], kind), k) for k in pool if k not in sel]; s, k = max(cand)
            if s <= best + 0.003: break
            best = s; sel.append(k); print(kind, step, k, round(s / 2, 3), flush=True)
        print('SEL', kind, sel); C.run(sel, kind=kind, label='greedy ' + kind)
        C.run(sel, kind='ridge' if kind == 'logit' else 'logit', label='greedy ' + kind + ' (outro modelo)')
