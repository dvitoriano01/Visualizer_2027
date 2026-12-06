# GT2 (2026-12-06) - VERDADE por parte ISOLADA de um construction kit (sinal limpo, sem mistura). EXPERIMENT.
# onsets_clean: inicio fisico de cada golpe numa parte de UM instrumento (kick/clap/snare/hat): salto de energia >= 9 dB em 12 ms
#   acima de (pico - 40 dB), vao 45 ms; o tempo e a 1a amostra (ate 15 ms antes do salto) com |x| >= 10% do pico dos 30 ms seguintes
#   (mesma convencao do GT1: inicio fisico do evento). Nao e heuristica sobre a MIX: e a parte isolada do proprio produtor.
# activity: envelope RMS (100 qps) da parte isolada = curva de atividade exata daquela parte.
import numpy as np

def _frames_db(x, sr, hop_s=0.0015, win_s=0.010):
    h = max(1, int(sr * hop_s)); w = max(h, int(sr * win_s)); n = 1 + max(0, (len(x) - w) // h)
    idx = np.arange(n)[:, None] * h + np.arange(w)[None, :]
    e = np.abs(x[idx]).max(1) ** 2          # envelope de PICO (nao oscila com o grave de 40-60 Hz como a energia em janela curta)
    return 10 * np.log10(e + 1e-12), h

def onsets_clean(x, sr, jump_db=9.0, floor_db=40.0, gap_s=0.045, look_s=0.025):
    x = np.asarray(x, np.float32)
    if x.ndim == 2: x = x.mean(1)
    if len(x) < sr * 0.01: return []
    pad = int(0.05 * sr); x = np.r_[np.zeros(pad, np.float32), x]   # silencio antes: golpe na amostra 0 tambem conta como salto
    d, h = _frames_db(x, sr); top = d.max(); L = max(1, int(look_s / (h / sr)))
    low = np.array([d[max(0, i - L):i + 1].min() for i in range(len(d))])
    rise = d - low; cand = np.where((rise >= jump_db) & (d >= top - floor_db))[0]
    out = []; last = -1e9; G = int(gap_s * sr / h)
    i = 0
    while i < len(cand):
        k = cand[i]
        if k - last < G: i += 1; continue
        # pico do salto: primeiro maximo local de d a partir de k (ate 20 ms)
        seg = d[k:k + max(2, int(0.02 * sr / h))]; kp = k + int(np.argmax(seg))
        s1 = kp * h; s0 = max(0, s1 - int(0.015 * sr)); pk = np.abs(x[s1:s1 + int(0.03 * sr)]).max() if s1 < len(x) else 0
        a = np.where(np.abs(x[s0:s1 + int(0.004 * sr)]) >= 0.1 * pk)[0]
        t = (s0 + a[0]) / sr if len(a) else s1 / sr
        t -= pad / sr
        if not out or t - out[-1] >= gap_s: out.append(round(float(max(t, 0.0)), 5))
        last = kp; i += 1
    return out

def centroid(x, sr):
    x = np.asarray(x, np.float32)
    if x.ndim == 2: x = x.mean(1)
    S = np.abs(np.fft.rfft(x[:min(len(x), sr * 8)] * 1.0)); f = np.fft.rfftfreq(min(len(x), sr * 8), 1 / sr)
    return float((S * f).sum() / max(S.sum(), 1e-12))

def peak_amp(x, sr, t, win_s=0.03):
    s = int(t * sr); return float(np.abs(x[s:s + int(win_s * sr)]).max()) if s < len(x) else 0.0

def activity(x, sr, fps=100, win_s=0.046):
    x = np.asarray(x, np.float32)
    if x.ndim == 2: x = x.mean(1)
    h = int(round(sr / fps)); w = int(win_s * sr); n = int(np.ceil(len(x) / h))
    xp = np.pad(x, (w // 2, w))
    c = np.cumsum(np.r_[0, xp.astype(np.float64) ** 2]); i = np.arange(n) * h
    return np.sqrt(np.maximum(c[i + w] - c[i], 0) / w).astype(np.float32)

def midi_wav_lag(notes, x, sr, max_s=0.08):
    """Atraso (s) da parte em WAV relativo ao MIDI: maximo da correlacao do trem de notas com o fluxo de energia da parte."""
    a = activity(x, sr, fps=1000, win_s=0.01); fl = np.maximum(np.diff(np.log(a + 1e-5), prepend=np.log(a[0] + 1e-5)), 0)
    imp = np.zeros_like(fl)
    for n in notes:
        i = int(round(n[0] * 1000))
        if 0 <= i < len(imp): imp[i] += 1
    best = (0, -1)
    for L in range(-int(max_s * 1000), int(max_s * 1000) + 1):
        v = float((imp[max(0, -L):len(imp) - max(0, L)] * fl[max(0, L):len(fl) - max(0, -L)]).sum()) if True else 0
        if v > best[1]: best = (L, v)
    return best[0] / 1000.0
