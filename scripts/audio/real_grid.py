# Em musica real: fracao dos eventos detectados que cai NA grade de 16avos (+-30 ms), separando acertos (TP) e falsos positivos (FP) contra o gabarito. EXPERIMENT.
# Sem gabarito: so a fracao total na grade por classe (acaso para 16avos a +-30 ms ~ 0.52 a 129 BPM). Uso: ... -- <params.json> <mix> [stems_analysis.json]
import sys, json
import numpy as np, aud
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import detect_drums
from analyser import tempo, grid
a = sys.argv[sys.argv.index('--') + 1:]; P = json.load(open(a[0]))
for path in a[1:]:
    if path.endswith('.json'): continue
    x = aud.Sound(path).resample(44100, False).data().astype(np.float32).mean(1); dur = len(x) / 44100
    ev = detect_drums(x, 44100, P); tr = tempo.track(x, 44100); b = grid.extend_beats(tr['beats'], dur); gt, _, _ = grid.subdivision_times(b, 4)
    chance = 0.06 / (60 / tr['bpm'] / 4); line = '%-34s bpm %6.2f chance %.2f ' % (path.replace(chr(92), '/').split('/')[-1][:34], tr['bpm'], min(1, chance))
    G = json.load(open(a[-1]))['onsets'] if a[-1].endswith('.json') else None
    for c in ('kick', 'snare', 'hat'):
        t = np.array([t for t, _ in ev[c]]); on = np.array([np.min(abs(gt - v)) <= .03 for v in t])
        s = '%s %.2f' % (c, on.mean())
        if G:
            T = np.array([e['t'] for e in G[c]]); tp = np.array([np.min(abs(T - v)) <= .05 for v in t]); s += ' (TP %.2f FP %.2f)' % (on[tp].mean() if tp.any() else 0, on[~tp].mean() if (~tp).any() else 0)
        line += '| ' + s + ' '
    print(line)
