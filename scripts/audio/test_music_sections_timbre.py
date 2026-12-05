# Secoes com TIMBRE por compasso (MFCC 1..13 + contraste espectral) na novidade: varre structure.TIMBRE_W. EXPERIMENT 2026-12-05.
# Gabarito: troca do conjunto de stems ativos (bar_activity dos gt_*.json) que persiste 2 compassos (igual a test_music_sections_long.py);
# Sweet: rotulo por compasso (main/breakdown/build/drop) e fronteiras 8/16/24 (igual a test_music_structure.py). Tudo a partir da MIX.
# Uso: blender -b --factory-startup --python test_music_sections_timbre.py      -> assets/audio/analysis/music_sections_timbre_eval.json
import sys, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; WS = [(0.0, 'all')] + [(w, d) for d in ('all', 'mfcc', 'contrast') for w in (0.25, 0.5)]
SW = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json'))
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav')] + [json.load(open(f)) for f in [f for f in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json')) if 'drums' not in f and 'escuta' not in f]]

def secs_for(F, w, d):
    dbi, _, _ = S.downbeat_track(F); B = S.bar_features(F, dbi); nov = S.bar_novelty(B, timbre_w=w, timbre_sel=d); q, Ld, _ = S.phrase_grid(nov)
    sec = S.sections(B, nov, q, Ld); bt = B['t']; P = float(np.median(np.diff(bt)))
    for s in sec: s['t0'] = float(bt[s['bar0']]) if s['bar0'] < len(bt) else float(bt[-1] + P)
    return sec

out = {}
for g in SETS:
    x, sr = librosa.load(g['mix'], sr=44100, mono=True); b = grid.extend_beats(tempo.track(x, sr)['beats'], len(x) / sr); F = S.beat_features(x, sr, b); r = {}
    for w, d in WS:
        sec = secs_for(F, w, d); est = np.array([s['t0'] for s in sec[1:]])
        if g['name'] == 'Sweet':
            bar = 4 * 60 / 128.91; main = np.array([SW['downbeats_s'][i] for i in (8, 16, 24)])
            gl = np.array(['main'] * 8 + ['breakdown'] * 8 + ['build'] * 8 + ['drop'] * 16); el = np.array(['?'] * 40, dtype=object)
            for s in sec: el[s['bar0']:min(40, s['bar1'])] = s['label']
            r['%s_%s' % (d, w)] = dict(label_bar_acc=round(float(np.mean(gl == el)), 3), main_recall=int(sum(np.min(np.abs(est - t)) <= 1.01 * bar for t in main)) if len(est) else 0, n_est=len(est))
        else:
            act = np.array([g['bar_activity'][n] for n in ('Bass', 'Other', 'Vocals', 'Drums')]).T; db = np.array(g['downbeats_s']); bar = 4 * 60 / g['bpm_label'] * g.get('beat_octave_vs_label', 1.0) ** -1
            gb = [i for i in range(2, len(act) - 2) if (act[i] != act[i - 1]).any() and (act[i] == act[i + 1]).all() and (act[i - 1] == act[i - 2]).all()]; gt_t = db[gb]
            rec = float(np.mean([np.min(np.abs(est - t)) <= 1.05 * bar for t in gt_t])) if len(est) and len(gt_t) else None
            prec = float(np.mean([np.min(np.abs(gt_t - t)) <= 1.05 * bar for t in est])) if len(est) and len(gt_t) else None
            r['%s_%s' % (d, w)] = dict(recall=None if rec is None else round(rec, 2), precision=None if prec is None else round(prec, 2), n_gt=len(gt_t), n_est=len(est))
    out[g['name']] = r; print('TIMBRE %-13s' % g['name'], json.dumps(r))
json.dump(out, open(ROOT + 'assets/audio/analysis/music_sections_timbre_eval.json', 'w'), indent=1)
