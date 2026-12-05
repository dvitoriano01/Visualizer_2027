# VOZ3: atributos (vocal.features, sem Basic Pitch) das 8 misturas sinteticas do VOZ2 -> cache .npz (fora do Git). Uso: ... -- <saida> <indices>
import sys, os, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from scipy.io import wavfile
from analyser import vocal as V
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; idx = [int(i) for i in a[1:]]
for i in idx:
    t0 = time.time(); sr, x = wavfile.read('F:/Projetos_2/Visualizer_2027/lab/voz2/mix_%02d.wav' % i); x = x.astype(np.float32) / 32768
    F = V.features(x, sr, use_bp=False, use_repet=False)
    np.savez_compressed(os.path.join(out, 'mix_%02d.npz' % i), **F); print('OK', i, round(time.time() - t0), flush=True)
