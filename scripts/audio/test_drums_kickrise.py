# D1: kick x nota de baixo na mix (so faixas de AJUSTE): tempo de subida (10->90%) e razao pico/pre do envelope < 120 Hz (1 ms) nos candidatos a kick
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import detect_drums
from test_drums_common import ORDER, SPLIT, track_paths, load, SR
import test_drums_eval as E
P = json.load(open('F:/Projetos_2/Visualizer_2027/assets/audio/bench/tuned5.json')); F = {'tp': [], 'fp': []}
for nm in [n for n in ORDER if SPLIT[n] == 'ajuste']:
    x = load(track_paths(nm)[0]); X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[fr > 120] = 0; lp = np.fft.irfft(X, len(x))
    e = np.abs(lp); e = np.convolve(e, np.ones(88) / 88, 'same')[::44]       # 1 ms
    g = np.array(E.gt(nm)['kick'])
    for t, _ in detect_drums(x, SR, P)['kick']:
        i = int(t * 1000); seg = e[max(0, i - 30):i + 60]
        if len(seg) < 20: continue
        k = int(np.argmax(seg)); pre = seg[:max(1, k)]; lo = pre.min(); pk = seg[k]
        a = np.argmax(pre >= lo + .1 * (pk - lo)) if len(pre) else 0; b = np.argmax(seg >= lo + .9 * (pk - lo))
        F['tp' if len(g) and np.min(abs(g - t)) <= .05 else 'fp'].append((b - a, pk / (seg[0] + 1e-9)))
for nm_, j in (('subida_ms', 0), ('pico/pre', 1)):
    print('RISE', nm_, 'tp', np.round(np.percentile([f[j] for f in F['tp']], [10, 25, 50, 75, 90]), 1), 'fp', np.round(np.percentile([f[j] for f in F['fp']], [10, 25, 50, 75, 90]), 1), len(F['tp']), len(F['fp']))
