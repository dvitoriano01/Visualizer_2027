# D1: bench sintetico (verdade exata) para um arquivo de parametros: F1 agregado por conjunto (treino/teste) e classe, todos os niveis
# e so acompanhados. Uma linha por conjunto. Uso: blender ... --python test_drums_bench.py -- <params.json> [rotulo]
import sys, glob, json, wave
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from analyser.onsets import detect_drums
a = sys.argv[sys.argv.index('--') + 1:]; P = json.load(open(a[0])); lab = a[1] if len(a) > 1 else a[0][-12:]
D = 'F:/Projetos_2/Visualizer_2027/assets/audio/bench'; agg = {}; err = {}
for jf in sorted(glob.glob(f'{D}/bench_*.json')):
    m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    ev = detect_drums(x, 44100, P); r = evaluate(m['verdade'], {c: [t for t, _ in ev[c]] for c in ev}, m['dur_s'], .05)
    for c in r:
        for key in ((m['conjunto'], 'todos', c), (m['conjunto'], 'acomp', c)) if m['nivel'] != 'solo' else ((m['conjunto'], 'todos', c),):
            g = agg.setdefault(key, [0, 0, 0]); g[0] += r[c]['tp']; g[1] += r[c]['fp']; g[2] += r[c]['fn']
        if r[c]['err_ms']: err.setdefault(c, []).append(r[c]['err_ms']['median'])
f1 = lambda tp, fp, fn: 2 * tp / max(1, 2 * tp + fp + fn)
for cj in ('treino', 'teste'):
    for nv in ('todos', 'acomp'):
        print('BENCH', lab, cj, nv, ' '.join(f"{c} {f1(*agg[(cj, nv, c)]):.3f}" for c in ('kick', 'snare', 'hat')))
print('BENCH', lab, 'erro mediano ms', {c: round(float(np.median(v)), 1) for c, v in err.items()})
