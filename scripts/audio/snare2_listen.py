# SNARE2 escuta (2026-12-05): checagem REAL sem ajustar por ela. Musica -18 dB + bip agudo 2,5 kHz em cada evento: <faixa>_caixa2.wav (camada 1)
# e <faixa>_fills2.wav (camada 2: fills/rolls/clap_offbeat/ghost, bip mais agudo 3,5 kHz). Local: lab/escuta9. Mesmo formato de test_listen_a_vs_b.py.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, SR, ROOT
from analyser import pipeline, snare2
OUT = ROOT + '/lab/escuta9/'; os.makedirs(OUT, exist_ok=True)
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
    from analyser import grid
    beats = grid.extend_beats(np.array(r['beats_s']), len(xm) / SR); kicks = np.array([e['t'] for e in r['events']['kick']])
    R = snare2.detect_snare(xm, SR, beats, kicks, xs)
    L1 = np.array([e['t'] for e in R['events'] if e['camada'] == 1]); L2 = np.array([e['t'] for e in R['events'] if e['camada'] == 2])
    sf.write(OUT + '%d_%s_caixa2.wav' % (n, lab), render(xm, L1, t0, D, 2500), SR, subtype='PCM_16')
    sf.write(OUT + '%d_%s_fills2.wav' % (n, lab), render(xm, L2, t0, D, 3500), SR, subtype='PCM_16')
    c1 = (L1 >= t0) & (L1 < t0 + D); c2 = (L2 >= t0) & (L2 < t0 + D)
    info[lab] = dict(camada1=int(c1.sum()), camada2=int(c2.sum()), bpm=r['bpm'], buildups=[b for b in R['buildups'] if b['ini'] < t0 + D and b['fim'] > t0],
                     rotulos2={k: int(sum(1 for e in R['events'] if e['camada'] == 2 and e['rotulo'] == k and t0 <= e['t'] < t0 + D)) for k in ('snare_fill', 'snare_roll', 'clap_offbeat', 'ghost')},
                     intervalo_medio_cam1_beats=float(np.median(np.diff(L1[c1])) / (60 / r['bpm'])) if c1.sum() > 2 else None)
print('INFO', json.dumps(info)); json.dump(info, open(OUT + 'info_caixa2.json', 'w'), indent=1)
