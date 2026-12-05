import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz3_judge import *
base = ['v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'ctx_mid', 'ctx_side']; cv_ = ['v_cen4', 'v_cen8', 'v_cen_h', 'v_cen_flux']
allk = [k for k in next(iter(DS.values())) if (k.startswith('v_') or k.startswith('ctx_') or k.startswith('l_')) and 'bp' not in k and 'midi' not in k and 'repet' not in k]
c = (1, 5)
evaluate('base ridge10', [(base, c, 10, 'ridge')])
evaluate('base logit10', [(base, c, 10, 'logit')])
for lam in (10, 30, 100):
    evaluate('A base+cen ridge%d' % lam, [(base + cv_, c, lam, 'ridge')])
    evaluate('B todos logit%d' % lam, [(allk, c, lam, 'logit')])
    evaluate('B todos ridge%d' % lam, [(allk, c, lam, 'ridge')])
evaluate('ENS A r30 + B l30', [(base + cv_, c, 30, 'ridge'), (allk, c, 30, 'logit')])
evaluate('ENS base r10 + A r30 + B l30', [(base, c, 10, 'ridge'), (base + cv_, c, 30, 'ridge'), (allk, c, 30, 'logit')])
