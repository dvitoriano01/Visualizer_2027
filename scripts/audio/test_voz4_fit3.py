# VOZ4: conjuntos pequenos (tn_m + coerencia) e ajuste nas 6 faixas (estimativa contaminada).
import sys
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz4_fit import *
if __name__ == '__main__':
    for nm, ks in (('tn_m+coh_lo+cohe_v1', ['tn_m', 'coh_lo', 'cohe_v1']), ('tn_m+tn_c+coh_lo+coh_hi', ['tn_m', 'tn_c', 'coh_lo', 'coh_hi']), ('tn_m+coh4', ['tn_m', 'coh_lo', 'coh_v1', 'coh_v2', 'coh_hi'])):
        J.evaluate('v3+' + nm, [(K3 + ks, (1, 5), 300, 'logit')])
        J.ADJ = list(J.DS); J.evaluate('ALL6 v3+' + nm, [(K3 + ks, (1, 5), 300, 'logit')]); J.ADJ = ['Sweet', 'Candy_Shop', 'Love_Missile']
    J.ADJ = list(J.DS); J.evaluate('ALL6 v3', [(K3, (1, 5), 300, 'logit')])
