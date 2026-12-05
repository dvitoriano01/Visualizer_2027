# Avaliacao MULTI-FAIXA contra os gabaritos de stems (Sweet + 5 faixas do usuario, test_music_gt*.py). EXPERIMENT 2026-12-05.
# Por faixa (sempre a partir da MIX): tempo 1 (F +-70 ms; so onde a margem do gabarito >= 0,15), altura do baixo por batida (batidas do gabarito),
# tonalidade (exata / relativa / quinta / paralela / errada) contra o rotulo, oitava do BPM contra o rotulo, AFINACAO (Hz de A4) contra o rotulo.
# Uso: blender -b --factory-startup --python test_music_multi.py
import sys, os, json, glob, re
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import tempo, grid, structure, music, notes as N
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
SW = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json'))
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', key='B minor', bpm_label=129.0, tuning_label=440.0,
             downbeats_s=SW['downbeats_s'], bar_phase_margin=0.7, beats_s=SW['beats_s'], bass_beat_pc=SW['bass_beat_pc'])]
for f in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json')):
    g = json.load(open(f)); g['tuning_label'] = float(re.search(r'-(\d{3})hz', g['stems']).group(1)); SETS.append(g)
NOTE = music.NOTE

def key_rel(est, ref):
    (et, em), (rt, rm) = est.split(), ref.split(); e, r = NOTE.index(et), NOTE.index(rt)
    if est == ref: return 'exata'
    if em != rm and ((em == 'major' and (e + 9) % 12 == r) or (em == 'minor' and (e + 3) % 12 == r)): return 'relativa'
    if em == rm and (e - r) % 12 in (5, 7): return 'quinta'
    if e == r: return 'paralela'
    return 'errada'

out = {}
for g in SETS:
    x, sr = librosa.load(g['mix'], sr=44100, mono=True); dur = len(x) / sr; tr = tempo.track(x, sr); b = grid.extend_beats(tr['beats'], dur)
    ev = detect_drums(x, sr, P); dr = {c: [dict(t=t, strength=s) for t, s in ev[c]] for c in ev}; oc = music.tempo_octave(tr['bpm'], b, dr)
    r = dict(bpm_label=g['bpm_label'], bpm_tracker=round(tr['bpm'], 2), bpm_out=oc['bpm'], octave_ok=abs(oc['bpm'] / g['bpm_label'] - 1) < 0.03,
             label_in_alts=any(abs(v / g['bpm_label'] - 1) < 0.03 for v in [oc['bpm']] + oc['octave_alternatives']))
    # tempo 1 (so se o gabarito e confiavel e a oitava das batidas e a mesma do gabarito)
    F = structure.beat_features(x, sr, b); ph, _, _ = structure.downbeat_phase(F); dbi, pos, jumps = structure.downbeat_track(F); dbu, _, _ = structure.downbeat_track(F, guard=True)
    ref = np.array(g['downbeats_s']); ref = ref[(ref > 0) & (ref < dur - 0.5)]
    kick = [t for t, _ in ev['kick']]; ks = {c: (np.array([t for t, _ in ev[c]]), np.array([s for _, s in ev[c]])) for c in ('kick', 'snare')}; ph0, _ = grid.bar_phase(b, ks)
    r['gt_margin'] = g['bar_phase_margin']; r['db_eval'] = g['bar_phase_margin'] >= 0.15
    r['db_F_base'] = round(mir_eval.beat.f_measure(ref, b[ph0::4], 0.07), 3); r['db_F_global'] = round(mir_eval.beat.f_measure(ref, b[ph::4], 0.07), 3)
    r['db_F_local'] = round(mir_eval.beat.f_measure(ref, b[dbi], 0.07), 3); r['db_F_local_com_trava'] = round(mir_eval.beat.f_measure(ref, b[dbu], 0.07), 3); r['jumps'] = jumps
    # baixo por batida (batidas do gabarito)
    B = N.transcribe_bass(x, sr, kick_t=kick); post = B.pop('post'); B0 = N.transcribe_bass(x, sr, kick_t=kick, post=post, fill=False); gb = np.array(g['beats_s']); gpc = np.array(g['bass_beat_pc'])
    epc, _ = N.beat_pitch_class(B['frame_t'], B['frame_midi'], gb); m = gpc >= 0; both = m & (epc >= 0)
    from basic_pitch.note_creation import model_output_to_notes
    _, ne = model_output_to_notes(post, onset_thresh=0.5, frame_thresh=0.3, min_note_len=11, melodia_trick=True)
    base = -np.ones(len(B['frame_t']), int)
    for s0, e0, p_, *_ in sorted([n for n in ne if n[2] <= 55], key=lambda n: -n[2]): base[(B['frame_t'] >= s0) & (B['frame_t'] < e0)] = p_   # mais grave vence
    bpc_, _ = N.beat_pitch_class(B['frame_t'], base, gb)
    r['bass_pc_all_base'] = round(float(np.mean(bpc_[m] == gpc[m])), 3) if m.any() else None; r['bass_pc_all_new'] = round(float(np.mean(epc[m] == gpc[m])), 3) if m.any() else None; e0_, _ = N.beat_pitch_class(B0['frame_t'], B0['frame_midi'], gb); r['bass_pc_all_new_sem_fill'] = round(float(np.mean(e0_[m] == gpc[m])), 3) if m.any() else None
    r['bass_pc_both_new'] = round(float(np.mean(epc[both] == gpc[both])), 3) if both.any() else None; r['bass_beats_ref'] = int(m.sum())
    # tonalidade e afinacao
    _, _, Cb = music.leads_chroma(x, sr, b); bpc, bvf = N.beat_pitch_class(B['frame_t'], B['frame_midi'], b); bc = np.zeros((12, len(bpc)))
    for i, p_ in enumerate(bpc):
        if p_ >= 0: bc[p_, i] = bvf[i]
    kn = music.estimate_key([Cb, bc + 1e-6], [1.0, 0.5]); y22 = librosa.resample(x, orig_sr=sr, target_sr=22050)
    Cf = librosa.feature.chroma_cqt(y=y22, sr=22050, hop_length=512); kb = music.estimate_key([Cf]); kf = music.estimate_key([Cb, bc + 1e-6, Cf], [1.0, 0.5, 1.0]); r['key_full_mix'] = kf['key']; r['key_full_rel'] = key_rel(kf['key'], g.get('key_verified', g['key']))
    r['key_label'] = g.get('key_verified', g['key']); r['key_base'] = kb['key']; r['key_new'] = kn['key']; r['key_base_rel'] = key_rel(kb['key'], r['key_label']); r['key_new_rel'] = key_rel(kn['key'], r['key_label'])
    tun = float(librosa.estimate_tuning(y=y22, sr=22050)); th = float(librosa.estimate_tuning(y=librosa.effects.harmonic(y22, margin=2.0), sr=22050, resolution=0.005)); r['tuning_hz_harm'] = round(440 * 2 ** (th / 12), 2); r['tuning_hz'] = round(440 * 2 ** (tun / 12), 2); r['tuning_label'] = g['tuning_label']; r['tuning_err_hz'] = round(r['tuning_hz'] - g['tuning_label'], 2)
    out[g['name']] = r; print('MULTI %-13s %s' % (g['name'], r))
S = list(out.values()); dbv = [v for v in S if v['db_eval']]
summ = dict(octave_ok='%d/%d' % (sum(v['octave_ok'] for v in S), len(S)), label_in_alts='%d/%d' % (sum(v['label_in_alts'] for v in S), len(S)),
            db_F_base=round(np.mean([v['db_F_base'] for v in dbv]), 3), db_F_global=round(np.mean([v['db_F_global'] for v in dbv]), 3), db_F_local=round(np.mean([v['db_F_local'] for v in dbv]), 3), db_n=len(dbv),
            bass_pc_all_base=round(np.mean([v['bass_pc_all_base'] for v in S if v['bass_pc_all_base'] is not None]), 3), bass_pc_all_new=round(np.mean([v['bass_pc_all_new'] for v in S if v['bass_pc_all_new'] is not None]), 3),
            key_base={k: sum(v['key_base_rel'] == k for v in S) for k in ('exata', 'relativa', 'quinta', 'paralela', 'errada')}, key_new={k: sum(v['key_new_rel'] == k for v in S) for k in ('exata', 'relativa', 'quinta', 'paralela', 'errada')},
            tuning_mae_hz=round(float(np.mean([abs(v['tuning_err_hz']) for v in S])), 2), tuning_mae_hz_harm=round(float(np.mean([abs(v['tuning_hz_harm'] - v['tuning_label']) for v in S])), 2),
            db_F_local_com_trava=round(np.mean([v['db_F_local_com_trava'] for v in dbv]), 3), bass_pc_all_new_sem_fill=round(np.mean([v['bass_pc_all_new_sem_fill'] for v in S if v['bass_pc_all_new_sem_fill'] is not None]), 3),
            key_full={k: sum(v['key_full_rel'] == k for v in S) for k in ('exata', 'relativa', 'quinta', 'paralela', 'errada')})
out['_resumo'] = summ; print('RESUMO', summ); json.dump(out, open(ROOT + 'assets/audio/analysis/music_multi_eval.json', 'w'), indent=1)
