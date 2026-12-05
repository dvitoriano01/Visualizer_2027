# QUAL1a: valida o extrator v2 de kick no bench sintetico solo (verdade exata). Uso: blender -b --factory-startup --python test_drums_gt_v2_synth.py -- [nivel=solo]
import sys, glob, json, wave
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import evaluate
import test_drums_gt_v2 as G
DIR = 'F:/Projetos_2/Visualizer_2027/assets/audio/bench'
def read(p):
    w = wave.open(p, 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x
def run(P=G.V2, LV='solo', quiet=False):
    tp = fp = fn = 0; err = []
    for jf in sorted(glob.glob(f'{DIR}/bench_*_{LV}.json')):
        m = json.load(open(jf)); ev, rej = G.extract_v2(read(jf[:-5] + '.wav'), 44100, P, True); r = evaluate({'kick': m['verdade']['kick']}, {'kick': [t for t, _ in ev]}, m['dur_s'], .05)['kick']
        tp += r['tp']; fp += r['fp']; fn += r['fn']
        if r['err_ms']: err.append(r['err_ms']['median'])
        if not quiet: print(f"{m['padrao']:11s} P{r['precision']:.2f} R{r['recall']:.2f} F{r['f1']:.2f} e{(r['err_ms'] or {}).get('median')} nT{r['n_truth']} nP{r['n_pred']} {rej}")
    p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); f = 2 * p * rc / max(1e-9, p + rc)
    res = (round(p, 3), round(rc, 3), round(f, 3), float(np.median(err)) if err else None)
    if not quiet: print('TOTAL', LV, res)
    return res
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; run(LV=a[0] if a else 'solo')
