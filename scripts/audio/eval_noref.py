# Avaliacao SEM gabarito de eventos (EXPERIMENT): compara v0.1 (porta numpy) e o nosso detector em mixes sem stems.
# Metricas: BPM (autocorrelacao do fluxo), regularidade da grade (kicks dentro de +-30 ms da grade ajustada), contagem de eventos,
# concordancia entre os dois metodos (F a +-50 ms). Uso: blender -b --factory-startup --python eval_noref.py -- <saida.json> <mix1> [mix2 ...]
import sys, json, os
import numpy as np, aud
a = sys.argv[sys.argv.index('--') + 1:]; OUT, FILES = a[0], a[1:]
SR = 44100
def load(p):
    x = aud.Sound(p).resample(SR, False).data().astype(np.float32).mean(axis=1); return x
def stft(x, N, HOP):
    w = np.hanning(N).astype(np.float32); n = (len(x) - N) // HOP
    S = np.empty((n, N // 2 + 1), np.float32)
    for i in range(n): S[i] = np.abs(np.fft.rfft(x[i * HOP:i * HOP + N] * w))
    return S, np.fft.rfftfreq(N, 1 / SR)
def peaks(f, k, AN, win_s=.6, gap=.2):
    W = int(win_s * AN); out = []; last = -1e9
    for i in range(2, len(f) - 2):
        lo, hi = max(0, i - W), min(len(f), i + W); thr = f[lo:hi].mean() + k * f[lo:hi].std()
        if f[i] > thr and f[i] >= f[i-1] and f[i] >= f[i+1] and (i - last) / AN > gap: out.append(i); last = i
    return out
def ours(x):
    S, fr = stft(x, 2048, 441); b = lambda lo, hi: np.log1p(30 * S[:, (fr >= lo) & (fr < hi)]).sum(1)
    fl = lambda e: np.maximum(np.diff(e, prepend=e[0]), 0)
    K = peaks(fl(b(30, 120)), 2.6, 100); Sn = peaks(fl(b(1500, 6000)), 2.6, 100); ks = set(K)
    Sn = [i for i in Sn if not any(abs(i - j) <= 3 for j in ks)]
    return np.array(K) / 100, np.array(Sn) / 100, fl(b(30, 120)) + fl(b(1500, 6000))
def v01(x):
    x = x / np.abs(x).max(); N, HOP = 2048, 441; xp = np.pad(x, (N // 2, N // 2 + HOP)); nfr = len(x) // HOP + 1
    win = np.hanning(N + 1)[:-1].astype(np.float32); M = np.empty((N // 2 + 1, nfr), np.float32)
    for k in range(nfr): M[:, k] = np.abs(np.fft.rfft(xp[k*HOP:k*HOP+N] * win)) / win.sum()
    fr = np.fft.rfftfreq(N, 1 / SR); be = lambda lo, hi: M[(fr >= lo) & (fr < hi)].mean(0)
    kk, sn, hh = be(30, 160), be(150, 5000), be(6000, 16000); cent = (fr[:, None] * M).sum(0) / (M.sum(0) + 1e-12)
    nm = M / (M.sum(0, keepdims=True) + 1e-12); fl = np.maximum(np.diff(nm, axis=1, prepend=nm[:, :1]), 0).sum(0)
    fs = np.convolve(fl, np.ones(6) / 6, mode='same'); thr = np.percentile(fs, 88)
    cand = sorted([i for i in range(1, nfr - 1) if fs[i] > thr and fs[i] >= fs[i-1] and fs[i] > fs[i+1]], key=lambda i: -fs[i]); keep = []
    for i in cand:
        if all(abs(i - j) >= 8 for j in keep): keep.append(i)
    keep.sort(); L = {'kick': [], 'snare': [], 'hat': [], 'other': []}
    for i in keep:
        t = kk[i] + sn[i] + hh[i] + 1e-12
        l = 'kick' if kk[i]/t >= .48 and cent[i] < 220 else 'hat' if hh[i]/t >= .48 and cent[i] >= 3500 else 'snare' if sn[i]/t >= .38 and cent[i] >= 500 else 'other'
        L[l].append(i * HOP / SR)
    return {k: np.array(v) for k, v in L.items()}
def bpm_grid(flux, kicks):
    f = flux - flux.mean(); ac = np.correlate(f, f, 'full')[len(f) - 1:]; lags = np.arange(len(ac)) / 100
    m = (lags > 60 / 180) & (lags < 60 / 70); L = lags[m][np.argmax(ac[m])]; bpm = 60 / L
    while bpm < 100: bpm *= 2
    while bpm > 180: bpm /= 2
    T = 60 / bpm; best = (0, 0)
    for ph in np.arange(0, T, .005):
        d = ((kicks - ph + T / 2) % T) - T / 2; sc = np.mean(abs(d) < .03)
        if sc > best[0]: best = (sc, ph)
    return bpm, best[0]
def agree(p, q, tol=.05):
    if len(p) == 0 or len(q) == 0: return 0.0
    r = np.mean([np.min(abs(q - x)) <= tol for x in p]); pr = np.mean([np.min(abs(p - x)) <= tol for x in q]); return 2 * r * pr / (r + pr + 1e-9)
res = {}
for f in FILES:
    x = load(f); K, Sn, fl = ours(x); v = v01(x); anyv = np.sort(np.concatenate(list(v.values())))
    bpm, g = bpm_grid(fl, K); name = os.path.basename(f)
    res[name] = dict(dur=round(len(x) / SR, 1), bpm=round(bpm, 1), kicks=len(K), snares=len(Sn), kick_na_grade=round(g, 2),
                     v01={k: len(t) for k, t in v.items()}, concordancia_kick=round(agree(K, anyv), 2), concordancia_snare=round(agree(Sn, anyv), 2),
                     kicks_t=[round(float(t), 3) for t in K], snares_t=[round(float(t), 3) for t in Sn])
    print(name, {k: v_ for k, v_ in res[name].items() if not k.endswith('_t')})
json.dump(res, open(OUT, 'w'))
