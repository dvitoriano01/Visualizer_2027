"""SNARE2 (2026-12-05) - detector de caixa/clap em DUAS CAMADAS para a mix L/R. EXPERIMENT. numpy puro.
Regra do usuario (CANON 2026-12-05):
 Camada 1 (metrica basica): FREQUENCIA primeiro (corpo 150-300 Hz + ruido 1-8 kHz; clap = rajadas em 1-3 kHz) e depois LOGICA DE BARRA
   (contratempo do kick / entre kicks / sobre o kick dos tempos 2 e 4), com a posicao RELATIVA as batidas e aos kicks como criterio FORTE.
   Independe do tempo 1: o perfil por posicao e aprendido da propria faixa (invariante a rotacao do compasso).
 Camada 2: fills, contratempos de clap, ghosts, rolls: aceitos so com evidencia de frequencia mais forte, com rotulo + curva de densidade
   por compasso que marca BUILD-UPS e VIRADAS.
Estagio A = so frequencia (GBDT) -> pA. Estagio B = pA + perfil por posicao + relacao com batidas/kicks + repeticao por compasso (GBDT por alvo).
Treino SO no treino do GT1, escolha SO na validacao (ISSUE-2026-12-04-02 / 2026-12-05-02). Coeficientes: assets/audio/bench/snare2.json.
API: detect_snare(x, sr, beats, kicks=None, x_lr=None, params=None) -> {'events': [{t, rotulo, p, camada}], 'density': {...}, 'buildups': [...]}.
"""
import json, os
import numpy as np
from .dsp import stft_mag, log_mag, superflux, pick_peaks

PARAMS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'audio', 'bench', 'snare2.json')
BANDS = {'low': (30, 150), 'body': (150, 300), 'lm': (300, 1000), 'n1': (1000, 3000), 'n2': (3000, 8000), 'hi': (8000, 16000)}
POOL = dict(n_ms=23.2, hop_ms=2.9, gap_ms=30, thr=0.10)
NAMES_A = None
NAMES_B = None


def _db(p):
    return 10 * np.log10(np.maximum(p, 1e-10))


def _local_med(v, W, step=64):
    n = len(v); c = np.arange(0, n, step); out = np.array([np.median(v[max(0, i - W // 2):i + W // 2 + 1]) for i in c])
    return np.interp(np.arange(n), c, out)


def features_a(x, sr, x_lr=None, P=None):
    """Candidatos (picos de fluxo 150-300 Hz + 1-8 kHz) e atributos de FREQUENCIA. Retorna (t[s], F[n,d], nomes, aux)."""
    global NAMES_A
    P = P or {}; pool = dict(POOL, **P.get('pool', {})); x = np.asarray(x, np.float32)
    n = int(2 ** round(np.log2(sr * pool['n_ms'] / 1000))); hop = max(1, int(round(sr * pool['hop_ms'] / 1000))); fps = sr / hop
    S, fr = stft_mag(x, sr, n, hop); Pw = S.astype(np.float64) ** 2; nf = len(S)
    ref = np.percentile(Pw.sum(1), 99.9) + 1e-12
    L = {b: _db(Pw[:, (fr >= lo) & (fr < hi)].sum(1) / ref) for b, (lo, hi) in BANDS.items()}
    Lm = log_mag(S)
    fl = {'n': superflux(Lm, fr, 1000, 8000), 'b': superflux(Lm, fr, 150, 300), 'h': superflux(Lm, fr, 8000, 16000), 'l': superflux(Lm, fr, 30, 150),
          'c': superflux(Lm, fr, 1000, 3000)}
    nz = lambda v: v / (np.percentile(v, 95) + 1e-9)
    f = nz(fl['n']) + nz(fl['b'])
    pk = pick_peaks(f, pool['thr'] * np.percentile(f, 95), fps, pool['gap_ms'] / 1000, 2)
    pk = pk[(pk > 20) & (pk < nf - 40)]
    if len(pk) == 0: return np.zeros(0), np.zeros((0, 0), np.float32), [], {}
    t = (pk * hop + n / 2) / sr
    F = {}
    pre = lambda b: np.array([np.median(L[b][k - 14:k - 5]) for k in pk])
    post = lambda b: np.array([L[b][k - 2:k + 7].max() for k in pk])
    LV = {}
    for b in BANDS:
        pr, po = pre(b), post(b); LV[b] = po; F['r_' + b] = po - pr
    loc = {b: _local_med(L[b], 520) for b in ('body', 'n1', 'n2', 'hi', 'low', 'lm')}
    for b in ('body', 'n1', 'n2', 'hi', 'low', 'lm'): F['rel_' + b] = LV[b] - loc[b][pk]
    F['tilt'] = LV['n1'] - LV['hi']; F['tilt2'] = LV['n2'] - LV['hi']; F['nb'] = LV['n1'] - LV['body']; F['bl'] = LV['body'] - LV['low']
    F['dec_n2'] = np.array([L['n2'][min(nf - 1, k + 17)] for k in pk]) - LV['n2']; F['dec_n1'] = np.array([L['n1'][min(nf - 1, k + 40)] for k in pk]) - LV['n1']
    F['dec_body'] = np.array([L['body'][min(nf - 1, k + 28)] for k in pk]) - LV['body']; F['dec_low'] = np.array([L['low'][min(nf - 1, k + 28)] for k in pk]) - LV['low']
    npk = np.zeros(len(pk)); mod = np.zeros(len(pk)); gap1 = np.zeros(len(pk))
    for i, k in enumerate(pk):   # rajadas em 1-3 kHz nos 45 ms seguintes (clap)
        s = L['n1'][k - 2:k + 16]; m = s.max(); c = (s[1:-1] > s[:-2]) & (s[1:-1] >= s[2:]) & (s[1:-1] >= m - 8)
        idx = np.where(c)[0] + 1; npk[i] = len(idx); mod[i] = m - s.min()
        gap1[i] = (idx[1] - idx[0]) if len(idx) > 1 else 0
    F['burst_n'] = npk; F['burst_mod'] = mod; F['burst_gap'] = gap1
    kk = np.minimum(pk + 1, nf - 1); m1 = (fr >= 1000) & (fr < 8000); mb = (fr >= 150) & (fr < 300)
    sp = Pw[kk][:, m1] + 1e-12; F['flat'] = np.exp(np.log(sp).mean(1)) / sp.mean(1)
    k3 = np.minimum(pk + 3, nf - 1); sb = Pw[k3][:, mb]; F['peaky_b'] = sb.max(1) / (sb.mean(1) + 1e-12)
    for nm, key in (('fl_n', 'n'), ('fl_b', 'b'), ('fl_h', 'h'), ('fl_l', 'l'), ('fl_c', 'c')): F[nm] = nz(fl[key])[pk]
    F['f_tot'] = f[pk]
    # contexto local de forca/densidade
    tt = t; F['rank250'] = np.array([F['f_tot'][i] / (F['f_tot'][(np.abs(tt - tt[i]) <= .25)].max() + 1e-9) for i in range(len(t))])
    F['dens500'] = np.array([np.sum((np.abs(tt - tt[i]) <= .5) & (F['f_tot'] >= .5 * F['f_tot'][i])) for i in range(len(t))]).astype(float)
    dprev = np.diff(tt, prepend=tt[0] - 1); dnext = np.diff(tt, append=tt[-1] + 1)
    F['lg_prev'] = np.log(np.clip(dprev, .02, 2)); F['lg_next'] = np.log(np.clip(dnext, .02, 2)); F['reg'] = np.minimum(dprev, dnext) / np.maximum(np.maximum(dprev, dnext), 1e-3)
    if x_lr is not None and np.ndim(x_lr) == 2 and x_lr.shape[1] >= 2:
        sd = ((x_lr[:, 0] - x_lr[:, 1]) * .5).astype(np.float32); Ss, _ = stft_mag(sd, sr, n, hop); Ps = Ss.astype(np.float64) ** 2
        Ls = _db(Ps[:, m1].sum(1) / ref); F['side_n'] = np.array([Ls[k - 2:k + 7].max() for k in pk]) - LV['n1']
        mb2 = (fr >= 150) & (fr < 300); Lsb = _db(Ps[:, mb2].sum(1) / ref); F['side_b'] = np.array([Lsb[k - 2:k + 7].max() for k in pk]) - LV['body']
    else: F['side_n'] = np.full(len(pk), -30.0); F['side_b'] = np.full(len(pk), -30.0)
    NAMES_A = list(F.keys())
    return t, np.stack([F[k] for k in NAMES_A], 1).astype(np.float32), NAMES_A, {'fps': fps}


# ---------------- modelos (inferencia) ----------------
def gbdt_predict(F, M):
    z = np.full(len(F), M['base'], np.float64)
    for tr in M['trees']:
        node = np.zeros(len(F), int); out = np.zeros(len(F)); done = np.zeros(len(F), bool)
        for _ in range(16):
            for ni in np.unique(node[~done]):
                nd = tr[ni]; sel = (node == ni) & ~done
                if nd[0] == 'leaf': out[sel] = nd[1]; done[sel] = True
                else:
                    go = F[sel, nd[0]] <= nd[1]; ids = np.where(sel)[0]; node[ids[go]] = nd[2]; node[ids[~go]] = nd[3]
            if done.all(): break
        z += M['lr'] * out
    return z


def score(F, M):
    return 1 / (1 + np.exp(-np.clip(gbdt_predict(F, M), -30, 30)))


# ---------------- estagio B: logica de barra ----------------
def _beat_pos(t, beats, per=4, meter=4, tol=.035):
    """Posicao de cada tempo na grade: (pos16 0..15 ou -1, desvio assinado s, indice da batida, fracao na batida)."""
    bi = np.clip(np.searchsorted(beats, t, side='right') - 1, 0, len(beats) - 2); fr = (t - beats[bi]) / (beats[bi + 1] - beats[bi])
    sub = np.round(fr * per); dev = (fr - sub / per) * (beats[bi + 1] - beats[bi]); sub = sub.astype(int); bj = bi + sub // per; sub = sub % per
    pos = np.where(np.abs(dev) <= tol, (bj % meter) * per + sub, -1)
    return pos.astype(int), dev, bj, fr


def _rep(t, w, per, thr, tol=.04):
    """Evidencia de repeticao: existe candidato com w>=thr a +-per s (1 compasso) de t."""
    ts = t[w >= thr]; out = np.zeros(len(t))
    if len(ts) == 0: return out
    for sgn in (-1, 1):
        q = t + sgn * per; j = np.searchsorted(ts, q); a = np.abs(ts[np.clip(j, 0, len(ts) - 1)] - q); b = np.abs(ts[np.clip(j - 1, 0, len(ts) - 1)] - q)
        out += (np.minimum(a, b) <= tol)
    return out


def features_b(t, pA, FA, namesA, beats, kicks):
    """Atributos de posicao RELATIVA a batidas/kicks e perfil por posicao (aprendido da faixa; invariante ao tempo 1)."""
    global NAMES_B
    beats = np.asarray(beats, float); kicks = np.sort(np.asarray(kicks if kicks is not None else [], float)); n = len(t)
    pos, dev, bj, fr = _beat_pos(t, beats); per_b = np.maximum(np.diff(beats), 1e-3); bper = per_b[np.clip(bj, 0, len(per_b) - 1)]
    # perfil da propria faixa pelos candidatos fortes em frequencia
    w = np.where(pA >= .5, pA, 0.0); prof = np.zeros(17)
    for p, ww in zip(pos, w): prof[p if p >= 0 else 16] += ww
    mx = prof[:16].max() + 1e-9; pn = prof / mx; tot = prof.sum() + 1e-9
    # kicks: perfil por posicao e distancias
    kpos, _, _, _ = _beat_pos(kicks, beats) if len(kicks) else (np.zeros(0, int), 0, 0, 0)
    kprof = np.zeros(17)
    for p in kpos: kprof[p if p >= 0 else 16] += 1
    kn = kprof / (kprof[:16].max() + 1e-9)
    if len(kicks):
        j = np.searchsorted(kicks, t); kp = kicks[np.clip(j - 1, 0, len(kicks) - 1)]; kn_ = kicks[np.clip(j, 0, len(kicks) - 1)]
        d_prev = np.clip(t - kp, 0, 4); d_next = np.clip(kn_ - t, 0, 4); d_prev[j == 0] = 4; d_next[j >= len(kicks)] = 4
        gap = np.clip(d_prev + d_next, 0, 8); mid = np.where(gap < 8, d_prev / np.maximum(gap, 1e-3), .5); dn = np.minimum(d_prev, d_next)
        kdens = np.array([np.sum(np.abs(kicks - tt) <= 1.0) for tt in t]).astype(float)
    else:
        d_prev = d_next = np.full(n, 4.0); gap = np.full(n, 8.0); mid = np.full(n, .5); dn = np.full(n, 4.0); kdens = np.zeros(n)
    sub = np.where(pos >= 0, pos % 4, 4); beatpos = np.where(pos >= 0, pos // 4, 4)
    # repeticao por compasso (4 batidas) e por 2 compassos, usando pA e a periodicidade local
    bar = bper * 4; r1 = _rep(t, pA, 0, .5); rep1 = np.zeros(n); rep2 = np.zeros(n); rep_half = np.zeros(n)
    ts = t[pA >= .5]
    if len(ts):
        for key, mult in (('1', 4), ('2', 8), ('h', 2)):
            acc = np.zeros(n)
            for sgn in (-1, 1):
                q = t + sgn * bper * mult; j = np.searchsorted(ts, q); a = np.abs(ts[np.clip(j, 0, len(ts) - 1)] - q); b = np.abs(ts[np.clip(j - 1, 0, len(ts) - 1)] - q)
                acc += (np.minimum(a, b) <= .04)
            if key == '1': rep1 = acc
            elif key == '2': rep2 = acc
            else: rep_half = acc
    pidx = np.where(pos >= 0, pos, 16)
    rk = np.array([np.sum(pn[:16] > pn[p]) if p < 16 else 16 for p in pidx]).astype(float)
    partner = np.where(pos >= 0, pn[(pos + 8) % 16], 0.0); self_ = pn[pidx]; share = prof[pidx] / tot
    loc_pA = np.array([pA[(np.abs(t - tt) <= .3)].max() for tt in t]); relA = pA / (loc_pA + 1e-9)
    nA = np.array([np.sum((np.abs(t - tt) <= bper[i] * 4) & (pA >= .5)) for i, tt in enumerate(t)]) / 4.0   # eventos fortes por batida (densidade local)
    nA1 = np.array([np.sum((np.abs(t - tt) <= bper[i]) & (pA >= .5)) for i, tt in enumerate(t)]).astype(float)
    B = dict(pA=pA, pos_ok=(pos >= 0).astype(float), sub=sub.astype(float), beatpos=beatpos.astype(float), dev_ms=dev * 1000, prof_self=self_, prof_rank=rk, prof_partner=partner, prof_share=share,
             prof_top=np.full(n, np.sort(pn[:16])[-2]), k_prof=kn[pidx], k_dn=dn / bper, k_prev=d_prev / bper, k_next=d_next / bper, k_gap=gap / bper, k_mid=mid, k_dens=kdens,
             k_same=(dn <= .04).astype(float), rep1=rep1, rep2=rep2, rep_half=rep_half, relA=relA, dA=nA, dA1=nA1, bper=bper)
    NAMES_B = list(B.keys())
    return np.stack([B[k] for k in NAMES_B], 1).astype(np.float32), NAMES_B


# ---------------- build-up / densidade ----------------
def density_curve(ev, beats):
    """Eventos de caixa por batida (todos os rotulos) e por compasso (4 batidas)."""
    beats = np.asarray(beats, float); t = np.array([e['t'] for e in ev]); nb = len(beats) - 1
    cb = np.histogram(t, bins=beats)[0].astype(float) if len(t) else np.zeros(nb)
    nbar = nb // 4; cbar = cb[:nbar * 4].reshape(nbar, 4).sum(1) if nbar else np.zeros(0)
    return cb, cbar


def find_buildups(ev, beats, P):
    """Build-up = trecho em que a densidade por batida de eventos nao-backbeat (fills/rolls) sobe e fica >= d_min por >= len_min batidas.
    Retorna lista de dict(ini, fim, tipo). Parametros em P['buildup'] (escolhidos na validacao)."""
    Q = dict(d_min=3.0, len_min=4, gap_max=1, win=2); Q.update(P.get('buildup', {})); beats = np.asarray(beats, float)
    t = np.array([e['t'] for e in ev if e['camada'] == 2 or e['rotulo'] in ('snare_roll', 'snare_fill')]); nb = len(beats) - 1
    if len(t) < 3 or nb < 4: return []
    cb = np.histogram(t, bins=beats)[0].astype(float); k = np.ones(Q['win']) / Q['win']; sm = np.convolve(cb, k, 'same')
    on = sm >= Q['d_min']; runs = []; i = 0
    while i < nb:
        if on[i]:
            j = i
            while j + 1 < nb and (on[j + 1] or (j + 2 < nb and on[j + 2] and Q['gap_max'] >= 1)): j += 1
            if j - i + 1 >= Q['len_min']: runs.append((i, j))
            i = j + 1
        else: i += 1
    return [dict(ini=float(beats[a]), fim=float(beats[min(b + 1, nb)]), tipo='buildup' if True else 'virada') for a, b in runs]


# ---------------- API ----------------
def load_params(params=None):
    if params is not None: return params
    return json.load(open(PARAMS_PATH))


def candidates(x, sr, beats, kicks=None, x_lr=None, params=None):
    """Passo comum treino/inferencia: candidatos, atributos A, pA e atributos B. Retorna dict."""
    P = load_params(params) if params is None or 'A' in (params or {}) else params
    t, FA, nA, aux = features_a(x, sr, x_lr, P)
    if len(t) == 0: return dict(t=t, FA=FA, FB=np.zeros((0, 0)), pA=np.zeros(0))
    pA = score(FA, P['A']) if 'A' in P else np.zeros(len(t))
    FB, nB = features_b(t, pA, FA, nA, beats, kicks)
    return dict(t=t - P.get('t_offset_s', 0.0), FA=FA, FB=FB, pA=pA)


def detect_snare(x, sr, beats, kicks=None, x_lr=None, params=None):
    P = load_params(params); C = candidates(x, sr, beats, kicks, x_lr, P); t = C['t']
    if len(t) == 0: return dict(events=[], density=dict(por_batida=[], por_compasso=[]), buildups=[])
    th = P['thr']; FB = C['FB']; pbb = score(FB, P['bb']); pfi = score(FB, P['fill']); pco = score(FB, P['cof']); pgh = score(FB, P['ghost'])
    ev = []
    for i in range(len(t)):
        if pbb[i] >= th['bb']: ev.append(dict(t=float(t[i]), rotulo='snare_backbeat', p=float(pbb[i]), camada=1))
        else:
            cands = [(pfi[i] / th['fill'], 'snare_fill'), (pco[i] / th['cof'], 'clap_offbeat'), (pgh[i] / th['ghost'], 'ghost')]
            r, lab = max(cands)
            if r >= 1.0 and C['pA'][i] >= th['pA2']: ev.append(dict(t=float(t[i]), rotulo=lab, p=float(max(pfi[i], pco[i], pgh[i])), camada=2))
    # supressao de duplas muito proximas (mantem a mais forte; rolls mais densos que gap_roll sao raros)
    ev.sort(key=lambda e: e['t']); out = []
    for e in ev:
        if out and e['t'] - out[-1]['t'] < th['gap_s']:
            if e['p'] > out[-1]['p']: out[-1] = e
        else: out.append(e)
    bu = find_buildups(out, beats, P)
    for e in out:   # rolls: eventos de camada 2 dentro de build-up
        if e['rotulo'] == 'snare_fill' and any(b['ini'] - .05 <= e['t'] <= b['fim'] + .05 for b in bu): e['rotulo'] = 'snare_roll'
    cb, cbar = density_curve(out, beats)
    return dict(events=out, density=dict(por_batida=cb.tolist(), por_compasso=cbar.tolist()), buildups=bu)
