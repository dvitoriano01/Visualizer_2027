"""Grade metrica: subdivisoes (16avos, tercinas, 32avos), fase do compasso (4/4 ou 2/2), frases de 4/8/16 compassos, e 'empurrao' de eventos para a grade."""
import numpy as np

def extend_beats(beats, dur):
    """Estende as batidas rastreadas ate 0 e dur usando o periodo local."""
    b = list(beats); p0 = np.median(np.diff(b[:8])); p1 = np.median(np.diff(b[-8:]))
    while b[0] - p0 > -1e-9: b.insert(0, b[0] - p0)
    while b[-1] + p1 < dur + p1: b.append(b[-1] + p1)
    return np.array(b)

def subdivision_times(beats, per_beat):
    """Tempos de grade: cada intervalo entre batidas dividido em 'per_beat' partes (4=16avos, 3=tercinas, 8=32avos). Retorna (tempos, indice_da_batida, posicao_na_batida)."""
    t, bi, ps = [], [], []
    for k in range(len(beats) - 1):
        for j in range(per_beat): t.append(beats[k] + (beats[k + 1] - beats[k]) * j / per_beat); bi.append(k); ps.append(j)
    return np.array(t), np.array(bi), np.array(ps)

def beat_strength(beats, times, strengths, win=0.04):
    """Forca media dos eventos (times/strengths) proximos de cada batida (+-win s)."""
    t = np.asarray(times); s = np.asarray(strengths); out = np.zeros(len(beats))
    if len(t) == 0: return out
    for i, b in enumerate(beats):
        m = np.abs(t - b) <= win; out[i] = s[m].sum() if m.any() else 0.0
    return out

def bar_phase(beats, ev, meter=4):
    """Fase do compasso (0..meter-1): qual batida e o tempo 1. 4/4: kick forte em 1 e 3, snare em 2 e 4 (ev = {'kick':(t,s), 'snare':(t,s)}).
    Pontua cada fase p por  kick(1,3) - kick(2,4) + snare(2,4) - snare(1,3), normalizado."""
    kb = beat_strength(beats, *ev['kick']); sb = beat_strength(beats, *ev['snare']); best = (-1e9, 0); scores = []
    for p in range(meter):
        idx = np.arange(len(beats)); rel = (idx - p) % meter
        odd = np.isin(rel, [0, 2]) if meter == 4 else (rel == 0); even = ~odd
        s = (kb[odd].mean() - kb[even].mean()) + (sb[even].mean() - sb[odd].mean()) if meter == 4 else (kb[odd].mean() - kb[even].mean())
        scores.append(float(s)); best = max(best, (s, p))
    sc = np.array(scores); conf = float((sc.max() - np.sort(sc)[-2]) / (np.abs(sc).max() + 1e-9)) if meter > 1 else 0.0
    return int(best[1]), conf

def phrases(beats, phase, energy_t, energy_v, meter=4, candidates=(4, 8, 16)):
    """Agrupa compassos em frases. Pontua cada comprimento L e fase de compasso q pela MUDANCA de energia nas fronteiras (media da diferenca absoluta
    entre os 2 compassos antes e depois) comparada ao meio dos blocos; retorna o melhor L e a lista de tempos de inicio de frase."""
    bars = beats[phase::meter]; nb = len(bars) - 1
    if nb < 8: return None
    e = np.array([np.mean(energy_v[(energy_t >= bars[i]) & (energy_t < bars[i + 1])]) if ((energy_t >= bars[i]) & (energy_t < bars[i + 1])).any() else 0 for i in range(nb)])
    best = None
    for L in candidates:
        if nb < 2 * L: continue
        for q in range(L):
            idx = np.arange(q, nb - 1, L); idx = idx[(idx >= 2) & (idx + 2 <= nb)]
            if len(idx) < 2: continue
            nov = np.mean([abs(e[i:i + 2].mean() - e[i - 2:i].mean()) for i in idx])
            inner = np.mean([abs(e[i + L // 2:i + L // 2 + 2].mean() - e[i + L // 2 - 2:i + L // 2].mean()) for i in idx if i + L // 2 + 2 <= nb]) if L >= 4 else 0
            sc = nov - inner
            if best is None or sc > best[0] + 1e-9 * L: best = (sc, L, q)
    if best is None: return None
    _, L, q = best; return dict(bars_per_phrase=L, phrase_starts=[float(bars[i]) for i in range(q, nb, L)], score=float(best[0]))

def snap_events(times, strengths, grid_t, tol=0.03, alpha=0.7):
    """Empurra cada evento para o ponto de grade mais proximo se |dist| <= tol: t' = t + alpha*(g - t). Retorna (novos tempos, flag na_grade, indice_grade)."""
    t = np.asarray(times, float); out = t.copy(); on = np.zeros(len(t), bool); gi = np.full(len(t), -1)
    for k, x in enumerate(t):
        j = int(np.argmin(np.abs(grid_t - x))); d = grid_t[j] - x
        if abs(d) <= tol: out[k] = x + alpha * d; on[k] = True; gi[k] = j
    return out, on, gi

def position_index(times, beats_ext, phase, meter=4, per=4, tol=0.03):
    """Posicao de cada evento no compasso: 0..meter*per-1 (ex.: 16 avos de um compasso 4/4), ou -1 se estiver fora da grade (> tol da subdivisao mais proxima)."""
    gt, bi, ps = subdivision_times(beats_ext, per); out = np.full(len(times), -1, int)
    for k, x in enumerate(times):
        j = int(np.argmin(np.abs(gt - x)))
        if abs(gt[j] - x) <= tol: out[k] = ((bi[j] - phase) % meter) * per + ps[j]
    return out

def profile_filter(strengths, pos, nbins, theta, s_high=1.0):
    """Perfil metrico por classe aprendido da propria faixa: histograma ponderado pela forca dos eventos por posicao no compasso (-1 = fora da grade, bin extra).
    Mantem o evento se prior(pos) >= theta * max(prior) OU forca >= s_high. Retorna mascara booleana e o perfil normalizado."""
    s = np.asarray(strengths, float); h = np.zeros(nbins + 1)
    for p, w in zip(pos, s): h[p if p >= 0 else nbins] += w
    pr = h / (h.max() + 1e-9); keep = np.array([pr[p if p >= 0 else nbins] >= theta or w >= s_high for p, w in zip(pos, s)], bool)
    return keep, pr
