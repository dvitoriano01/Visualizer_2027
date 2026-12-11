# Audita onde esta o "drop" de verdade num audio, sem usar a analise: salto de energia (grave + total) entre 4 s antes e 4 s depois.
# blender -b --factory-startup --python auditar_drop.py -- <audio> <analise.full.v02.json> [<json_saida>]
import sys, json
import numpy as np, aud
a = sys.argv[sys.argv.index('--') + 1:]
s = aud.Sound(a[0]); sr = int(s.specs[0]); d = s.data(); x = (d.mean(axis=1) if d.ndim == 2 else d).astype(np.float64)
H = 0.25; st = int(sr * H); n = len(x) // st
from numpy.fft import rfft, irfft
X = rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); Xl = X.copy(); Xl[f > 150] = 0; lo = irfft(Xl, len(x))
tot = np.sqrt((x[:n * st].reshape(n, st) ** 2).mean(1)); gr = np.sqrt((lo[:n * st].reshape(n, st) ** 2).mean(1))
J = json.load(open(a[1])); sec = J['music']['sections']
W = int(4 / H)
sc = np.zeros(n)
for i in range(W, n - W):
    ant = 0.5 * tot[i - W:i].mean() + 0.5 * gr[i - W:i].mean() * (tot.mean() / (gr.mean() + 1e-9))
    dep = 0.5 * tot[i:i + W].mean() + 0.5 * gr[i:i + W].mean() * (tot.mean() / (gr.mean() + 1e-9))
    sc[i] = dep / (ant + 1e-9)
cand = []
for i in np.argsort(-sc):
    t = i * H
    if all(abs(t - c[0]) > 12 for c in cand): cand.append((float(t), float(sc[i])))
    if len(cand) == 5: break
print('PERFIL_10s', ' '.join('%d:%.2f' % (k * 10, tot[int(k * 10 / H):int((k + 1) * 10 / H)].mean() / tot.max()) for k in range(n // 40)))
print('DROPS_ROTULADOS', [(round(z['t0'], 1), round(z['t1'], 1)) for z in sec if z['label'] == 'drop'])
print('CANDIDATOS_SALTO', [(round(t, 1), round(v, 2)) for t, v in cand])
for t, v in cand[:3]:
    lab = [z['label'] for z in sec if z['t0'] <= t < z['t1']]
    print('  em %.1fs salto x%.2f secao_analise=%s' % (t, v, lab))
if len(a) > 2: json.dump(dict(drops_rotulados=[(z['t0'], z['t1']) for z in sec if z['label'] == 'drop'], candidatos=cand), open(a[2], 'w'))
