import numpy as np

def stft_mag(x, sr, n, hop, chunk=1500):
    """Magnitude |STFT| em blocos (memoria limitada). Quadro k cobre amostras [k*hop, k*hop+n). Retorna (S[frames,bins], freqs)."""
    win = np.hanning(n + 1)[:-1].astype(np.float32); nfr = 1 + (len(x) - n) // hop
    S = np.empty((nfr, n // 2 + 1), np.float32)
    for a in range(0, nfr, chunk):
        b = min(nfr, a + chunk)
        idx = (np.arange(a, b)[:, None] * hop + np.arange(n)[None, :])
        S[a:b] = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    return S, np.fft.rfftfreq(n, 1.0 / sr)

def log_mag(S, ref=None, g=100.0):
    ref = ref if ref is not None else np.percentile(S, 99.9) + 1e-9
    return np.log1p(g * S / ref)

def superflux(L, freqs, lo, hi, lag=2, maxw=1):
    """Fluxo positivo de Bock (SuperFlux): compara cada quadro com o MAXIMO local (em frequencia) do quadro 'lag' antes -> suprime vibrato/sustentados."""
    m = (freqs >= lo) & (freqs < hi); B = L[:, m]
    if maxw > 0:
        P = B.copy()
        for s in range(1, maxw + 1): P[:, s:] = np.maximum(P[:, s:], B[:, :-s]); P[:, :-s] = np.maximum(P[:, :-s], B[:, s:])
    else: P = B
    ref = np.vstack([np.repeat(P[:1], lag, 0), P[:-lag]]) if lag > 0 else P
    return np.maximum(B - ref, 0).sum(axis=1)

def local_thresh(f, fps, k=3.0, win_s=1.0):
    """Limiar adaptativo: mediana + k*MAD em janela deslizante (centrada)."""
    W = max(3, int(win_s * fps) | 1); pad = W // 2; fp = np.pad(f, (pad, pad), mode='edge')
    from numpy.lib.stride_tricks import sliding_window_view as sw
    win = sw(fp, W); med = np.median(win, axis=1); mad = np.median(np.abs(win - med[:, None]), axis=1) + 1e-9
    return med + k * 1.4826 * mad

def pick_peaks(f, thr, fps, min_gap_s=0.05, neigh=2):
    """Maximos locais acima do limiar, com distancia minima (gulosa por altura). Retorna indices ordenados."""
    n = len(f); c = np.ones(n, bool)
    for s in range(1, neigh + 1): c[s:] &= f[s:] >= f[:-s]; c[:-s] &= f[:-s] > f[s:]
    cand = np.where(c & (f > thr))[0]; order = cand[np.argsort(-f[cand])]; keep = []; gap = max(1, int(round(min_gap_s * fps)))
    taken = np.zeros(n, bool)
    for i in order:
        if not taken[max(0, i - gap + 1):i + gap].any(): keep.append(i); taken[i] = True
    return np.array(sorted(keep), int)
