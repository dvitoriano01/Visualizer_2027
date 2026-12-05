# T1F diagnostico: taxa de kick/snare NA batida e no MEIO entre batidas; sequencia por batida (K/S/B) com a posicao no compasso do rastreador atual.
import sys, json, pickle, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; show = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
rate = lambda ts, tt, tol=0.06: float(np.mean([np.any(np.abs(ts - t) < tol) for t in tt])) if len(ts) and len(tt) else 0.0
for f in sorted(glob.glob(ROOT + 'lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); b = d['beats']; mid = (b[1:] + b[:-1]) / 2; bb = b[(b > b[0] + 1) & (b < b[-1] - 1)]; mm = mid[(mid > b[0] + 1) & (mid < b[-1] - 1)]
    print('DIAG %-11s snare beat %.2f mid %.2f | kick beat %.2f mid %.2f | bpm %.1f' % (d['name'], rate(d['snare'], bb), rate(d['snare'], mm), rate(d['kick'], bb), rate(d['kick'], mm), d['oct']['bpm']))
    if d['name'] in show:
        F = d['F']; meter, _ = S.meter_estimate(F); dbi, pos, j = S.downbeat_track(F, meter)
        for a in range(0, len(b) - 1, 16):
            s = ''.join(('B' if (np.any(np.abs(d['kick'] - t) < .07) and np.any(np.abs(d['snare'] - t) < .07)) else 'K' if np.any(np.abs(d['kick'] - t) < .07) else 'S' if np.any(np.abs(d['snare'] - t) < .07) else '.') for t in b[a:a + 16])
            print('  %5.1fs %s | %s' % (b[a], s, ''.join(str(p) for p in pos[a:a + 16])))
