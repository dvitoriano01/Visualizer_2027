"""BPM (comb de autocorrelacao com prior) e batidas (programacao dinamica estilo Ellis). Versao em pacote de tempo_test.py/beat_track.py."""
import numpy as np
from .dsp import stft_mag, log_mag, superflux

AN_HOP = 441   # 100 quadros/s
BEAT_OFFSET_S = 0.030   # batidas da DP marcam o inicio da janela; +30 ms (mediana no treino sintetico, +-3 ms) alinha ao centro de janela / ataque

def onset_envs(x, sr):
    """(env_pulso, env_geral) a 100 qps. env_pulso = fluxo kick+snare (usado no BPM); env_geral = fluxo log de banda larga (usado na DP)."""
    S, fr = stft_mag(x, sr, 2048, AN_HOP); L = log_mag(S, g=30.0, ref=1.0) if False else np.log1p(30 * S)
    fl = lambda lo, hi: np.maximum(np.diff(L[:, (fr >= lo) & (fr < hi)].sum(1), prepend=0), 0)
    pulse = fl(30, 120) + fl(1500, 6000)
    m = (fr >= 30) & (fr < 8000); d = np.maximum(np.diff(L[:, m], axis=0, prepend=L[:1, m]), 0).sum(1)
    d = np.maximum(d - np.convolve(d, np.ones(51) / 51, mode='same'), 0); return pulse, d / (d.std() + 1e-9)

def est_bpm(pulse, lo=70, hi=180, step=0.25):
    f = pulse - pulse.mean(); n = len(f); ac = np.correlate(f, f, 'full')[n - 1:]; ac = ac / (ac[0] + 1e-9)
    def A(lag):
        i = int(lag); return ac[i] * (1 - (lag - i)) + ac[i + 1] * (lag - i) if i + 1 < n else 0.0
    best = (-1, 0)
    for bpm in np.arange(lo, hi, step):
        L = 6000 / bpm; s = sum(A(m * L) / m ** .5 for m in (1, 2, 3, 4)) * np.exp(-.5 * (np.log2(bpm / 120) / 0.9) ** 2)
        if s > best[0]: best = (s, bpm)
    return float(best[1])

def dp_beats(o, bpm, tight=100.0):
    T = 6000.0 / bpm; n = len(o); C = o.copy(); P = -np.ones(n, int)
    lag = np.arange(int(round(T * .5)), int(round(T * 2)) + 1); pen = -tight * np.log(lag / T) ** 2
    for t in range(n):
        idx = t - lag; ok = idx >= 0
        if ok.any():
            s = C[idx[ok]] + pen[ok]; j = np.argmax(s); C[t] = o[t] + s[j]; P[t] = idx[ok][j]
    t = int(np.argmax(C[-int(T * 2):]) + n - int(T * 2)); b = [t]
    while P[b[-1]] >= 0: b.append(P[b[-1]])
    return np.array(b[::-1]) / 100.0

_MEMO = dict(x=None, sr=None, r=None)   # FE1: memo de 1 entrada por identidade do array (guarda a referencia -> id nao e reutilizado)

def clear_memo(): _MEMO.update(x=None, sr=None, r=None)

def track(x, sr):
    """Memoizado por identidade de x (mesmo objeto + mesmo sr): export_full chama 3x com o mesmo array. Devolve copia."""
    if _MEMO["x"] is not x or _MEMO["sr"] != sr: _MEMO.update(x=x, sr=sr, r=_track(x, sr))
    r = _MEMO["r"]; return dict(r, beats=r["beats"].copy())

def _track(x, sr):
    """-> dict(bpm_comb, beats (s), bpm_dp). Os tempos de batida seguem a convencao de centro de janela (2048): soma n/2/sr."""
    pulse, env = onset_envs(x, sr); g = est_bpm(pulse); b = dp_beats(env, g); bpm = 60.0 / np.polyfit(np.arange(len(b)), b, 1)[0]
    return dict(bpm_comb=g, bpm=float(bpm), beats=b + BEAT_OFFSET_S)

DEBUG_W = None
WOBBLE_TOL, WOBBLE_MAX, WOBBLE_MIS, WOBBLE_RATIO = 0.06, 8, 0.15, 3.0   # T1F (WOBBLE_RATIO: so corrige se o suporte de pulso de uma corrida e >= 3x o da outra; Turn 1,11 x 0,27; sem isso Mambo/Idaho/Ja Rule pioravam)

def _runs(b, tol, min_run):
    d = np.diff(b); med = np.median(d); good = np.abs(d / med - 1) <= tol; runs, i = [], 0   # corridas de batidas [a, c] com intervalos bons
    while i < len(d):
        if good[i]:
            j = i
            while j + 1 < len(d) and good[j + 1]: j += 1
            if j - i + 1 >= min_run: runs.append((i, j + 1))
            i = j + 1
        else: i += 1
    return runs

def regularize(beats, pulse, tol=WOBBLE_TOL, max_wobble=WOBBLE_MAX, mis=WOBBLE_MIS, min_run=4, ratio=WOBBLE_RATIO):
    """Corrige DESLIZE de grade do rastreador DP (T1F, Turn The Lights Off: 5 batidas a 0,41 s numa intro sem bateria deslocaram a grade meia batida e o UM 'pulou' a 14,7 s; o arquivo NAO tem corte:
    o padrao ritmico mantem periodo 1,82 s). Corridas regulares (|d/mediana-1| <= tol) separadas por trechos irregulares de ate max_wobble intervalos: se a seguinte esta deslocada mais que
    mis*periodo da grade da anterior, fica a de MAIOR suporte no envelope de pulso (kick+snare, 100 qps) medio nas proprias batidas; a outra + o trecho irregular sao regeneradas na grade vencedora.
    Sem desalinhamento: devolve as batidas inalteradas. pulse = primeiro retorno de onset_envs."""
    b = np.asarray(beats, float).copy()
    if len(b) < 2 * min_run + 2: return b
    sup = lambda a, c: float(np.mean([pulse[min(len(pulse) - 1, max(0, int(round(t * 100))))] for t in b[a:c + 1]]))
    for _ in range(20):
        runs = _runs(b, tol, min_run); changed = False
        for (a0, c0), r in zip(runs[:-1], runs[1:]):
            if not 0 < r[0] - c0 <= max_wobble: continue
            P0 = float(np.median(np.diff(b[a0:c0 + 1]))); dev = (b[r[0]] - b[a0]) / P0; dev = dev - np.round(dev)
            if abs(dev) <= mis: continue
            s0, s1 = sup(a0, c0), sup(*r)
            if DEBUG_W is not None: DEBUG_W.append((round(float(b[a0]), 1), round(float(b[c0]), 1), round(float(b[r[0]]), 1), round(float(b[r[1]]), 1), round(s0, 2), round(s1, 2), round(float(dev), 2)))
            if max(s0, s1) < ratio * min(s0, s1): continue
            if s0 >= s1:   # anterior vence: refaz de c0 ate o fim da seguinte
                n = int(round((b[r[1]] - b[c0]) / P0)); b = np.r_[b[:c0], b[c0] + P0 * np.arange(0, n + 1), b[r[1] + 1:]]
            else:                        # seguinte vence: refaz da anterior ate o inicio da seguinte, para tras
                P1 = float(np.median(np.diff(b[r[0]:r[1] + 1]))); n = int(round((b[r[0]] - b[a0]) / P1)); b = np.r_[b[:a0], b[r[0]] - P1 * np.arange(n, 0, -1), b[r[0]:]]
            changed = True; break
        if not changed: break
    return b

# ---- T1G: deslize de grade (criterio geral; substitui o uso de regularize com ratio) ----
SLIP_ON = True            # False desliga
SLIP_DEV, SLIP_MIN_N = 0.05, 3   # (a) >= 3 intervalos SEGUIDOS, mesmo sinal, desviando > 5% do periodo global
SLIP_DP = 0.03            # (a) tempo estavel: periodo das corridas vizinhas igual (< 3%)
SLIP_LOW = 0.25           # (b) regiao de baixa confianca: suporte de pulso medio de AMBAS as corridas vizinhas < 0,25 x media do envelope de pulso da faixa (Turn 1,5/0,9 x media 16; Mambo 8,8; Idaho 6,8)
SLIP_GAIN = 1.2           # (b) a grade vencedora (anterior estendida x seguinte para tras) precisa ter suporte (pulso + banda larga, max em +-10 ms) >= 1,2 x o da perdedora
DEBUG_S = None

def slip_fix(beats, pulse, env, dev=SLIP_DEV, min_n=SLIP_MIN_N, dp=SLIP_DP, low=SLIP_LOW, gain=SLIP_GAIN, tol=WOBBLE_TOL, max_wobble=WOBBLE_MAX, mis=WOBBLE_MIS, min_run=4):
    """T1G: corrige deslize de grade do rastreador DP so quando TODOS valem: (a) entre duas corridas regulares ha um trecho (<= max_wobble intervalos) com >= min_n intervalos seguidos
    do mesmo sinal desviando > dev do periodo global (batidas comprimidas/esticadas) E as duas corridas tem o mesmo periodo (|dP| < dp: tempo constante) E ficam desalinhadas > mis periodo;
    (b) as duas corridas estao em regiao de baixa confianca (suporte de pulso < low x media da faixa) E a grade de uma delas (estendida sobre o trecho) tem suporte de pulso+banda larga >= gain x o
    das batidas rastreadas no trecho. Vence a grade de maior suporte; a outra + o trecho sao refeitos nela. Caso contrario devolve as batidas inalteradas (Mambo/Idaho/Ja Rule/Psycho etc. nao passam em (a)/(b))."""
    b = np.asarray(beats, float).copy()
    if len(b) < 2 * min_run + 2: return b
    at = lambda e, ts: float(np.mean([e[min(len(e) - 1, max(0, int(round(t * 100))))] for t in ts])) if len(ts) else 0.0
    mx = lambda e, ts: float(np.mean([e[max(0, int(round(t * 100)) - 1):int(round(t * 100)) + 2].max() if 0 <= int(round(t * 100)) < len(e) else 0.0 for t in ts])) if len(ts) else 0.0   # T1G: suporte tolerante (max em +-10 ms): a amostra pontual e fragil a erro de periodo
    S = lambda ts: mx(pulse, ts) + mx(env, ts)
    for _ in range(20):
        runs = _runs(b, tol, min_run); changed = False; Pg = float(np.median(np.diff(b))); G = float(np.mean(pulse))
        for (a0, c0), r in zip(runs[:-1], runs[1:]):
            if not 0 < r[0] - c0 <= max_wobble: continue
            fit = lambda i, j: np.polyfit(np.arange(j - i + 1), b[i:j + 1], 1)   # T1G: periodo = inclinacao do ajuste linear (a mediana dos intervalos e quantizada em 10 ms: 0,450 x 0,4553 real = deriva de 1,2%)
            f0, f1 = fit(a0, c0), fit(r[0], r[1]); P0, P1 = float(f0[0]), float(f1[0]); x0, x1 = float(np.polyval(f0, c0 - a0)), float(np.polyval(f1, 0))
            d = (x1 - float(np.polyval(f0, 0))) / P0; d = d - np.round(d)
            if abs(d) <= mis or abs(P1 / P0 - 1) >= dp: continue
            wi = np.diff(b[c0:r[0] + 1]) / Pg - 1; sg = np.sign(wi) * (np.abs(wi) > dev); best = cur = 0
            for s in sg: cur = cur + 1 if (s != 0 and cur and s == last) else (1 if s != 0 else 0); last = s; best = max(best, cur)
            ok_a = best >= min_n; p0, p1 = at(pulse, b[a0:c0 + 1]), at(pulse, b[r[0]:r[1] + 1]); ok_low = max(p0, p1) < low * G
            w = b[c0:r[0] + 1]; ext = x0 + P0 * np.arange(0, int(round((x1 - x0) / P0)) + 1); back = x1 - P1 * np.arange(int(round((x1 - x0) / P1)), -1, -1)
            sw, se, sb = S(w), S(ext), S(back); ok_gain = max(se, sb) >= gain * min(se, sb)   # T1G: o trecho rastreado sempre ganha (o DP escolhe maximos); decide-se entre as DUAS grades (anterior x seguinte), vencedora com margem >= gain
            if DEBUG_S is not None: DEBUG_S.append(dict(t=(round(float(b[a0]), 1), round(float(b[c0]), 1), round(float(b[r[0]]), 1), round(float(b[r[1]]), 1)), best=best, a=bool(ok_a), p=(round(p0, 2), round(p1, 2), round(G, 2)), low=bool(ok_low), s=(round(sw, 2), round(se, 2), round(sb, 2)), gain=bool(ok_gain)))
            if not (ok_a and ok_low and ok_gain): continue
            if se >= sb: n = int(round((b[r[1]] - x0) / P0)); b = np.r_[b[:c0], x0 + P0 * np.arange(0, n + 1), b[r[1] + 1:]]
            else: n = int(round((x1 - float(np.polyval(f0, 0))) / P1)); b = np.r_[b[:a0], x1 - P1 * np.arange(n, 0, -1), b[r[0]:]]
            changed = True; break
        if not changed: break
    return b
