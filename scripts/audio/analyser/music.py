"""Analise musical a partir da MIX (EXPERIMENT 2026-12-05): oitava do BPM (alternativas x2 / /2 com escolha pelo ritmo), chroma de leads,
tonalidade, baixo (notes.py) e estrutura (structure.py), juntando tudo no contrato do Data Engine (docs/DATA_ENGINE_CONTRATO.md, segundos).
Ponto de ligacao proposto (sem mudar pipeline.py): r = pipeline.analyse(...); r.update(analyse_music(x, sr, tempo=tempo.track(x, sr), grid=None, drums=r['events']))."""
import numpy as np
from . import notes as N, structure as S

SNARE_MID_MAX, KICK_MID_MIN = 0.3, 0.5   # T1F (ver tempo_octave); None-equivalente: SNARE_MID_MAX=-1 desliga o ramo novo
SLIP_FIX = True   # T1G: liga a correcao de deslize de grade (tempo.slip_fix). False desliga
NOTE = 'C C# D D# E F F# G G# A A# B'.split()
# Perfis de tonalidade (Krumhansl-Kessler; dominio publico em literatura de cognicao musical)
KK_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KK_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

def _lr():
    import lab_env, librosa  # noqa: F401
    return librosa

# ---------------- oitava do BPM ----------------
def snare_offbeat_ratio(beats, snare_t, snare_s=None):
    """Fracao (ponderada pela forca) dos snares que caem no CONTRATEMPO (meio da batida, fase 0,35..0,65) contra os que caem NA batida (fase < 0,15
    ou > 0,85). Se a batida estimada e a metade da real, o backbeat (2 e 4 reais) cai no contratempo."""
    b = np.asarray(beats); t = np.asarray(snare_t, float); w = np.ones(len(t)) if snare_s is None else np.asarray(snare_s, float); on = off = 0.0
    for x, ww in zip(t, w):
        i = np.searchsorted(b, x) - 1
        if i < 0 or i + 1 >= len(b): continue
        ph = (x - b[i]) / (b[i + 1] - b[i])
        if ph < 0.15 or ph > 0.85: on += ww
        elif 0.35 < ph < 0.65: off += ww
    return off / (on + off) if on + off > 0 else 0.0, on + off

def beat_rate(beats, times, tol=0.06):
    """Fracao das batidas (sem 1 s das pontas) que tem um evento a <= tol."""
    b = np.asarray(beats); t = np.asarray(times, float); b = b[(b > b[0] + 1) & (b < b[-1] - 1)] if len(b) > 4 else b
    return float(np.mean([np.any(np.abs(t - v) < tol) for v in b])) if len(t) and len(b) else 0.0

def tempo_octave(bpm, beats, drums=None, snare_min=0.75, kick_max=0.6, max_bpm=200.0, snare_mid_max=SNARE_MID_MAX, kick_mid_min=KICK_MID_MIN):
    """-> dict(bpm (escolhido), bpm_tracker, octave_alternatives [/2, x2], rule, snare_beat_rate, kick_beat_rate, snare_offbeat_ratio).
    DOBRA quando o rastreador travou no meio-tempo: o snare cai em quase TODA batida rastreada (>= snare_min) e o kick em poucas (<= kick_max).
    Medido (test_music_tempo_key.py): dnb/trap sinteticos 0,80-1,00; 17 faixas reais 0,33-0,68 (nenhuma dispara). Nunca divide automaticamente.
    NEGATIVO (2026-12-05): 'snare no contratempo' nao serve: o rastreador alinha as batidas NOS snares do dnb (contratempo 0,05-0,13)."""
    ts = lambda c: [e['t'] if isinstance(e, dict) else e[0] for e in (drums or {}).get(c, [])]
    sr_, kr_ = beat_rate(beats, ts('snare')), beat_rate(beats, ts('kick')); off, _ = snare_offbeat_ratio(beats, ts('snare')) if ts('snare') else (0.0, 0)
    out = dict(bpm_tracker=round(float(bpm), 2), snare_beat_rate=round(sr_, 3), kick_beat_rate=round(kr_, 3), snare_offbeat_ratio=round(float(off), 3), rule='tracker')
    mid = (b_[1:] + b_[:-1]) / 2 if (b_ := np.asarray(beats)).size > 2 else np.array([]); mid = mid[(mid > b_[0] + 1) & (mid < b_[-1] - 1)] if len(mid) else mid
    sm_, km_ = beat_rate(mid, ts('snare')) if len(mid) else 0.0, beat_rate(mid, ts('kick')) if len(mid) else 0.0   # taxa no MEIO entre batidas (T1F)
    out.update(snare_mid_rate=round(sm_, 3), kick_mid_rate=round(km_, 3))
    # T1F: o detector de kick e ruidoso em algumas faixas (Hey Ya: kick em 82% das batidas); a prova de meio-tempo e o snare em quase toda batida E quase nunca no meio
    # (snare_mid <= snare_mid_max) com kicks tambem no meio (>= kick_mid_min): backbeat 2 e 4 reais = batidas rastreadas, kick 1 e 3 = pontos medios. Hey Ya 0,77/0,17/0,66; nenhuma outra das 12 faixas do cache tem snare >= 0,60.
    if 2 * bpm <= max_bpm and sr_ >= snare_min and (kr_ <= kick_max or (sm_ <= snare_mid_max and km_ >= kick_mid_min)): out['bpm'] = round(2 * float(bpm), 2); out['rule'] = 'dobro (snare em toda batida, kick raro: meio-tempo)'
    else: out['bpm'] = round(float(bpm), 2)
    out['octave_alternatives'] = [round(out['bpm'] / 2, 2), round(out['bpm'] * 2, 2)]; return out

def double_beats(beats):
    """Insere o ponto medio entre batidas (usado quando a oitava escolhida e o dobro)."""
    b = np.asarray(beats); return np.sort(np.r_[b, (b[:-1] + b[1:]) / 2])

# ---------------- chroma e tonalidade ----------------
def leads_chroma(x, sr, beats=None, hop=512, sr_an=22050, _sh=None, fe=None):
    """Chroma harmonico SEM graves: HPSS (parte harmonica) e CQT a partir de C3 (tira baixo e kick). Retorna (t, chroma 12 x n) e, se beats, por batida.
    FE2: com fe (frontend.FrontEnd da mesma faixa) usa fe.harm_chroma() (calculado uma vez, compartilhado com vocal.lead_activity)."""
    librosa = _lr()
    if fe is not None: C = fe.harm_chroma(sr_an, hop)
    elif _sh is not None and _sh.get("C") is not None and hop == 512 and sr_an == 22050: C = _sh["C"]   # FE1: chroma harmonico ja calculado (compartilhado com vocal.lead_activity)
    else:
        y = librosa.resample(np.asarray(x, np.float32), orig_sr=sr, target_sr=sr_an) if sr != sr_an else np.asarray(x, np.float32)
        from .frontend import harmonic as _harm, CHROMA_FMAX; yh = _harm(y, sr_an, 2.0, CHROMA_FMAX)   # FE2: HPSS recortado (chroma ate B7)
        C = librosa.feature.chroma_cqt(y=yh, sr=sr_an, hop_length=hop, fmin=librosa.note_to_hz('C3'), n_octaves=5)
        if _sh is not None and hop == 512 and sr_an == 22050: _sh["C"] = C
    t = librosa.frames_to_time(np.arange(C.shape[1]), sr=sr_an, hop_length=hop)
    if beats is None: return t, C, None
    fr = np.clip(librosa.time_to_frames(beats, sr=sr_an, hop_length=hop), 0, C.shape[1] - 1)
    Cb = librosa.util.sync(C, fr, aggregate=np.median)[:, 1:len(beats)]; return t, C, Cb

def estimate_key(chroma_list, weights=None):
    """Tonalidade por correlacao com os perfis KK (24 tonalidades). chroma_list = matrizes 12 x n (ex.: leads e baixo), somadas com 'weights'.
    Retorna dict(key 'B minor', tonic, mode, score, second, margin, relative_ambiguous)."""
    w = weights or [1.0] * len(chroma_list); prof = sum(wi * (M / (M.sum(0, keepdims=True) + 1e-9)).mean(1) for wi, M in zip(w, chroma_list))
    sc = []
    for k in range(12):
        sc.append((np.corrcoef(prof, np.roll(KK_MAJ, k))[0, 1], k, 'major')); sc.append((np.corrcoef(prof, np.roll(KK_MIN, k))[0, 1], k, 'minor'))
    sc.sort(reverse=True); (s1, k1, m1), (s2, k2, m2) = sc[0], sc[1]
    rel = (m1 != m2) and ((k1 + 9) % 12 == k2 if m1 == 'major' else (k1 + 3) % 12 == k2)
    return dict(key='%s %s' % (NOTE[k1], m1), tonic=NOTE[k1], mode=m1, score=round(float(s1), 3), second='%s %s' % (NOTE[k2], m2), margin=round(float(s1 - s2), 3),
                relative_ambiguous=bool(rel), profile=[round(float(v), 4) for v in prof / prof.max()])

# ---------------- troca de acorde (EXPERIMENT 2026-12-05; test_music_chords.py: AUC 0,78 / corr 0,52 vs stems Bass+Other em 6 faixas) ----------------
def _chord_events(hc, beats, pct=75):
    """Eventos de troca de acorde: batidas com troca de chroma >= percentil 'pct' da faixa e pico local (+-1 batida); strength = valor / maximo."""
    hc = np.asarray(hc, float); beats = np.asarray(beats)
    if len(hc) < 3: return []
    thr = np.percentile(hc, pct); mx = hc.max() + 1e-9
    return [dict(t=round(float(beats[i]), 4), strength=round(float(hc[i] / mx), 3)) for i in range(1, len(hc)) if i < len(beats) and hc[i] >= thr and hc[i] >= hc[max(0, i - 1):i + 2].max()]

# ---------------- integracao ----------------
def analyse_music(x, sr, tempo, grid=None, drums=None, curves_fps=100, _sh=None, fe=None):
    """Analise musical completa no contrato (segundos). tempo = saida de analyser.tempo.track (bpm, beats); grid = None (usa grid.extend_beats) ou batidas
    ja estendidas; drums = events do pipeline (para filtro de kick do baixo e oitava do BPM). Retorna dict com chaves do contrato v0.2 + 'music'."""
    from . import grid as G
    dur = len(x) / sr
    if grid is not None: beats = np.asarray(grid)
    else:
        from . import tempo as T   # T1G: corrige deslize de grade (so dispara com o criterio geral de tempo.slip_fix)
        tb = tempo['beats']
        if SLIP_FIX and T.SLIP_ON: tb = T.slip_fix(tb, *T.onset_envs(x, sr))
        beats = G.extend_beats(tb, dur)
    oc = tempo_octave(tempo['bpm'], beats, drums)
    if oc['rule'].startswith('dobro'): beats = double_beats(beats)
    st = S.analyse_structure(x, sr, beats)
    kick = [e['t'] if isinstance(e, dict) else e[0] for e in (drums or {}).get('kick', [])] or None
    B = N.transcribe_bass(x, sr, kick_t=kick); post = B.pop('post')
    tl, Cl, Clb = leads_chroma(x, sr, beats, _sh=_sh, fe=fe); bpc, bvf = N.beat_pitch_class(B['frame_t'], B['frame_midi'], beats)
    bass_chroma = np.zeros((12, len(bpc)))
    for i, p in enumerate(bpc):
        if p >= 0: bass_chroma[p, i] = bvf[i]
    key = estimate_key([Clb, bass_chroma + 1e-6], [1.0, 0.5])
    tc = np.arange(0, dur, 1.0 / curves_fps)
    f0 = np.interp(tc, B['frame_t'], np.where(B['frame_midi'] >= 0, B['frame_midi'], 0).astype(float)); f0[np.interp(tc, B['frame_t'], (B['frame_midi'] < 0).astype(float)) > 0.5] = 0
    lc = np.array([np.interp(tc, tl, Cl[k]) for k in range(12)]); lc = lc / (lc.max(0, keepdims=True) + 1e-9)
    db = st['downbeats_s']
    return dict(
        tempo=dict(bpm=oc['bpm'], bpm_tracker=oc['bpm_tracker'], octave_alternatives=oc['octave_alternatives'], octave_rule=oc['rule'],
                   meter=st['meter'], meter_scores=st['meter_scores'], beats_s=[round(float(b), 4) for b in beats if 0 <= b <= dur], downbeats_s=db, bar_phase_confidence=st['bar_phase_confidence'], phase_jumps=st['phase_jumps'], downbeat_fallback=st['downbeat_fallback']),
        events=dict(bass_note=[dict(t=n[0], dur=round(n[1] - n[0], 4), midi=n[2], pc=NOTE[n[2] % 12], strength=n[3]) for n in B['notes']],
                    downbeat=[dict(t=t, strength=1.0) for t in db], chord_change=_chord_events(st['harm_change'], beats),
                    phrase_4=[dict(t=t) for t in st['phrases']['4']], phrase_8=[dict(t=t) for t in st['phrases']['8']], phrase_16=[dict(t=t) for t in st['phrases']['16']]),
        curves=dict(fps=curves_fps, bass_midi=[round(float(v), 2) for v in f0], bass_active=[int(v > 0) for v in f0],
                    leads_chroma=[[round(float(v), 3) for v in col] for col in lc.T]),
        music=dict(key=key, bass_beat_pc=[(NOTE[p] if p >= 0 else None) for p in bpc], sections=[dict(t0=s['t0'], t1=s['t1'], label=s['label'], bar0=s['bar0'], bar1=s['bar1']) for s in st['sections']],
                   phrase_len=st['phrase_len'], phrase_offset_bars=st['phrase_offset_bars'],
                   status=dict(downbeat='experimental (4 faixas c/ stems F 0,75; Sweet 1,00)', bass='experimental (altura/batida 0,84 em 6 faixas)', key='experimental (tonica 6/6, modo 4/6)', sections='experimental (Sweet rotulo/compasso 0,90; faixas longas fracas)')))

# ---------------- exportacao no contrato v0.2 (ponto de ligacao com a frente B; nao muda pipeline.py) ----------------
SCHEMA = '3dv.audio_analysis.v0.2'; LEADS_FPS = 25   # leads_chroma a 25 qps: 12 valores por quadro a 100 qps pesam ~3 MB numa faixa de 7 min (medido em test_music_export.py)

def _bar_pos16(t, beats, db):
    """Posicao de semicolcheia (0..15) no compasso, contada a partir do TEMPO 1 da analise musical (nao do grid.bar_phase antigo). None fora das batidas."""
    beats = np.asarray(beats); bidx = np.searchsorted(beats, np.asarray(db) - 1e-3); bpos = np.full(len(beats), -1)
    for k, i0 in enumerate(bidx):
        i1 = bidx[k + 1] if k + 1 < len(bidx) else len(beats); bpos[i0:i1] = np.arange(i1 - i0)
    out = []
    for tt in t:
        i = int(np.searchsorted(beats, tt + 1e-4, 'right') - 1)
        if i < 0 or i >= len(beats) - 1 or bpos[i] < 0: out.append(None); continue
        q = bpos[i] * 4 + int(round(4 * (tt - beats[i]) / (beats[i + 1] - beats[i]))); out.append(int(q % 16))
    return out

def to_v02(base, m, source=None, leads_fps=LEADS_FPS, params=None):
    """Junta a saida de pipeline.analyse (bateria: kick/snare/hat) e a de analyse_music num dict do contrato v0.2 (docs/DATA_ENGINE_CONTRATO.md).
    - tempo: o da analise musical (oitava decidida, tempo 1 local); bpm_comb do pipeline preservado.
    - events: kick/snare/hat do pipeline com bar_pos16 RECALCULADO pelo tempo 1 da analise musical (o do pipeline usa grid.bar_phase, que erra 1x3)
      + bass_note, downbeat, phrase_4/8/16.
    - curves: bass_midi/bass_active a curves.fps; leads_chroma reamostrado a leads_fps (curves.leads_chroma_fps).
    O exportador da frente B acrescenta as curvas de energia/bandas (energy, sub, ..., kick_env) e grava o arquivo."""
    tm = dict(m['tempo']); tm['bpm_comb'] = base.get('bpm_comb'); beats, db = tm['beats_s'], tm['downbeats_s']
    ev = {}
    for c in ('kick', 'snare', 'hat'):
        e = base['events'].get(c, []); p16 = _bar_pos16([d['t'] for d in e], beats, db)
        ev[c] = [dict(t=d['t'], strength=d['strength'], bar_pos16=p) for d, p in zip(e, p16)]
    ev.update(m['events'])
    cv = m['curves']; fps = cv['fps']; lc = np.asarray(cv['leads_chroma']); step = max(1, int(round(fps / leads_fps)))
    lc = lc[::step] if len(lc) else lc
    curves = dict(fps=fps, bass_midi=cv['bass_midi'], bass_active=cv['bass_active'], leads_chroma_fps=fps / step, leads_chroma=[[round(float(v), 2) for v in r] for r in lc])
    st = dict(m['music']['status']); st.update(kick='experimental', snare='experimental', hat='experimental')
    return dict(schema=SCHEMA, source=source or {}, meta=dict(analyser_version='0.2-music', params=params or {}, status=st,
                bar_pos16_ref='tempo 1 da analise musical (tempo.downbeats_s)'), tempo=tm, events=ev, curves=curves, music=m['music'])

def analyse_v02(x, sr, params, source=None, leads_fps=LEADS_FPS, x_lr=None, _F=None, _sh=None, fe=None):
    """Atalho ponta a ponta: pipeline.analyse (bateria) + tempo.track + analyse_music -> dict v0.2. x mono float, sr Hz, params = tuned5.json (D1, nmf_flux) ou tuned4.json."""
    from . import pipeline, tempo as T
    base = pipeline.analyse(x, sr, params, x_lr=None if x_lr is None else np.asarray(x_lr).T); tr = T.track(x, sr)   # pipeline quer (n, 2)
    drums = {c: [dict(t=e['t'], strength=e['strength']) for e in base['events'][c]] for c in base['events']}
    m = analyse_music(x, sr, tr, None, drums, _sh=_sh, fe=fe)
    src = dict(source or {}); src.setdefault('duration_s', round(len(x) / sr, 3)); src.setdefault('sample_rate', sr)
    J = to_v02(base, m, src, leads_fps, params)
    if x_lr is not None:   # canal de VOZ (precisa do estereo original): vocal.vocal_activity (V2 2026-12-05, so DSP, ridge+logistica)
        from . import vocal as V
        fps = J['curves']['fps']; va = V.vocal_activity(x_lr, sr, fps, _F=_F, variant='v3mix'); nn = int(round(len(x) / sr * fps))   # VOZ3 2026-12-05: real 0,740->0,762, VOZ2 0,755->0,766 (estimativa sem contaminacao v3mix_adj 0,763)
        fit = lambda v: np.r_[np.asarray(v, float), np.zeros(max(0, nn - len(v)))][:nn]
        J['curves']['vocal_env'] = [round(float(v), 3) for v in fit(va['env'])]
        J['curves']['vocal_conf'] = [round(float(v), 3) for v in fit(va['conf'])]
        J['curves']['vocal_active'] = [int(v > 0.5) for v in fit(va['conf'])]
        st = J['meta']['status']; st['vocal_env'] = 'experimental (vocal_activity: corr 0,70 / AUC 0,86 teste deixa-uma-fora, 6 faixas; stems ~ Demucs)'
        st['vocal_conf'] = st['vocal_active'] = 'experimental (logistica; acerto de quadros 0,67-0,91)'
    return J

# ---------------- canal de VOZ (EXPERIMENT 2026-12-05; test_music_vocal.py) ----------------
def vocal_env(x_lr, sr, fps=100):
    """Envelope de VOZ 0..1 a 'fps' a partir da MIX ESTEREO (2 x n): energia HARMONICA (HPSS) do MID em 300-3400 Hz menos a do SIDE (a voz costuma
    estar no centro; pads/synths largos se cancelam). Medido contra o stem Vocals em 6 faixas: correlacao 0,43, AUC de atividade 0,69 (FRACO:
    bom na Sweet/Mambo/Idaho, ruim em Candy/Freaky). NEGATIVO: modulacao silabica 3-8 Hz (AUC 0,47). Sem estereo real (mono duplicado) o side e zero."""
    librosa = _lr(); x_lr = np.asarray(x_lr, np.float32)
    if x_lr.ndim == 1: x_lr = np.vstack([x_lr, x_lr])
    hop = 220; SRv = hop * fps   # taxa multipla exata do fps (22,05 kHz com hop 220 dava 100,23 qps: a curva derivava ~0,5 s em 4 min; lag +5 vs stems)
    y = librosa.resample(x_lr, orig_sr=sr, target_sr=SRv) if sr != SRv else x_lr
    SL, SRr = librosa.stft(y[0], n_fft=2048, hop_length=hop), librosa.stft(y[1], n_fft=2048, hop_length=hop); f = librosa.fft_frequencies(sr=SRv, n_fft=2048); bb = (f >= 300) & (f < 3400)
    Hm, _ = librosa.decompose.hpss(np.abs((SL + SRr) / 2), margin=2.0); Hs, _ = librosa.decompose.hpss(np.abs((SL - SRr) / 2), margin=2.0)
    e = np.maximum(np.sqrt((Hm[bb] ** 2).sum(0)) - np.sqrt((Hs[bb] ** 2).sum(0)), 0); e = np.convolve(e, np.ones(5) / 5, 'same')
    n = int(round(y.shape[1] / SRv * fps)); e = np.r_[e, np.zeros(max(0, n - len(e)))][:n]
    return np.clip(e / (np.percentile(e, 99.5) + 1e-9), 0, 1)
