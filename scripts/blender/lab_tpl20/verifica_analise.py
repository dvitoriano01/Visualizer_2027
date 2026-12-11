# Mede o deslocamento entre a ANALISE (kicks/beats do JSON v0.2) e o AUDIO original, sem video no meio.
# blender -b --factory-startup --python verifica_analise.py -- <audio> <analise.full.v02.json> [<json_saida>] [t_ini t_fim]
# Metodo: envelope de grave (<150 Hz) -> derivada positiva; trem de impulsos dos kicks (peso = forca); correlacao cruzada em +-300 ms
# com pico parabolico. atraso_ms > 0 => o evento da analise vem DEPOIS do onset de grave do audio (analise atrasada).
import sys, json
import numpy as np
import aud
a = sys.argv[sys.argv.index('--') + 1:]
audio, aj = a[0], a[1]
saida = a[2] if len(a) > 2 else None
snd = aud.Sound(audio); sr = snd.specs[0]
d = snd.data(); x = d.mean(axis=1) if d.ndim == 2 else d
x = x.astype(np.float64)
J = json.load(open(aj))
ti = float(a[3]) if len(a) > 3 else 0.0
tf = float(a[4]) if len(a) > 4 else len(x) / sr
HOP = 0.005
# passa-baixa por FFT em blocos simples: media movel dupla ~ <150 Hz basta aqui (janela 1/150 s)
w = max(1, int(sr / 150)); k = np.ones(w) / w
lp = np.convolve(np.convolve(x, k, 'same'), k, 'same')
step = int(sr * HOP); n = len(lp) // step
env = np.sqrt((lp[:n * step].reshape(n, step) ** 2).mean(axis=1))
on = np.maximum(0, np.diff(env, prepend=env[0]))
on = on / (on.max() + 1e-12)
i0, i1 = int(ti / HOP), min(n, int(tf / HOP))
def trem(ts, ps):
    v = np.zeros(n)
    for t, p in zip(ts, ps):
        j = int(round(t / HOP))
        if 0 <= j < n: v[j] += p
    return v
res = {}
for nome in ('kick', 'downbeat'):
    ev = J['events'].get(nome, [])
    ts = [e['t'] for e in ev]; ps = [e.get('strength', 1.0) for e in ev]
    v = trem(ts, ps)
    # suaviza o trem com gaussiana de 10 ms para a correlacao tolerar jitter
    g = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2); v = np.convolve(v, g, 'same')
    A, Bv = on[i0:i1] - on[i0:i1].mean(), v[i0:i1] - v[i0:i1].mean()
    L = int(0.3 / HOP); lags = np.arange(-L, L + 1); cs = []
    for l in lags:
        if l >= 0: c = np.dot(A[l:], Bv[:len(Bv) - l])
        else: c = np.dot(A[:l], Bv[-l:])
        cs.append(c)
    cs = np.array(cs) / (np.linalg.norm(A) * np.linalg.norm(Bv) + 1e-12)
    p = int(np.argmax(cs)); fr = 0.0
    if 0 < p < len(cs) - 1:
        y0, y1, y2 = cs[p - 1], cs[p], cs[p + 1]; den = y0 - 2 * y1 + y2
        fr = 0.5 * (y0 - y2) / den if den else 0.0
    # sinal: lag positivo (audio avanca) => onset do audio em t, evento em t + lag*HOP? correlacao A[l:]·B[:-l]: audio em n+l casa com evento em n => evento ANTES do audio
    atraso_ms = -(lags[p] + fr) * HOP * 1000.0
    res[nome] = dict(n_eventos=len(ts), atraso_analise_ms=round(float(atraso_ms), 1), corr=round(float(cs[p]), 3),
                     corr_media=round(float(np.mean(np.abs(cs))), 3))
res['audio'] = audio; res['janela_s'] = [ti, round(tf, 2)]
print('VERIF_ANALISE', json.dumps(res))
if saida: json.dump(res, open(saida, 'w'), indent=1)
