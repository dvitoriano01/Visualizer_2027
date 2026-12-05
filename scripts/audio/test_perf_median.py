# FE2 (EXPERIMENT 2026-12-05): frontend.hpss (mediana 1D rapida do scipy) x librosa.decompose.hpss: igualdade bit a bit e tempo.
# blender -b --factory-startup --python scripts/audio/test_perf_median.py -- [audio]
import sys, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import frontend as FE
ROOT = 'F:/Projetos_2/Visualizer_2027/'
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F = A[0] if A else ROOT + 'reference/Audio Reference/Musicas/The B-52S - Private Idaho (Remix ).mp3'
y, sr = librosa.load(F, sr=22050, mono=True, offset=60, duration=60)
D4 = librosa.stft(y, n_fft=4096, hop_length=441); D2 = librosa.stft(y, n_fft=2048, hop_length=441); D5 = librosa.stft(y, n_fft=512, hop_length=128)
CASES = [('n4096 k31 m1 mask', np.abs(D4)[:760], dict(kernel_size=31, margin=1.0, mask=True)),
         ('n2048 k31 m2', np.abs(D2)[:388], dict(kernel_size=31, margin=2.0)),
         ('n2048 k31 m1', np.abs(D2)[:388], dict(kernel_size=31, margin=1.0)),
         ('n512 k17 m1 mask', np.abs(D5)[:88], dict(kernel_size=17, margin=1.0, mask=True)),
         ('stereo (31,5) m2', np.abs(D2)[:17], dict(kernel_size=(31, 5), margin=2.0)),
         ('bass (61,31) m1', np.abs(D2)[:60], dict(kernel_size=(61, 31), margin=1.0)),
         ('complexo k31 m2', D2, dict(kernel_size=31, margin=2.0))]
for nm, S, kw in CASES:
    t = time.perf_counter(); a = librosa.decompose.hpss(S, **kw); ta = time.perf_counter() - t
    t = time.perf_counter(); b = FE.hpss(S, **kw); tb = time.perf_counter() - t
    eq = all(np.array_equal(u, v) for u, v in zip(a, b)); mx = max(float(np.abs(u - v).max()) for u, v in zip(a, b))
    print('%-20s %-14s librosa %.2f s  rapido %.2f s  (%.1fx)  identico %s  maxabs %.1e' % (nm, str(S.shape), ta, tb, ta / tb, eq, mx), flush=True)
