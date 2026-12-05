# T1F: so lab/escuta7/06_turnlights_tempo1.wav com a grade de batidas corrigida (tempo.regularize, ratio=1.0 = EXPERIMENTAL so p/ confirmar a hipotese de deslize de grade; NAO ligado ao analyse_music).
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, soundfile as sf
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; info = json.load(open(ROOT + 'lab/escuta2/info.json'))['turnlights_t1']
x, sr = librosa.load(ROOT + 'reference/Audio Reference/Turn The Lights Off [Sample].mp3', sr=44100, mono=True, duration=60.0); tr = tempo.track(x, sr)
b = grid.extend_beats(tempo.regularize(tr['beats'], tempo.onset_envs(x, sr)[0], ratio=1.0), len(x) / sr); st = S.analyse_structure(x, sr, b); db = np.array(st['downbeats_s'])
def click(f=2500, n=0.06, amp=0.9): t = np.arange(int(n * sr)) / sr; return amp * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008)
y = 0.25 * x.copy(); c = click()
for t in db: i = int(t * sr); y[i:i + len(c)] += c[:max(0, len(y) - i)]
a, z = info['recorte_s']; sf.write(ROOT + 'lab/escuta7/06_turnlights_tempo1.wav', np.clip(y[int(a * sr):int(z * sr)], -1, 1), sr, subtype='PCM_16')
g = np.diff(db[(db >= a) & (db <= z)]); print('TURN gaps UM no recorte', np.round(g, 2).tolist(), 'jumps', st['phase_jumps'], 'beat gaps fora', [(round(float(b[i]), 1), round(float(b[i + 1] - b[i]), 2)) for i in range(len(b) - 1) if abs(b[i + 1] - b[i] - 0.4553) > 0.05])
