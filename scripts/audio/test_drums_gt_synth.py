# D1: valida o extrator de gabarito (test_drums_gt.extract) nos arquivos 'solo' do bench sintetico (verdade exata).
# Uso: blender -b --factory-startup --python test_drums_gt_synth.py -- [nivel=solo]
import sys, glob, json, wave
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
import test_drums_gt as G
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; LV = a[0] if a else 'solo'
DIR = 'F:/Projetos_2/Visualizer_2027/assets/audio/bench'
def read(p):
    w = wave.open(p, 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x
def run(P=G.GT, quiet=False):
    tot = {c: [0, 0, 0] for c in G.CL}; err = {c: [] for c in G.CL}
    for jf in sorted(glob.glob(f'{DIR}/bench_*_{LV}.json')):
        m = json.load(open(jf)); ev = G.extract(read(jf[:-5] + '.wav'), 44100, P); pr = {c: [t for t, _ in ev[c]] for c in G.CL}
        r = evaluate(m['verdade'], pr, m['dur_s'], .05); line = []
        for c in G.CL:
            for k, f in enumerate(('tp', 'fp', 'fn')): tot[c][k] += r[c][f]
            if r[c]['err_ms']: err[c].append(r[c]['err_ms']['median'])
            line.append(f"{c} {r[c]['precision']:.2f}/{r[c]['recall']:.2f}/{r[c]['f1']:.2f} e{(r[c]['err_ms'] or {}).get('median')}")
        if not quiet: print(f"{m['padrao']:11s}", ' | '.join(line))
    res = {}
    for c in G.CL:
        tp, fp, fn = tot[c]; p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); res[c] = (round(p, 3), round(rc, 3), round(2 * p * rc / max(1e-9, p + rc), 3), float(np.median(err[c])) if err[c] else None)
    if not quiet: print('TOTAL', LV, res)
    return res
if __name__ == '__main__': run()
