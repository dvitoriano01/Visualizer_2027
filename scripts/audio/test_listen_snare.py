# ESC4: escuta da CAIXA, gabarito v1 (A) x v2 (B), mesmo trecho de 15 s, musica -18 dB + bip agudo 2,5 kHz (formato do usuario). LOCAL: lab/escuta4. EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python scripts/audio/test_listen_snare.py
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, ANA, SR, ROOT
OUT = ROOT + '/lab/escuta4/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
def find(o, k):
    if isinstance(o, dict):
        if k in o and isinstance(o[k], list): return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r
    return None
def render(mix, ts, t0, D):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip()
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
info = {}
for n, (nm, lab) in enumerate([('Sweet', 'sweet'), ('Love_Missile', 'lovemissile'), ('Candy_Shop', 'candy')], 1):
    xm = load(track_paths(nm)[0], stereo=True).mean(1)
    v1 = np.array([e['t'] for e in find(json.load(open(f'{ANA}/gt_drums_{nm}.json')), 'snare')])
    v2 = np.array([e['t'] for e in find(json.load(open(f'{ANA}/gt_snare_{nm}_v2.json')), 'snare')])
    D = 15.0; st = np.arange(0, len(xm) / SR - D, 2.5)
    sc = [min(np.sum((v1 >= s) & (v1 < s + D)), np.sum((v2 >= s) & (v2 < s + D))) for s in st]; t0 = float(st[int(np.argmax(sc))])
    for v, ts in (('A', v1), ('B', v2)): sf.write(OUT + '%02d_%s_caixa_%s.wav' % (n, lab, v), render(xm, ts, t0, D), SR, subtype='PCM_16')
    info[lab] = dict(t0=t0, n_A=int(np.sum((v1 >= t0) & (v1 < t0 + D))), n_B=int(np.sum((v2 >= t0) & (v2 < t0 + D)))); print(lab, info[lab])
json.dump(info, open(OUT + 'info.json', 'w'), indent=1)
