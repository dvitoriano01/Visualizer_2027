# D1: diagnostico do extrator de gabarito no sintetico solo: forca dos acertos x FPs, fonte do FP e distancia ao evento mais proximo.
import sys, glob, json, wave, copy
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_drums_gt as G
DIR = 'F:/Projetos_2/Visualizer_2027/assets/audio/bench'
P = copy.deepcopy(G.GT); P.update(json.loads(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else {})
def read(p):
    w = wave.open(p, 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x
for jf in sorted(glob.glob(f'{DIR}/bench_*_solo.json')):
    m = json.load(open(jf)); ev = G.extract(read(jf[:-5] + '.wav'), 44100, P); T = {c: np.array(m['verdade'][c]) for c in G.CL}; out = []
    for c in G.CL:
        src = {}
        for t, s in ev[c]:
            if len(T[c]) and np.min(abs(T[c] - t)) <= .05: continue
            near = min(((abs(T[o] - t).min(), o, (t - T[o][np.argmin(abs(T[o] - t))]) * 1000) for o in G.CL if len(T[o])))
            key = f"{near[1]}{int(round(near[2] / 10) * 10):+d}"; src[key] = src.get(key, 0) + 1
        out.append(c + ':' + ','.join(f'{k}x{v}' for k, v in sorted(src.items(), key=lambda kv: -kv[1])[:4]))
    print(m['padrao'], ' | '.join(out))
