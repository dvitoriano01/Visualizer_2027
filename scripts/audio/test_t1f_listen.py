# T1F: pacote de escuta lab/escuta7 (LOCAL): 20 s nos MESMOS trechos da escuta2 (04-07), musica -12 dB + bip AGUDO 2,5 kHz alto SO no tempo 1 (formato so1),
# com o tempo 1 NOVO (structure.analyse_structure ponta a ponta, apos T1F). Uso: blender -b --factory-startup --python test_t1f_listen.py
import sys, os, json, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, soundfile as sf
from analyser import structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; OUT = ROOT + 'lab/escuta7/'; os.makedirs(OUT, exist_ok=True); info = json.load(open(ROOT + 'lab/escuta2/info.json')); res = {}
def click(sr, f=2500, n=0.06, amp=0.9): t = np.arange(int(n * sr)) / sr; return amp * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008)
for k, (nm, lab) in enumerate([('HeyYa', 'heyya'), ('Falco', 'falco'), ('Turn', 'turnlights'), ('Psycho', 'psycho')], 4):
    d = pickle.load(open(ROOT + 'lab/t1f/%s.pkl' % nm, 'rb')); t0, t1 = d['trecho']; x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=t0, duration=t1 - t0)
    st = S.analyse_structure(x, sr, d['beats']); db = np.array(st['downbeats_s']); y = 0.25 * x.copy(); c = click(sr)
    for b in db: i = int(b * sr); y[i:i + len(c)] += c[:max(0, len(y) - i)]
    a, z = info[lab + '_t1']['recorte_s']; seg = np.clip(y[int(a * sr):int(z * sr)], -1, 1); sf.write(OUT + '%02d_%s_tempo1.wav' % (k, lab), seg, sr, subtype='PCM_16')
    gp = np.diff(db[(db >= a) & (db <= z)]); res[lab] = dict(recorte_s=[a, z], trecho_mix_s=[t0, t1], bpm=d['oct']['bpm'], n_um_no_recorte=int(len(gp) + 1), intervalo_um_s=round(float(np.median(gp)), 2) if len(gp) else None, saltos_total=st['phase_jumps'], meter=st['meter']); print('LISTEN', lab, res[lab], flush=True)
json.dump(res, open(OUT + 'info.json', 'w'), indent=1)
