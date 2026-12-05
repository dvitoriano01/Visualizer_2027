"""VOZ e LEADS a partir da MIX ESTEREO (frente V1, EXPERIMENT 2026-12-05). So DSP + Basic Pitch (ONNX, ja instalado, via notes.py);
sem separacao de fontes por modelo e sem stems (stems so no avaliador: scripts/audio/test_vocal*.py).
Etapas: (1) extracao do CENTRO por mascara de coerencia L/R (fase e magnitude por bin) e ressintese; (2) HPSS em dois estagios (Tachibana):
janela longa separa o sustentado-estavel (pads/synths/leads) do resto; janela curta separa a voz (harmonica em escala curta) da bateria;
(3) atributos por quadro (50 qps) e (4) combinacao linear simples aprendida nas 6 faixas com stems (validacao deixa-uma-faixa-fora)."""
import numpy as np

SR_AN, HOP, FPS_AN, NFFT = 22050, 441, 50, 2048        # 50 qps exatos a 22,05 kHz
VB = (300, 3400)                                         # banda vocal (gabarito: RMS do stem Vocals nessa banda)
LB = (300, 4000)                                         # banda de leads (gabarito da frente B: RMS do stem Other/Leads)

def _lr():
    import lab_env, librosa  # noqa: F401
    return librosa

def prep(x_lr, sr):
    """-> estereo 2 x n float32 a 22,05 kHz (mono vira L=R)."""
    librosa = _lr(); x = np.asarray(x_lr, np.float32)
    if x.ndim == 1: x = np.vstack([x, x])
    if x.shape[0] != 2 and x.shape[-1] == 2: x = x.T
    return librosa.resample(x, orig_sr=sr, target_sr=SR_AN) if sr != SR_AN else x

def band_rms(P, f, lo, hi):
    m = (f >= lo) & (f < hi); return np.sqrt((np.abs(P[m]) ** 2).sum(0))

def _fit(v, n):
    v = np.asarray(v, float); return np.r_[v, np.full(max(0, n - len(v)), v[-1] if len(v) else 0.0)][:n]

def _to_grid(v, hop, n, sr=SR_AN):
    """Curva com passo 'hop' (amostras) -> grade de 50 qps por media de POTENCIA na janela de cada quadro."""
    t = np.arange(len(v)) * hop / sr; idx = np.clip(np.round(t * FPS_AN).astype(int), 0, n - 1)
    s = np.zeros(n); c = np.zeros(n); np.add.at(s, idx, np.asarray(v, float) ** 2); np.add.at(c, idx, 1)
    out = np.sqrt(s / np.maximum(c, 1)); e = c == 0
    if e.any(): out[e] = np.interp(np.where(e)[0], np.where(~e)[0], out[~e])
    return out

def center_mask(SL, SRr, p=4.0):
    """Mascara de CENTRO por bin: 2 Re(L R*) / (|L|^2 + |R|^2) (=1 so com L e R iguais em magnitude E fase; <= 0 fora de fase), elevada a p."""
    c = 2 * np.real(SL * np.conj(SRr)) / (np.abs(SL) ** 2 + np.abs(SRr) ** 2 + 1e-12); return np.clip(c, 0, 1) ** p

def two_stage(y, librosa, n1=4096, k1=31, n2=512, h2=128, k2=17, margin=1.0, fmax1=None, fmax2=None):
    """HPSS em dois estagios. Estagio 1 (janela longa n1, hop HOP): H1 = sustentado-estavel. Resto (P1) e ressintetizado e passa pelo estagio 2
    (janela curta n2, hop h2): H2 = voz (harmonica na escala curta, nao estavel na longa), P2 = percussao. Retorna dict de espectros/hops.
    FE2: fmax1/fmax2 (Hz) recortam a mediana de cada estagio (frontend.hpss_crop); acima do recorte as mascaras valem 0 (H1/H2/P2 = 0 e o
    residuo do estagio 1 vira passa-baixa). None = como antes (espectro inteiro)."""
    from .frontend import hpss_crop
    S1 = librosa.stft(y, n_fft=n1, hop_length=HOP); mh, mp = hpss_crop(np.abs(S1), SR_AN, fmax1, kernel_size=k1, margin=margin, mask=True)
    r = librosa.istft(S1 * mp, hop_length=HOP, length=len(y))
    S2 = librosa.stft(r, n_fft=n2, hop_length=h2); mh2, mp2 = hpss_crop(np.abs(S2), SR_AN, fmax2, kernel_size=k2, margin=margin, mask=True)
    return dict(H1=np.abs(S1) * mh, f1=librosa.fft_frequencies(sr=SR_AN, n_fft=n1), H2=np.abs(S2) * mh2, P2=np.abs(S2) * mp2,
                f2=librosa.fft_frequencies(sr=SR_AN, n_fft=n2), h2=h2)

def repet_fg(Mag, f, librosa, hop, width_s=2.0, lo=VB[0], hi=VB[1]):
    """Primeiro plano NAO-repetitivo (REPET-SIM, Rafii & Pardo; versao do exemplo do librosa): o fundo de cada quadro = mediana dos quadros mais
    parecidos (cosseno); o resto (soft mask) e voz/eventos. Retorna RMS do primeiro plano na banda [lo, hi)."""
    m = (f >= lo) & (f < hi); B = Mag[m]
    flt = librosa.decompose.nn_filter(B, aggregate=np.median, metric='cosine', width=max(3, int(round(width_s * SR_AN / hop))))
    flt = np.minimum(B, flt); mv = librosa.util.softmask(B - flt, 2 * flt, power=2)
    return np.sqrt(((B * mv) ** 2).sum(0))

def features(x_lr, sr, use_bp=True, use_repet=True):
    """Atributos por quadro a 50 qps (dict nome -> vetor n) a partir da MIX ESTEREO. Chaves 'v_*' = candidatos de voz, 'l_*' = de leads,
    'ctx_*' = contexto (energia total etc.). Tambem guarda 'chroma_*' (12 x n) para a melodia/harmonia."""
    librosa = _lr(); y = prep(x_lr, sr); n = int(round(y.shape[1] / SR_AN * FPS_AN)); F = {}
    SL, SRr = librosa.stft(y[0], n_fft=NFFT, hop_length=HOP), librosa.stft(y[1], n_fft=NFFT, hop_length=HOP); f = librosa.fft_frequencies(sr=SR_AN, n_fft=NFFT)
    M, S = (SL + SRr) / 2, (SL - SRr) / 2; aM, aS = np.abs(M), np.abs(S)
    Hm, Pm = librosa.decompose.hpss(aM, margin=2.0); Hs, _ = librosa.decompose.hpss(aS, margin=2.0)
    g = lambda v: _fit(v, n)
    F['v_ms'] = g(np.maximum(band_rms(Hm, f, *VB) - band_rms(Hs, f, *VB), 0))      # base (music.vocal_env, a 50 qps)
    F['ctx_mid'] = g(band_rms(aM, f, *VB)); F['ctx_side'] = g(band_rms(aS, f, *VB)); F['ctx_all'] = g(band_rms(aM, f, 30, 11000))
    F['ctx_low'] = g(band_rms(aM, f, 30, 250)); F['ctx_hi'] = g(band_rms(aM, f, 5000, 11000))
    for p in (2, 4, 8):
        cm = center_mask(SL, SRr, p); F['v_cen%d' % p] = g(band_rms(aM * cm, f, *VB))
    cm = center_mask(SL, SRr, 4.0); C = M * cm; yc = librosa.istft(C, hop_length=HOP, length=y.shape[1])
    Hc, Pc = librosa.decompose.hpss(np.abs(C), margin=2.0); F['v_cen_h'] = g(band_rms(Hc, f, *VB))
    F['v_cen_sib'] = g(band_rms(Pc, f, 4000, 9000))
    lc = np.log1p(100 * np.abs(C) / (np.abs(C).max() + 1e-9)); fl = np.maximum(np.diff(lc, axis=1, prepend=lc[:, :1]), 0)
    F['v_cen_flux'] = g(fl[(f >= VB[0]) & (f < VB[1])].sum(0))
    # dois estagios no CENTRO e no MID
    yc1 = librosa.istft(M * center_mask(SL, SRr, 1.0), hop_length=HOP, length=y.shape[1]); H1 = {}
    for tag, sig in (('c', yc), ('m', (y[0] + y[1]) / 2), ('c1', yc1), ('s', (y[0] - y[1]) / 2)):
        T = two_stage(sig, librosa); H1[tag] = T['H1']
        F['v_2s_' + tag] = _to_grid(band_rms(T['H2'], T['f2'], *VB), T['h2'], n)
        F['v_2s_lo_' + tag] = _to_grid(band_rms(T['H2'], T['f2'], 300, 1000), T['h2'], n); F['v_2s_hi_' + tag] = _to_grid(band_rms(T['H2'], T['f2'], 1000, 3400), T['h2'], n)
        F['l_h1_' + tag] = g(band_rms(T['H1'], T['f1'], *LB)); F['ctx_p2_' + tag] = _to_grid(band_rms(T['P2'], T['f2'], 300, 9000), T['h2'], n)
        if tag == 'm': H1m, f1 = T['H1'], T['f1']
    # leads
    F['l_base'] = g(band_rms(librosa.decompose.hpss(aM, kernel_size=31, margin=1.0)[0], f, *LB))   # = lead_env da frente B (mono)
    F['l_side_h'] = g(band_rms(Hs, f, *LB)); F['l_mid_h'] = g(band_rms(Hm, f, *LB))
    # chroma: estavel (H1 do mid, 130 Hz+) e harmonico simples
    import librosa.filters as LF
    W = LF.chroma(sr=SR_AN, n_fft=4096, n_chroma=12, ctroct=5.0, octwidth=2.0, base_c=True); W = W * (f1 >= 130)[None, :]
    F['chroma_h1'] = np.array([g(r) for r in (W @ H1m)]); F['chroma_h1s'] = np.array([g(r) for r in (W @ H1['s'])])
    W2 = LF.chroma(sr=SR_AN, n_fft=NFFT, n_chroma=12, ctroct=5.0, octwidth=2.0, base_c=True) * (f >= 130)[None, :]
    F['chroma_hs'] = np.array([g(r) for r in (W2 @ Hs)]); F['chroma_hm'] = np.array([g(r) for r in (W2 @ Hm)])
    if use_repet:
        hop_r = 1102; Mr = np.abs(librosa.stft((y[0] + y[1]) / 2, n_fft=NFFT, hop_length=hop_r)); Cr = np.abs(librosa.stft(yc, n_fft=NFFT, hop_length=hop_r))
        F['v_repet_m'] = _to_grid(repet_fg(Mr, f, librosa, hop_r), hop_r, n); F['v_repet_c'] = _to_grid(repet_fg(Cr, f, librosa, hop_r), hop_r, n)
    if use_bp:
        F.update(bp_features(yc, (y[0] + y[1]) / 2, n))
    return F

def bp_features(yc, ym, n):
    """Basic Pitch (posteriores) no CENTRO e no MID: saliencia de nota na faixa vocal (MIDI 48-84), quantas notas, e fracao do contorno fino
    (3 bins/semitom) FORA do centro do semitom (voz desafina/glissa/vibra; synth fica no semitom)."""
    from . import notes as N
    out = {}
    for tag, sig in (('c', yc), ('m', ym)):
        post = N.bp_posteriors(sig, SR_AN); t = post['t']; tg = np.arange(n) / FPS_AN
        nt = post['note'][:, 48 - N.MIDI0:85 - N.MIDI0]; ct = post['contour']
        # contorno: 264 bins = 88 semitons x 3, bin central de cada semitom = indice 3k+1 (A0 = 0)
        lo, hi = (48 - N.MIDI0) * 3, (85 - N.MIDI0) * 3; cv = ct[:, lo:hi]; on = cv[:, 1::3].sum(1); off = cv[:, 0::3].sum(1) + cv[:, 2::3].sum(1)
        cmax = cv.max(1); arg = cv.argmax(1).astype(float); dv = np.abs(np.diff(arg, prepend=arg[:1])); glide = ((dv >= 1) & (dv <= 4) & (cmax > 0.3)).astype(float)
        I = lambda v: np.interp(tg, t, v)
        out['v_bp_max_' + tag] = I(nt.max(1)); out['v_bp_sum_' + tag] = I(nt.sum(1)); out['v_bp_cmax_' + tag] = I(cmax)
        out['v_bp_off_' + tag] = I(off / (on + off + 1e-6) * (cmax > 0.2)); out['v_bp_glide_' + tag] = I(np.convolve(glide, np.ones(9) / 9, 'same'))
        out['v_bp_n_' + tag] = I((nt > 0.3).sum(1).astype(float))
        pm = np.where(nt.max(1) > 0.3, nt.argmax(1) + 48, 0).astype(float); out['v_bp_midi_' + tag] = np.round(np.interp(tg, t, pm))
        out['chroma_bp_' + tag] = bp_chroma(post, tg)
    return out

def bp_chroma(post, tg, lo=48, hi=96):
    """Chroma 12 x n (C=0) das posteriores de NOTA do Basic Pitch entre MIDI lo..hi, interpolado na grade tg."""
    from . import notes as N
    midi = np.arange(post['note'].shape[1]) + N.MIDI0; sel = (midi >= lo) & (midi <= hi); P = post['note'][:, sel]; pc = midi[sel] % 12
    return np.array([np.interp(tg, post['t'], P[:, pc == k].sum(1)) for k in range(12)])

# --- V2: coeficientes FIXOS (ajuste nas 6 faixas; assets/audio/analysis/vocal_coefs.json; teste deixa-uma-faixa-fora no handoff) ---
VOZ_KEYS = ['v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'ctx_mid', 'ctx_side']
LEAD_KEYS = ['l_side_h', 'l_h1_s', 'l_h1_m', 'l_base', 'ctx_side', 'ctx_all']
VOZ_RIDGE = dict(mu=[1.719502, 1.719494, 1.423366, 1.421605, 1.33631, 1.334202, 1.505509, 1.507101, 1.86208, 1.86214, 1.734996, 1.735572],
    sd=[0.514493, 0.420529, 0.565944, 0.41339, 0.612257, 0.441581, 0.653044, 0.560827, 0.423791, 0.348074, 0.591265, 0.546684],
    w=[1.198375, 0.063233, 0.422878, 0.17677, 0.328389, -0.105362, -0.096322, -0.004664, 0.062989, 0.002385, -0.107026, 0.028189, -0.289023])
VOZ_LOGIT = dict(mu=[1.719502, 1.719494, 1.423366, 1.421605, 1.33631, 1.334202, 1.505509, 1.507101, 1.86208, 1.86214, 1.734996, 1.735572],
    sd=[0.514493, 0.420529, 0.565944, 0.41339, 0.612257, 0.441581, 0.653044, 0.560827, 0.423791, 0.348074, 0.591265, 0.546684],
    w=[0.719351, 0.031739, 0.696777, 0.911868, 0.596221, -0.260352, 0.096721, 0.285141, -0.066594, -0.011763, 0.181952, -0.090035, -0.956056])
LEAD_RIDGE = dict(mu=[1.57904, 1.580044, 1.694555, 1.695049, 1.783969, 1.784819, 1.737595, 1.738181, 1.734996, 1.735572, 1.791637, 1.79417],
    sd=[0.636592, 0.601657, 0.594789, 0.568374, 0.42402, 0.376103, 0.459597, 0.401053, 0.591265, 0.546684, 0.462756, 0.390295],
    w=[1.399537, -0.212942, -0.093361, 0.412924, 0.849054, -0.0084, -0.106389, 0.00697, 0.175104, -0.041946, -0.34907, -0.032823, -0.082634])

# --- V2: API final (so DSP; sem Basic Pitch; sem stems) ---
def _lean(x_lr, sr, fe=None):
    """Atributos enxutos (50 qps) para voz e leads: so os usados pelos modelos fixos. Retorna (dict, mid_mono_22k, n).
    FE2: HPSS recortados (frontend.CROP): Hs/l_base em LB[1] (exato em-banda), two_stage em TWO_STAGE_FMAX1 / VB[1] (residuo passa-baixa)."""
    from .frontend import hpss_crop, TWO_STAGE_FMAX1
    fmax, fmax1, fmax2 = LB[1], TWO_STAGE_FMAX1, VB[1]
    librosa = _lr(); y = fe.xs(SR_AN) if fe is not None else prep(x_lr, sr); n = int(round(y.shape[1] / SR_AN * FPS_AN)); g = lambda v: _fit(v, n); F = {}
    SL, SRr = librosa.stft(y[0], n_fft=NFFT, hop_length=HOP), librosa.stft(y[1], n_fft=NFFT, hop_length=HOP); f = librosa.fft_frequencies(sr=SR_AN, n_fft=NFFT)
    M, S = (SL + SRr) / 2, (SL - SRr) / 2; aM, aS = np.abs(M), np.abs(S)
    Hs = hpss_crop(aS, SR_AN, fmax, margin=2.0)[0]   # FE2: so a banda LB e lida -> recorte exato em-banda
    F['ctx_mid'] = g(band_rms(aM, f, *VB)); F['ctx_side'] = g(band_rms(aS, f, *VB)); F['ctx_all'] = g(band_rms(aM, f, 30, 11000))
    F['v_cen2'] = g(band_rms(aM * center_mask(SL, SRr, 2.0), f, *VB))
    F['l_base'] = g(band_rms(hpss_crop(aM, SR_AN, fmax, kernel_size=31, margin=1.0)[0], f, *LB)); F['l_side_h'] = g(band_rms(Hs, f, *LB))
    yc1 = librosa.istft(M * center_mask(SL, SRr, 1.0), hop_length=HOP, length=y.shape[1])
    for tag, sig in (('m', (y[0] + y[1]) / 2), ('c1', yc1), ('s', (y[0] - y[1]) / 2)):
        T = two_stage(sig, librosa, fmax1=fmax1, fmax2=fmax2); F['v_2s_' + tag] = _to_grid(band_rms(T['H2'], T['f2'], *VB), T['h2'], n)
        if tag != 'c1': F['l_h1_' + tag] = g(band_rms(T['H1'], T['f1'], *LB))
    return F, (y[0] + y[1]) / 2, n

def _pool10(v):
    v = np.asarray(v, float); k = len(v) // 5 * 5; return np.sqrt((v[:k].reshape(-1, 5) ** 2).mean(1))

def _lg(v): return np.log1p(np.maximum(v, 0) / (np.percentile(v, 95) + 1e-9) * 10)

def _sm(v, k): return np.convolve(v, np.ones(k) / k, 'same') if k > 1 else v

def _design(F, keys):
    cols = []
    for k in keys:
        z = _lg(_pool10(F[k]))
        for c in (1, 5): cols.append(_sm(z, c))
    return np.array(cols).T

def _lin(m, X): return np.c_[np.ones(len(X)), (X - np.array(m['mu'])) / np.array(m['sd'])] @ np.array(m['w'])

def _to_fps(v10, fps, dur):
    """Curva a 10 qps (centros em (i+0.5)/10 s) -> fps, interpolacao linear."""
    t = np.arange(int(round(dur * fps))) / fps; return np.interp(t, (np.arange(len(v10)) + 0.5) / 10.0, v10)

def _norm01(z):
    z = np.maximum(z, 0); return np.clip(z / (np.percentile(z, 99) + 1e-9), 0, 1)

def _core(x_lr, sr):
    F, mid, n = _lean(x_lr, sr); return F, mid, n

def vocal_activity(x_lr, sr, fps=100, _F=None, fe=None):
    """VOZ a partir da mix estereo (x_lr: n x 2 ou 2 x n, ou mono). Retorna dict: env (0..1, fps, regressao ridge do envelope da voz),
    active (bool, fps, logistica > 0,5), conf (0..1, probabilidade da logistica). Resolucao efetiva ~100 ms (modelo a 10 qps, interpolado)."""
    F, _, n = _F or _lean(x_lr, sr, fe=fe); X = _design(F, VOZ_KEYS); dur = n / FPS_AN
    z = _sm(_lin(VOZ_RIDGE, X), 3); p = 1 / (1 + np.exp(-_lin(VOZ_LOGIT, X)))
    conf = np.clip(_to_fps(p, fps, dur), 0, 1)
    return dict(env=_to_fps(_norm01(z), fps, dur), active=conf > 0.5, conf=conf)

def lead_activity(x_lr, sr, fps=100, _F=None, _sh=None, fe=None):
    """LEADS/harmonia a partir da mix estereo. Retorna dict: env (0..1, fps, ridge sobre side harmonico + estabilidade + contexto) e
    chroma (12 x n, C=0, fps, normalizado por quadro; CQT do harmonico do mid, a melhor classe medida: acerto da dominante ~0,58, top-3 ~0,86)."""
    librosa = _lr(); F, mid, n = _F or _lean(x_lr, sr, fe=fe); dur = n / FPS_AN
    z = _sm(_lin(LEAD_RIDGE, _design(F, LEAD_KEYS)), 3); env = _to_fps(_norm01(z), fps, dur)
    if fe is not None: C = fe.harm_chroma()   # FE2: chroma harmonico do FrontEnd (o mesmo de music.leads_chroma)
    elif _sh is not None and _sh.get("C") is not None: C = _sh["C"]   # FE1: reutiliza o chroma harmonico de music.leads_chroma
    else: from .frontend import harmonic as _harm, CHROMA_FMAX; C = librosa.feature.chroma_cqt(y=_harm(mid, SR_AN, 2.0, CHROMA_FMAX), sr=SR_AN, hop_length=512, fmin=librosa.note_to_hz('C3'), n_octaves=5)
    tc = librosa.frames_to_time(np.arange(C.shape[1]), sr=SR_AN, hop_length=512); tg = np.arange(len(env)) / fps
    chroma = np.array([np.interp(tg, tc, r) for r in C]); chroma = chroma / (chroma.sum(0, keepdims=True) + 1e-9)
    return dict(env=env, chroma=chroma)
