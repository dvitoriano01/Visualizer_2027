"""Exportador completo (frente B): music.analyse_v02 + curvas contínuas (energia, 6 bandas, envelopes por instrumento) a 100 qps. EXPERIMENT 2026-12-05.
Só LÊ onsets.curves; não altera pipeline/music. Uso: export_full(x, sr, params, source) -> dict do contrato v0.2 (docs/DATA_ENGINE_CONTRATO.md)."""
import numpy as np
from . import music, onsets

FPS = 100
BANDS = dict(sub=(20, 60), bass=(60, 250), low_mid=(250, 500), mid=(500, 2000), high_mid=(2000, 6000), high=(6000, 16000))
SHIFT = dict(kick=0.0, snare=0.0, hat=0.0)  # ajuste residual (s) medido contra stems (B2)
NEW = ['energy'] + list(BANDS) + ['kick_env', 'snare_env', 'hat_env', 'bass_env', 'bass_env_legacy', 'bass_conf', 'lead_env', 'lead_env2', 'lead_env2_legacy']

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

def export_full(x, sr, params, source=None, x_lr=None, legacy=False):
    """legacy=True calcula tambem lead_env2_legacy (HPSS do side, ~38 s); padrao False -> None. tempo.track fica memoizado so durante a chamada (FE1)."""
    from . import tempo as _T; _T.clear_memo()
    try: return _export_full(x, sr, params, source, x_lr, legacy)
    finally: _T.clear_memo()

def _export_full(x, sr, params, source, x_lr, legacy):
    import librosa
    F = None
    if x_lr is not None:   # INT1: atributos de voz/leads calculados UMA vez e compartilhados
        from . import vocal as _V; F = _V._lean(x_lr, sr)
    SH = {}   # FE1: chroma harmonico compartilhado (leads_chroma -> lead_activity)
    J = music.analyse_v02(x, sr, params, source, x_lr=x_lr, _F=F, _sh=SH if x_lr is not None else None)
    dur = len(x) / sr; n = int(round(dur * FPS)); cv = J['curves']; cv['fps'] = FPS
    S, f = _spec(x, sr)
    # energia total e bandas (RMS espectral por quadro)
    cv['energy'] = _norm(np.sqrt((S ** 2).sum(0)), n)
    for k, (lo, hi) in BANDS.items(): cv[k] = _norm(_band(S, f, lo, hi), n)
    # envelopes por instrumento de bateria (curvas de onset, so leitura)
    ep = params if "method" not in params else _tuned4()   # envelopes validados (B2) usam o detector antigo; eventos vem de params (tuned5)
    oc = onsets.curves(x, sr, ep)
    for c in ('kick', 'snare', 'hat'): cv[c + '_env'] = _norm(_resample_max(oc[c], ep["hop"], sr, n, (ep[c]["n"] / 2) / sr - ep[c].get("lat_ms", 0) / 1000.0 + SHIFT[c]), n)
    # baixo e leads: parte harmonica (HPSS por mediana) do espectro
    H, _ = librosa.decompose.hpss(S, kernel_size=31, margin=1.0)
    cv['bass_env'] = _norm(_band(H, f, 30, 250), n); cv['lead_env'] = _norm(_band(H, f, 300, 4000), n)
    if x_lr is not None:   # B3 2026-12-05: centro por coerencia L/R + HPSS (61,31): corr/AUC 0,58/0,81 -> 0,69/0,88 vs stem Bass
        from . import bass as BA
        cv['bass_env_legacy'] = cv['bass_env']; ba = BA.bass_activity(x_lr, sr, FPS)
        cv['bass_env'] = _norm(ba['env'], n); c = np.asarray(ba['conf'], float); c = np.pad(c, (0, max(0, n - len(c))), mode='edge')[:n]; cv['bass_conf'] = [round(float(a), 3) for a in np.clip(c, 0, 1)]
    if x_lr is None or np.ndim(x_lr) != 2 or legacy:   # FE1: o caminho legado (HPSS do side, ~38 s) so roda sem estereo ou com legacy=True
        cv['lead_env2'], le2 = _lead_side(x_lr, sr, n, cv['lead_env'])
    else: cv['lead_env2'], le2 = None, 'legado (HPSS do side) nao calculado: legacy=False'
    if x_lr is not None:
        from . import vocal as _V; cv['lead_env2_legacy'] = cv['lead_env2']; cv['lead_env2'] = _norm(_V.lead_activity(x_lr, sr, FPS, _F=F, _sh=SH)['env'], n); le2 = 'com estereo: vocal.lead_activity (INT1: ridge sobre side harmonico+estabilidade+contexto, atributos de _lean compartilhados com a voz); legado em lead_env2_legacy: ' + le2
        J['stereo'] = _stereo(x_lr, sr)
    meta = J['meta']; st = meta['status']
    for k in NEW: st[k] = 'experimental'
    meta['analyser_version'] = '0.2-export'
    meta['curves_norm'] = dict(strategy='percentil 99,5 da propria faixa, truncado em 1', fps=FPS, decimals=3,
        energy='RMS espectral total (STFT 2048, hop %d)' % int(round(sr / FPS)), bands_hz={k: list(v) for k, v in BANDS.items()},
        onset_envs='curva superflux de onsets.curves reduzida a 100 qps por maximo (kick/snare/hat)',
        bass_env='com estereo: bass.bass_activity (centro por coerencia L/R, HPSS 61x31, RMS 30-250 Hz); sem estereo: HPSS k31 mono', bass_env_legacy='HPSS (mediana, kernel 31) harmonico mono, RMS 30-250 Hz', bass_conf='fracao tonal/sustentada do baixo (0,5 s)', lead_env='HPSS harmonico, RMS 300-4000 Hz', lead_env2=le2, legacy=bool(legacy), length='round(duracao*fps)')
    return J

SIDE_MIN = 0.08   # razao RMS side/mid (300-4000 Hz) abaixo da qual a faixa e tratada como quase mono -> lead_env2 = lead_env

def _lead_side(x_lr, sr, n, fallback):
    """LEADS pelo HARMONICO DO SIDE (L-R), 300-4000 Hz: V1 2026-12-05 mediu corr 0,78/AUC 0,91 vs stem Other (4 faixas) contra 0,45/0,73 do
    lead_env mono. Pads/leads/guitarras costumam vir abertos no estereo; voz, baixo e bumbo no centro (cancelam no side). Sem estereo ou com
    side fraco (quase mono) devolve o lead_env mono. Retorna (curva, descricao)."""
    if x_lr is None or np.ndim(x_lr) != 2: return fallback, 'sem estereo: copia de lead_env'
    import librosa
    L, R = np.asarray(x_lr, float)
    Sm, f = _spec((L + R) / 2, sr); Ss, _ = _spec((L - R) / 2, sr)
    r = float(np.sqrt((_band(Ss, f, 300, 4000) ** 2).mean()) / (np.sqrt((_band(Sm, f, 300, 4000) ** 2).mean()) + 1e-12))
    if r < SIDE_MIN: return fallback, 'side fraco (%.3f < %.2f): copia de lead_env' % (r, SIDE_MIN)
    Hs, _ = librosa.decompose.hpss(Ss, margin=2.0)
    return _norm(_band(Hs, f, 300, 4000), n), 'HPSS (margin 2) harmonico do SIDE (L-R)/2, RMS 300-4000 Hz; razao side/mid %.3f' % r

def _tuned4():
    import json, os
    return json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'audio', 'bench', 'tuned4.json')))

STEREO_FPS = 10

def _stereo(x_lr, sr):
    """PANORAMA por instrumento (L1 2026-12-05, stereo.py variante 'coh'). static: pan medio (-1 esq .. +1 dir), largura 0..1 e fracao ativa por
    canal (confiavel: erro do pan medio <= 0,02; lead 0,04). curves a 10 qps: pan/width (None onde o canal nao tem energia); usar so como
    deslocamento LENTO (corr 0,5-0,7 vs stems)."""
    from . import stereo as SP
    pc = SP.pan_curves(x_lr, sr, fps=STEREO_FPS)
    r3 = lambda a: [None if not np.isfinite(v) else round(float(v), 3) for v in a]
    return dict(fps=STEREO_FPS, static=SP.static_summary(pc), status='experimental',
                curves={ch: dict(pan=r3(c['pan']), width=r3(c['width'])) for ch, c in pc.items()})
