import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_lead3_exp import *
K0 = ALL; ldk = [k for k in ALL if k.startswith('l_')]; cx = [k for k in ALL if k.startswith('ctx_')]
nolow = [k for k in ALL if k not in ('ctx_low',)]; no_cen = [k for k in ALL if not k.startswith('v_cen')]
for nm, K in (('lead+ctx', ldk + cx), ('nolow', nolow), ('no_cen', no_cen), ('lead+ctx+2s', ldk + cx + [k for k in ALL if k.startswith('v_2s')])):
    for lam in (30, 100):
        evaluate('%s ridge lam%d adj +base' % (nm, lam), [(K, (1, 5), lam, 'ridge')], ADJ, mixbase=True)
for ctx in ((1, 5, 15), (3, 9), (1, 3, 9, 25)):
    evaluate('all23 ctx%s lam100 +base' % (ctx,), [(K0, ctx, 100, 'ridge')], ADJ, mixbase=True)
evaluate('lead+ctx ridge lam30 ALL6 +base', [(ldk + cx, (1, 5), 30, 'ridge')], list(DS), mixbase=True)
evaluate('lead+ctx ridge lam10 adj +base', [(ldk + cx, (1, 5), 10, 'ridge')], ADJ, mixbase=True)
