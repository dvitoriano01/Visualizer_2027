# QUAL1a: avalia o kick do detector tuned6 (mix) contra o gabarito v2 (gt_drums_<Nome>_v2.json); tolerancia 50 ms. Acrescenta 'tuned6_vs_v2' em drums_v2_eval.json.
# Uso: blender -b --factory-startup --python test_drums_gt_v2_eval.py
import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import evaluate
from analyser import onsets
from test_drums_common import ORDER, SPLIT, track_paths, load, ANA, SR, ROOT
P = json.load(open(ROOT + '/assets/audio/bench/tuned6.json')); out = {}; agg = {}
for nm in ORDER:
    xs = load(track_paths(nm)[0], True); det = onsets.detect_drums(xs.mean(1), SR, P, x_lr=xs); dt = [e[0] for e in det['kick']]
    res = {}
    for ver, f in (('v1', f'{ANA}/gt_drums_{nm}.json'), ('v2', f'{ANA}/gt_drums_{nm}_v2.json')):
        g = [e['t'] for e in json.load(open(f))['eventos']['kick']]; r = evaluate({'kick': g}, {'kick': dt}, len(xs) / SR, .05)['kick']
        res[ver] = dict(n_gt=r['n_truth'], n_det=r['n_pred'], precisao=r['precision'], recall=r['recall'], f1=r['f1'], err_med_ms=(r['err_ms'] or {}).get('median'))
        if ver == 'v2': a = agg.setdefault(SPLIT[nm], [0, 0, 0]); a[0] += r['tp']; a[1] += r['fp']; a[2] += r['fn']
    out[nm] = res; print(nm, SPLIT[nm], res, flush=True)
summ = {}
for sp, (tp, fp, fn) in agg.items():
    p = tp / max(1, tp + fp); rc = tp / max(1, tp + fn); summ[sp] = [round(p, 3), round(rc, 3), round(2 * p * rc / max(1e-9, p + rc), 3)]
print('AGREGADO v2 (P/R/F1):', summ)
j = json.load(open(f'{ANA}/drums_v2_eval.json')); j['tuned6_vs_gabaritos'] = out; j['tuned6_vs_v2_agregado_P_R_F1'] = summ; json.dump(j, open(f'{ANA}/drums_v2_eval.json', 'w'), indent=1)
