import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz3_judge import *
allk = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
bad = lambda k: k in ('v_ms', 'l_mid_h', 'v_cen_h', 'v_cen_sib', 'v_2s_c', 'l_h1_c', 'ctx_p2_c') or k.endswith('_c') and k.startswith(('v_2s', 'ctx_p2', 'l_h1'))
L = [k for k in allk if not bad(k)]
for lam in (100, 300):
    evaluate('L logit%d ctx1,5,-51' % lam, [(L, (1, 5, -51), lam, 'logit')]); evaluate('L logit%d ctx1,5,-21' % lam, [(L, (1, 5, -21), lam, 'logit')])
evaluate('L logit300 ctx1,5,9,-51', [(L, (1, 5, 9, -51), 300, 'logit')])
evaluate('L ridge300 ctx1,5,-51', [(L, (1, 5, -51), 300, 'ridge')])
