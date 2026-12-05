# Teste da ESTRUTURA (tempo 1, frases, secoes) a partir da MIX, contra o gabarito dos stems (test_music_gt.py). EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_music_structure.py -- [mix_sweet] [outras faixas...]
# Metricas: downbeat F (mir_eval, +-70 ms) BASE (grid.bar_phase, kick/snare) x NOVO (structure.downbeat_phase); fronteiras de secao (acerto +-1 compasso);
# nas outras faixas (sem gabarito): fase escolhida, confianca, concordancia entre pistas e ESTABILIDADE da fase em janelas de 16 compassos.
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import tempo, grid, structure
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MIX = a[0] if a else r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav'
OTHERS = a[1:]
P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json')); GT = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json'))
out = {}

def run(path, gt=None):
    t0 = time.time(); x, sr = librosa.load(path, sr=44100, mono=True); dur = len(x) / sr
    tr = tempo.track(x, sr); b = grid.extend_beats(tr['beats'], dur)
    ev = detect_drums(x, sr, P); ks = {c: (np.array([t for t, _ in ev[c]]), np.array([s for _, s in ev[c]])) for c in ev}
    ph0, c0 = grid.bar_phase(b, {'kick': ks['kick'], 'snare': ks['snare']}); base_db = b[ph0::4]
    S = structure.analyse_structure(x, sr, b); new_db = np.array(S['downbeats_s'])
    F = structure.beat_features(x, sr, b); win = []
    for s0 in range(0, len(F['rms']) - 64, 32):   # estabilidade: fase em janelas de 16 compassos (64 batidas), passo de 8 compassos
        Fw = {k: (v[..., s0:s0 + 64] if isinstance(v, np.ndarray) and v.shape[-1] == len(F['rms']) else v) for k, v in F.items()}
        win.append((structure.downbeat_phase(Fw)[0] + s0) % 4)
    r = dict(bpm=round(tr['bpm'], 2), base_phase=ph0, base_conf=round(c0, 3), new_phase=S['bar_phase'], new_conf=S['bar_phase_confidence'], cues=S['cues'],
             window_phases=[int(w) for w in win], stability=round(float(np.mean(np.array(win) == S['bar_phase'])) if win else 0, 3),
             phase_jumps=S['phase_jumps'], track_dominant=S['phase_dominance'],
             phrase_offset=S['phrase_offset_bars'], phrase_len=S['phrase_len'], phrase_contrast=S['phrase_contrast'],
             sections=[(s['bar0'], s['bar1'], s['label']) for s in S['sections']], secs=round(time.time() - t0, 1))
    if gt:
        ref = np.array(gt['downbeats_s']); ref = ref[ref < dur - 0.5]
        r['db_F_base'] = round(mir_eval.beat.f_measure(ref, base_db[base_db < dur], 0.07), 3); r['db_F_new'] = round(mir_eval.beat.f_measure(ref, new_db, 0.07), 3)
        r['beat_F'] = round(mir_eval.beat.f_measure(np.array(gt['beats_s']), b[(b > 0) & (b < dur)], 0.07), 3)
        # fronteiras: converte as do gabarito (compassos do GT) para segundos e compara com as do novo (+- 1 compasso ~1,86 s)
        gb = np.array(gt['section_bounds_s']); main = np.array([gt['downbeats_s'][i] for i in (8, 16, 24)])
        eb = np.array([s['t0'] for s in S['sections'][1:]]); bar = 4 * 60 / tr['bpm']
        hit = lambda R, E: (sum(np.min(abs(E - v)) <= bar * 1.01 for v in R) if len(E) else 0)
        r['bounds_main_recall'] = '%d/%d' % (hit(main, eb), len(main)); r['bounds_est_precision_vs_allGT'] = '%d/%d' % (hit(eb, gb), len(eb))
        r['est_bounds_s'] = [round(float(v), 2) for v in eb]
        lab = {s['label']: [] for s in S['sections']}
        for s in S['sections']: lab[s['label']].append((round(s['t0'], 1), round(s['t1'], 1)))
        r['labels_s'] = lab
        gl = np.array(['main'] * 8 + ['breakdown'] * 8 + ['build'] * 8 + ['drop'] * 16); el = np.array(['?'] * 40, dtype=object)
        for s in S['sections']: el[s['bar0']:min(40, s['bar1'])] = s['label']
        r['label_bar_acc'] = round(float(np.mean(gl == el)), 3); r['drop_bar_err'] = [s['bar0'] - 24 for s in S['sections'] if s['label'] == 'drop']
        # tempo 1: deslocamento do primeiro downbeat estimado em batidas relativo ao GT (0 = certo, 2 = errou 1x3, 1/3 = errou par/impar)
        r['new_phase_err_beats'] = int(round(((new_db[np.argmin(abs(new_db - ref[2]))] - ref[2]) / (60 / tr['bpm'])))) % 4
        r['base_phase_err_beats'] = int(round(((base_db[np.argmin(abs(base_db - ref[2]))] - ref[2]) / (60 / tr['bpm'])))) % 4
    return r

out['sweet'] = run(MIX, GT); print('SWEET', json.dumps(out['sweet']))

# Sweet EDITADA (gabarito controlado de salto de fase): remove 1 batida em ~23 s e 2 batidas em ~51 s (cortes na grade do gabarito, crossfade 5 ms).
def edited(cuts):
    x, sr = librosa.load(MIX, sr=44100, mono=True); bt = np.array(GT['beats_s']); db = np.array(GT['downbeats_s']); segs = []; last = 0; removed = []
    for i, nb in cuts: a, c = int(bt[i] * sr), int(bt[i + nb] * sr); segs.append(x[last:a]); removed.append((bt[i], bt[i + nb])); last = c
    segs.append(x[last:]); f = 220
    y = segs[0]
    for sg in segs[1:]: r = np.linspace(0, 1, f); y = np.r_[y[:-f], y[-f:] * (1 - r) + sg[:f] * r, sg[f:]]
    ref = []
    for t in db:
        if any(a <= t < c for a, c in removed): continue
        ref.append(t - sum(c - a for a, c in removed if c <= t))
    dur = len(y) / sr; tr = tempo.track(y, sr); b = grid.extend_beats(tr['beats'], dur); F = structure.beat_features(y, sr, b)
    ph, _, _ = structure.downbeat_phase(F); dbi, pos, jumps = structure.downbeat_track(F); ref = np.array(ref)
    fg = mir_eval.beat.f_measure(ref, b[ph::4], 0.07); fl = mir_eval.beat.f_measure(ref, b[dbi], 0.07)
    return dict(F_global=round(fg, 3), F_local=round(fl, 3), jumps=jumps, cuts=cuts)
out['sweet_editada'] = [edited(c) for c in ([(50, 1), (110, 2)], [(30, 3), (90, 1)], [(70, 2)])]; print('SWEET_EDITADA', out['sweet_editada'])
for f in OTHERS:
    nm = os.path.basename(f)[:40]; out[nm] = run(f); r = out[nm]
    print('%-40s bpm %6.2f base %d new %d(%.2f) stab %.2f jumps %d dom %.2f win %s phr q%d L%d secs %s' % (nm, r['bpm'], r['base_phase'], r['new_phase'], r['new_conf'], r['stability'], r['phase_jumps'], r['track_dominant'], ''.join(map(str, r['window_phases'])), r['phrase_offset'], r['phrase_len'], [(a_, l[0]) for a_, _, l in r['sections']]))
json.dump(out, open(ROOT + 'assets/audio/analysis/music_structure_eval.json', 'w'), indent=1)
