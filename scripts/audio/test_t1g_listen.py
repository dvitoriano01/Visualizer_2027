# T1G: lab/escuta7/06_turnlights_tempo1.wav pelo CAMINHO DE PRODUCAO (music.analyse_music com slip_fix ligado).
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, soundfile as sf
from analyser import tempo, music
ROOT = r'F:/Projetos_2/Visualizer_2027/'; info = json.load(open(ROOT + 'lab/escuta2/info.json'))['turnlights_t1']
x, sr = librosa.load(ROOT + 'reference/Audio Reference/Turn The Lights Off [Sample].mp3', sr=44100, mono=True, duration=60.0)
m = music.analyse_music(x, sr, tempo.track(x, sr), None, None); t = m['tempo']; db = np.array(t['downbeats_s']); bt = np.array(t['beats_s'])
def click(f=2500, n=0.06, amp=0.9): u = np.arange(int(n * sr)) / sr; return amp * np.sin(2 * np.pi * f * u) * np.exp(-u / 0.008)
y = 0.25 * x.copy(); c = click()
for u in db: i = int(u * sr); y[i:i + len(c)] += c[:max(0, len(y) - i)]
a, z = info['recorte_s']; sf.write(ROOT + 'lab/escuta7/06_turnlights_tempo1.wav', np.clip(y[int(a * sr):int(z * sr)], -1, 1), sr, subtype='PCM_16')
print('TURN gaps UM', np.round(np.diff(db[(db >= a) & (db <= z)]), 2).tolist(), 'jumps', t['phase_jumps'], 'beats fora do periodo', [(round(float(bt[i]), 1), round(float(bt[i + 1] - bt[i]), 2)) for i in range(len(bt) - 1) if abs(bt[i + 1] - bt[i] - 0.4553) > 0.05], flush=True)
