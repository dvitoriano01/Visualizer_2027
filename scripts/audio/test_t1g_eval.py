# T1G: aplica slip_fix a todas as faixas em cache (lab/t1f/*.pkl): lista candidatos (criterios a/b), e se as batidas mudaram.
import sys, glob, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo
for f in sorted(glob.glob(r'F:/Projetos_2/Visualizer_2027/lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=d['trecho'][0], duration=None if d['trecho'][1] is None else d['trecho'][1] - d['trecho'][0])
    tr = tempo.track(x, sr); pulse, env = tempo.onset_envs(x, sr); tempo.DEBUG_S = []; nb = tempo.slip_fix(tr['beats'], pulse, env)
    same = len(nb) == len(tr['beats']) and np.allclose(nb, tr['beats'])
    print('SLIP', d['name'], 'CHANGED' if not same else 'same', flush=True)
    for c in tempo.DEBUG_S: print('   ', c, flush=True)
