# Atribuicao de falsos positivos na mix real: cada FP coincide (+-30 ms) com que evento dos outros stems? EXPERIMENT.
import sys, json
import numpy as np, aud
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import detect_drums
a = sys.argv[sys.argv.index('--') + 1:]
x = aud.Sound(a[0]).resample(44100, False).data().astype(np.float32).mean(1); G = json.load(open(a[1]))['onsets']; P = json.load(open(a[2]))
o = detect_drums(x, 44100, P); keys = ['kick', 'snare', 'hat', 'bass_note', 'lead_note', 'vocal_onset']
for c in ('kick', 'snare', 'hat'):
    T = np.array([e['t'] for e in G[c]]); cnt = {'tp': 0}; 
    for t, s in o[c]:
        if np.min(abs(T - t)) <= .05: cnt['tp'] += 1; continue
        att = [k for k in keys if k != c and len(G[k]) and np.min(abs(np.array([e['t'] for e in G[k]]) - t)) <= .03]
        k = '+'.join(att) if att else 'nada'; cnt[k] = cnt.get(k, 0) + 1
    print(c, dict(sorted(cnt.items(), key=lambda kv: -kv[1])[:7]))
