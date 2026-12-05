"""Exportador completo (frente B): music.analyse_v02 + curvas contínuas (energia, 6 bandas, envelopes por instrumento) a 100 qps. EXPERIMENT 2026-12-05.
Só LÊ onsets.curves; não altera pipeline/music. Uso: export_full(x, sr, params, source) -> dict do contrato v0.2 (docs/DATA_ENGINE_CONTRATO.md)."""
import numpy as np
from . import music, onsets

FPS = 100
BANDS = dict(sub=(20, 60), bass=(60, 250), low_mid=(250, 500), mid=(500, 2000), high_mid=(2000, 6000), high=(6000, 16000))
SHIFT = dict(kick=0.0, snare=0.0, hat=0.0)  # ajuste residual (s) medido contra stems (B2)
NEW = ['energy'] + list(BANDS) + ['kick_env', 'snare_env', 'hat_env', 'bass_env', 'lead_env']

def _norm(v, n):
    """Ajusta ao comprimento n, normaliza pelo percentil 99,5 da faixa, trunca em 1, 3 casas."""
    v = np.asarray(v, float)
    v = np.pad(v, (0, max(0, n - len(v))), mode='edge')[:n] if len(v) else np.zeros(n)
    s = np.percentile(v, 99.5) + 1e-12
    return [round(float(a), 3) for a in np.clip(v / s, 0, 1)]

def _spec(x, sr, n=2048):
    import librosa
    hop = int(round(sr / FPS)); S = np.abs(librosa.stft(x, n_fft=n, hop_length=hop, center=True)); return S, np.fft.rfftfreq(n, 1.0 / sr)

def _band(P, f, lo, hi):
    m = (f >= lo) & (f < hi); return np.sqrt((P[m] ** 2).sum(0))

def _resample_max(v, hop, sr, n, off=0.0):
    """Curva de onset (passo hop) -> FPS qps por maximo em cada janela (preserva picos). off = deslocamento em s do quadro i (t=i*hop/sr+off), igual ao dos eventos (onsets.to_events: +n/2 -lat_ms). B2 2026-12-05: sem off a curva ficava 1-3 quadros adiantada."""
    t = np.arange(len(v)) * hop / sr + off; idx = np.clip(np.round(t * FPS).astype(int), 0, n - 1)
    out = np.zeros(n); np.maximum.at(out, idx, np.maximum(v, 0)); return out

def export_full(x, sr, params, source=None):
    import librosa
    J = music.analyse_v02(x, sr, params, source)
    dur = len(x) / sr; n = int(round(dur * FPS)); cv = J['curves']; cv['fps'] = FPS
    S, f = _spec(x, sr)
    # energia total e bandas (RMS espectral por quadro)
    cv['energy'] = _norm(np.sqrt((S ** 2).sum(0)), n)
    for k, (lo, hi) in BANDS.items(): cv[k] = _norm(_band(S, f, lo, hi), n)
    # envelopes por instrumento de bateria (curvas de onset, so leitura)
    oc = onsets.curves(x, sr, params)
    for c in ('kick', 'snare', 'hat'): cv[c + '_env'] = _norm(_resample_max(oc[c], params["hop"], sr, n, (params[c]["n"] / 2) / sr - params[c].get("lat_ms", 0) / 1000.0 + SHIFT[c]), n)
    # baixo e leads: parte harmonica (HPSS por mediana) do espectro
    H, _ = librosa.decompose.hpss(S, kernel_size=31, margin=1.0)
    cv['bass_env'] = _norm(_band(H, f, 30, 250), n); cv['lead_env'] = _norm(_band(H, f, 300, 4000), n)
    meta = J['meta']; st = meta['status']
    for k in NEW: st[k] = 'experimental'
    meta['analyser_version'] = '0.2-export'
    meta['curves_norm'] = dict(strategy='percentil 99,5 da propria faixa, truncado em 1', fps=FPS, decimals=3,
        energy='RMS espectral total (STFT 2048, hop %d)' % int(round(sr / FPS)), bands_hz={k: list(v) for k, v in BANDS.items()},
        onset_envs='curva superflux de onsets.curves reduzida a 100 qps por maximo (kick/snare/hat)',
        bass_env='HPSS (mediana, kernel 31) harmonico, RMS 30-250 Hz', lead_env='HPSS harmonico, RMS 300-4000 Hz', length='round(duracao*fps)')
    return J
