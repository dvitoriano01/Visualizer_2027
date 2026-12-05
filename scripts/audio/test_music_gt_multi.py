# Gabarito musical a partir de STEMS (Bass/Drums/Other/Vocals) para varias faixas (so medicao; o produto nunca le stems). EXPERIMENT 2026-12-05.
# Stems adicionados pelo usuario em reference/Audio Reference/Stems (2026-12-05); nome da pasta traz tonalidade e BPM do separador (rotulo, nao verdade absoluta).
# Uso: blender -b --factory-startup --python test_music_gt_multi.py      -> assets/audio/analysis/gt_<slug>.json
# Metodo (igual ao da Sweet, test_music_gt.py): batidas = tempo.track no stem de Drums (limpo); tempo 1 = fase com maior troca de chroma em Bass+Other;
# altura do baixo por batida = consenso >= 2/3 (pYIN, CQT grave, Basic Pitch) no stem de baixo; atividade por compasso por RMS de cada stem.
import sys, os, json, glob, re
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, notes as Nn
ROOT = r'F:/Projetos_2/Visualizer_2027/'; R = ROOT + 'reference/Audio Reference/'
MIX = {'Candy Shop': R + 'Candy Shop [Sample].mp3', 'Freaky 1': R + 'Freaky 1 [Sample].mp3', 'Mambo': R + 'Mambo [Sample].mp3',
       'Love Missile': R + 'Musicas/Sigue Sigue Sputnik - Love Missile F111 [Re-Recording Part II].mp3', 'Private Idaho': R + 'Musicas/The B-52S - Private Idaho (Remix ).mp3'}
SR, HOP = 22050, 256
FL = {'Gb': 'F#', 'Db': 'C#', 'Ab': 'G#', 'Eb': 'D#', 'Bb': 'A#'}

def build(name, mix):
    d = [p for p in glob.glob(R + 'Stems/*') if os.path.basename(p).startswith(name)][0]; tag = os.path.basename(d)
    m = re.search(r'-([A-G][b#]?) (major|minor)-(\d+)bpm', tag); key = '%s %s' % (FL.get(m.group(1), m.group(1)), m.group(2)); bpm_label = float(m.group(3))
    L = lambda n: glob.glob(os.path.join(d, '*-%s-*' % n))[0]
    xd, _ = librosa.load(L('Drums'), sr=44100, mono=True); dur = len(xd) / 44100; tr = tempo.track(xd, 44100); beats = grid.extend_beats(tr['beats'], dur)
    beats = beats[(beats >= 0) & (beats <= dur)]; ratio = tr['bpm'] / bpm_label
    st = {n: librosa.load(L(n), sr=SR, mono=True)[0] for n in ('Bass', 'Other', 'Vocals', 'Drums')}
    fr = librosa.time_to_frames(beats, sr=SR, hop_length=HOP)
    def chg(y):
        C = librosa.util.sync(librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP), fr, aggregate=np.median)[:, 1:]
        C = C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9); return np.r_[0, 1 - (C[:, 1:] * C[:, :-1]).sum(0)][:len(beats)]
    c = chg(st['Bass']) + chg(st['Other']); i = np.arange(len(c)); ev = [float(c[i % 4 == p].mean()) for p in range(4)]; ph = int(np.argmax(ev))
    srt = sorted(ev); conf = (srt[-1] - srt[-2]) / (srt[-1] + 1e-9)
    db = beats[ph::4]; bars = np.r_[db, db[-1] + 4 * np.median(np.diff(beats))]; act = {}
    for n, y in st.items():
        r = librosa.feature.rms(y=y, hop_length=HOP)[0]; t = librosa.frames_to_time(np.arange(len(r)), sr=SR, hop_length=HOP)
        rb = np.array([r[(t >= bars[k]) & (t < bars[k + 1])].mean() if ((t >= bars[k]) & (t < bars[k + 1])).any() else 0 for k in range(len(bars) - 1)])
        act[n] = (rb > 0.15 * np.percentile(rb, 95)).astype(int).tolist()
    sig = [''.join(str(act[n][k]) for n in st) for k in range(len(bars) - 1)]; bounds = [k for k in range(1, len(sig)) if sig[k] != sig[k - 1]]
    y = st['Bass']; f0, vf, _ = librosa.pyin(y, fmin=30, fmax=400, sr=SR, frame_length=2048, hop_length=HOP); tt = librosa.frames_to_time(np.arange(len(f0)), sr=SR, hop_length=HOP)
    mm = np.where(vf & np.isfinite(f0), np.round(librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0))), -1).astype(int)
    T = np.arange(0, dur, 0.01); e1, _ = Nn.beat_pitch_class(T, mm[np.clip(np.searchsorted(tt, T), 0, len(mm) - 1)], beats)
    Cq = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz('B0'), n_bins=24)); tq = librosa.frames_to_time(np.arange(Cq.shape[1]), sr=SR, hop_length=HOP)
    e2 = np.array([(35 + int(np.argmax(np.median(Cq[:, (tq >= beats[k]) & (tq < beats[k + 1])], axis=1)))) % 12 if ((tq >= beats[k]) & (tq < beats[k + 1])).any() else -1 for k in range(len(beats) - 1)])
    Bb = Nn.transcribe_bass(y, SR); e3, _ = Nn.beat_pitch_class(Bb['frame_t'], Bb['frame_midi'], beats)
    rq = librosa.feature.rms(y=y, hop_length=HOP)[0]; rb_ = np.array([rq[(tq[:len(rq)] >= beats[k]) & (tq[:len(rq)] < beats[k + 1])].mean() for k in range(len(beats) - 1)])
    active = rb_ > 0.15 * np.percentile(rb_, 95); bpc = -np.ones(len(beats) - 1, int)
    for k in range(len(beats) - 1):
        if not active[k]: continue
        v = [p for p in (e1[k], e2[k], e3[k]) if p >= 0]
        if v and np.bincount(v, minlength=12).max() >= 2: bpc[k] = int(np.bincount(v, minlength=12).argmax())
    agree = lambda a, b: float(np.mean(a[(a >= 0) & (b >= 0)] == b[(a >= 0) & (b >= 0)])) if ((a >= 0) & (b >= 0)).any() else 0
    res = dict(name=name, mix=mix, stems=tag, key=key, key_source='rotulo do separador no nome da pasta', bpm_label=bpm_label, bpm_drums_tracker=round(tr['bpm'], 3),
               beat_octave_vs_label=round(ratio, 3), beats_s=[round(float(b), 4) for b in beats], downbeat_phase=ph, bar_phase_evidence=[round(v, 4) for v in ev],
               bar_phase_margin=round(conf, 3), downbeats_s=[round(float(b), 4) for b in db], bar_activity=act, section_bounds_bar=bounds,
               bass_beat_pc=bpc.tolist(), bass_beat_active=active.astype(int).tolist(), bass_estimators_agreement=dict(pyin_cqt=round(agree(e1, e2), 3), pyin_bp=round(agree(e1, e3), 3), cqt_bp=round(agree(e2, e3), 3)))
    slug = ''.join(ch if ch.isalnum() else '_' for ch in name); json.dump(res, open(ROOT + 'assets/audio/analysis/gt_%s.json' % slug, 'w'))
    print('GT %-14s key %-9s bpm label %5.1f tracker(drums) %6.2f | fase %d evid %s margem %.2f | baixo concord %s | compassos %d bounds %s' % (name, key, bpm_label, tr['bpm'], ph, [round(v, 3) for v in ev], conf, res['bass_estimators_agreement'], len(db), bounds[:12]))

for k, v in MIX.items(): build(k, v)
