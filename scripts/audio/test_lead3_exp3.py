import sys; sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_lead3_exp import *
K0 = ALL
for ctx in ((1, 3, 9, 25), (1, 5, 15, 45), (1, 3, 9, 25, 75), (1, 9, 25), (1, 2, 4, 9, 25)):
    for lam in (100, 300):
        evaluate('all23 ctx%s lam%d +base' % (ctx, lam), [(K0, ctx, lam, 'ridge')], ADJ, mixbase=True)
evaluate('all23 ctx1,3,9,25 lam100 nobase', [(K0, (1, 3, 9, 25), 100, 'ridge')], ADJ)
evaluate('all23 ctx1,3,9,25 lam100 ALL6 +base', [(K0, (1, 3, 9, 25), 100, 'ridge')], list(DS), mixbase=True)
