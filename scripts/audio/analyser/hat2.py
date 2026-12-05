"""HAT2 (2026-12-05) - detector de HI-HAT (closed/open/roll) para a mix L/R. EXPERIMENT. numpy puro.
Metodo (igual KICK2/SNARE2; ISSUE-2026-12-05-02): treino SO no treino do GT1, escolha SO na validacao, teste UMA vez. Nenhum gabarito heuristico.
Estagio A = atributos baratos 6-16 kHz (fluxo, nivel por banda, decaimento p/ open x closed, planura, largura estereo, regularidade) -> pA (GBDT).
Estagio B = pA + grade de batidas (desvios p/ 1/16, 1/24, 1/32, 1/48), perfil por posicao da propria faixa, repeticao +-1/4,1/2,1 batida e 1 compasso
 -> GBDTs: 'det' (e hat), 'open' (aberto x resto), 'roll' (rolo x resto). Coeficientes: assets/audio/bench/hat2.json.
API: detect_hat(x, sr, beats=None, x_lr=None, params=None) -> {'events': [{t, rotulo('hat_closed'|'hat_open'|'hat_roll'), p, p_open, p_roll}]}.
 beats=None degrada (atributos de grade neutros); com beats e melhor.
"""
import json, os
import numpy as np
from .dsp import stft_mag, log_mag, superflux, pick_peaks
from .snare2 import gbdt_predict, score, _local_med, _beat_pos

PARAMS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'audio', 'bench', 'hat2.json')
BANDS = {'low': (100, 1000), 'b1': (1000, 3000), 'b2': (3000, 6000), 'h1': (6000, 8000), 'h2': (8000, 11000), 'h3': (11000, 16000), 'hh': (6000, 16000)}
POOL = dict(n_ms=11.6, hop_ms=2.9, gap_ms=18, thr=0.08)
NAMES_A = None
NAMES_B = None


def _db(p):
    return 10 * np.log10(np.maximum(p, 1e-10))


def features_a(x, sr, x_lr=None, P=None):
    """Candidatos (picos de fluxo 6-16 kHz) e atributos de frequencia. Retorna (t[s], F[n,d], nomes, aux)."""
    global NAMES_A
    P = P or {}; pool = dict(POOL, **P.get('pool', {})); x = np.asarray(x, np.float32)
    n = int(2 ** round(np.log2(sr * pool['n_ms'] / 1000))); hop = max(1, int(round(sr * pool['hop_ms'] / 1000))); fps = sr / hop
    S, fr = stft_mag(x, sr, n, hop); Pw = S.astype(np.float64) ** 2; nf = len(S)
    ref = np.percentile(Pw.sum(1), 99.9) + 1e-12
    L = {b: _db(Pw[:, (fr >= lo) & (fr < hi)].sum(1) / ref) for b, (lo, hi) in BANDS.items()}
    Lm = log_mag(S)
    fl = {'hh': superflux(Lm, fr, 6000, 16000), 'h2': superflux(Lm, fr, 8000, 16000), 'b2': superflux(Lm, fr, 2000, 6000), 'lo': superflux(Lm, fr, 100, 2000)}
    nz = lambda v: v / (np.percentile(v, 95) + 1e-9)
    f = nz(fl['hh'])
    pk = pick_peaks(f, pool['thr'] * np.percentile(f, 95), fps, pool['gap_ms'] / 1000, 2)
    pk = pk[(pk > 12) & (pk < nf - 3)]
    if len(pk) == 0: return np.zeros(0), np.zeros((0, 0), np.float32), [], {}
    t = (pk * hop + n / 2) / sr; F = {}; cl = lambda k: np.minimum(k, nf - 1)
    LV = {}
    for b in BANDS:
        po = np.array([L[b][k - 1:k + 5].max() for k in pk]); pr = np.array([np.median(L[b][k - 10:k - 3]) for k in pk]); LV[b] = po; F['r_' + b] = po - pr
        if b == 'hh': F['pre_hh'] = pr
    loc = {b: _local_med(L[b], 520) for b in BANDS}
    for b in BANDS: F['rel_' + b] = LV[b] - loc[b][pk]
    F['tilt1'] = LV['h1'] - LV['h3']; F['tilt2'] = LV['h2'] - LV['h3']; F['tilt3'] = LV['b2'] - LV['h1']; F['hh_low'] = LV['hh'] - LV['low']; F['hh_b1'] = LV['hh'] - LV['b1']
    for nm, d in (('26', 9), ('50', 17), ('100', 34), ('200', 69), ('400', 138)):
        F['dec_hh' + nm] = np.array([L['hh'][cl(k + d)] for k in pk]) - LV['hh']
    F['dec_h3_100'] = np.array([L['h3'][cl(k + 34)] for k in pk]) - LV['h3']; F['dec_h1_100'] = np.array([L['h1'][cl(k + 34)] for k in pk]) - LV['h1']
    F['dec_rel100'] = np.array([L['hh'][cl(k + 34)] for k in pk]) - F['pre_hh']; F['dec_rel200'] = np.array([L['hh'][cl(k + 69)] for k in pk]) - F['pre_hh']
    F['tail_min'] = np.array([L['hh'][k + 8:cl(k + 60) + 1].min() if cl(k + 60) > k + 8 else L['hh'][cl(k + 8)] for k in pk]) - LV['hh']
    m6 = (fr >= 6000) & (fr < 16000); sp = Pw[cl(pk + 1)][:, m6] + 1e-12; F['flat'] = np.exp(np.log(sp).mean(1)) / sp.mean(1)
    sp2 = Pw[cl(pk + 1)][:, (fr >= 3000) & (fr < 8000)] + 1e-12; F['peaky'] = sp2.max(1) / sp2.mean(1)
    for nm, key in (('fl_hh', 'hh'), ('fl_h2', 'h2'), ('fl_b2', 'b2'), ('fl_lo', 'lo')): F[nm] = nz(fl[key])[pk]
    F['f_tot'] = f[pk]
    # contexto local
    j0 = np.searchsorted(t, t - .25); j1 = np.searchsorted(t, t + .25, side='right'); ft = F['f_tot']
    F['rank250'] = np.array([ft[i] / (ft[j0[i]:j1[i]].max() + 1e-9) for i in range(len(t))])
    F['dens500'] = np.array([np.sum(ft[np.searchsorted(t, t[i] - .5):np.searchsorted(t, t[i] + .5, side='right')] >= .5 * ft[i]) for i in range(len(t))]).astype(float)
    dprev = np.diff(t, prepend=t[0] - 1); dnext = np.diff(t, append=t[-1] + 1)
    F['lg_prev'] = np.log(np.clip(dprev, .015, 2)); F['lg_next'] = np.log(np.clip(dnext, .015, 2)); F['reg'] = np.minimum(dprev, dnext) / np.maximum(np.maximum(dprev, dnext), 1e-3)
    if x_lr is not None and np.ndim(x_lr) == 2 and x_lr.shape[1] >= 2:
        sd = ((x_lr[:, 0] - x_lr[:, 1]) * .5).astype(np.float32); Ss, _ = stft_mag(sd, sr, n, hop); Ps = Ss.astype(np.float64) ** 2
        Ls = _db(Ps[:, m6].sum(1) / ref); F['side_hh'] = np.array([Ls[k - 1:k + 5].max() for k in pk]) - LV['hh']
        Lb = _db(Ps[:, (fr >= 100) & (fr < 1000)].sum(1) / ref); F['side_low'] = np.array([Lb[k - 1:k + 5].max() for k in pk]) - LV['low']
    else: F['side_hh'] = np.full(len(pk), -30.0); F['side_low'] = np.full(len(pk), -30.0)
    NAMES_A = list(F.keys())
    return t, np.stack([F[k] for k in NAMES_A], 1).astype(np.float32), NAMES_A, {'fps': fps}


def features_b(t, pA, beats=None):
    """pA + grade/perfil/repeticao. Sem beats: atributos de grade neutros."""
    global NAMES_B
    n = len(t); beats = None if beats is None or len(beats) < 3 else np.asarray(beats, float)
    B = dict(pA=pA)
    j0 = np.searchsorted(t, t - .15); j1 = np.searchsorted(t, t + .15, side='right')
    B['relA'] = np.array([pA[i] / (pA[j0[i]:j1[i]].max() + 1e-9) for i in range(n)])
    B['pA_prev'] = np.r_[0.0, pA[:-1]]; B['pA_next'] = np.r_[pA[1:], 0.0]
    if beats is None:
        for k in ('dev4', 'dev6', 'dev8', 'dev12', 'dev3', 'pos_ok', 'sub', 'beatpos', 'prof_self', 'prof_rank', 'prof_share', 'prof_part', 'rep_q', 'rep_h', 'rep_b', 'rep_bar', 'bper', 'nA_beat', 'nA_bar', 'dens_rel'):
            B[k] = np.zeros(n)
    else:
        bi = np.clip(np.searchsorted(beats, t, side='right') - 1, 0, len(beats) - 2); per = beats[bi + 1] - beats[bi]; fr_ = (t - beats[bi]) / per
        for nm, dv in (('dev4', 4), ('dev6', 6), ('dev8', 8), ('dev12', 12), ('dev3', 3)): B[nm] = (fr_ * dv - np.round(fr_ * dv)) / dv * per * 1000
        pos, dev, bj, _ = _beat_pos(t, beats, 4, 4, .035); B['pos_ok'] = (pos >= 0).astype(float); B['sub'] = np.where(pos >= 0, pos % 4, 4).astype(float)
        B['beatpos'] = np.where(pos >= 0, pos // 4, 4).astype(float); B['bper'] = per
        w = np.where(pA >= .5, pA, 0.0); prof = np.zeros(17)
        for p, ww in zip(pos, w): prof[p if p >= 0 else 16] += ww
        pn = prof / (prof[:16].max() + 1e-9); pidx = np.where(pos >= 0, pos, 16); tot = prof.sum() + 1e-9
        B['prof_self'] = pn[pidx]; B['prof_rank'] = np.array([np.sum(pn[:16] > pn[p]) if p < 16 else 16 for p in pidx]).astype(float)
        B['prof_share'] = prof[pidx] / tot; B['prof_part'] = np.where(pos >= 0, pn[(pos + 8) % 16], 0.0)
        ts = t[pA >= .5]
        for key, mult in (('rep_q', .25), ('rep_h', .5), ('rep_b', 1.0), ('rep_bar', 4.0)):
            acc = np.zeros(n)
            if len(ts):
                for sgn in (-1, 1):
                    q = t + sgn * per * mult; j = np.searchsorted(ts, q); a = np.abs(ts[np.clip(j, 0, len(ts) - 1)] - q); b = np.abs(ts[np.clip(j - 1, 0, len(ts) - 1)] - q)
                    acc += (np.minimum(a, b) <= .03 + .0 * per)
            B[key] = acc
        lo = np.searchsorted(ts, t - per); hi = np.searchsorted(ts, t + per, side='right'); B['nA_beat'] = (hi - lo).astype(float)
        lo = np.searchsorted(ts, t - 2 * per); hi = np.searchsorted(ts, t + 2 * per, side='right'); B['nA_bar'] = (hi - lo).astype(float)
        B['dens_rel'] = B['nA_beat'] / (np.median(B['nA_beat']) + 1e-9)
    NAMES_B = list(B.keys())
    return np.stack([B[k] for k in NAMES_B], 1).astype(np.float32), NAMES_B


def merge(ev, gap_s):
    ev = sorted(ev, key=lambda e: e['t']); out = []
    for e in ev:
        if out and e['t'] - out[-1]['t'] < gap_s:
            if e['p'] > out[-1]['p']: out[-1] = e
        else: out.append(e)
    return out


def events_from(t, pB, pO, pR, th, off=0.0):
    ev = []
    for i in np.where(pB >= th['det'])[0]:
        lab = 'hat_open' if pO[i] >= th['open'] else ('hat_roll' if pR[i] >= th['roll'] else 'hat_closed')
        ev.append(dict(t=float(t[i] - off), rotulo=lab, p=float(pB[i]), p_open=float(pO[i]), p_roll=float(pR[i])))
    return merge(ev, th.get('gap_s', .02))


def detect_hat(x, sr, beats=None, x_lr=None, params=None):
    if params is None: params = json.load(open(PARAMS_PATH))
    t, FA, names, _ = features_a(x, sr, x_lr, params.get('pool') and {'pool': params['pool']})
    if len(t) == 0: return {'events': []}
    pA = score(FA, params['A']); FB, _ = features_b(t, pA, beats); X = np.concatenate([FA, FB], 1)
    pB, pO, pR = score(X, params['det']), score(X, params['open']), score(X, params['roll'])
    return {'events': events_from(t, pB, pO, pR, params['thr'], params.get('t_offset_s', 0.0))}
