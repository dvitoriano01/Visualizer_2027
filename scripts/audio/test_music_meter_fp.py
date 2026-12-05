# Alarme FALSO de compasso: structure.meter_estimate em todas as refs (primeiros 120 s; todas em 4/4 pelo que se sabe; Hey Ya tem compassos de 2/4 no meio).
# Uso: blender -b --factory-startup --python test_music_meter_fp.py   -> assets/audio/analysis/music_meter_fp_eval.json
import sys, json, glob, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; out = {}
files = sorted(glob.glob(ROOT + 'reference/Audio Reference/Musicas/*.mp3') + glob.glob(ROOT + 'reference/Audio Reference/*.mp3'))
for f in files:
    x, sr = librosa.load(f, sr=44100, mono=True, duration=120); b = grid.extend_beats(tempo.track(x, sr)['beats'], len(x) / sr)
    m, sc = S.meter_estimate(S.beat_features(x, sr, b)); nm = os.path.basename(f)[:40]; out[nm] = dict(meter=m, s3=sc[3], s4=sc[4], folga4=round(sc[4] - sc[3], 3)); print('FP %-40s' % nm, out[nm])
fp = sum(v['meter'] == 3 for v in out.values()); out['RESUMO'] = dict(n=len(files), meter3=fp, menor_folga4=min(v['folga4'] for v in out.values() if isinstance(v, dict) and 'folga4' in v)); print('RESUMO', out['RESUMO'])
json.dump(out, open(ROOT + 'assets/audio/analysis/music_meter_fp_eval.json', 'w'), indent=1)
