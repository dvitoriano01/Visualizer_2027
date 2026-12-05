"""ENVELOPE DO BAIXO a partir da MIX ESTEREO (frente B3, EXPERIMENT 2026-12-05). So DSP (sem stems, sem separacao por modelo).
Receita (escolhida por medicao contra o stem Bass nas 6 faixas; ver docs/sessions/2026-12-05_HANDOFF_frente_B3_baixo.md):
mid (L+R)/2 a 12 kHz, STFT 2048 (hop 10 ms) so ate 600 Hz -> mascara de CENTRO por coerencia L/R (vocal.center_mask, p=4: o baixo fica no centro,
panoramas/pads laterais caem) -> HPSS (mediana) com kernel temporal LONGO (61 quadros = 0,6 s, so notas sustentadas; o corpo curto do kick e
tratado como percussivo) -> RMS 30-250 Hz. Sem coeficientes aprendidos."""
import numpy as np

SR_B, NFFT, FMAX = 12000, 2048, 600.0

def _stft_lr(x_lr, sr, fe=None):
    import lab_env, librosa  # noqa: F401
    x = np.asarray(x_lr, np.float32)
    if x.ndim == 1: x = np.vstack([x, x])
    if x.shape[0] != 2 and x.shape[-1] == 2: x = x.T
    y = fe.xs(SR_B) if fe is not None else (librosa.resample(x, orig_sr=sr, target_sr=SR_B) if sr != SR_B else x)   # FE2: resample do FrontEnd
    return librosa, [librosa.stft(c, n_fft=NFFT, hop_length=SR_B // 100, center=True) for c in y]

def bass_activity(x_lr, sr, fps=100, center_p=4.0, kernel=(61, 31), fe=None):
    """x_lr: n x 2 ou 2 x n (ou mono). Retorna dict: env (0..1 a 'fps', RMS 30-250 Hz da parte harmonica-sustentada do CENTRO; normalizado pelo
    percentil 99,5 da faixa) e conf (0..1, fps: fracao tonal/sustentada da energia do baixo, suavizada 0,5 s; baixa = baixo percussivo/curto)."""
    from .vocal import center_mask
    librosa, (SL, SRr) = _stft_lr(x_lr, sr, fe); f = np.fft.rfftfreq(NFFT, 1.0 / SR_B); sel = f <= FMAX; f = f[sel]
    SL, SRr = SL[sel], SRr[sel]; A = np.abs((SL + SRr) / 2) * center_mask(SL, SRr, center_p)
    from .frontend import hpss as _hpss; Hh, Pp = _hpss(A, kernel_size=kernel, margin=1.0); m = (f >= 30) & (f < 250)
    eh = np.sqrt((Hh[m] ** 2).sum(0)); ep = np.sqrt((Pp[m] ** 2).sum(0)); n100 = len(eh)
    env = np.clip(eh / (np.percentile(eh, 99.5) + 1e-12), 0, 1); k = 50
    conf = np.clip(np.convolve(eh ** 2, np.ones(k) / k, 'same') / (np.convolve(eh ** 2 + ep ** 2, np.ones(k) / k, 'same') + 1e-12), 0, 1)
    if fps != 100:
        t = np.arange(int(round(n100 * fps / 100.0))) / float(fps); g = np.arange(n100) / 100.0; env, conf = np.interp(t, g, env), np.interp(t, g, conf)
    return dict(env=env, conf=conf)
