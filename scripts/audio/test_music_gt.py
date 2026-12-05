# Gabarito musical da Sweet a partir dos STEMS (so medicao; o produto nunca le stems). EXPERIMENT 2026-12-05.
# Saida: assets/audio/analysis/sweet_music_gt.json  {beats_s, downbeats_s, bar_phase_evidence, sections (compassos), bass_notes [t0,t1,midi], key}
# Uso: blender -b --factory-startup --python test_music_gt.py -- [pasta_stems] [saida.json]
# Metodo (independente do mix):
#  - batidas = cliques do stem Metronome (ajuste linear; o metronomo NAO tem acento), estendidas ate o fim (75 s; o metronomo so tem 60 s);
#  - tempo 1 = fase (mod 4) em que o chroma do Bass e dos Leads mais muda (troca de acorde cai no tempo 1);
#  - secoes = compassos em que o conjunto de stems ativos (RMS > 15% do p95 do stem) muda;
#  - notas do baixo = pYIN no stem de baixo (monofonico), segmentado por troca de semitom, >= 70 ms.
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
D = a[0] if a else r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT'
OUT = a[1] if len(a) > 1 else r'F:/Projetos_2/Visualizer_2027/assets/audio/analysis/sweet_music_gt.json'
SR, HOP = 22050, 256
J = json.load(open(r'F:/Projetos_2/Visualizer_2027/assets/audio/sweet_stems_analysis.json'))
L = lambda n: librosa.load(glob.glob(os.path.join(D, n + '*'))[0], sr=SR, mono=True)[0]
st = {n: L(n) for n in ('Bass', 'Leads', 'Vocals', 'Drums')}; dur = len(st['Bass']) / SR

mt = np.array([e['t'] for e in J['onsets']['metronome']]); k = np.arange(len(mt)); P, t0 = np.polyfit(k, mt, 1)
beats = t0 + P * np.arange(int(np.floor(-t0 / P)) + 1, int((dur - t0) / P) + 1)
fr = librosa.time_to_frames(beats, sr=SR, hop_length=HOP)

def chroma_change(y):
    C = librosa.util.sync(librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP), fr, aggregate=np.median)[:, 1:]
    C = C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9); return np.r_[0, 1 - (C[:, 1:] * C[:, :-1]).sum(0)][:len(beats)]
chg = chroma_change(st['Bass']) + chroma_change(st['Leads']); idx = np.arange(len(chg))
ev = [float(chg[idx % 4 == p].mean()) for p in range(4)]; ph = int(np.argmax(ev))
downbeats = beats[ph::4]

bars = np.r_[downbeats, downbeats[-1] + 4 * P]
act = {}
for n, y in st.items():
    r = librosa.feature.rms(y=y, hop_length=HOP)[0]; tr = librosa.frames_to_time(np.arange(len(r)), sr=SR, hop_length=HOP)
    rb = np.array([r[(tr >= bars[i]) & (tr < bars[i + 1])].mean() if ((tr >= bars[i]) & (tr < bars[i + 1])).any() else 0 for i in range(len(bars) - 1)])
    act[n] = (rb > 0.15 * np.percentile(rb, 95)).astype(int).tolist()
sig = [''.join(str(act[n][i]) for n in st) for i in range(len(bars) - 1)]
bounds = [i for i in range(1, len(sig)) if sig[i] != sig[i - 1]]

y = st['Bass']; f0, vf, vp = librosa.pyin(y, fmin=30, fmax=400, sr=SR, frame_length=2048, hop_length=HOP)
tt = librosa.frames_to_time(np.arange(len(f0)), sr=SR, hop_length=HOP); m = np.where(vf & np.isfinite(f0), np.round(librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0))), -1).astype(int)
# v2: segmentacao pelos ATAQUES do stem (monofonico e limpo -> ataque confiavel); altura = mediana do pYIN nos quadros com voz do trecho
# (v1 segmentava pelo proprio pYIN e fragmentava: ate o decodificador no stem dava F1 de onset ~0,4).
ons = librosa.onset.onset_detect(y=y, sr=SR, hop_length=HOP, backtrack=False, units='frames'); ons = np.r_[ons, len(m)]
notes = []
for i0, i1 in zip(ons[:-1], ons[1:]):
    seg = m[i0:i1]; v = seg >= 0
    if i1 - i0 < 2 or v.mean() < 0.5: continue
    head = seg[:max(2, int(0.6 * len(seg)))]; head = head[head >= 0]; last = i0 + np.where(v)[0][-1]
    if len(head) and tt[last] - tt[i0] >= 0.05: notes.append([round(float(tt[i0]), 4), round(float(tt[last] + HOP / SR), 4), int(np.median(head))])

# v3: altura do baixo POR BATIDA = consenso (>= 2 de 3) entre pYIN (notas acima), chroma CQT grave e Basic Pitch, todos rodando no STEM de baixo;
# atividade por batida = RMS do stem > 15% do p95. (Concordancia medida entre os 3 no stem: 0,89-0,94.) Usado como gabarito principal do baixo.
from analyser import notes as Nn
T = np.arange(0, dur, 0.01); gm = -np.ones(len(T), int)
for t0_, t1_, m_ in notes: gm[(T >= t0_) & (T < t1_)] = m_
e1, _ = Nn.beat_pitch_class(T, gm, beats)
Cq = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz('B0'), n_bins=24)); tq = librosa.frames_to_time(np.arange(Cq.shape[1]), sr=SR, hop_length=HOP)
e2 = np.array([(35 + int(np.argmax(np.median(Cq[:, (tq >= beats[i]) & (tq < beats[i + 1])], axis=1)))) % 12 for i in range(len(beats) - 1)])
Bb = Nn.transcribe_bass(y, SR); e3, _ = Nn.beat_pitch_class(Bb['frame_t'], Bb['frame_midi'], beats)
rq = librosa.feature.rms(y=y, hop_length=HOP)[0]; rb_ = np.array([rq[(tq[:len(rq)] >= beats[i]) & (tq[:len(rq)] < beats[i + 1])].mean() for i in range(len(beats) - 1)])
active = rb_ > 0.15 * np.percentile(rb_, 95); bpc = -np.ones(len(beats) - 1, int)
for i in range(len(beats) - 1):
    if not active[i]: continue
    v = [p for p in (e1[i], e2[i], e3[i]) if p >= 0]; c = np.bincount(v, minlength=12) if v else np.zeros(12)
    if c.max() >= 2: bpc[i] = int(c.argmax())
res = dict(bass_beat_active=active.astype(int).tolist(), bass_beat_pc=bpc.tolist(), bass_beat_pc_method='consenso>=2/3 (pYIN, CQT, BasicPitch) no stem; -1 = sem nota ou sem consenso',
source='stems Sweet Disposition (Bass/Leads/Vocals/Drums/Metronome)', method=__doc__ if __doc__ else 'ver cabecalho', bpm=round(60 / P, 3),
           beats_s=[round(float(b), 4) for b in beats], downbeat_phase_in_beats_s=ph, bar_phase_evidence=[round(v, 4) for v in ev],
           downbeats_s=[round(float(b), 4) for b in downbeats], bar_activity={n: act[n] for n in st}, section_bounds_bar=bounds,
           section_bounds_s=[round(float(bars[i]), 4) for i in bounds], bass_notes=notes, key='B minor', key_source='nome do arquivo dos stems')
json.dump(res, open(OUT, 'w'))
print('GT bpm %.3f beats %d phase %d evid %s' % (60 / P, len(beats), ph, [round(v, 3) for v in ev]))
print('GT downbeat[0..3]', [round(float(v), 3) for v in downbeats[:4]], 'bars', len(bars) - 1)
for n in st: print('   %-6s %s' % (n, ''.join(map(str, act[n]))))
print('GT bounds (bar)', bounds, 'notas baixo', len(notes), 'midi range', min(n[2] for n in notes), max(n[2] for n in notes))
