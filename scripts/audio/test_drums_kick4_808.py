# KICK4: F1 do kick (tol. 50 ms) nos 12 casos do bench BAIXO2 (verdade exata) com o detector real. Uso: blender ... --python test_drums_kick4_808.py -- <params.json> <rotulo>
import sys, json, os
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
import librosa
from scipy.io import wavfile
from eval_onsets import match
from analyser.onsets import detect_drums
a = sys.argv[sys.argv.index('--') + 1:]; P = json.load(open(a[0])); B2 = 'F:/Projetos_2/Visualizer_2027/lab/baixo2/'; agg = {}; per = {}
for f in sorted(os.listdir(B2)):
    if not (f.startswith('mix_') and f.endswith('.wav')): continue
    cid = f[4:-4]; sr, m = wavfile.read(B2 + f); xs = (m.astype(np.float32) / 32768).T; xs = librosa.resample(xs, orig_sr=sr, target_sr=44100)
    ev = detect_drums(xs.mean(0), 44100, P, x_lr=xs.T)['kick']; T = sorted(np.load(B2 + 'truth_%s.npz' % cid)['kicks_true'].tolist()); t = [e[0] for e in ev]
    tp = len(match(T, t, .05)); fp = len(t) - tp; fn = len(T) - tp; tipo, v = cid.rsplit('_', 1); g = ('808_' + ('va' if v == '1' else 'tr')) if tipo in ('808_longo', '808_sint', 'sem_baixo') else 'outros'
    per[cid] = [round(2 * tp / max(1, 2 * tp + fp + fn), 3), tp, fp, fn]; s = agg.setdefault(g, [0, 0, 0]); s[0] += tp; s[1] += fp; s[2] += fn
print('K4808', a[1], {g: round(2 * tp / max(1, 2 * tp + fp + fn), 3) for g, (tp, fp, fn) in agg.items()}, flush=True); print('K4808', a[1], per, flush=True)
