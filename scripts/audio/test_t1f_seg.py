# T1F: margem de evidencia por trecho de fase constante do Viterbi (antes da fusao): quanto cada trecho ganha de evidencia com a sua fase contra a fase do vizinho/dominante.
import sys, pickle, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import structure as S
for f in sorted(glob.glob(r'F:/Projetos_2/Visualizer_2027/lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); S.DEBUG_E = {}; F = d['F']; b = d['beats']; S.downbeat_track(F, 4, min_seg_bars=None); E = S.DEBUG_E['E']; st = S.DEBUG_E['st0']; n = len(st); off = (np.arange(n) - st) % 4
    cut = [0] + [i for i in range(1, n) if off[i] != off[i - 1]] + [n]
    if len(cut) < 3: continue
    dom = int(np.bincount(off).argmax()); out = []
    for a, c in zip(cut[:-1], cut[1:]):
        o = off[a]; idx = np.arange(a, c); ev_own = E[idx, (idx - o) % 4].sum(); ev_dom = E[idx, (idx - dom) % 4].sum(); out.append('%.0f-%.0fs o%d %db dE/bar %.2f' % (b[a], b[min(c, n) - 1], o, c - a, (ev_own - ev_dom) / ((c - a) / 4)))
    print('SEG', d['name'], ' | '.join(out))
