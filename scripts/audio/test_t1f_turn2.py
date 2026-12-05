# T1F: Turn: suporte do envelope de pulso (kick+snare) nas batidas de cada corrida regular vs. deslocadas meia batida.
import sys, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo
x, sr = librosa.load(r'F:/Projetos_2/Visualizer_2027/reference/Audio Reference/Turn The Lights Off [Sample].mp3', sr=44100, mono=True, duration=30)
pulse, env = tempo.onset_envs(x, sr); P = 0.4553
at = lambda t: np.mean([env[int(round(v * 100)) - 2:int(round(v * 100)) + 3].max() for v in t])
for nm, t0, t1, ref in (('antes', 8.25, 13.25, 8.25), ('depois', 15.3, 27.0, 15.3)):
    on = np.arange(ref, t1, P); on = on[on >= t0]; print('RUN', nm, 'na grade %.2f' % at(on), 'meia batida %.2f' % at(on + P / 2), 'pulso na/meia %.2f %.2f' % (np.mean([pulse[int(v * 100)] for v in on]), np.mean([pulse[int(v * 100)] for v in on + P / 2])))
# grade do 'antes' estendida ate 27 s vs grade do 'depois'
g = np.arange(8.25, 27.0, P); g = g[g > 15.3]; print('RUN grade_antes_estendida em 15-27: %.2f ; grade_depois: %.2f' % (at(g), at(np.arange(15.3, 27, P))))
g = np.arange(8.25 + 13 * P, 27.0, P)
for nm, gg in (('antes_estendida', g), ('depois', np.arange(15.3, 27, P)), ('antes_estendida+meia', g + P / 2)): print('RUN pulso', nm, round(float(np.mean([pulse[int(v * 100)] for v in gg])), 2))
