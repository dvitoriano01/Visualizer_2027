# VOZ4: adicao individual de atributos extras e conjuntos de coerencia; conjuntos em media com o v3.
import sys
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_voz4_fit import *
if __name__ == '__main__':
    for k in E: J.evaluate('v3+' + k, [(K3 + [k], (1, 5), 300, 'logit')])
    for nm, ks in (('coh4', ['coh_lo', 'coh_v1', 'coh_v2', 'coh_hi']), ('coh_v', ['coh_v1', 'coh_v2', 'cohe_v1', 'cohe_v2']), ('coh5+j_c+vib_c', GR['coh'] + ['j_c', 'vib_c'])):
        J.evaluate('v3+' + nm, [(K3 + ks, (1, 5), 300, 'logit')])
    J.evaluate('avg(v3, v3+coh)', [(K3, (1, 5), 300, 'logit'), (K3 + GR['coh'], (1, 5), 300, 'logit')])
    J.evaluate('avg(v3, v3+jit+vib)', [(K3, (1, 5), 300, 'logit'), (K3 + GR['jit'] + GR['vib'], (1, 5), 300, 'logit')])
    J.evaluate('avg(v3, v3+todos)', [(K3, (1, 5), 300, 'logit'), (K3 + E, (1, 5), 300, 'logit')])
    J.evaluate('avg(v3, v3+coh, v3+jit+vib)', [(K3, (1, 5), 300, 'logit'), (K3 + GR['coh'], (1, 5), 300, 'logit'), (K3 + GR['jit'] + GR['vib'], (1, 5), 300, 'logit')])
