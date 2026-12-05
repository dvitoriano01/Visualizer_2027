import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz3_judge import *
allk = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
bad = lambda k: k in ('v_ms', 'l_mid_h', 'v_cen_h', 'v_cen_sib', 'v_2s_c', 'l_h1_c', 'ctx_p2_c') or k.endswith('_c') and k.startswith(('v_2s', 'ctx_p2', 'l_h1'))
L = [k for k in allk if not bad(k)]; L2 = [k for k in L if not k.startswith('ctx_p2')]; L3 = [k for k in L2 if k not in ('ctx_hi',)]
for nm, K in (('L', L), ('L-p2', L2), ('L-p2-hi', L3)): evaluate(nm + ' logit300', [(K, (1, 5), 300, 'logit')]); evaluate(nm + ' logit100', [(K, (1, 5), 100, 'logit')])
