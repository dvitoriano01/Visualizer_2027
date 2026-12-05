# Fronteiras de secao em faixas LONGAS contra o gabarito de stems (bar_activity dos gt_*.json; fronteira = troca do conjunto de stems ativos que persiste 2 compassos). EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_music_sections_long.py
import sys, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'
for f in ('gt_Private_Idaho.json', 'gt_Love_Missile.json'):
    g = json.load(open(ROOT + 'assets/audio/analysis/' + f)); x, sr = librosa.load(g['mix'], sr=44100, mono=True)
    b = grid.extend_beats(tempo.track(x, sr)['beats'], len(x) / sr); st = S.analyse_structure(x, sr, b)
    act = np.array([g['bar_activity'][n] for n in ('Bass', 'Other', 'Vocals', 'Drums')]).T; db = np.array(g['downbeats_s'])
    # fronteiras do gabarito que persistem >= 2 compassos dos dois lados
    gb = [i for i in range(2, len(act) - 2) if (act[i] != act[i - 1]).any() and (act[i] == act[i + 1]).all() and (act[i - 1] == act[i - 2]).all()]
    gt_t = db[gb]; est = np.array([s['t0'] for s in st['sections'][1:]]); bar = 4 * 60 / g['bpm_label']
    rec = np.mean([np.min(np.abs(est - t)) <= 1.05 * bar for t in gt_t]) if len(est) else 0; prec = np.mean([np.min(np.abs(gt_t - t)) <= 1.05 * bar for t in est]) if len(est) else 0
    print('SEC %-13s compassos %d | gabarito %d fronteiras | estimado %d | recall %.2f precisao %.2f' % (g['name'], len(act), len(gt_t), len(est), rec, prec))
