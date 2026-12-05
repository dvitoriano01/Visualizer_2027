"""KICK7 (2026-12-05) - detector de kick para a MIX com baixo real. EXPERIMENT. numpy puro.
Ideia: (1) pool de candidatos com recall alto = subidas do nivel grave (30-160 Hz) em quadros curtos;
(2) atributos baratos de FORMA por candidato (subida por banda, transiente 1-5 kHz, decaimento, queda de altura dcen,
estabilidade espectral do grave antes/depois = baixo sustentado, picos harmonicos, estereo L/R, contexto local);
(3) classificador pequeno (arvores de gradiente rasas ou logistica) com coeficientes em assets/audio/bench/kick2.json,
treinado SO no treino do GT1 (gabarito independente), escolhido SO na validacao (ISSUE-2026-12-04-02 / 2026-12-05-02).
API: detect_kick(x, sr, x_lr=None, params=None) -> lista de dicts {t, forca, p, rotulo ('kick'|'kick_808')}.
"""
import json, os
import numpy as np
from .dsp import stft_mag

PARAMS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'audio', 'bench', 'kick2.json')

POOL = dict(n_ms=23.2, hop_ms=2.9, low=(30, 160), rise_fr=4, rmin_db=1.0, gap_ms=40)
BANDS = {'low': (30, 160), 'lowmid': (160, 400), 'mid': (400, 1000), 'trans': (1000, 5000), 'high': (5000, 14000)}

FEAT_NAMES = None   # preenchido em features()


def _db(p, floor):
    return 10 * np.log10(np.maximum(p, floor))


def _rolling_median(v, W):
    """Mediana deslizante centrada aproximada (blocos de W/4 quadros, interpolada) - barata para sinais longos."""
    st = max(1, W // 4); n = len(v); c = np.arange(0, n, st); out = np.empty(len(c))
    for j, i in enumerate(c): out[j] = np.median(v[max(0, i - W // 2):i + W // 2 + 1])
    return np.interp(np.arange(n), c, out)


def _seg_spec(x, starts, n, nfft, sr, lo, hi):
    """|FFT| de segmentos x[s:s+n] (janela de Hann, zero-padding nfft), so os bins lo..hi Hz. starts: amostras."""
    starts = np.clip(np.asarray(starts, int), 0, max(0, len(x) - n)); idx = starts[:, None] + np.arange(n)[None, :]
    w = np.hanning(n).astype(np.float32); X = np.abs(np.fft.rfft(x[idx] * w, nfft, axis=1)); f = np.fft.rfftfreq(nfft, 1.0 / sr)
    m = (f >= lo) & (f < hi); return X[:, m], f[m]


def features(x, sr, x_lr=None, P=None):
    """Candidatos e atributos. Retorna (t[s], F[n, d], nomes, aux) ; aux tem o pico grave (forca) por candidato."""
    global FEAT_NAMES
    P = P or {}; pool = dict(POOL, **P.get('pool', {}))
    x = np.asarray(x, np.float32)
    n = int(2 ** round(np.log2(sr * pool['n_ms'] / 1000))); hop = max(1, int(round(sr * pool['hop_ms'] / 1000))); fps = sr / hop
    S, fr = stft_mag(x, sr, n, hop); Pw = S.astype(np.float64) ** 2
    L = {}
    ref = np.percentile(Pw.sum(1), 99.9) + 1e-12
    for b, (lo, hi) in BANDS.items():
        m = (fr >= lo) & (fr < hi); L[b] = _db(Pw[:, m].sum(1) / ref, 1e-9)
    nf = len(L['low']); k_r = pool['rise_fr']
    def rise(v):
        r = np.zeros_like(v); r[k_r:-1] = v[k_r + 1:] - v[:-k_r - 1]; return r
    R = {b: rise(L[b]) for b in BANDS}
    # pool: maximos locais da subida grave
    r = R['low']; c = np.ones(nf, bool)
    for s in (1, 2, 3): c[s:] &= r[s:] >= r[:-s]; c[:-s] &= r[:-s] > r[s:]
    cand = np.where(c & (r > pool['rmin_db']))[0]; gap = max(1, int(round(pool['gap_ms'] / 1000 * fps)))
    order = cand[np.argsort(-r[cand])]; taken = np.zeros(nf, bool); keep = []
    for i in order:
        if not taken[max(0, i - gap + 1):i + gap].any(): keep.append(i); taken[i] = True
    K = np.array(sorted(keep), int)
    t = (K * hop + n / 2) / sr
    if len(K) == 0: return t, np.zeros((0, 0)), [], {'peak': np.zeros(0)}
    fpm = fps / 1000.0; fr_ms = lambda ms: int(round(ms * fpm)); clipi = lambda a: np.clip(a, 0, nf - 1)
    W = int(2.0 * fps) | 1; med = {b: _rolling_median(L[b], W) for b in ('low', 'lowmid', 'trans', 'high')}
    F = {}
    for b in BANDS:   # subida por banda (max em -2..+2 quadros) - transiente/clique coincidente
        Rm = np.max(np.stack([R[b][clipi(K + d)] for d in range(-2, 3)]), 0); F['rise_' + b] = Rm
    win = lambda v, a, b: np.max(np.stack([v[clipi(K + d)] for d in range(fr_ms(a), fr_ms(b) + 1)]), 0)
    pk_low = win(L['low'], 0, 30); F['low_rel'] = pk_low - med['low'][K]; F['pre_rel'] = L['low'][clipi(K - fr_ms(15))] - med['low'][K]
    F['jump_low'] = pk_low - L['low'][clipi(K - fr_ms(15))]
    for ms in (60, 120, 250): F['dec%d' % ms] = pk_low - L['low'][clipi(K + fr_ms(ms))]
    F['trans_rel'] = win(L['trans'], -3, 12) - med['trans'][K]; F['high_rel'] = win(L['high'], -3, 12) - med['high'][K]
    F['lowmid_rel'] = win(L['lowmid'], 0, 30) - med['lowmid'][K]
    F['tilt'] = win(L['trans'], -3, 12) - pk_low
    # v2: espectro da SUBIDA (forma do ataque) e nivel relativo em 10 bandas log (60 Hz - 14 kHz)
    if P.get('rise_spec', True):
        ed = np.geomspace(60, 14000, 11)
        for q in range(10):
            m = (fr >= ed[q]) & (fr < ed[q + 1])
            if not m.any(): m = np.argmin(np.abs(fr - ed[q])) == np.arange(len(fr))
            Lq = _db(Pw[:, m].sum(1) / ref, 1e-9); Rq = rise(Lq)
            F['rs%d' % q] = np.max(np.stack([Rq[clipi(K + d)] for d in range(-2, 3)]), 0)
            F['lv%d' % q] = Lq[clipi(K + fr_ms(10))] - _rolling_median(Lq, W)[K]
    # contexto: forca relativa aos outros candidatos em +-3 s (normaliza o nivel da bateria na mix)
    rl = F['rise_low']; tt = t; ctx = np.empty(len(K)); ctx2 = np.empty(len(K))
    lo_i = np.searchsorted(tt, tt - 3.0); hi_i = np.searchsorted(tt, tt + 3.0)
    for j in range(len(K)):
        seg = rl[lo_i[j]:hi_i[j]]; ctx[j] = rl[j] / (np.percentile(seg, 90) + 1e-6); ctx2[j] = (hi_i[j] - lo_i[j]) / 6.0
    F['rise_ctx'] = ctx; F['cand_rate'] = ctx2
    # janelas longas (grave em alta resolucao): pre, corpo, cauda
    t0 = (K * hop + n / 2).astype(int)                       # amostra do candidato
    n46 = int(2 ** round(np.log2(sr * .0464))); n93 = 2 * n46; nfft = 4 * n93
    A, fA = _seg_spec(x, t0, n46, nfft, sr, 25, 300); B, _ = _seg_spec(x, t0 + n46, n46, nfft, sr, 25, 300); C, _ = _seg_spec(x, t0 + 2 * n46, n46, nfft, sr, 25, 300)
    cen = lambda M: (M ** 2 * fA).sum(1) / ((M ** 2).sum(1) + 1e-12)
    cA, cB, cC = cen(A), cen(B), cen(C); F['cen0'] = cA; F['dcen1'] = cA - cB; F['dcen2'] = cB - cC
    Pre, fp_ = _seg_spec(x, t0 - n93 - n46 // 4, n93, nfft, sr, 25, 300); Post, _ = _seg_spec(x, t0, n93, nfft, sr, 25, 300)
    Post2, _ = _seg_spec(x, t0 + n93, n93, nfft, sr, 25, 300)
    nrm = lambda M: M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-12)
    F['sim_pre'] = (nrm(Pre) * nrm(Post)).sum(1); F['sim_tail'] = (nrm(Post) * nrm(Post2)).sum(1)
    e = lambda M: 10 * np.log10((M ** 2).sum(1) + 1e-12)
    F['e_post_pre'] = e(Post) - e(Pre); F['e_tail'] = e(Post2) - e(Post)
    F['peaky'] = Post.max(1) / (Post.mean(1) + 1e-12); F['peaky_pre'] = Pre.max(1) / (Pre.mean(1) + 1e-12)
    # frequencia do pico (pre x pos): baixo trocando de nota x kick
    pf_pre = fp_[np.argmax(Pre, 1)]; pf_post = fp_[np.argmax(Post, 1)]; F['f_post'] = pf_post; F['df_pre_post'] = np.log2((pf_post + 1) / (pf_pre + 1))
    # estereo: kick no centro (cuidado: baixo tambem costuma estar)
    if x_lr is not None and np.ndim(x_lr) == 2 and x_lr.shape[1] >= 2:
        sd = (x_lr[:, 0] - x_lr[:, 1]).astype(np.float32) * .5
        Ps, _ = _seg_spec(sd, t0, n46, nfft, sr, 25, 300); F['side_low'] = e(Ps) - e(A)
        Ht, _ = _seg_spec(sd, t0 - n46 // 4, n46, n46, sr, 1000, 8000); Hm, _ = _seg_spec(x, t0 - n46 // 4, n46, n46, sr, 1000, 8000); F['side_hi'] = e(Ht) - e(Hm)
    else:
        F['side_low'] = np.full(len(K), -40.0); F['side_hi'] = np.full(len(K), -40.0)
    FEAT_NAMES = list(F.keys())
    return t, np.stack([F[k] for k in FEAT_NAMES], 1).astype(np.float32), FEAT_NAMES, {'peak': pk_low, 'fps': fps}


# ---------------- modelos (inferencia) ----------------
def gbdt_predict(F, M):
    """Arvores de gradiente: M = {'base': f0, 'lr': .., 'trees': [[[feat, thr, left, right] ou ['leaf', v]], ...]}."""
    z = np.full(len(F), M['base'], np.float64)
    for tr in M['trees']:
        node = np.zeros(len(F), int); out = np.zeros(len(F))
        done = np.zeros(len(F), bool)
        for _ in range(16):
            for ni in np.unique(node[~done]):
                nd = tr[ni]; sel = (node == ni) & ~done
                if nd[0] == 'leaf': out[sel] = nd[1]; done[sel] = True
                else:
                    go = F[sel, nd[0]] <= nd[1]; ids = np.where(sel)[0]; node[ids[go]] = nd[2]; node[ids[~go]] = nd[3]
            if done.all(): break
        z += M['lr'] * out
    return z


def logit_predict(F, M):
    X = (F - np.array(M['mu'])) / np.array(M['sd']); return X @ np.array(M['w']) + M['b']


def score(F, M):
    z = gbdt_predict(F, M) if M['tipo'] == 'gbdt' else logit_predict(F, M)
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


CTX_NAMES = ['z1', 'per1', 'per2', 'per4', 'per1m', 'loc_rank', 'nb_max', 'dens3', 'T_beat']


def context(t, p1, tol=.03):
    """Estagio 2: contexto RITMICO do estagio 1. Periodo de batida T pela autocorrelacao do trem de impulsos ponderado por p1
    (0,3-1,0 s); apoio periodico = maior p1 de candidatos em t +- m*T (m = 1, 2, 4); posto local; vizinho mais forte; densidade."""
    n = len(t); g = .01; L = int(t[-1] / g) + 2 if n else 1; imp = np.zeros(L)
    np.maximum.at(imp, np.round(t / g).astype(int), p1 ** 2)
    nfft = 1 << int(np.ceil(np.log2(2 * L))); Fq = np.fft.rfft(imp - imp.mean(), nfft); ac = np.fft.irfft(Fq * np.conj(Fq), nfft)[:L]
    lo, hi = int(.3 / g), min(int(1.0 / g), L - 1); T = (lo + int(np.argmax(ac[lo:hi + 1]))) * g if hi > lo else .5
    def sup(dt):
        out = np.zeros(n)
        for s in (-1, 1):
            q = t + s * dt; a = np.searchsorted(t, q - tol); b = np.searchsorted(t, q + tol)
            for i in range(n):
                if b[i] > a[i]: out[i] = max(out[i], p1[a[i]:b[i]].max())
        return out
    s1, s2, s4 = sup(T), sup(2 * T), sup(4 * T)
    s1m = np.zeros(n)
    for s in (-1, 1):
        q = t + s * T; a = np.searchsorted(t, q - tol); b = np.searchsorted(t, q + tol)
        s1m += np.array([p1[a[i]:b[i]].max() if b[i] > a[i] else 0 for i in range(n)]) / 2
    a1 = np.searchsorted(t, t - .25); b1 = np.searchsorted(t, t + .25); a2 = np.searchsorted(t, t - .1); b2 = np.searchsorted(t, t + .1)
    a3 = np.searchsorted(t, t - 3); b3 = np.searchsorted(t, t + 3)
    rank = np.zeros(n); nb = np.zeros(n); dens = np.zeros(n)
    for i in range(n):
        rank[i] = p1[i] / (p1[a1[i]:b1[i]].max() + 1e-9)
        w = np.r_[p1[a2[i]:i], p1[i + 1:b2[i]]]; nb[i] = w.max() if len(w) else 0
        w3 = np.sort(p1[a3[i]:b3[i]]); dens[i] = w3[-max(1, len(w3) // 4):].mean()
    z1 = np.log(np.clip(p1, 1e-6, 1 - 1e-6) / (1 - np.clip(p1, 1e-6, 1 - 1e-6)))
    return np.stack([z1, s1, s2, s4, s1m, rank, nb, dens, np.full(n, T)], 1).astype(np.float32)


def score2(t, F, P):
    p1 = score(F, P['modelo'])
    if not P.get('modelo2'): return p1
    return score(np.hstack([F, context(t, p1)]), P['modelo2'])


RAMOS = ('kick', 'kick_808', 'kick_soft')


def tipo_probs(F, MT):
    """KICK8: tipo do candidato (ramo) por 3 logisticas um-contra-resto treinadas nos positivos: kick normal / 808 / soft."""
    Z = np.stack([logit_predict(F, MT[r]) for r in RAMOS], 1); Z -= Z.max(1, keepdims=True); E = np.exp(Z); return E / E.sum(1, keepdims=True)


def decide(t, F, P, p=None, q=None, ctx=None):
    """KICK8: aceita candidato se p >= limiar do SEU ramo (argmax do tipo); RECUPERACAO limitada: p >= rec_p E apoio de grade
    (max(per2, per4) >= rec_sup) E evidencia de grave (jump_low >= rec_jump dB). Depois supressao de nao-maximos."""
    p = score(F, P['modelo']) if p is None else p
    R = P.get('ramos')
    if not R: return nms(t, p, P['limiar'], P['gap_s'])
    q = tipo_probs(F, P['modelo_tipo']) if q is None else q; b = np.argmax(q, 1)
    th = np.array([R['limiar'][r] for r in RAMOS])[b]; ok = p >= th
    rc = R.get('recuperacao')
    if rc and rc.get('ativo'):
        C = context(t, p) if ctx is None else ctx; sup = np.maximum(C[:, 2], C[:, 3]); jl = F[:, P['feat_names'].index('jump_low')]
        ok |= (p >= rc['p']) & (sup >= rc['sup']) & (jl >= rc['jump'])
    return nms(t, np.where(ok, p, -1.0), -.5, P['gap_s'])


def nms(t, p, thr, gap_s):
    """Supressao de nao-maximos: maior p primeiro; descarta vizinhos a < gap_s (t ordenado)."""
    import bisect
    sel = np.where(p >= thr)[0]; order = sel[np.argsort(-p[sel], kind='stable')]; kt = []; keep = []
    for i in order:
        j = bisect.bisect_left(kt, t[i])
        if (j < len(kt) and kt[j] - t[i] < gap_s) or (j > 0 and t[i] - kt[j - 1] < gap_s): continue
        kt.insert(j, t[i]); keep.append(i)
    return np.array(sorted(keep), int)


def load_params(params=None):
    if isinstance(params, dict): return params
    return json.load(open(params or PARAMS_PATH))


def detect_kick(x, sr, x_lr=None, params=None):
    """x mono; x_lr (n,2) opcional. Retorna lista de {t, forca, p, rotulo}."""
    P = load_params(params)
    t, F, names, aux = features(x, sr, x_lr, P)
    if len(t) == 0: return []
    assert names == P['feat_names'], 'atributos mudaram: retreinar kick2.json'
    if P.get('ramos'):
        p = score(F, P['modelo']); q = tipo_probs(F, P['modelo_tipo']); keep = decide(t, F, P, p, q)
        lab = [RAMOS[k] for k in np.argmax(q, 1)]
    else:
        p = score2(t, F, P); keep = nms(t, p, P['limiar'], P['gap_s'])
        M8 = P.get('modelo_808'); p8 = score(F, M8) if M8 else np.zeros(len(t)); lab = ['kick_808' if v >= P.get('limiar_808', .5) else 'kick' for v in p8]
    out = []; pk = aux['peak']; sc = np.percentile(pk[keep], 95) if len(keep) else 1.0
    for i in keep:
        out.append(dict(t=float(t[i] - P.get('offset_s', 0.0)), p=float(p[i]), forca=float(np.clip(10 ** ((pk[i] - sc) / 20), 0, 1)), rotulo=lab[i]))
    return out
