# Teste do BAIXO a partir da MIX contra o gabarito do stem (pYIN, test_music_gt.py). EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_music_bass.py -- [mix] [variante=valor ...]
# Metricas: F1 de notas (mir_eval, onset +-50 ms, sem offset) IGNORANDO oitava (pitch dobrado em classe) e exato; acerto de classe de altura por quadro
# nos quadros com nota no gabarito; voz (atividade) recall/falso alarme. BASE = Basic Pitch padrao (onset .5, frame .3, melodia) restrito a MIDI <= 55.
import sys, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import notes as N
from analyser.onsets import detect_drums
from basic_pitch.note_creation import model_output_to_notes
ROOT = r'F:/Projetos_2/Visualizer_2027/'; D = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MIX = a[0] if a and not '=' in a[0] else D + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'
GT = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json')); P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
R = np.array([[n[0], n[1]] for n in GT['bass_notes']]); RM = np.array([n[2] for n in GT['bass_notes']])
hz = lambda m, fold: librosa.midi_to_hz(48 + np.asarray(m) % 12 if fold else np.asarray(m))

def score(notes, tag):
    E = np.array([[n[0], max(n[1], n[0] + 0.02)] for n in notes]) if notes else np.zeros((0, 2)); EM = np.array([n[2] for n in notes]) if notes else np.zeros(0)
    r = {}
    for fold in (True, False):
        p, rc, f, _ = mir_eval.transcription.precision_recall_f1_overlap(R, hz(RM, fold), E, hz(EM, fold), onset_tolerance=0.05, pitch_tolerance=50, offset_ratio=None)
        r['F1_fold' if fold else 'F1_exact'] = round(f, 3); r['P_fold' if fold else 'P_exact'] = round(p, 3); r['R_fold' if fold else 'R_exact'] = round(rc, 3)
    # por quadro (100 qps)
    T = np.arange(0, R[:, 1].max() + 1, 0.01); g = -np.ones(len(T), int); e = -np.ones(len(T), int)
    for (t0, t1), m in zip(R, RM): g[(T >= t0) & (T < t1)] = m
    for (t0, t1), m in zip(E, EM): e[(T >= t0) & (T < t1)] = m
    v = g >= 0; r['frame_pc_acc'] = round(float(np.mean((e[v] >= 0) & (e[v] % 12 == g[v] % 12))), 3); r['voicing_recall'] = round(float(np.mean(e[v] >= 0)), 3)
    r['voicing_false_alarm'] = round(float(np.mean(e[~v] >= 0)), 3); r['n_est'] = len(notes); r['n_ref'] = len(R)
    # metricas para ANIMAR: classe de altura por batida (batidas do gabarito) e instantes de TROCA de classe de altura (+-70 ms)
    bt = np.array(GT['beats_s']); gpc = np.array(GT['bass_beat_pc']); act = np.array(GT['bass_beat_active']).astype(bool)
    for sk in (0.0, 0.09):
        epc, _ = N.beat_pitch_class(T, e, bt, skip=sk); both = (gpc >= 0) & (epc >= 0); ea = epc >= 0
        tp = (ea & act).sum(); pv, rv = tp / max(1, ea.sum()), tp / max(1, act.sum())
        r['beat_pc_acc_skip%02d' % int(sk * 100)] = round(float(np.mean(epc[both] == gpc[both])), 3)
        r['beat_pc_acc_all_skip%02d' % int(sk * 100)] = round(float(np.mean(epc[gpc >= 0] == gpc[gpc >= 0])), 3)
    ep0, _ = N.beat_pitch_class(T, e, bt); seqc = lambda v: np.array([i for i in range(1, len(v)) if v[i] >= 0 and v[i] != v[i - 1]])
    gc_, ec_ = seqc(gpc), seqc(ep0); tpc = len(np.intersect1d(gc_, ec_)); r['beat_change_F'] = round(2 * tpc / max(1, len(gc_) + len(ec_)), 3)
    r['beat_activity_F'] = round(2 * pv * rv / max(1e-9, pv + rv), 3); r['beat_activity_P'] = round(float(pv), 3); r['beat_activity_R'] = round(float(rv), 3)
    def changes(I, M, gap=0.5):   # troca de classe de altura OU reentrada apos silencio >= gap
        ch, last, lt = [], None, -9.0
        for (t0, t1), m in sorted(zip(I.tolist(), M.tolist())):
            if last is None or m % 12 != last or t0 - lt >= gap: ch.append(t0)
            last, lt = m % 12, max(lt, t1)
        return np.unique(np.round(ch, 4))
    gc, ec = changes(R, RM), changes(E, EM)
    r['change_F'] = round(mir_eval.onset.f_measure(gc, ec, window=0.07)[0], 3) if len(ec) else 0.0; r['n_changes_ref'] = len(gc); r['n_changes_est'] = len(ec)
    print('%-28s %s' % (tag, r)); return r

t0 = time.time(); x, sr = librosa.load(MIX, sr=44100, mono=True)
ev = detect_drums(x, sr, P); kick = [t for t, _ in ev['kick']]
post = N.bp_posteriors(x, sr); print('posteriors %.1fs' % (time.time() - t0))
res = {}
_, ne = model_output_to_notes(post, onset_thresh=0.5, frame_thresh=0.3, min_note_len=11, melodia_trick=True)
res['base_bp_default_le55'] = score([[s, e, p, a_] for s, e, p, a_, _ in ne if p <= 55], 'BASE bp padrao <=55')
B = N.transcribe_bass(x, sr, kick_t=kick, post=post); res['new'] = score(B['notes'], 'NOVO bass_line+segment')
B0 = N.transcribe_bass(x, sr, kick_t=None, post=post); res['new_sem_filtro_kick'] = score(B0['notes'], 'NOVO sem filtro kick')
ys, _ = librosa.load(D + 'Bass-B minor-129bpm-440hz_[SWEET_DISPOSITION_EDIT].mp3', sr=44100, mono=True)
res['teto_no_stem'] = score(N.transcribe_bass(ys, sr)['notes'], 'TETO (decoder no stem)')
json.dump(res, open(ROOT + 'assets/audio/analysis/music_bass_eval.json', 'w'), indent=1); print('total %.1fs' % (time.time() - t0))
