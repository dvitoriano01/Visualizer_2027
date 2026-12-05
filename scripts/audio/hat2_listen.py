# HAT2 escuta (2026-12-05): checagem REAL sem ajustar por ela. Musica -18 dB + bip agudo 2,5 kHz em cada hat: lab/escuta10/<faixa>_hat2.wav
# (Sweet 35-50 s, Mambo 8-23 s, Candy 7,5-22,5 s). Mesmo formato de test_listen_a_vs_b.py. Beats/kicks: pipeline tuned4 (so leitura).
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, SR, ROOT
from analyser import pipeline, hat2, grid
OUT = ROOT + '/lab/escuta10/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
def render(mix, ts, t0, D, f):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip(f)
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
info = {}
for n, (nm, lab, t0, D) in enumerate([('Sweet', 'sweet', 35.0, 15.0), ('Mambo', 'mambo', 8.0, 15.0), ('Candy_Shop', 'candy', 7.5, 15.0)], 1):
    xs = load(track_paths(nm)[0], stereo=True); xm = xs.mean(1)
    P4 = json.load(open(ROOT + '/assets/audio/bench/tuned4.json')); r = pipeline.analyse(xm, SR, P4, x_lr=xs)
    beats = grid.extend_beats(np.array(r['beats_s']), len(xm) / SR)
    R = hat2.detect_hat(xm, SR, beats, xs); ev = [e for e in R['events'] if t0 <= e['t'] < t0 + D]; ts = np.array([e['t'] for e in R['events']])
    sf.write(OUT + '%s_hat2.wav' % lab, render(xm, ts, t0, D, 2500), SR, subtype='PCM_16')
    cnt = {k: sum(1 for e in ev if e['rotulo'] == k) for k in ('hat_closed', 'hat_open', 'hat_roll')}
    info[lab] = dict(bpm=r['bpm'], n=len(ev), por_rotulo=cnt, por_batida=round(len(ev) / (D / (60 / r['bpm'])), 2), por_min_faixa=round(len(R['events']) / (len(xm) / SR / 60), 1))
print('INFO', json.dumps(info)); json.dump(info, open(OUT + 'info_hat2.json', 'w'), indent=1)
