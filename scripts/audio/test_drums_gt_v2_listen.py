# QUAL1a: pacote de escuta do gabarito de kick v2 (LOCAL, lab/escuta3, fora do Git). Mix real 15 s a -18 dB + bip AGUDO 2,5 kHz alto em cada kick v2 (formato do test_listen_pack.py).
# Trecho = janela de 15 s com contagem de kicks v2 mais proxima da mediana da faixa (representativa, nao a mais densa).
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, ANA, SR, ROOT
OUT = ROOT + '/lab/escuta3/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
info = {}
for nm, lab in [('Sweet', 'sweet'), ('Love_Missile', 'lovemissile'), ('Mambo', 'mambo')]:
    mix = load(track_paths(nm)[0]); ts = np.array([e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']]); D = 15.0
    st = np.arange(10, len(mix) / SR - D, 2.5); cn = np.array([np.sum((ts >= s) & (ts < s + D)) for s in st]); t0 = float(st[int(np.argmin(abs(cn - np.median(cn[cn > 0]))))])
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip(); sel = ts[(ts >= t0) & (ts < t0 + D)]
    for t in sel:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    y = np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1); f = OUT + f'{lab}_kick_v2.wav'; sf.write(f, y, SR, subtype='PCM_16')
    info[lab] = dict(arquivo=f, recorte_s=[round(t0, 1), round(t0 + D, 1)], n_kicks=int(len(sel)), kicks_por_s=round(len(sel) / D, 2), int_med_s=round(float(np.median(np.diff(sel))), 3)); print(lab, info[lab], flush=True)
json.dump(info, open(OUT + 'info.json', 'w'), indent=1, ensure_ascii=False)
