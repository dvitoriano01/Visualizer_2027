# SEC1: guarda em cache (pickle, fora do Git) as features por batida e as batidas de cada faixa, para varrer variantes de secoes sem recalcular.
# Uso: blender -b --factory-startup --python test_music_sections_cache.py -- <pasta_cache>
import sys, json, glob, pickle, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; D = sys.argv[sys.argv.index('--') + 1]; os.makedirs(D, exist_ok=True)
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav')] + [json.load(open(f)) for f in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json')) if 'drums' not in f and 'escuta' not in f]
for g in SETS:
    x, sr = librosa.load(g['mix'], sr=44100, mono=True); b = grid.extend_beats(tempo.track(x, sr)['beats'], len(x) / sr); F = S.beat_features(x, sr, b)
    F = {k: v for k, v in F.items() if not k.startswith('frame_')}
    pickle.dump(dict(F=F, g={k: v for k, v in g.items() if k in ('name', 'bar_activity', 'downbeats_s', 'bpm_label', 'beat_octave_vs_label')}, dur=len(x) / sr), open(D + '/' + g['name'].replace(' ', '_') + '.pkl', 'wb')); print('CACHE', g['name'], flush=True)
