# Detector novo na mix real da Sweet contra o gabarito (circular) dos stems. EXPERIMENT.
# Uso: blender -b --factory-startup --python real_check.py -- <mix.wav> <stems_analysis.json> <params.json>
import sys, json
import numpy as np, aud
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate, format_report
from analyser.onsets import detect_drums
a = sys.argv[sys.argv.index('--') + 1:]
x = aud.Sound(a[0]).resample(44100, False).data().astype(np.float32).mean(1); g = json.load(open(a[1]))['onsets']; P = json.load(open(a[2]))
o = detect_drums(x, 44100, P); T = {c: [e['t'] for e in g[c]] for c in ('kick', 'snare', 'hat')}
print(format_report(evaluate(T, {c: [t for t, _ in o[c]] for c in o}, len(x) / 44100, .05)))
