# VOZ4: experimentos sobre cache (v2 real + voz3 synth + extras voz4). Ajuste = Sweet, Candy, Love; teste = Freaky, Mambo, Idaho; juiz = VOZ2.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_voz3_judge as J
import numpy as np
from analyser import vocal as V
X4 = 'F:/Projetos_2/Visualizer_2027/lab/voz4/cache/'
for nm, D in J.DS.items(): D.update(dict(np.load(X4 + ('Sweet' if nm == 'Sweet' else nm) + '.npz')))
for i, (F, t) in J.SYN.items(): F.update(dict(np.load(X4 + 'mix_%02d.npz' % i)))
K3 = V.VOZ3_KEYS; E = V.VOZ4_EXTRA
GR = {'jit': ['j_c', 'j_m', 'jd_c', 'jd_m', 'tn_c', 'tn_m'], 'vib': ['vib_c', 'vib_m', 'am_c', 'am_m'], 'coh': ['coh_lo', 'coh_v1', 'coh_v2', 'coh_hi', 'coh_all', 'cohe_v1', 'cohe_v2']}
if __name__ == '__main__':
    J.evaluate('v3 (23)', [(K3, (1, 5), 300, 'logit')])
    for nm, ks in (('+jit', GR['jit']), ('+vib', GR['vib']), ('+coh', GR['coh']), ('+jit+vib', GR['jit'] + GR['vib']), ('+todos', E)):
        for lam in (300, 600): J.evaluate('v3%s lam%d' % (nm, lam), [(K3 + ks, (1, 5), lam, 'logit')])
