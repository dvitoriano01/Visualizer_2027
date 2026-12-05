import sys, glob, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo
for f in sorted(glob.glob(r'F:/Projetos_2/Visualizer_2027/lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=d['trecho'][0], duration=None if d['trecho'][1] is None else d['trecho'][1] - d['trecho'][0])
    pulse, env = tempo.onset_envs(x, sr); print('SCALE', d['name'], 'mean %.2f std %.2f p90 %.2f p99 %.2f' % (pulse.mean(), pulse.std(), np.percentile(pulse, 90), np.percentile(pulse, 99)), flush=True)
