"""Notas a partir da MIX (EXPERIMENT 2026-12-05): Basic Pitch (ONNX, Apache-2.0) como extrator de posteriorgramas + decodificacao propria.
Baixo: voz mais grave (MIDI 24..55), monofonica, com supressao de harmonicos (prefere a oitava de baixo quando ela tem saliencia) e filtro de kick
(notas curtas e graves que nascem num kick sem continuidade). Saida em segundos. Nao usa stems nem separacao de fontes."""
import numpy as np

BP_SR, BP_HOP, MIDI0 = 22050, 256, 21          # Basic Pitch: 22,05 kHz, hop 256 (~86 qps), nota 0 = MIDI 21 (A0)
BASS_LO, BASS_HI = 24, 55                       # C1..G3
_MODEL = None

def _model():
    global _MODEL
    if _MODEL is None:
        import lab_env  # noqa: F401
        from basic_pitch.inference import Model
        from basic_pitch import ICASSP_2022_MODEL_PATH
        p = str(ICASSP_2022_MODEL_PATH)
        if not p.endswith('.onnx'): p = str(ICASSP_2022_MODEL_PATH.parent / 'nmp.onnx')
        _MODEL = Model(p)
    return _MODEL

def bp_posteriors(x, sr):
    """Roda o Basic Pitch sobre um array (sem arquivo). Retorna dict note/onset (n x 88), contour (n x 264) e t (s) por quadro."""
    import lab_env, librosa  # noqa: F401
    from basic_pitch.inference import window_audio_file, unwrap_output
    from basic_pitch.constants import AUDIO_N_SAMPLES
    from basic_pitch.note_creation import model_frames_to_time
    y = librosa.resample(np.asarray(x, np.float32), orig_sr=sr, target_sr=BP_SR) if sr != BP_SR else np.asarray(x, np.float32)
    nov = 30; ol = nov * BP_HOP; hop = AUDIO_N_SAMPLES - ol; n0 = len(y); y = np.concatenate([np.zeros(ol // 2, np.float32), y])
    out = {'note': [], 'onset': [], 'contour': []}; m = _model()
    for w, _ in window_audio_file(y, hop):
        for k, v in m.predict(w[None]).items(): out[k].append(v)
    post = {k: unwrap_output(np.concatenate(v), n0, nov) for k, v in out.items()}
    post['t'] = model_frames_to_time(post['note'].shape[0]); return post

def bass_line(post, lo=BASS_LO, hi=BASS_HI, thr=0.25, harm=0.35):
    """Pitch do baixo por quadro (MIDI int, -1 = silencio) e saliencia. Regra: entre os semitons lo..hi com posterior >= thr, pega o MAIS GRAVE
    cuja saliencia seja >= 0,5 x o maximo da regiao; se a oitava de baixo (p-12) tiver >= harm x a saliencia de p, desce a oitava."""
    N = post['note'][:, lo - MIDI0:hi - MIDI0 + 1]; n = len(N); pitch = -np.ones(n, int); sal = np.zeros(n)
    for i in range(n):
        v = N[i]; mx = v.max()
        if mx < thr: continue
        cand = np.where(v >= max(thr, 0.5 * mx))[0]; p = int(cand[0])
        while p - 12 >= 0 and v[p - 12] >= harm * v[p]: p -= 12
        pitch[i] = p + lo; sal[i] = v[p]
    # suavizacao: mediana de 5 quadros no pitch (so onde ha voz) e remocao de buracos de 1 quadro
    out = pitch.copy()
    for i in range(2, n - 2):
        w = pitch[i - 2:i + 3]; w = w[w >= 0]
        if pitch[i] >= 0 and len(w) >= 3: out[i] = int(np.median(w))
    for i in range(1, n - 1):
        if out[i] < 0 and out[i - 1] >= 0 and out[i - 1] == out[i + 1]: out[i] = out[i - 1]
    return out, sal

def segment_notes(post, pitch, sal, min_len=0.07, onset_thr=0.35, kick_t=None, kick_len=0.10, kick_tol=0.03):
    """Notas = trechos de pitch constante, separados tambem por pico de onset do Basic Pitch no proprio pitch (notas repetidas).
    Filtro de kick: descarta nota mais curta que kick_len, abaixo de MIDI 36, que comeca a <= kick_tol de um kick. Retorna [[t0, t1, midi, forca]]."""
    t = post['t']; O = post['onset']; n = len(pitch); notes = []; i = 0
    kt = np.asarray(kick_t if kick_t is not None else [], float)
    while i < n:
        if pitch[i] < 0: i += 1; continue
        j = i
        while j + 1 < n and pitch[j + 1] == pitch[i]:
            c = pitch[i] - MIDI0; o = O[j + 1, c]
            if o >= onset_thr and o >= O[j, c] and (j + 2 >= n or o >= O[j + 2, c]) and j + 1 - i >= 4: break
            j += 1
        t0, t1 = float(t[i]), float(t[min(j + 1, n - 1)])
        if t1 - t0 >= min_len:
            k = len(kt) and np.min(np.abs(kt - t0)) <= kick_tol
            if not (k and t1 - t0 < kick_len and pitch[i] < 36): notes.append([round(t0, 4), round(t1, 4), int(pitch[i]), round(float(sal[i:j + 1].mean()), 3)])
        i = j + 1
    return notes

def kick_clean(notes, kick_t, ctx=1.0, tol=0.04, max_len=0.25, below=36):
    """Filtro de kick por CONTEXTO: nota grave (< below) e curta (< max_len) que nasce a <= tol de um kick e cuja classe de altura difere da classe
    dominante (ponderada por duracao) das outras notas em +-ctx s e removida. Kick soa como nota grave (~G1/A1) sem relacao com a linha."""
    if kick_t is None or not len(notes): return notes, []
    kt = np.asarray(kick_t, float); keep, drop = [], []
    for k, n in enumerate(notes):
        if n[2] < below and n[1] - n[0] < max_len and np.min(np.abs(kt - n[0])) <= tol:
            w = np.zeros(12)
            for j, m in enumerate(notes):
                if j != k and abs(m[0] - n[0]) <= ctx: w[m[2] % 12] += m[1] - m[0]
            if w.sum() > 0 and int(np.argmax(w)) != n[2] % 12: drop.append(n); continue
        keep.append(n)
    return keep, drop

def frames_from_notes(notes, t):
    """Curva de pitch por quadro (MIDI, -1 silencio) reconstruida das notas finais (para o contrato: bass_f0/atividade)."""
    out = -np.ones(len(t), int)
    for t0, t1, m, _ in notes: out[(t >= t0) & (t < t1)] = m
    return out

def beat_pitch_class(t, midi, beats, min_voiced=0.2, skip=0.0):
    """Classe de altura dominante do baixo por batida ([b_i + skip, b_i+1)); -1 se < min_voiced dos quadros tem nota. Retorna (pc, fracao_com_voz).
    skip > 0 ignora o ataque do kick no inicio da batida (na mix o kick soa como G1/A1 nos primeiros ~90 ms)."""
    pc = -np.ones(len(beats) - 1, int); vf = np.zeros(len(beats) - 1)
    for i in range(len(beats) - 1):
        m = midi[(t >= beats[i] + skip) & (t < beats[i + 1])]
        if len(m) == 0: continue
        v = m[m >= 0]; vf[i] = len(v) / len(m)
        if vf[i] >= min_voiced: pc[i] = int(np.bincount(v % 12, minlength=12).argmax())
    return pc, vf

def default_low_frames(post, hi=BASS_HI):
    """Pitch por quadro a partir das notas PADRAO do Basic Pitch (onset .5, frame .3, melodia), so ate 'hi'; a nota mais grave vence."""
    from basic_pitch.note_creation import model_output_to_notes
    _, ne = model_output_to_notes(post, onset_thresh=0.5, frame_thresh=0.3, min_note_len=11, melodia_trick=True); t = post['t']; out = -np.ones(len(t), int)
    for s0, e0, p_, *_ in sorted([n for n in ne if n[2] <= hi], key=lambda n: -n[2]): out[(t >= s0) & (t < e0)] = p_
    return out

def transcribe_bass(x, sr, kick_t=None, post=None, fill=True):
    """-> dict(notes [[t0,t1,midi,forca]], frame_t, frame_midi (-1 silencio; apos filtros), frame_sal, kick_drop). Reusa 'post' se ja calculado.
    fill=True: onde o decodificador grave (limiar 0,25, preciso mas mudo em parte das faixas) nao tem nota, usa a nota mais grave do Basic Pitch padrao
    (medido em 6 faixas com stems: test_music_multi.py)."""
    post = post if post is not None else bp_posteriors(x, sr); p, s = bass_line(post)
    nt, dropped = kick_clean(segment_notes(post, p, s), kick_t); fm = frames_from_notes(nt, post['t'])
    if fill:
        d = default_low_frames(post); gap = (fm < 0) & (d >= 0); fm = np.where(gap, d, fm)
        extra = []; t = post['t']; i = 0
        while i < len(fm):
            if not gap[i]: i += 1; continue
            j = i
            while j + 1 < len(fm) and gap[j + 1] and fm[j + 1] == fm[i]: j += 1
            if t[min(j + 1, len(t) - 1)] - t[i] >= 0.07: extra.append([round(float(t[i]), 4), round(float(t[min(j + 1, len(t) - 1)]), 4), int(fm[i]), 0.0])
            i = j + 1
        extra, d2 = kick_clean(extra, kick_t); dropped += d2; nt = sorted(nt + extra); fm = frames_from_notes(nt, post['t'])
    return dict(notes=nt, frame_t=post['t'], frame_midi=fm, frame_sal=s, kick_drop=dropped, post=post)
