import numpy as np
from .dsp import stft_mag, log_mag, superflux, local_thresh, pick_peaks

DEFAULT = {
    'hop': 220, 'r': 0.0,            # r: competicao entre classes (0 = desligada)
    'kick':  dict(n=2048, lo=35,   hi=120,   lag=2, maxw=0, k=2.0, floor=0.5, gap=.06, lat_ms=0.0),
    'snare': dict(n=1024, lo=1500, hi=5500,  lag=2, maxw=1, k=8.0, floor=0.5, gap=.07, lat_ms=0.0),
    'hat':   dict(n=512,  lo=8000, hi=16000, lag=2, maxw=1, k=2.0, floor=0.3, gap=.03, lat_ms=0.0),
}
CLASSES = ('kick', 'snare', 'hat')

def curves(x, sr, P):
    """Curvas de onset (superflux) por classe, no passo hop."""
    out = {}
    for c in CLASSES:
        q = P[c]; S, fr = stft_mag(x, sr, q['n'], P['hop']); out[c] = superflux(log_mag(S), fr, q['lo'], q['hi'], q['lag'], q['maxw'])
    return out

def peaks_from_curves(cur, sr, P):
    hop = P['hop']; fps = sr / hop; norm = {c: cur[c] / (np.percentile(cur[c], 99.5) + 1e-9) for c in CLASSES}; pk = {}
    for c in CLASSES:
        q = P[c]; f = cur[c]; thr = np.maximum(local_thresh(f, fps, q['k']), q['floor'] * np.percentile(f, 99.5)); pk[c] = pick_peaks(f, thr, fps, q['gap'])
    r = P.get('r', 0.0); out = {}; w = 3
    for c in CLASSES:
        keep = []
        for i in pk[c]:
            if r > 0:
                oth = max(norm[o][max(0, i - w):i + w + 1].max() for o in CLASSES if o != c)
                if norm[c][i] < r * oth: continue
            keep.append(i)
        keep = np.array(keep, int); q = P[c]
        t = (keep * hop + q['n'] / 2) / sr - q['lat_ms'] / 1000.0
        out[c] = [(float(ti), float(cur[c][i] / (np.percentile(cur[c], 99.5) + 1e-9))) for ti, i in zip(t, keep)]
    return out

def detect_drums(x, sr, params=None, return_curves=False):
    P = params or DEFAULT; cur = curves(x, sr, P); out = peaks_from_curves(cur, sr, P)
    return (out, cur) if return_curves else out
