# VOZ4: extrai atributos extras (vocal._voz4_extra) das 6 faixas reais e das 8 mixes sinteticas -> lab/voz4/cache (fora do Git). Uso: ... -- real | synth | time
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from scipy.io import wavfile
from analyser import vocal as V
ROOT = 'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
MIX = {'Sweet': SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'}
for nm in ('Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho'): MIX[nm] = json.load(open(A + 'gt_%s.json' % nm))['mix']
mode = sys.argv[sys.argv.index('--') + 1]; OUT = ROOT + 'lab/voz4/cache/'
if mode == 'real':
    for nm, p in MIX.items():
        y, sr = librosa.load(p, sr=V.SR_AN, mono=False); y = y if y.ndim == 2 else np.vstack([y, y]); t0 = time.time(); E = V._voz4_extra(y, sr)
        np.savez_compressed(OUT + nm + '.npz', **E); print(nm, round(time.time() - t0, 2), 's', round(y.shape[1] / sr), 's audio', flush=True)
elif mode == 'synth':
    for i in range(8):
        sr, x = wavfile.read(ROOT + 'lab/voz2/mix_%02d.wav' % i); x = x.astype(np.float32) / 32768; E = V._voz4_extra(x, sr); np.savez_compressed(OUT + 'mix_%02d.npz' % i, **E); print(i, flush=True)
