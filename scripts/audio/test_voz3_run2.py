import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz3_judge import *
allk = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
bad = lambda k: k in ('v_ms', 'l_mid_h', 'v_cen_h', 'v_cen_sib', 'v_2s_c', 'l_h1_c', 'ctx_p2_c') or k.endswith('_c') and k.startswith(('v_2s', 'ctx_p2', 'l_h1'))
L = [k for k in allk if not bad(k)]; print('L', len(L), L)
c = (1, 5)
for lam in (100, 300, 1000):
    evaluate('L logit%d' % lam, [(L, c, lam, 'logit')]); evaluate('L ridge%d' % lam, [(L, c, lam, 'ridge')])
for lam in (100, 300): evaluate('todos logit%d' % lam, [(allk, c, lam, 'logit')])
evaluate('L logit300 ctx135', [(L, (1, 3, 5), 300, 'logit')]); evaluate('L logit300 ctx1', [(L, (1,), 300, 'logit')]); evaluate('L logit300 ctx1,9', [(L, (1, 9), 300, 'logit')])
evaluate('L+cen_h/sib logit300', [(L + ['v_cen_h', 'v_cen_sib'], c, 300, 'logit')])
evaluate('ENS L r300 + L l300', [(L, c, 300, 'ridge'), (L, c, 300, 'logit')])
