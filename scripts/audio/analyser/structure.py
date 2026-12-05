"""Estrutura musical a partir da MIX (EXPERIMENT 2026-12-05): tempo 1 do compasso, frases de 4/8/16 compassos, secoes e drops/breakdowns.
Entrada: x (mono float), sr e as batidas JA rastreadas (tempo.track + grid.extend_beats). Usa librosa (lab_env).
Ideia central do tempo 1: em musica pop/eletronica a HARMONIA (acorde e nota do baixo) troca no tempo 1; o par kick(1,3)/snare(2,4) so separa
par x impar. Combinamos pistas por fase (0..3) com pesos fixos (nada ajustado na Sweet; ver docs/sessions/PROGRESSO_FABLE_A.md)."""
import numpy as np

SR = 22050; HOP = 512
SEC_PCT, SEC_FLOOR = 75, 0.12   # secoes: percentil local da novidade e piso (0 = limiar global antigo 0,35)
CUE_W = dict(harm=1.0, bass=1.0, drum=0.5, nov=0.5)   # pesos das pistas do tempo 1 (escolhidos a priori, nao ajustados no gabarito)
TIMBRE_W = 0.25   # peso do TIMBRE por compasso na novidade das secoes (0 = desligado). Medido em test_music_sections_timbre.py: fronteiras 15/35 -> 17/35 (Idaho 0,31->0,44, Mambo 0,5->1,0, Love Missile 0,54->0,46; Sweet igual); escolhido entre 7 variantes NOS MESMOS dados (risco de sobreajuste)
PARITY_SEP = 0.8   # trava de paridade no tempo 1 local: se a separabilidade da bateria (kick x snare) >= este valor, saltos de 1 ou 3 tempos sao proibidos (None = desligada). Medido (test_music_downbeat_variants.py): Ja Rule (escuta) 0,81 -> 1,00, 0 saltos; nenhuma outra faixa muda com 0,5/0,8/1,0 (Sweet 0,21 e Blue Monday 0,23 ficam livres p/ cortes)
NOV_K = 2   # meia-largura (compassos) do kernel de novidade. SEC1 (test_music_sections_sec1.py): k=4 -> 17/35 fronteiras; k=2 -> 23/35 (+/-1 compasso; precisao 22/51 vs 17/40, mesma taxa), melhora em 3 de 4 faixas e nunca piora; k=3/6/8 piores
MIN_ADV = 1.5   # T1F: trecho de fase diferente da dominante so permanece se ganhar >= MIN_ADV de evidencia POR COMPASSO sobre a fase dominante (None = desligado). Medido em test_t1f_seg.py: trechos reais espurios 0,7-1,2 (Falco, Psycho, Usher); trechos reais de Hey Ya 4,6
DEBUG_E = None   # dict opcional preenchido com E e o caminho do Viterbi (diagnostico)
MIN_SEG_BARS = 8   # T1F: um trecho de fase constante menor que isto (compassos) entre/antes de outra fase e absorvido pelo vizinho mais longo (None = desligado). Escuta do usuario 2026-12-05: Turn The Lights Off e Psycho Killer 'deslocam' (o UM muda de batida no meio); so ha troca de fase com evidencia SUSTENTADA
TIMBRE_SEL = dict(all=slice(0, 20), mfcc=slice(0, 13), contrast=slice(13, 20)); TIMBRE_DIMS = 'contrast'   # contraste espectral (7); MFCC piora o Love Missile

def _lr():
    import lab_env, librosa  # noqa: F401
    return librosa

def beat_features(x, sr, beats):
    """Features sincronizadas por batida (segmento [b_i, b_i+1)). Retorna dict de arrays (n_beats-1 colunas) + curvas por quadro."""
    librosa = _lr(); y = librosa.resample(np.asarray(x, np.float32), orig_sr=sr, target_sr=SR) if sr != SR else np.asarray(x, np.float32)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP)); f = librosa.fft_frequencies(sr=SR, n_fft=2048); L = np.log1p(20 * S)
    chroma = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz('C2'), n_octaves=6)
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz('C1'), n_bins=36))   # C1..B3: regiao do baixo
    bchroma = C.reshape(3, 12, -1).sum(0)
    flux = lambda lo, hi: np.maximum(np.diff(L[(f >= lo) & (f < hi)], axis=1, prepend=L[(f >= lo) & (f < hi), :1]), 0).sum(0)
    low, mid, high = flux(30, 150), flux(1500, 6000), flux(6000, 11000)
    mf = librosa.feature.mfcc(S=librosa.power_to_db(librosa.feature.melspectrogram(S=S ** 2, sr=SR, n_mels=64)), n_mfcc=14)[1:]   # timbre (sem c0 = volume)
    sc = librosa.feature.spectral_contrast(S=S, sr=SR, fmin=100.0, n_bands=6)
    rms = librosa.feature.rms(S=S)[0]; bass_e = S[(f >= 30) & (f < 250)].sum(0); hi_e = S[(f >= 4000)].sum(0)
    edges = [30, 150, 500, 1500, 4000, 8000, 11000]   # 6 bandas: nivel (dB) e fluxo (densidade de ataques) por banda -> presenca de bateria/baixo/voz por compasso
    BL = np.array([L[(f >= lo) & (f < hi)].mean(0) for lo, hi in zip(edges[:-1], edges[1:])])
    BF = np.array([np.maximum(np.diff(L[(f >= lo) & (f < hi)], axis=1, prepend=L[(f >= lo) & (f < hi), :1]), 0).sum(0) for lo, hi in zip(edges[:-1], edges[1:])])
    n = min(chroma.shape[1], C.shape[1], S.shape[1]); fr = librosa.time_to_frames(beats, sr=SR, hop_length=HOP); fr = np.clip(fr, 0, n - 1)
    def sync(M, agg=np.mean):
        M = np.atleast_2d(M)[:, :n]; out = np.zeros((M.shape[0], len(fr) - 1))
        for i in range(len(fr) - 1):
            a, b = fr[i], max(fr[i + 1], fr[i] + 1); out[:, i] = agg(M[:, a:b], axis=1)
        return out
    def at_beat(v, w=2):   # pico perto da batida (+-w quadros)
        return np.array([v[max(0, k - w):k + w + 1].max() if k < len(v) else 0 for k in fr[:-1]])
    return dict(beats=np.asarray(beats), chroma=sync(chroma, np.median), bchroma=sync(bchroma, np.median), low=at_beat(low[:n]), mid=at_beat(mid[:n]),
                high=at_beat(high[:n]), rms=sync(rms)[0], bass_e=sync(bass_e)[0], hi_e=sync(hi_e)[0], frame_t=librosa.frames_to_time(np.arange(n), sr=SR, hop_length=HOP),
                frame_rms=rms[:n], frame_chroma=chroma[:, :n], timbre=sync(np.r_[mf, sc]), bands=sync(BL), bflux=sync(BF))

def _change(M):
    M = M / (np.linalg.norm(M, axis=0, keepdims=True) + 1e-9); return np.r_[0, 1 - (M[:, 1:] * M[:, :-1]).sum(0)]

def _phase_vec(v, meter=4):
    """Media de v nas batidas de cada fase p (batida i e tempo 1 se (i-p)%meter==0) menos a media geral; escala pelo desvio das 4 medias."""
    i = np.arange(len(v)); m = np.array([v[(i - p) % meter == 0].mean() if ((i - p) % meter == 0).any() else 0 for p in range(meter)])
    m = m - m.mean(); return m / (np.abs(m).max() + 1e-9), float(np.abs(m).max() / (v.std() + 1e-9))

def downbeat_phase(F, meter=4, weights=CUE_W):
    """Fase do compasso por pistas combinadas. Retorna (fase, confianca 0..1, detalhes por pista).
    harm = troca de chroma geral; bass = troca de chroma do baixo (C1..B3); drum = kick no tempo (1,3) e snare em (2,4) (so par/impar);
    nov = novidade de energia em escala de compasso (4 batidas antes x depois): secoes comecam no tempo 1."""
    harm = _change(F['chroma']); bass = _change(F['bchroma']) * (F['bass_e'] / (np.percentile(F['bass_e'], 95) + 1e-9)).clip(0, 1)
    k = F['low'] / (F['low'].std() + 1e-9); s = F['mid'] / (F['mid'].std() + 1e-9); drum_b = k - s       # kick-snare na batida
    e = np.log1p(F['rms'] / (np.median(F['rms']) + 1e-9)); nov = np.array([abs(e[i:i + 4].mean() - e[max(0, i - 4):i].mean()) if i >= 4 and i + 4 <= len(e) else 0 for i in range(len(e))])
    cues = {}
    for name, v in (('harm', harm), ('bass', bass), ('nov', nov)): cues[name] = _phase_vec(v, meter)
    dv, ds = _phase_vec(drum_b, meter); dv2 = np.array([dv[p] + dv[(p + 2) % meter] for p in range(meter)]) / 2 if meter == 4 else dv; cues['drum'] = (dv2, ds)
    tot = sum(weights[c] * cues[c][0] * min(1.0, cues[c][1]) for c in cues)
    o = np.sort(tot); conf = float((o[-1] - o[-2]) / (np.abs(tot).sum() + 1e-9))
    return int(np.argmax(tot)), conf, {c: [round(float(u), 3) for u in cues[c][0]] + [round(cues[c][1], 3)] for c in cues} | {'total': [round(float(u), 3) for u in tot]}

def _merge_short(st, meter, min_beats):
    """Absorve trechos de fase constante com menos de min_beats batidas no vizinho MAIS LONGO (repete ate nao haver). st = posicao por batida."""
    n = len(st); off = (np.arange(n) - st) % meter
    while True:
        cut = [0] + [i for i in range(1, n) if off[i] != off[i - 1]] + [n]; seg = list(zip(cut[:-1], cut[1:]))
        if len(seg) < 2: break
        L = [b - a for a, b in seg]; k = int(np.argmin(L))
        if L[k] >= min_beats: break
        nb = [j for j in (k - 1, k + 1) if 0 <= j < len(seg)]; j = max(nb, key=lambda j: L[j]); off[seg[k][0]:seg[k][1]] = off[seg[j][0]]
    return (np.arange(n) - off) % meter

def downbeat_track(F, meter=4, weights=CUE_W, eps=0.03, guard=True, parity_sep=PARITY_SEP, min_seg_bars=MIN_SEG_BARS):   # guard+eps medidos: 4 faixas reais F 0,748 (global 0,741; sem trava 0,58), Sweet editada 0,68 (global 0,47)   # eps=0,03: recupera 3/3 cortes controlados na Sweet sem saltos espurios (test_music_structure)
    """Tempo 1 LOCAL (Viterbi): estado = posicao da batida no compasso (0 = tempo 1); avanca 1 por batida, salto raro (eps) para absorver batida
    pulada pelo rastreador ou edicao (compasso cortado). Evidencia por batida = pistas z-normalizadas, pesadas pela separabilidade GLOBAL de cada
    pista (a mesma de downbeat_phase), para que uma pista que nao separa fases nesta faixa (ex.: bateria na Sweet) nao mande.
    Retorna (indices das batidas que sao tempo 1, posicao por batida, n_saltos)."""
    ph, conf, cues = downbeat_phase(F, meter, weights); rel = {c: min(1.0, cues[c][-1]) for c in ('harm', 'bass', 'nov', 'drum')}
    harm = _change(F['chroma']); bass = _change(F['bchroma']) * (F['bass_e'] / (np.percentile(F['bass_e'], 95) + 1e-9)).clip(0, 1)
    k = F['low'] / (F['low'].std() + 1e-9); sn = F['mid'] / (F['mid'].std() + 1e-9); drum_b = k - sn
    e = np.log1p(F['rms'] / (np.median(F['rms']) + 1e-9)); nov = np.array([abs(e[i:i + 4].mean() - e[max(0, i - 4):i].mean()) if i >= 4 and i + 4 <= len(e) else 0 for i in range(len(e))])
    def zc(v, pair=False):   # escala CONSISTENTE com downbeat_phase: (v - media) / contraste de fase da pista -> soma por fase = vetor global normalizado
        i = np.arange(len(v)); m = np.array([v[(i - p) % meter == 0].mean() for p in range(meter)])
        if pair and meter == 4: m = np.array([(m[p] + m[(p + 2) % meter]) / 2 for p in range(meter)])
        return (v - v.mean()) / (np.abs(m - m.mean()).max() + 1e-9)
    db = weights['harm'] * rel['harm'] * zc(harm) + weights['bass'] * rel['bass'] * zc(bass) + weights['nov'] * rel['nov'] * zc(nov); dr = weights['drum'] * rel['drum'] * zc(drum_b, True) / 2
    n = len(db); E = np.zeros((n, meter))
    E[:, 0] = db + dr
    if meter == 4: E[:, 2] = dr; E[:, 1] = -dr; E[:, 3] = -dr
    la, lj = np.log(1 - eps), np.log(eps / (meter - 1)); D = np.zeros((n, meter)); Bk = np.zeros((n, meter), int); D[0] = E[0]
    lock = parity_sep is not None and meter == 4 and cues['drum'][-1] >= parity_sep   # bateria com kick/snare bem separados: salto so de 2 tempos (paridade fixa)
    LJ = np.array([[lj if not (lock and (s_ - j - 1) % 2) else -1e9 for s_ in range(meter)] for j in range(meter)])   # LJ[j, s_]: de j para s_ (salto)
    for i in range(1, n):
        for s_ in range(meter):
            prev = (s_ - 1) % meter; c = D[i - 1] + LJ[:, s_]; c[prev] = D[i - 1, prev] + la; j = int(np.argmax(c)); D[i, s_] = c[j] + E[i, s_]; Bk[i, s_] = j
    st = np.zeros(n, int); st[-1] = int(np.argmax(D[-1]))
    for i in range(n - 1, 0, -1): st[i - 1] = Bk[i, st[i]]
    if DEBUG_E is not None: DEBUG_E['E'] = E; DEBUG_E['st0'] = st.copy()
    if min_seg_bars: st = _merge_short(st, meter, int(min_seg_bars * meter))
    if MIN_ADV and min_seg_bars:
        off = (np.arange(n) - st) % meter; dom_o = int(np.bincount(off).argmax()); cut = [0] + [i for i in range(1, n) if off[i] != off[i - 1]] + [n]
        for a, c in zip(cut[:-1], cut[1:]):
            if off[a] != dom_o:
                idx = np.arange(a, c); adv = (E[idx, (idx - off[a]) % meter].sum() - E[idx, (idx - dom_o) % meter].sum()) / (len(idx) / meter)
                if adv < MIN_ADV: st[a:c] = (idx - dom_o) % meter
    jumps = int(np.sum(st[1:] != (st[:-1] + 1) % meter)); dom = int(np.bincount((np.arange(n) - st) % meter).argmax())
    if guard and dom != ph:   # trava: o rastreamento local so vale se a fase dominante dele concorda com a global (Mambo: salto espurio derrubava F 0,99 -> 0,20)
        st = (np.arange(n) - ph) % meter; jumps = 0
    return np.where(st == 0)[0], st, jumps

def bar_features(F, db_idx, meter=4):
    """Agrega features por compasso; compasso k = batidas [db_idx[k], db_idx[k+1]) (aceita compassos irregulares apos salto)."""
    ed = list(db_idx) + [min(len(F['rms']), db_idx[-1] + meter)] if len(db_idx) else []
    seg = [(a, b) for a, b in zip(ed[:-1], ed[1:]) if b > a]; nb = len(seg)
    ch = np.array([F['chroma'][:, a:b].mean(1) for a, b in seg]); bc = np.array([F['bchroma'][:, a:b].mean(1) for a, b in seg])
    lv = lambda v: np.array([np.log1p(v[a:b].mean() / (np.median(v) + 1e-9)) for a, b in seg])
    en = np.c_[lv(F['rms']), lv(F['bass_e']), lv(F['hi_e']), lv(F['low']), lv(F['mid']), lv(F['high'])]
    nz = lambda M: M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)
    T = np.array([F['timbre'][:, a:b].mean(1) for a, b in seg]) if 'timbre' in F else np.zeros((nb, 0))
    T = (T - T.mean(0)) / (T.std(0) + 1e-9)   # z por dimensao (13 MFCC + 7 contraste); bar_novelty escolhe as dimensoes e reescala
    return dict(t=F['beats'][[a for a, _ in seg]], chroma=nz(ch), bchroma=nz(bc), energy=en, timbre=T, nb=nb)

def bar_novelty(B, k=None, timbre_w=None, timbre_sel=None):
    """Novidade por compasso (kernel xadrez de Foote, meia-largura k compassos) sobre energia + chroma. Valor no compasso i = mudanca entre [i-k,i) e [i,i+k)."""
    k = NOV_K if k is None else k
    E = (B['energy'] - B['energy'].mean(0)) / (B['energy'].std(0) + 1e-9); X = np.c_[E, 2 * B['chroma'], B['bchroma']]
    tw = TIMBRE_W if timbre_w is None else timbre_w
    if tw > 0 and B.get('timbre') is not None and B['timbre'].shape[1]:
        T = B['timbre'][:, TIMBRE_SEL[timbre_sel or TIMBRE_DIMS]]; X = np.c_[X, tw * T * np.sqrt(6.0 / T.shape[1])]   # norma comparavel a das 6 de energia
    n = len(X); nov = np.zeros(n)
    for i in range(1, n):
        a, b = X[max(0, i - k):i], X[i:min(n, i + k)]
        if len(a) and len(b): nov[i] = np.linalg.norm(a.mean(0) - b.mean(0))
    return nov / (nov.max() + 1e-9)

def _peaks(nov):
    """So os picos locais (+-1 compasso) da novidade; o resto vira 0 (evita que o 'borrado' depois de uma mudanca puxe a grade)."""
    p = np.zeros_like(nov)
    for i in range(len(nov)):
        if nov[i] >= nov[max(0, i - 1):i + 2].max(): p[i] = nov[i]
    return p

def phrase_grid(nov, max_l=16):
    """Melhor deslocamento q da grade de frases (compassos) supondo hierarquia 4 < 8 < 16: pontua os PICOS de novidade nas fronteiras com pesos 1/2/3.
    Retorna (q, L dominante, contrastes). L dominante = comprimento cujas fronteiras tem novidade (picos) media mais acima do resto."""
    pk = _peaks(nov); n = len(nov); best = (-1e9, 0); idx = np.arange(n)
    for q in range(max_l):
        r = (idx - q) % 16; s = sum(w * pk[(r % L) == 0].mean() for L, w in ((4, 1.0), (8, 2.0), (16, 3.0)) if ((r % L) == 0).any())
        if s > best[0] + 1e-9: best = (s, q)
    q = best[1]; contrast = {}
    for L in (4, 8, 16):
        on = ((idx - q) % L) == 0
        contrast[L] = float(pk[on].mean() - pk[~on].mean()) if on.any() and (~on).any() and n >= 2 * L else -1
    Ld = max(contrast, key=lambda L: contrast[L] + 0.02 * (L == 8)); return q, Ld, contrast

def sections(B, nov, q, L, min_gap=4):
    """Fronteiras de secao = picos de novidade (>= 0,35 do maximo), puxados para a grade de 4 compassos (+-1) e com distancia minima.
    Rotula cada secao pelo nivel de energia (graves + agudos): 'breakdown' (sem graves/kick), 'build' (sobe), 'drop' (salto de graves/kick apos secao baixa), 'main'."""
    n = len(nov); thr = [min(0.35, max(SEC_FLOOR, np.percentile(nov[max(0, i - 16):i + 17], SEC_PCT))) if SEC_PCT else 0.35 for i in range(n)]   # limiar ADAPTATIVO (+-16 compassos): faixas longas
    pk = [i for i in range(1, n - 1) if nov[i] >= nov[i - 1] and nov[i] >= nov[i + 1] and nov[i] >= thr[i]]
    snapped = []
    for i in sorted(pk, key=lambda i: -nov[i]):
        g = q + 4 * round((i - q) / 4); j = g if abs(g - i) <= 1 and 0 < g < n and nov[g] >= 0.7 * nov[i] else i
        if all(abs(j - s) >= min_gap for s in snapped): snapped.append(j)
    bd = [0] + sorted(snapped) + [n]; E = B['energy']; low = E[:, 1] + E[:, 3]; loud = E[:, 0]; out = []
    for a, b in zip(bd[:-1], bd[1:]): out.append(dict(bar0=int(a), bar1=int(b), low=float(low[a:b].mean()), loud=float(loud[a:b].mean())))
    lowm = np.median(low)
    for k, s in enumerate(out):
        s['label'] = 'main'
        if s['low'] < lowm - 0.35: s['label'] = 'breakdown'
        if k > 0 and s['low'] - out[k - 1]['low'] > 0.35 and out[k - 1]['low'] < lowm: s['label'] = 'drop'
        if k + 1 < len(out) and s['label'] != 'drop' and out[k + 1]['low'] - s['low'] > 0.35 and (low[s['bar1'] - 1] - low[s['bar0']]) > 0.1: s['label'] = 'build' if s['label'] != 'breakdown' else 'breakdown'
    for k in range(1, len(out)):   # secao logo antes de um drop e mais forte que a anterior = build-up (subida antes do drop)
        if k + 1 < len(out) and out[k + 1]['label'] == 'drop' and out[k]['loud'] > out[k - 1]['loud'] + 0.1: out[k]['label'] = 'build'
    return out

JUMP_MAX_PER_BAR = 0.4   # mais de 1 salto a cada 2,5 compassos -> descarta o local (Turn The Lights Off: 20 saltos em 16 compassos; Hey Ya 5 em ~20 e legitimo: compassos de 2/4)
METER_MARGIN = 0.3   # 3/4 so se a autocorrelacao (harm+baixo+kick) em 3 batidas superar a de 4 por esta folga (test_music_meter.py: 4/4 reais folga 0,60..1,14 p/ 4; 3/4 editadas 0,82..1,35 p/ 3)

def meter_estimate(F, margin=None):
    """Compasso 3 x 4 pela periodicidade das pistas por batida: media da autocorrelacao normalizada nos atrasos m, 2m, 4m da troca de chroma,
    da troca do baixo e do kick; 3 so com folga (conservador: errar 4/4 para 3/4 quebra a musica mais comum). Retorna (meter, {3: s3, 4: s4})."""
    harm = _change(F['chroma']); bass = _change(F['bchroma']) * (F['bass_e'] / (np.percentile(F['bass_e'], 95) + 1e-9)).clip(0, 1); k = F['low'] / (F['low'].std() + 1e-9)
    sc = {}
    for m in (3, 4):
        tot = 0.0
        for v in (harm, bass, k):
            v = v - v.mean(); den = (v * v).sum() + 1e-9; tot += float(np.mean([(v[L:] * v[:-L]).sum() / den for L in (m, 2 * m, 4 * m) if L < len(v)] or [0]))
        sc[m] = round(tot, 3)
    mg = METER_MARGIN if margin is None else margin
    return (3 if sc[3] - sc[4] >= mg else 4), sc

def analyse_structure(x, sr, beats, meter=None):
    """-> dict(downbeats_s, bar_phase, bar_phase_confidence, cues, phrases{4,8,16: inicios em s}, phrase_offset_bars, phrase_len, sections)."""
    F = beat_features(x, sr, beats); msc = None
    if meter is None: meter, msc = meter_estimate(F)
    ph, conf, cues = downbeat_phase(F, meter); dbi, pos, jumps = downbeat_track(F, meter); fallback = False
    if jumps > JUMP_MAX_PER_BAR * len(pos) / meter:   # salvaguarda: saltos demais = rastreamento local perdido -> fase global (tempo 1 regular)
        pos = (np.arange(len(pos)) - ph) % meter; dbi = np.where(pos == 0)[0]; jumps = 0; fallback = True
    B = bar_features(F, dbi, meter); nov = bar_novelty(B)
    q, Ld, contrast = phrase_grid(nov); bt = B['t']; P = float(np.median(np.diff(bt))) if len(bt) > 1 else 0
    tb = lambda i: float(bt[i]) if i < len(bt) else float(bt[-1] + (i - len(bt) + 1) * P)
    secs = sections(B, nov, q, Ld)
    for s in secs: s['t0'] = round(tb(s['bar0']), 4); s['t1'] = round(tb(s['bar1']), 4)
    return dict(meter=int(meter), meter_scores=msc, downbeat_fallback=fallback, downbeats_s=[round(float(t), 4) for t in bt], bar_phase=ph, bar_phase_confidence=round(conf, 3), cues=cues, phase_jumps=jumps, phase_dominance=round(float(np.bincount((np.arange(len(pos)) - pos) % meter).max() / len(pos)), 3),
                harm_change=[round(float(v), 4) for v in _change(F['chroma'])], bar_novelty=[round(float(v), 3) for v in nov], phrase_offset_bars=int(q), phrase_len=int(Ld), phrase_contrast={str(k): round(v, 3) for k, v in contrast.items()},
                phrases={str(L): [round(tb(i), 4) for i in range(q % L, B['nb'], L)] for L in (4, 8, 16)}, sections=secs)
