# D1: varredura do extrator de gabarito no sintetico (verdade exata) + estatistica de coincidencia no real. Uso: blender ... --python test_drums_gt_sweep.py -- <json params extras>
import sys, copy, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_drums_gt as G
import test_drums_gt_synth as Syn
from test_drums_common import ORDER, track_paths, load
P = copy.deepcopy(G.GT); P.update(json.loads(sys.argv[sys.argv.index('--') + 1]))
for lv in ('solo', 'acc_m6dB'):
    Syn.LV = lv; r = Syn.run(P, quiet=True); print('SINT', lv, {c: r[c][:3] for c in r}, flush=True)
for nm in ORDER:
    ev = G.extract(load(track_paths(nm)[1]), 44100, P); T = {c: np.array([t for t, _ in ev[c]]) for c in G.CL}
    co = lambda a, b: np.mean([np.min(abs(T[b] - t)) <= .02 for t in T[a]]) if len(T[a]) and len(T[b]) else 0
    print('REAL', nm, {c: len(T[c]) for c in G.CL}, 's->h %.2f k->s %.2f h->s %.2f' % (co('snare', 'hat'), co('kick', 'snare'), co('hat', 'snare')), flush=True)
