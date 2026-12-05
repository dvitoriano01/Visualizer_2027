# KICK5: cache das batidas (tempo.track) dos casos sem 'beats' no cache (bench sintetico e 808 BAIXO2). Saida lab/kick5/beats.json
import sys, os, json, glob, wave
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
from analyser import tempo
from scipy.io import wavfile
ROOT = 'F:/Projetos_2/Visualizer_2027'; O = {}
for jf in sorted(glob.glob(ROOT + '/assets/audio/bench/bench_*.json')):
    w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    O[os.path.basename(jf)[6:-5]] = [round(float(b), 4) for b in tempo.track(x, 44100)['beats']]
B2 = ROOT + '/lab/baixo2/'
import librosa
for f in sorted(os.listdir(B2)):
    if f.startswith('mix_') and f.endswith('.wav'):
        sr, m = wavfile.read(B2 + f); x = (m.astype(np.float32) / 32768); x = x.mean(1) if x.ndim == 2 else x
        if sr != 44100: x = librosa.resample(x, orig_sr=sr, target_sr=44100)
        O[f[4:-4]] = [round(float(b), 4) for b in tempo.track(x, 44100)['beats']]
json.dump(O, open(ROOT + '/lab/kick5/beats.json', 'w')); print('K5B ok', len(O))
