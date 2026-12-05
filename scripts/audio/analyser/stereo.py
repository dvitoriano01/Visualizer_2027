"""Panorama estereo POR INSTRUMENTO a partir da mix L/R (frente L1, EXPERIMENT 2026-12-05). So DSP (HPSS por banda + pan ponderado por energia).
API:
  pan_curves(x_lr, sr, fps=10, variant='base') -> dict canal -> dict(pan, width, energy, conf, valid) (arrays por quadro a `fps`)
      pan   em [-1,1] (-1 = esquerda), NaN onde nao ha energia do canal;  width em [0,1] (0 = mono/correlato, 1 = decorrelato), NaN idem
      energy = energia do canal por quadro (suavizada); conf = energia/p95 em [0,1]; valid = bool (energia > LIMIAR * p95)
  static_summary(curves) -> dict canal -> dict(pan, width, activity)  (pan/width medios ponderados por energia)
  band_curves(x_lr, sr, bands, fps) -> mesma coisa so por filtro de banda (sem HPSS): usada p/ o GABARITO nos stems.
Pan por bin: (|R|^2-|L|^2)/(|L|^2+|R|^2); media ponderada = (sum eR - sum eL)/(sum eR + sum eL).
Largura: 1 - max(coerencia, 0), coerencia = sum w Re(L R*) / sqrt(sum w|L|^2 * sum w|R|^2) (independe do pan)."""
import numpy as np, librosa

NF, HOP = 2048, 512
# canal -> lista de (lo, hi, 'h'|'p', peso)
CHANNELS = dict(
    kick=[(30, 150, 'p', 1.0)],
    snare=[(150, 2000, 'p', 1.0), (2000, 5000, 'p', 1.0)],
    hat=[(6000, 10500, 'p', 1.0)],
    bass=[(30, 250, 'h', 1.0)],
    vocal=[(300, 3400, 'h', 1.0)],
    lead=[(300, 4000, 'h', 1.0)],
)
VALID_FRAC = 0.05   # quadro valido se energia > 5% do p95 do canal
SMOOTH = 3          # quadros (a `fps`) de soma de energias antes da razao

def _odd(n): n = int(max(3, n)); return n if n % 2 else n + 1

def _stft2(x_lr):
    x = np.asarray(x_lr, dtype=np.float32)
    if x.ndim == 1: x = np.vstack([x, x])
    return librosa.stft(x[0], n_fft=NF, hop_length=HOP), librosa.stft(x[1], n_fft=NF, hop_length=HOP)

def _hp_mask(mag, f, lo, hi, kind):
    """mascara suave H ou P em [lo,hi) usando HPSS sobre a banda alargada (contexto)."""
    sel = (f >= lo / 1.5) & (f < hi * 1.5); idx = np.where(sel)[0]
    sl = mag[idx]
    kf = _odd(min(31, max(3, (np.sum((f >= lo) & (f < hi))) // 2)))
    from .frontend import hpss as _hpss; H, P = _hpss(sl, kernel_size=(31, kf), margin=2.0)   # (harm=tempo, perc=freq); FE2: mediana rapida, identico
    a = (H if kind == 'h' else P) ** 2; b = (P if kind == 'h' else H) ** 2
    m = a / (a + b + 1e-12)
    out = np.zeros_like(mag); out[idx] = m
    band = (f >= lo) & (f < hi); out[~band] = 0
    return out

def _coh_weight(SL, SR, k=5):
    """coerencia inter-canal suavizada no tempo (k quadros), 0..1."""
    ker = np.ones(k) / k
    def sm(z): return np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 1, z)
    c = np.abs(sm(SL * np.conj(SR))) / (np.sqrt(sm(np.abs(SL) ** 2) * sm(np.abs(SR) ** 2)) + 1e-12)
    return np.clip(c, 0, 1) ** 2

def _accumulate(SL, SR, W, sr, fps):
    """W: pesos (bins x quadros). Retorna eL, eR, xLR, e por quadro a `fps`, ja somados em SMOOTH quadros."""
    aL, aR = np.abs(SL) ** 2, np.abs(SR) ** 2
    t = (np.arange(SL.shape[1]) * HOP / sr * fps).astype(int); nb = t.max() + 1
    def agg(z):
        v = np.bincount(t, weights=(z * W).sum(0), minlength=nb)
        return np.convolve(v, np.ones(SMOOTH), 'same')
    return agg(aL), agg(aR), agg(np.real(SL * np.conj(SR)))

def _finish(eL, eR, x, fps):
    e = eL + eR; p95 = np.percentile(e, 95) + 1e-20
    valid = e > VALID_FRAC * p95
    pan = np.where(valid, (eR - eL) / (e + 1e-20), np.nan)
    coh = np.where(valid, x / (np.sqrt(eL * eR) + 1e-20), np.nan)
    width = np.where(valid, 1 - np.clip(coh, 0, 1), np.nan)
    return dict(pan=pan, width=width, energy=e, conf=np.clip(e / p95, 0, 1), valid=valid)

def pan_curves(x_lr, sr, fps=10, variant='coh', channels=None, fe=None):
    """x_lr: array (2, n) (ou mono -> pan 0). variant: 'base' | 'thr' (descarta bins fracos) | 'coh' (pondera por coerencia L/R)."""
    SL, SR = (fe.stft('L', sr, NF, HOP), fe.stft('R', sr, NF, HOP)) if fe is not None else _stft2(x_lr); f = librosa.fft_frequencies(sr=sr, n_fft=NF)   # FE2: STFT do FrontEnd
    mid = np.abs(SL + SR) / 2
    extra = None
    if variant == 'coh': extra = _coh_weight(SL, SR)
    elif variant == 'thr':
        extra = (mid > 10 ** (-35 / 20) * mid.max(0, keepdims=True)).astype(np.float32)
    out = {}
    for ch, bands in (channels or CHANNELS).items():
        W = np.zeros(SL.shape, np.float32)
        for lo, hi, kind, w in bands: W += w * _hp_mask(mid, f, lo, min(hi, sr / 2 - 1), kind)
        if ch == 'lead':   # menos o centro (vocal/baixo no centro): peso (1 - balanco)^2
            bal = 2 * np.abs(SL) * np.abs(SR) / (np.abs(SL) ** 2 + np.abs(SR) ** 2 + 1e-12)
            W *= (1 - bal ** 4)
        if extra is not None: W *= extra
        out[ch] = _finish(*_accumulate(SL, SR, W, sr, fps), fps)
    return out

def band_curves(x_lr, sr, bands, fps=10):
    """GABARITO / medicao sem HPSS: so filtro de banda (lista [(lo,hi)]). Para stems."""
    SL, SR = _stft2(x_lr); f = librosa.fft_frequencies(sr=sr, n_fft=NF)
    W = np.zeros(SL.shape, np.float32)
    for lo, hi in bands: W[(f >= lo) & (f < min(hi, sr / 2 - 1))] = 1
    return _finish(*_accumulate(SL, SR, W, sr, fps), fps)

def static_summary(curves):
    r = {}
    for ch, c in curves.items():
        v = c['valid']; e = c['energy']
        if not v.any() or e[v].sum() <= 0: r[ch] = dict(pan=None, width=None, activity=0.0); continue
        r[ch] = dict(pan=round(float(np.nansum(c['pan'][v] * e[v]) / e[v].sum()), 3), width=round(float(np.nansum(c['width'][v] * e[v]) / e[v].sum()), 3), activity=round(float(v.mean()), 3))
    return r
