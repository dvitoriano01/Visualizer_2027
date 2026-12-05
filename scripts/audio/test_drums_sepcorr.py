# D1: o drums separado (Demucs, lab/sep) e o stem de referencia (gabarito) sao o mesmo audio? corr de forma de onda e razao de energia da diferenca.
import sys
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_drums_common import ORDER, track_paths, load
for nm in ORDER:
    r = load(track_paths(nm)[1]); s = load(f'F:/Projetos_2/Visualizer_2027/lab/sep/{nm}/drums.wav'); n = min(len(r), len(s)); r, s = r[:n], s[:n]
    print('SEPCORR', nm, 'corr %.3f  dif/ref %.1f dB' % (np.corrcoef(r, s)[0, 1], 10 * np.log10(np.mean((r - s) ** 2) / np.mean(r ** 2))))
