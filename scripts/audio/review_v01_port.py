# Revisao do analyser v0.1 do Time IA: porta fiel em numpy (sem scipy/soundfile) para rodar no Python do Blender
# e medir contra o gabarito dos stems (assets/audio/sweet_stems_analysis.json). EXPERIMENT.
# Uso: blender -b --factory-startup --python review_v01_port.py -- <mix.wav|mp3> <stems_analysis.json>
import sys, json
import numpy as np
import aud
a = sys.argv[sys.argv.index('--') + 1:]
MIX, GT = a[0], json.load(open(a[1]))
SR, N, HOP = 44100, 2048, 441

x = aud.Sound(MIX).resample(SR, False).data().astype(np.float32).mean(axis=1)
x /= np.abs(x).max()
# STFT scipy-like (hann, boundary zeros, padded): quadro k centrado em k*HOP
xp = np.pad(x, (N // 2, N // 2 + HOP)); nfr = len(x) // HOP + 1
win = np.hanning(N + 1)[:-1].astype(np.float32)           # hann periodica (scipy get_window)
M = np.empty((N // 2 + 1, nfr), np.float32)
for k in range(nfr): M[:, k] = np.abs(np.fft.rfft(xp[k * HOP:k * HOP + N] * win)) / win.sum()
fr = np.fft.rfftfreq(N, 1 / SR); times = np.arange(nfr) * HOP / SR
def be(lo, hi): m = (fr >= lo) & (fr < hi); return M[m].mean(axis=0)
kick, snare, hat = be(30, 160), be(150, 5000), be(6000, 16000)
cent = (fr[:, None] * M).sum(0) / (M.sum(0) + 1e-12)
nm = M / (M.sum(0, keepdims=True) + 1e-12)
flux = np.maximum(np.diff(nm, axis=1, prepend=nm[:, :1]), 0).sum(0)
fs = np.convolve(flux, np.ones(6) / 6, mode='same')
thr = np.percentile(fs, 88); prom = max(fs.std() * 0.5, 1e-7)
cand = [i for i in range(1, nfr - 1) if fs[i] > thr and fs[i] >= fs[i - 1] and fs[i] > fs[i + 1]]
cand.sort(key=lambda i: -fs[i]); keep = []
for i in cand:                                           # distance=8 (guloso por altura, como find_peaks)
    if all(abs(i - j) >= 8 for j in keep): keep.append(i)
keep.sort()
lab = []
for i in keep:
    lo, mi, hi = kick[i], snare[i], hat[i]; t = lo + mi + hi + 1e-12
    if lo / t >= .48 and cent[i] < 220: l = 'kick'
    elif hi / t >= .48 and cent[i] >= 3500: l = 'hat'
    elif mi / t >= .38 and cent[i] >= 500: l = 'snare'
    else: l = 'other'
    lab.append((times[i], l))
print('EVENTOS v0.1:', len(lab), {c: sum(1 for _, l in lab if l == c) for c in ('kick', 'snare', 'hat', 'other')})
print('strength: a funcao normalize_01([valor unico]) devolve', float(np.clip(fs[keep[0]] / np.percentile(np.array([fs[keep[0]]]), 99), 0, 1)), '(sempre 1.0)')

def score(truth, pred, tol=0.05):
    truth, pred = np.array(truth), np.array(pred); tp = 0; err = []
    for t in truth:
        if len(pred):
            d = pred - t; j = np.argmin(abs(d))
            if abs(d[j]) <= tol: tp += 1; err.append(d[j] * 1000)
    rec = tp / max(1, len(truth)); prec = sum(1 for p in pred if len(truth) and np.min(abs(truth - p)) <= tol) / max(1, len(pred))
    f = 2 * prec * rec / (prec + rec + 1e-9); return rec, prec, f, (float(np.median(err)) if err else None)
allp = [t for t, _ in lab]
for cls, key in (('kick', 'kick'), ('snare', 'snare'), ('hat', 'hat')):
    truth = [e['t'] for e in GT['onsets'][key]]
    r1 = score(truth, [t for t, l in lab if l == cls])
    r2 = score(truth, allp)
    print(f'{cls:6s} ROTULADO  recall {r1[0]:.2f} prec {r1[1]:.2f} F {r1[2]:.2f} | SEM ROTULO (qualquer evento) recall {r2[0]:.2f}  mediana do erro {r2[3]} ms')
