# D1: o gabarito perde kicks? Conta ataques 30-110 Hz no stem (fluxo da banda nucleo) e o gabarito com/sem portao. Uma linha por faixa.
import sys, copy
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_drums_gt as G
from analyser.dsp import local_thresh, pick_peaks
from test_drums_common import ORDER, track_paths, load
for nm in ORDER:
    x = load(track_paths(nm)[1]); dur = len(x) / 44100; V, e = G.flux_bands(x, 44100); c = np.sqrt(e[:-1] * e[1:]); cv = V[(c >= 30) & (c < 110)].sum(0)
    n = {th: len(pick_peaks(cv, np.maximum(local_thresh(cv, 200.45, 2), th * np.percentile(cv, 99.5)), 200.45, .08)) for th in (.2, .4)}
    P = copy.deepcopy(G.GT); P['gate']['kick'] = 0; ng = len(G.extract(x, 44100, P)['kick']); n0 = len(G.extract(x, 44100)['kick'])
    print('KC', nm, 'ataques30-110/min th.2 %.0f th.4 %.0f | gabarito/min %.0f sem portao %.0f' % (n[.2] / dur * 60, n[.4] / dur * 60, n0 / dur * 60, ng / dur * 60), flush=True)
