import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
R = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/gtpool.json'))
K = ('fm', 'body', 'tilt', 'sus', 'kk', 'nb', 'bodyabs')
P = {k: [] for k in K}; N = {k: [] for k in K}
for nm, e in R.items():
    if not nm.startswith('B_'): continue
    t = np.array(e['f']['t']); gt = np.array(e['gt']); y = np.array([np.abs(gt - x).min() <= .05 for x in t])
    for k in K:
        v = np.array(e['f'][k]); P[k] += list(v[y]); N[k] += list(v[~y])
    print(nm, 'pool', len(t), 'pos', int(y.sum()), 'gt', len(gt), 'recall pool', round(len(set(np.argmin(np.abs(t[:, None] - gt[None]), 0)[np.abs(t[:, None] - gt[None]).min(0) <= .05])) / len(gt), 2))
q = lambda v: [round(float(np.percentile(v, p)), 2) for p in (5, 25, 50, 75, 95)]
for k in K: print(k, 'POS', q(P[k]), 'NEG', q(N[k]))
