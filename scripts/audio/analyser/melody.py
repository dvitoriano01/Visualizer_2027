# MEL1 (EXPERIMENT 2026-12-05): melodia principal dos leads (classe dominante por quadro) so por DSP, a partir da mix L/R.
# (a) salience harmonica no mid harmonico (100-2000 Hz) + Viterbi de continuidade de altura; (b) chroma CQT + suavizacao + Viterbi entre 12 classes.
import numpy as np, librosa
SR, HOP, NFFT = 22050, 441, 4096          # 50 qps
MIDI0, MIDI1, SUB = 43.0, 83.0, 2          # ~98 Hz .. ~1397 Hz (h1); 2 sub-bins por semitom
P = dict(decay=0.8, nh=6, lam=0.6, jmax=12, comp=0.5, conf_floor=0.0)

def _mid_harm(x_lr):
    y = np.asarray(x_lr, np.float32); y = y.mean(0) if y.ndim == 2 else y
    return librosa.effects.harmonic(y, margin=2.0)

def salience(x_lr, sr=SR, nh=None, decay=None, comp=None):
    """-> (S [nbin x n] salience, midi_grid, qps=50). Soma de harmonicos h=1..nh com peso decay**(h-1) sobre |STFT|**comp do mid harmonico."""
    nh = nh or P['nh']; decay = decay or P['decay']; comp = comp or P['comp']
    y = x_lr if sr == SR else librosa.resample(np.asarray(x_lr), orig_sr=sr, target_sr=SR)
    h = _mid_harm(y); M = np.abs(librosa.stft(h, n_fft=NFFT, hop_length=HOP)) ** comp
    f = librosa.fft_frequencies(sr=SR, n_fft=NFFT); grid = np.arange(MIDI0, MIDI1 + 1e-9, 1.0 / SUB); f0 = librosa.midi_to_hz(grid)
    # remove piso por quadro (whitening simples por mediana em frequencia)
    M = np.maximum(M - np.median(M, 0, keepdims=True), 0)
    S = np.zeros((len(grid), M.shape[1]), np.float32)
    for k in range(1, nh + 1):
        fk = f0 * k; ok = fk < 2000 * 1.0 + 4000 * (k > 1)
        idx = np.clip(np.searchsorted(f, fk) , 1, len(f) - 1); fr = (fk - f[idx - 1]) / (f[idx] - f[idx - 1])
        for j in np.where(ok & (fk < SR / 2 - 100))[0]: S[j] += decay ** (k - 1) * ((1 - fr[j]) * M[idx[j] - 1] + fr[j] * M[idx[j]])
    return S, grid

def viterbi_pitch(S, lam=None, jmax=None):
    """Caminho de altura de custo minimo: emissao = -log salience normalizada, transicao = lam * min(|dj|/SUB, jmax) (semitons)."""
    lam = P['lam'] if lam is None else lam; jmax = P['jmax'] if jmax is None else jmax
    E = S / (S.sum(0, keepdims=True) + 1e-9); E = -np.log(E * S.shape[0] + 1e-3)       # custo baixo onde ha pico relativo
    nb, n = E.shape; j = np.arange(nb); T = lam * np.minimum(np.abs(j[:, None] - j[None, :]) / SUB, jmax)
    cost = np.zeros(nb); bp = np.zeros((n, nb), np.int32); cost = E[:, 0].copy()
    for t in range(1, n):
        tot = cost[None, :] + T; bp[t] = tot.argmin(1); cost = tot.min(1) + E[:, t]
    path = np.zeros(n, int); path[-1] = cost.argmin()
    for t in range(n - 1, 0, -1): path[t - 1] = bp[t, path[t]]
    return path

def fold_chroma(S, grid):
    C = np.zeros((12, S.shape[1]), np.float32); pc = np.round(grid).astype(int) % 12
    for c in range(12): C[c] = S[pc == c].sum(0)
    return C / (C.sum(0, keepdims=True) + 1e-9)

def viterbi_chroma(C, lam=0.5, sm=3):
    """(b) chroma 12 x n -> suavizacao temporal (media sm quadros) + Viterbi entre 12 classes; custo de salto = lam * distancia ciclica (semitons, max 6)."""
    if sm > 1: C = np.array([np.convolve(r, np.ones(sm) / sm, 'same') for r in C])
    C = C / (C.sum(0, keepdims=True) + 1e-9); E = -np.log(C + 1e-3); d = np.abs(np.arange(12)[:, None] - np.arange(12)[None, :]); d = np.minimum(d, 12 - d)
    T = lam * (d > 0) * (1.0 + d / 6.0); n = C.shape[1]; cost = E[:, 0].copy(); bp = np.zeros((n, 12), int)
    for t in range(1, n):
        tot = cost[None, :] + T; bp[t] = tot.argmin(1); cost = tot.min(1) + E[:, t]
    path = np.zeros(n, int); path[-1] = cost.argmin()
    for t in range(n - 1, 0, -1): path[t - 1] = bp[t, path[t]]
    return path

def lead_melody(x_lr, sr, fps=25, _S=None):
    """-> dict(pc int[n] (0=C), conf float[n] 0..1, midi_or_none float[n] (NaN = sem altura estavel)). Metodo (a): salience + Viterbi de altura. NEGATIVO na medicao (acerto 0,49 teste vs 0,58 do chroma CQT base): NAO integrar; usar vocal.lead_activity()['chroma'].argmax."""
    S, grid = _S if _S is not None else salience(x_lr, sr)
    path = viterbi_pitch(S); midi = grid[path]; pk = S[path, np.arange(S.shape[1])]
    conf = pk / (np.percentile(S.max(0), 90) + 1e-9); conf = np.clip(conf, 0, 1)
    n50 = S.shape[1]; dur = n50 / 50.0; n = int(dur * fps); tg = np.arange(n) / fps; ix = np.clip((tg * 50).astype(int), 0, n50 - 1)
    pc = np.round(midi[ix]).astype(int) % 12; cf = conf[ix]; md = np.where(cf > 0.15, midi[ix], np.nan)
    return dict(pc=pc, conf=cf, midi_or_none=md)
