# D1: avalia o detector de bateria na MIX contra o gabarito do stem (gt_drums_<Nome>.json). Uma linha por faixa; detalhes em JSON.
# Uso: blender -b --factory-startup --python test_drums_eval.py -- <modo: detect|pipeline> <params.json> <rotulo> [faixas...]
import sys, json, time
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate
from test_drums_common import ORDER, SPLIT, track_paths, load, ANA, SR
CL = ('kick', 'snare', 'hat')
def gt(nm): return {c: [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos'][c]] for c in CL}
SRC = lambda nm: track_paths(nm)[0]          # fonte do audio avaliado (mix); trocavel p/ teto com stem separado
def run(detect, label, names=ORDER, save=True, quiet=False):
    res = {}; agg = {}
    for nm in names:
        xlr = load(SRC(nm), True); t0 = time.time(); ev = detect(xlr.mean(1), xlr); dt = time.time() - t0
        r = evaluate(gt(nm), {c: [e[0] if isinstance(e, (tuple, list)) else e['t'] for e in ev[c]] for c in CL}, len(xlr) / SR, .05); res[nm] = r
        for c in CL:
            a = agg.setdefault((SPLIT[nm], c), [0, 0, 0]); a[0] += r[c]['tp']; a[1] += r[c]['fp']; a[2] += r[c]['fn']
        if not quiet: print(f"{label} {nm:13s} {SPLIT[nm]:6s} " + ' | '.join(f"{c} {r[c]['precision']:.2f}/{r[c]['recall']:.2f}/{r[c]['f1']:.2f} e{(r[c]['err_ms'] or {}).get('median')}" for c in CL) + f'  ({dt:.0f}s)', flush=True)
    summ = {}
    for (sp, c), (tp, fp, fn) in agg.items():
        p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); summ[f'{sp}|{c}'] = [round(p, 3), round(rc, 3), round(2 * p * rc / max(1e-9, p + rc), 3)]
    if not quiet: print(label, 'AGREGADO (prec/rec/F1):', summ, flush=True)
    if save: json.dump({'rotulo': label, 'gabarito': 'gt_drums_<Nome>.json (test_drums_gt.py)', 'tol_s': .05, 'por_faixa': res, 'agregado': summ}, open(f'{ANA}/drums_{label}_eval.json', 'w'), indent=1)
    return res, summ
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; mode, pf, label = a[0], a[1], a[2]; names = a[3:] or ORDER; P = json.load(open(pf))
    if mode.endswith('_sep'): SRC = lambda nm: f'F:/Projetos_2/Visualizer_2027/lab/sep/{nm}/drums.wav'; mode = mode[:-4]   # teto: drums separado (Demucs, so lab)
    if mode == 'pipeline':
        from analyser.pipeline import analyse
        det = lambda x, xlr: {c: [(e['t'],) for e in v] for c, v in analyse(x, SR, P)['events'].items()}
    else:
        from analyser.onsets import detect_drums
        det = lambda x, xlr: detect_drums(x, SR, P)
    run(det, label, names)
