"""BPM (comb de autocorrelacao com prior) e batidas (programacao dinamica estilo Ellis). Versao em pacote de tempo_test.py/beat_track.py."""
import numpy as np
from .dsp import stft_mag, log_mag, superflux

AN_HOP = 441   # 100 quadros/s
BEAT_OFFSET_S = 0.030   # batidas da DP marcam o inicio da janela; +30 ms (mediana no treino sintetico, +-3 ms) alinha ao centro de janela / ataque

def onset_envs(x, sr):
    """(env_pulso, env_geral) a 100 qps. env_pulso = fluxo kick+snare (usado no BPM); env_geral = fluxo log de banda larga (usado na DP)."""
    S, fr = stft_mag(x, sr, 2048, AN_HOP); L = log_mag(S, g=30.0, ref=1.0) if False else np.log1p(30 * S)
    fl = lambda lo, hi: np.maximum(np.diff(L[:, (fr >= lo) & (fr < hi)].sum(1), prepend=0), 0)
    pulse = fl(30, 120) + fl(1500, 6000)
    m = (fr >= 30) & (fr < 8000); d = np.maximum(np.diff(L[:, m], axis=0, prepend=L[:1, m]), 0).sum(1)
    d = np.maximum(d - np.convolve(d, np.ones(51) / 51, mode='same'), 0); return pulse, d / (d.std() + 1e-9)

def est_bpm(pulse, lo=70, hi=180, step=0.25):
    f = pulse - pulse.mean(); n = len(f); ac = np.correlate(f, f, 'full')[n - 1:]; ac = ac / (ac[0] + 1e-9)
    def A(lag):
        i = int(lag); return ac[i] * (1 - (lag - i)) + ac[i + 1] * (lag - i) if i + 1 < n else 0.0
    best = (-1, 0)
    for bpm in np.arange(lo, hi, step):
        L = 6000 / bpm; s = sum(A(m * L) / m ** .5 for m in (1, 2, 3, 4)) * np.exp(-.5 * (np.log2(bpm / 120) / 0.9) ** 2)
        if s > best[0]: best = (s, bpm)
    return float(best[1])

def dp_beats(o, bpm, tight=100.0):
    T = 6000.0 / bpm; n = len(o); C = o.copy(); P = -np.ones(n, int)
    lag = np.arange(int(round(T * .5)), int(round(T * 2)) + 1); pen = -tight * np.log(lag / T) ** 2
    for t in range(n):
        idx = t - lag; ok = idx >= 0
        if ok.any():
            s = C[idx[ok]] + pen[ok]; j = np.argmax(s); C[t] = o[t] + s[j]; P[t] = idx[ok][j]
    t = int(np.argmax(C[-int(T * 2):]) + n - int(T * 2)); b = [t]
    while P[b[-1]] >= 0: b.append(P[b[-1]])
    return np.array(b[::-1]) / 100.0

_MEMO = dict(x=None, sr=None, r=None)   # FE1: memo de 1 entrada por identidade do array (guarda a referencia -> id nao e reutilizado)

def clear_memo(): _MEMO.update(x=None, sr=None, r=None)

def track(x, sr):
    """Memoizado por identidade de x (mesmo objeto + mesmo sr): export_full chama 3x com o mesmo array. Devolve copia."""
    if _MEMO["x"] is not x or _MEMO["sr"] != sr: _MEMO.update(x=x, sr=sr, r=_track(x, sr))
    r = _MEMO["r"]; return dict(r, beats=r["beats"].copy())

def _track(x, sr):
    """-> dict(bpm_comb, beats (s), bpm_dp). Os tempos de batida seguem a convencao de centro de janela (2048): soma n/2/sr."""
    pulse, env = onset_envs(x, sr); g = est_bpm(pulse); b = dp_beats(env, g); bpm = 60.0 / np.polyfit(np.arange(len(b)), b, 1)[0]
    return dict(bpm_comb=g, bpm=float(bpm), beats=b + BEAT_OFFSET_S)
