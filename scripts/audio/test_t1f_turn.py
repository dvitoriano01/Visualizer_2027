# T1F: diagnostico de Turn The Lights Off em torno de 10-20 s: intervalos de batida e de tempo 1.
import sys, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import structure as S
d = pickle.load(open(r'F:/Projetos_2/Visualizer_2027/lab/t1f/Turn.pkl', 'rb')); b = d['beats']; st = S.analyse_structure(None, 44100, b) if False else None
db_i, pos, j = S.downbeat_track(d['F'], 4); db = b[db_i]
print('BEATS', [(round(float(b[i]), 2), round(float(b[i + 1] - b[i]), 3)) for i in range(len(b) - 1) if 8 < b[i] < 22])
print('UM', [round(float(t), 2) for t in db if 5 < t < 30]); print('gapsUM', np.round(np.diff(db[(db > 5) & (db < 30)]), 2))
print('allgaps beats off', [(round(float(b[i]), 2), round(float(b[i + 1] - b[i]), 3)) for i in range(len(b) - 1) if abs(b[i + 1] - b[i] - np.median(np.diff(b))) > 0.06])
