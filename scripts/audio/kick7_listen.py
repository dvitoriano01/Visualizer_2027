# KICK7 (2026-12-05): ESCUTA8 - kick2 nas 3 faixas reais (Sweet 35-50 s, Mambo 8-23 s, Candy 7,5-22,5 s). Checagem real, SEM ajustar por ela.
# Musica -18 dB + bip agudo 2,5 kHz em cada kick (mesmo formato de test_listen_a_vs_b.py). Saida local: lab/escuta8/<faixa>_kick2.wav. EXPERIMENT.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, SR, ROOT
from analyser import kick2
OUT = ROOT + '/lab/escuta8/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
def render(mix, ts, t0, D):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip()
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
info = {}
for nm, lab, t0 in [('Sweet', 'sweet', 35.0), ('Mambo', 'mambo', 8.0), ('Candy_Shop', 'candy', 7.5)]:
    xs = load(track_paths(nm)[0], stereo=True); xm = xs.mean(1); D = 15.0
    ev = kick2.detect_kick(xm, SR, xs); ts = np.array([e['t'] for e in ev]); sf.write(OUT + '%s_kick2.wav' % lab, render(xm, ts, t0, D), SR, subtype='PCM_16')
    w = (ts >= t0) & (ts < t0 + D); info[lab] = dict(kicks_trecho=int(w.sum()), por_min=round(w.sum() / D * 60, 1), kick_808=int(sum(1 for e, m in zip(ev, w) if m and e['rotulo'] == 'kick_808')),
                                                    tempos=[round(float(t), 3) for t in ts[w]], kicks_faixa_por_min=round(len(ts) / (len(xm) / SR / 60), 1))
print('INFO', json.dumps(info)); json.dump(info, open(OUT + 'info.json', 'w'), indent=1)
