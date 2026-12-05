# Uso: blender -b --factory-startup --python run_pipeline.py -- <params.json> <entrada> <saida.json>
import sys, json
import numpy as np, aud
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.pipeline import analyse
a = sys.argv[sys.argv.index('--') + 1:]
x = aud.Sound(a[1]).resample(44100, False).data().astype(np.float32).mean(1); r = analyse(x, 44100, json.load(open(a[0]))); r['source'] = {'file': a[1].replace(chr(92), '/').split('/')[-1], 'duration_s': round(len(x) / 44100, 3)}
json.dump(r, open(a[2], 'w')); print('PIPE bpm', r['bpm'], {c: len(v) for c, v in r['events'].items()}, 'fase', r['bar_phase'], 'conf', r['bar_phase_confidence'])
