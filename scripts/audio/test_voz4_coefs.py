# VOZ4: ajusta v4 (26 atributos: VOZ3 + tn_m, coh_lo, cohe_v1; logistica lam 300, ctx 1/5) com Sweet/Candy/Love (v4) e com as 6 faixas (v4all) -> assets/audio/analysis/voz4_coefs.json
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz4_fit import *
KEYS = K3 + ['tn_m', 'coh_lo', 'cohe_v1']; out = dict(keys=KEYS, ctx=[1, 5], lam=300); adj = list(J.ADJ)
for tag, trn in (('v4', adj), ('v4all', list(J.DS))):
    J.ADJ = trn; m = J.fit(KEYS, (1, 5), 300, 'logit'); out[tag] = dict(mu=[round(float(x), 6) for x in m['mu']], sd=[round(float(x), 6) for x in m['sd']], w=[round(float(x), 6) for x in m['w']])
json.dump(out, open('F:/Projetos_2/Visualizer_2027/assets/audio/analysis/voz4_coefs.json', 'w'))
