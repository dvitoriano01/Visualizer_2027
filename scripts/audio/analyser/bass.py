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

def bass_activity(x_lr, sr, fps=100, center_p=4.0, kernel=(61, 31), fe=None, kick_times=None, kick_sub=None):
    """x_lr: n x 2 ou 2 x n (ou mono). Retorna dict: env (0..1 a 'fps', RMS 30-250 Hz da parte harmonica-sustentada do CENTRO; normalizado pelo
    percentil 99,5 da faixa) e conf (0..1, fps: fracao tonal/sustentada da energia do baixo, suavizada 0,5 s; baixa = baixo percussivo/curto)."""
    from .vocal import center_mask
    librosa, (SL, SRr) = _stft_lr(x_lr, sr, fe); f = np.fft.rfftfreq(NFFT, 1.0 / SR_B); sel = f <= FMAX; f = f[sel]
    SL, SRr = SL[sel], SRr[sel]; A = np.abs((SL + SRr) / 2) * center_mask(SL, SRr, center_p)
    kfr = None
    if kick_times is not None and kick_sub is not None:   # BAIXO2: desconta o modelo do kick travado nos eventos (padrao None = saida antiga bit a bit)
        A, kfr = kick_subtract(A, f, kick_times, **kick_sub)
    from .frontend import hpss as _hpss; Hh, Pp = _hpss(A, kernel_size=kernel, margin=1.0); m = (f >= 30) & (f < 250)
    eh = np.sqrt((Hh[m] ** 2).sum(0)); ep = np.sqrt((Pp[m] ** 2).sum(0)); n100 = len(eh)
    env = np.clip(eh / (np.percentile(eh, 99.5) + 1e-12), 0, 1); k = 50
    conf = np.clip(np.convolve(eh ** 2, np.ones(k) / k, 'same') / (np.convolve(eh ** 2 + ep ** 2, np.ones(k) / k, 'same') + 1e-12), 0, 1)
    if kfr is not None and (kick_sub or {}).get('conf', True):   # incerteza: fracao da energia 30-250 Hz explicada pelo kick (suavizada 0,5 s) reduz a conf
        conf = np.clip(conf * (1 - np.convolve(kfr, np.ones(k) / k, 'same')), 0, 1)
    if fps != 100:
        t = np.arange(int(round(n100 * fps / 100.0))) / float(fps); g = np.arange(n100) / 100.0; env, conf = np.interp(t, g, env), np.interp(t, g, conf)
    return dict(env=env, conf=conf)

def kick_subtract(A, f, kick_times, q=0.25, L_s=0.8, pre=2, mode='abs', alpha=1.0, beta=0.05, fmax=250.0, conf=True, min_kicks=8, cons=0.0, mono=0.0, ref=0.0, ref_lag=0.15):
    """BAIXO2 (EXPERIMENT 2026-12-05): modelo do kick TRAVADO nos eventos detectados (onsets.detect_drums), por bin e por atraso.
    A: modulo (bins x quadros a 100 qps) do centro; f: frequencias dos bins; kick_times: s (lista de t ou de (t, forca)).
    Molde T(f, l) = percentil q (baixo) da potencia em t_k + l sobre todos os kicks (l = -pre .. L_s; cada janela cortada no kick seguinte):
    o que se repete em TODO kick (corpo/cauda/808) entra no molde; o baixo, que muda de nota e liga/desliga, fica acima do percentil.
    mode 'flat' subtrai so a parte do molde que VARIA com o atraso (T - min_l T): preserva baixo sustentado de nota fixa (pedal).
    Potencia limpa = max(P - alpha*T, beta*P) so nos bins <= fmax. Retorna (A_limpo, fracao removida 30-250 Hz por quadro).
    cons>0 (BAIXO3): multiplica o molde por (T_q/T_mediana)^cons por (bin, atraso). Padrao 0 = identico ao BAIXO2.
    Eventos: use os do detector SEM o portao rise_db/dec_veto do tuned7 (ele descarta 808 longos; ver handoff BAIXO2)."""
    kt = np.asarray([k[0] if isinstance(k, (tuple, list)) else k for k in kick_times], float)
    n = A.shape[1]; kf = np.unique(np.round(kt * 100).astype(int)); kf = kf[(kf >= 0) & (kf < n)]
    if len(kf) < min_kicks: return A, np.zeros(n)
    sb = f <= fmax; P = A[sb] ** 2; L = int(round(L_s * 100)); lags = np.arange(-pre, L); nxt = np.r_[kf[1:], n + L + pre]
    M = np.full((len(kf), P.shape[0], len(lags)), np.nan, np.float32)
    for i, (t0, t1) in enumerate(zip(kf, nxt)):
        ok = (t0 + lags >= 0) & (t0 + lags < min(n, t1 - pre)); M[i][:, ok] = P[:, t0 + lags[ok]]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); T = np.nanpercentile(M, q * 100, axis=0)
        Tm = np.nanpercentile(M, 50, axis=0) if cons > 0 else None
    T = np.nan_to_num(T)
    if cons > 0: T = T * np.clip(T / (np.nan_to_num(Tm) + 1e-12), 0, 1) ** cons   # BAIXO3: peso de consistencia (T_q/mediana): trechos do molde que so aparecem em parte dos kicks (baixo absorvido) pesam menos
    if ref > 0:   # BAIXO3: nos atrasos longos so conta o que excede o nivel TIPICO da faixa (mediana temporal do bin): molde absorvido de baixo ~ mediana vira 0, cauda de kick/808 (acima da mediana) fica
        j = pre + int(round(ref_lag * 100)); T[:, j:] = np.maximum(T[:, j:] - ref * np.median(P, axis=1, keepdims=True), 0)
    if mono > 0:   # BAIXO3: molde so decai (minimo corrente por bin a partir do atraso 0): nota de baixo que entra depois do kick nao vira molde
        i0 = pre + np.argmax(T[:, pre:pre + 10], axis=1)   # a partir do pico do corpo (ate 0,1 s), por bin
        for b in range(T.shape[0]): T[b, i0[b]:] = np.minimum.accumulate(T[b, i0[b]:])
    if mode == 'flat': T = np.maximum(T - T.min(1, keepdims=True), 0)
    R = np.zeros_like(P)
    for t0, t1 in zip(kf, nxt):
        ok = (t0 + lags >= 0) & (t0 + lags < min(n, t1 - pre)); idx = t0 + lags[ok]; R[:, idx] = np.maximum(R[:, idx], T[:, ok])
    Pc = np.maximum(P - alpha * R, beta * P); B = A.copy(); B[sb] = np.sqrt(Pc)
    m = (f[sb] >= 30) & (f[sb] < 250); fr = np.clip((P[m] - Pc[m]).sum(0) / (P[m].sum(0) + 1e-12), 0, 1)
    return B, fr

