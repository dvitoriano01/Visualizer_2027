# VOZ3: ajusta o modelo final (logistica, lam 300, ctx 1/5) com as faixas de AJUSTE (v3) e com as 6 faixas (v3all); grava JSON e trecho de codigo.
import sys, json; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_voz3_judge as J
from test_voz3_judge import *
KEYS = ['ctx_mid', 'ctx_side', 'ctx_all', 'ctx_low', 'ctx_hi', 'v_cen2', 'v_cen4', 'v_cen8', 'v_cen_flux', 'v_2s_m', 'v_2s_lo_m', 'v_2s_hi_m', 'l_h1_m', 'v_2s_c1', 'v_2s_lo_c1', 'v_2s_hi_c1', 'l_h1_c1',
        'v_2s_s', 'v_2s_lo_s', 'v_2s_hi_s', 'l_h1_s', 'l_base', 'l_side_h']
out = dict(keys=KEYS, ctx=[1, 5], lam=300)
for tag, trn in (('v3', ADJ), ('v3all', list(DS))):
    J.ADJ = trn; m = J.fit(KEYS, (1, 5), 300, 'logit'); out[tag] = dict(mu=[round(float(x), 6) for x in m['mu']], sd=[round(float(x), 6) for x in m['sd']], w=[round(float(x), 6) for x in m['w']])
    J.evaluate(tag, [(KEYS, (1, 5), 300, 'logit')])
json.dump(out, open('F:/Projetos_2/Visualizer_2027/assets/audio/analysis/voz3_coefs.json', 'w'))
