"""FRONT-END compartilhado da exportacao (frente FE2, EXPERIMENT 2026-12-05). Ver docs/sessions/2026-12-05_HANDOFF_frente_FE2.md.
(1) HPSS com RECORTE EM FREQUENCIA (`hpss_crop`): a mediana so roda nos bins abaixo de fmax + meia janela do kernel vertical (percussivo).
    Como a mediana e local (+-kperc//2 bins na frequencia; a horizontal nao mistura bins), todo bin <= fmax sai IDENTICO ao HPSS completo.
    Acima do recorte a saida e preenchida (0 por padrao): so use quando o consumidor le apenas a banda <= fmax.
(2) `FrontEnd(x_lr, sr)`: cache preguicoso de resample, STFT, HPSS (por sinal, n_fft, hop, kernel, margin, fmax) e chroma harmonico,
    para os modulos (fe=None opcional) nao recalcularem o mesmo produto. Sem `fe` tudo funciona como antes."""
import numpy as np

def _lb():
    import lab_env, librosa  # noqa: F401
    return librosa

CROP = True   # chave geral: False = todo HPSS no espectro inteiro (comportamento anterior ao FE2; usado no A/B)

def crop_bins(n_bins, sr, fmax, kperc):
    """Numero de bins mantidos: primeiro bin >= fmax + kperc//2 + 1 (margem do kernel vertical), limitado a n_bins."""
    if fmax is None or not CROP: return n_bins
    f = np.fft.rfftfreq(2 * (n_bins - 1), 1.0 / sr)
    return int(min(n_bins, np.searchsorted(f, fmax) + int(kperc) // 2 + 1))

FAST_MEDIAN = False   # mediana 1D rapida do scipy (ver _med_axis); False = scipy generico 2D (como o librosa)

def _med_axis(S, k, axis):
    """Mediana movel de tamanho k (impar) ao longo de `axis` de uma matriz 2D, modo 'reflect' do scipy (= np.pad 'symmetric').
    O scipy so usa o algoritmo rapido de mediana (O(n log k)) em entrada 1D; o filtro 2D com pegada (1,k) cai no caminho generico (O(n k)).
    Aqui cada linha e estendida por reflexao (k//2 de cada lado) e as linhas sao concatenadas num vetor 1D: nenhuma janela cruza linhas,
    entao o resultado e IDENTICO bit a bit (a mediana e um dos proprios valores da janela)."""
    from scipy.ndimage import median_filter
    A = S if axis == -1 or axis == S.ndim - 1 else S.swapaxes(-1, axis)
    h = k // 2; P = np.pad(A, ((0, 0), (h, h)), mode='symmetric')
    out = median_filter(P.ravel(), size=k, mode='reflect').reshape(P.shape)[:, h:P.shape[1] - h]
    return out if A is S else np.ascontiguousarray(out.swapaxes(-1, axis))

def hpss(S, kernel_size=31, power=2.0, mask=False, margin=1.0):
    """= librosa.decompose.hpss (mesmas mascaras e mesma ordem de operacoes), com a mediana por _med_axis. Resultado identico ao librosa;
    cai no librosa quando a entrada nao e 2D, o kernel e par ou maior que a matriz."""
    librosa = _lb()
    kh, kp = (kernel_size if isinstance(kernel_size, (tuple, list)) else (kernel_size, kernel_size))
    kh, kp = int(kh), int(kp)
    if (not FAST_MEDIAN or S.ndim != 2 or kh % 2 == 0 or kp % 2 == 0 or kh >= S.shape[1] or kp >= S.shape[0]):
        return librosa.decompose.hpss(S, kernel_size=kernel_size, power=power, mask=mask, margin=margin)
    if np.iscomplexobj(S): S, phase = librosa.magphase(S)
    else: phase = 1
    mh_, mp_ = (margin if isinstance(margin, (tuple, list)) else (margin, margin))
    harm = _med_axis(S, kh, -1); perc = _med_axis(S, kp, 0)
    split_zeros = mh_ == 1 and mp_ == 1
    ref_perc = perc if mh_ == 1 else perc * mh_
    mask_harm = librosa.util.softmask(harm, ref_perc, power=power, split_zeros=split_zeros)
    if split_zeros and np.isfinite(power): mask_perc = 1.0 - mask_harm
    else:
        ref_harm = harm if mp_ == 1 else harm * mp_
        mask_perc = librosa.util.softmask(perc, ref_harm, power=power, split_zeros=split_zeros)
    if mask: return mask_harm, mask_perc
    return ((S * mask_harm) * phase, (S * mask_perc) * phase)

def hpss_crop(S, sr, fmax=None, kernel_size=31, margin=1.0, mask=False, power=2.0, fill=(0.0, 0.0)):
    """hpss (mediana rapida, identico ao librosa.decompose.hpss) sobre S[:kb] (kb = crop_bins), devolvido no formato completo (bins acima de kb = fill).
    fmax=None -> HPSS completo (igual ao librosa). S pode ser modulo ou complexo (como no librosa)."""
    kp = kernel_size[1] if isinstance(kernel_size, (tuple, list)) else kernel_size
    kb = crop_bins(S.shape[-2], sr, fmax, kp)
    if kb >= S.shape[-2]: return hpss(S, kernel_size=kernel_size, margin=margin, mask=mask, power=power)
    a, b = hpss(S[..., :kb, :], kernel_size=kernel_size, margin=margin, mask=mask, power=power)
    out = []
    for z, fv in zip((a, b), fill):
        o = np.full(S.shape, fv, dtype=z.dtype); o[..., :kb, :] = z; out.append(o)
    return tuple(out)

def harmonic(y, sr, margin=2.0, fmax=None, n_fft=2048):
    """= librosa.effects.harmonic(y, margin) (STFT n_fft, hop n_fft//4, HPSS kernel 31, ISTFT), com recorte em fmax: acima dele o harmonico = 0
    (passa-baixa). fmax=None -> exatamente librosa.effects.harmonic."""
    librosa = _lb()
    if fmax is None or not CROP: return librosa.effects.harmonic(y, margin=margin, n_fft=n_fft)
    D = librosa.stft(y, n_fft=n_fft)
    H, _ = hpss_crop(D, sr, fmax, margin=margin)
    return librosa.istft(H, n_fft=n_fft, length=y.shape[-1], dtype=y.dtype)

class FrontEnd:
    """Cache preguicoso do front-end de UMA faixa (cada produto e calculado na 1a vez que alguem o pede; chave = parametros).
    x_lr: estereo (2 x n, n x 2) ou None; x: mono da faixa (padrao: media L/R em float32). Sinais: 'x' (o mono como veio, so na taxa original),
    'mono' (mono float32 reamostrado), 'L', 'R', 'mid' ((L+R)/2), 'side' ((L-R)/2) do estereo float32 reamostrado.
    Os produtos replicam exatamente o que cada modulo calculava sozinho (mesmo dtype, mesma ordem de operacoes).
    Memoria: STFT/HPSS de faixa longa pesam centenas de MB; quem orquestra (export) chama drop() ao fim de cada etapa."""
    def __init__(self, x_lr=None, sr=44100, x=None):
        z = None
        if x_lr is not None:
            z = np.asarray(x_lr, np.float32)
            if z.ndim == 1: z = np.vstack([z, z])
            if z.shape[0] != 2 and z.shape[-1] == 2: z = z.T
        self.x_lr, self.sr = z, sr
        self.x = x if x is not None else (z.mean(0) if z is not None else None)
        self._c = {}

    def _get(self, key, fn):
        if key not in self._c: self._c[key] = fn()
        return self._c[key]

    def drop(self, *kinds):
        """Libera do cache os produtos dos tipos dados ('stft', 'hpss', ...); sem argumento libera tudo menos sinais/tempo/chroma."""
        kinds = kinds or ('stft', 'hpss')
        for k in [k for k in self._c if any(k[0].startswith(q) for q in kinds)]: del self._c[k]

    def xs(self, sr_t):
        """Estereo 2 x n float32 na taxa sr_t (= vocal.prep / bass._stft_lr / stereo._stft2)."""
        if sr_t == self.sr: return self.x_lr
        return self._get(('xs', sr_t), lambda: _lb().resample(self.x_lr, orig_sr=self.sr, target_sr=sr_t))

    def mono(self, sr_t):
        """Mono float32 na taxa sr_t (= music.leads_chroma)."""
        y = np.asarray(self.x, np.float32)
        if sr_t == self.sr: return y
        return self._get(('mono', sr_t), lambda: _lb().resample(y, orig_sr=self.sr, target_sr=sr_t))

    def sig(self, name, sr_t):
        if name == 'x':
            assert sr_t == self.sr, "'x' so na taxa original"; return self.x
        if name == 'mono': return self.mono(sr_t)
        y = self.xs(sr_t)
        return dict(L=lambda: y[0], R=lambda: y[1], mid=lambda: (y[0] + y[1]) / 2, side=lambda: (y[0] - y[1]) / 2)[name]()

    def stft(self, name, sr_t, n_fft, hop, center=True):
        """STFT complexa librosa (janela hann, pad constante)."""
        return self._get(('stft', name, sr_t, n_fft, hop, center),
                         lambda: _lb().stft(self.sig(name, sr_t), n_fft=n_fft, hop_length=hop, center=center))

    def mag(self, name, sr_t, n_fft, hop, center=True):
        return self._get(('stft_mag', name, sr_t, n_fft, hop, center), lambda: np.abs(self.stft(name, sr_t, n_fft, hop, center)))

    def hpss(self, name, sr_t, n_fft, hop, kernel_size=31, margin=1.0, fmax=None, mask=False):
        """(H, P) do MODULO da STFT, com recorte em fmax (hpss_crop). Chave inclui todos os parametros."""
        ks = tuple(kernel_size) if isinstance(kernel_size, (tuple, list)) else kernel_size
        return self._get(('hpss', name, sr_t, n_fft, hop, ks, margin, fmax if CROP else None, mask),
                         lambda: hpss_crop(self.mag(name, sr_t, n_fft, hop), sr_t, fmax, kernel_size=kernel_size, margin=margin, mask=mask))

    def harm_chroma(self, sr_t=22050, hop=512):
        """Chroma CQT (C3, 5 oitavas) do harmonico (HPSS margin 2, recorte CHROMA_FMAX) do mono reamostrado: o mesmo de
        music.leads_chroma e vocal.lead_activity (calculado uma vez por faixa)."""
        def f():
            librosa = _lb()
            return librosa.feature.chroma_cqt(y=harmonic(self.mono(sr_t), sr_t, 2.0, CHROMA_FMAX), sr=sr_t, hop_length=hop,
                                              fmin=librosa.note_to_hz('C3'), n_octaves=5)
        return self._get(('chroma', sr_t, hop, CROP), f)

    def tempo(self):
        """tempo.track do mono (memo do proprio tempo.py por identidade de x)."""
        from . import tempo as T
        return T.track(self.x, self.sr)   # devolve copia; nao guarda aqui

# recortes padrao (Hz), medidos em scripts/audio/test_perf_crop.py (Idaho 60-120 s): chroma 5 kHz -> erro max 3e-4, argmax 100% igual;
# two_stage 4 kHz -> H1 identico, v_2s erro max relativo ~1e-4 (4,4 e 5 kHz dao o mesmo erro: vem do vazamento, nao do recorte)
CHROMA_FMAX = 5000.0   # chroma CQT C3..B7 (topo ~3,95 kHz): harmonico acima de 5 kHz nao entra
TWO_STAGE_FMAX1 = 4000.0   # estagio 1 do two_stage (H1 lido ate 4 kHz; o residuo alimenta o estagio 2, lido ate 3,4 kHz + kernel)
