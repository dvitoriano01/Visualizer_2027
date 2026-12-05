# D1: contagens por janela de 10 s (gabarito x tuned4 x tuned5) nos casos apontados pelo coordenador. Uma linha por caso.
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import detect_drums
from test_drums_common import track_paths, load, SR
import test_drums_eval as E
PP = {t: json.load(open(f'F:/Projetos_2/Visualizer_2027/assets/audio/bench/{t}.json')) for t in ('tuned4', 'tuned5')}
for nm, c, wins in (('Mambo', 'hat', [(6.8, 10.7), (10.7, 16.8), (16.8, 26.8)]), ('Mambo', 'snare', [(6.8, 16.8)]), ('Candy_Shop', 'kick', [(a, a + 10) for a in range(0, 50, 10)]), ('Sweet', 'snare', [(0, 22), (22, 44), (44, 66)])):
    x = load(track_paths(nm)[0]); g = np.array(E.gt(nm)[c]); ev = {t: np.array([e[0] for e in detect_drums(x, SR, P)[c]]) for t, P in PP.items()}
    n = lambda v, a, b: int(np.sum((v >= a) & (v < b)))
    print('WIN', nm, c, ' '.join(f'[{a:.0f}-{b:.0f}] gab {n(g, a, b)} t4 {n(ev["tuned4"], a, b)} t5 {n(ev["tuned5"], a, b)}' for a, b in wins))
