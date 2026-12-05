# T1F: casos candidatos de deslize de grade (corrida anterior x seguinte, suporte de pulso, desvio de fase) por faixa em cache.
import sys, glob, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid
d_ = pickle.load(open(r'F:/Projetos_2/Visualizer_2027/lab/t1f/Turn.pkl', 'rb'))
for f in sorted(glob.glob(r'F:/Projetos_2/Visualizer_2027/lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=d['trecho'][0], duration=None if d['trecho'][1] is None else d['trecho'][1] - d['trecho'][0])
    tr = tempo.track(x, sr); pulse = tempo.onset_envs(x, sr)[0]; tempo.DEBUG_W = []; tempo.regularize(tr['beats'], pulse, ratio=1.0); print('WOB', d['name'], tempo.DEBUG_W[:6], flush=True)
