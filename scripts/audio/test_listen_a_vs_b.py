# ESC6: opcao (a) tuned9 x opcao (b) tuned4 + filtro de posicao da caixa (pipeline automatico), 3 faixas, kick e caixa em arquivos separados.
# Musica -18 dB + bip agudo 2,5 kHz em cada evento detectado. LOCAL: lab/escuta6. EXPERIMENT 2026-12-05 (pedido do usuario apos ISSUE-2026-12-05-02).
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, SR, ROOT
from analyser import pipeline
OUT = ROOT + '/lab/escuta6/'; os.makedirs(OUT, exist_ok=True)
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
def render(mix, ts, t0, D):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip()
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
OP = {'a_tuned9': 'tuned9', 'b_tuned4': 'tuned4'}
info = {}
for n, (nm, lab, t0) in enumerate([('Sweet', 'sweet', 35.0), ('Mambo', 'mambo', 8.0), ('Candy_Shop', 'candy', 7.5)], 1):
    xs = load(track_paths(nm)[0], stereo=True); xm = xs.mean(1); D = 15.0
    for op, tn in OP.items():
        P = json.load(open(ROOT + '/assets/audio/bench/%s.json' % tn)); ev = pipeline.analyse(xm, SR, P, x_lr=xs)['events']
        for c in ('kick', 'snare'):
            ts = np.array([e['t'] for e in ev[c]]); sf.write(OUT + '%d_%s_%s_%s.wav' % (n, lab, 'caixa' if c == 'snare' else c, op), render(xm, ts, t0, D), SR, subtype='PCM_16')
            info['%s_%s_%s' % (lab, c, op)] = int(np.sum((ts >= t0) & (ts < t0 + D)))
print('INFO', json.dumps(info)); json.dump(info, open(OUT + 'info.json', 'w'), indent=1)
