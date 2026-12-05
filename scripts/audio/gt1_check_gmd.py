# GT1: sanidade da grade LOCAL dos grooves GMD (gmd_take): fracao de caixas fortes no 2/4 e de kicks no 1/3, por estilo, em janelas de 16
# compassos (inicio, meio). Compara com a grade nominal sem ajuste (fit=False). Diagnostico; nao altera nada.
# blender -b --factory-startup --python scripts/audio/gt1_check_gmd.py
import sys, collections
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import gt1_render as G
BI, FI = G.gmd_index(); res = collections.defaultdict(list)
def fr(tk, piece, pos, loud=True):
    q = np.array([p for p, pc, v in tk if pc == piece and (not loud or v >= G.GHOST_VN)])
    return np.mean((np.abs(q - np.round(q)) <= .2) & np.isin(np.round(q).astype(int) % 4, pos)) if len(q) >= 6 else np.nan
for sp, L in BI.items():
    for r in L:
        ev, T = G.gmd_events(r); nb = int(ev[-1][0] / (4 * T)) - 1
        for b0 in (0, max(0, nb // 2 - 8)):
            row = []
            for fit in (True, False):
                tk, q = G.gmd_take(ev, T, b0, 16, fit); row += [fr(tk, 'snare', (1, 3)), fr(tk, 'kick', (0, 2), False)]
            res[(sp, r['style'].split('/')[0])].append(row)
print('conjunto  estilo       n   caixa2/4 ajuste|nominal   kick1/3 ajuste|nominal   janelas c/ caixa2/4>=0.6 (ajuste)')
for k in sorted(res):
    a = np.array(res[k], float); print('%-9s %-12s %3d   %.2f | %.2f   %.2f | %.2f   %d' % (k[0], k[1], len(a), np.nanmedian(a[:, 0]), np.nanmedian(a[:, 2]), np.nanmedian(a[:, 1]), np.nanmedian(a[:, 3]), int(np.nansum(a[:, 0] >= .6))))
