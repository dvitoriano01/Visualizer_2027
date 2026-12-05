# D1: pacote de escuta do gabarito de bateria (LOCAL, lab/escuta, fora do Git): stem Drums -6 dB + bip curto por evento
# (kick 150 Hz grave, snare 700 Hz medio, hat 3000 Hz agudo; panorama: kick centro, snare esquerda, hat direita). 30 s a partir do trecho mais ativo.
import sys, json, wave
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_drums_common import ORDER, track_paths, load, ANA, SR
BIP = {'kick': (150, (1, 1)), 'snare': (700, (1, .35)), 'hat': (3000, (.35, 1))}
def bip(f, d=.06): t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3)) * 0.35
for nm in ORDER:
    g = json.load(open(f'{ANA}/gt_drums_{nm}.json')); x = load(track_paths(nm)[1]); ev = {c: np.array([e['t'] for e in g['eventos'][c]]) for c in BIP}
    allt = np.concatenate(list(ev.values())); D = 30.0; starts = np.arange(0, max(1, len(x) / SR - D), 5.0)
    t0 = float(starts[np.argmax([np.sum((allt >= s) & (allt < s + D)) for s in starts])]); a = int(t0 * SR); seg = x[a:a + int(D * SR)] * 10 ** (-6 / 20)
    y = np.stack([seg, seg], 1).astype(np.float32)
    for c, (f, (gl, gr)) in BIP.items():
        b = bip(f)
        for t in ev[c][(ev[c] >= t0) & (ev[c] < t0 + D)]:
            i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m, 0] += gl * b[:m]; y[i:i + m, 1] += gr * b[:m]
    y /= max(1.0, np.abs(y).max() / .95); out = f'F:/Projetos_2/Visualizer_2027/lab/escuta/{nm}_drums_gt.wav'
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes()); w.close()
    print(nm, 'trecho %.0f-%.0f s' % (t0, t0 + D), out)
