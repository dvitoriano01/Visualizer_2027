# ESC5: Mambo 8-23 s (secao onde o tuned9 perde 18 kicks do gabarito v2, KICK5). A = gabarito v2, B = detector tuned9. Musica -18 dB + bip 2,5 kHz. LOCAL: lab/escuta5. EXPERIMENT 2026-12-05.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, ANA, SR, ROOT
from analyser import onsets
OUT = ROOT + '/lab/escuta5/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
def render(mix, ts, t0, D):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip()
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
xs = load(track_paths('Mambo')[0], stereo=True); xm = xs.mean(1)
g = json.load(open(f'{ANA}/gt_drums_Mambo_v2.json')); gt = np.array([e['t'] for e in g['eventos']['kick']])
P = json.load(open(ROOT + '/assets/audio/bench/tuned9.json')); det = np.array([e[0] for e in onsets.detect_drums(xm, SR, P, x_lr=xs)['kick']])
t0, D = 8.0, 15.0
for v, ts in (('A', gt), ('B', det)): sf.write(OUT + 'mambo_kick_%s.wav' % v, render(xm, ts, t0, D), SR, subtype='PCM_16')
info = dict(t0=t0, D=D, n_A=int(np.sum((gt >= t0) & (gt < t0 + D))), n_B=int(np.sum((det >= t0) & (det < t0 + D)))); print('INFO', info); json.dump(info, open(OUT + 'info.json', 'w'))
