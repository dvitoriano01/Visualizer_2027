import numpy as np
from .dsp import stft_mag, log_mag, superflux, local_thresh, pick_peaks

DEFAULT = {
    'hop': 220,
    # competicao assimetrica: rmat[c][o] = quanto o escore normalizado de c precisa superar o de o (na vizinhanca de +-3 quadros)
    # para c ser mantido. 0 = sem restricao. Vazamento do kick nos medios/agudos e o principal falso positivo de snare/hat.
    'rmat': {'kick': {'snare': 0.5, 'hat': 0.5}, 'snare': {'kick': 0.5, 'hat': 0.5}, 'hat': {'kick': 0.5, 'snare': 0.5}},
    'kick':  dict(n=2048, lo=35,   hi=120,   lag=2, maxw=0, k=2.0, floor=0.5, gap=.06, lat_ms=0.0),
    'snare': dict(n=1024, lo=1500, hi=5500,  lag=2, maxw=1, k=8.0, floor=0.5, gap=.07, lat_ms=0.0),   # bandas largas (media geometrica): testadas, piores
    'hat':   dict(n=512,  lo=8000, hi=16000, lag=2, maxw=1, k=2.0, floor=0.3, gap=.03, lat_ms=0.0),
}
CLASSES = ('kick', 'snare', 'hat')

def curves(x, sr, P):
    """Curvas de onset (superflux) por classe, no passo hop."""
    out = {}
    for c in CLASSES:
        q = P[c]; S, fr = stft_mag(x, sr, q['n'], P['hop']); L = log_mag(S)
        if q.get('bands'):
            fl = [superflux(L, fr, lo, hi, q['lag'], q['maxw']) for lo, hi in q['bands']]
            fl = [np.clip(f / (np.percentile(f, 99.5) + 1e-9), 1e-3, None) for f in fl]; out[c] = np.exp(np.mean(np.log(fl), axis=0))
        else: out[c] = superflux(L, fr, q['lo'], q['hi'], q['lag'], q['maxw'])
    return out

def candidates(cur, sr, P):
    """Picos por classe (indices) e curvas normalizadas. Independente da competicao -> permite varrer rmat sem recalcular."""
    fps = sr / P['hop']; norm = {c: cur[c] / (np.percentile(cur[c], 99.5) + 1e-9) for c in CLASSES}; pk = {}
    for c in CLASSES:
        q = P[c]; f = cur[c]; thr = np.maximum(local_thresh(f, fps, q['k']), q['floor'] * np.percentile(f, 99.5)); pk[c] = pick_peaks(f, thr, fps, q['gap'])
    return pk, norm

def compete(pk, norm, rmat, w=3):
    out = {}
    for c in CLASSES:
        keep = []
        for i in pk[c]:
            ok = True
            for o, r in (rmat.get(c) or {}).items():
                seg = norm[o][max(0, i - w):i + w + 1]   # guarda (2026-12-05): curvas de classes com comprimentos diferentes quebravam no fim do audio (Hey Ya)
                if r > 0 and len(seg) and norm[c][i] < r * seg.max(): ok = False; break
            if ok: keep.append(i)
        out[c] = np.array(keep, int)
    return out

def to_events(idx, cur, sr, P):
    hop = P['hop']; out = {}
    for c in CLASSES:
        q = P[c]; t = (idx[c] * hop + q['n'] / 2) / sr - q['lat_ms'] / 1000.0; sc = np.percentile(cur[c], 99.5) + 1e-9
        out[c] = [(float(ti), float(min(1.0, cur[c][i] / sc))) for ti, i in zip(t, idx[c])]
    return out

def peaks_from_curves(cur, sr, P):
    pk, norm = candidates(cur, sr, P); return to_events(compete(pk, norm, P.get('rmat', {})), cur, sr, P)

def detect_drums(x, sr, params=None, return_curves=False):
    P = params or DEFAULT; cur = curves(x, sr, P); out = peaks_from_curves(cur, sr, P)
    return (out, cur) if return_curves else out
