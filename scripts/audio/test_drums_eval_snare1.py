# SNARE1: detector completo na MIX; kick contra gt_drums_<Nome>_v2, snare contra v1 (gt_drums_<Nome>) E v2 (gt_snare_<Nome>_v2), hat contra v1. Tol. 50 ms.
# Uso: blender ... --python test_drums_eval_snare1.py -- <rotulo>=<params.json> ...   (grava assets/audio/analysis/drums_snare1_eval.json)
import sys, json, os, time
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
from eval_onsets import evaluate
from analyser.onsets import detect_drums
from test_drums_common import ORDER, SPLIT, track_paths, load, ANA, SR
OUTF = f'{ANA}/drums_snare1_eval.json'; ev_ = lambda p, k: [e['t'] for e in json.load(open(p))['eventos'][k]]
AUD = {nm: load(track_paths(nm)[0], True) for nm in ORDER}; J = json.load(open(OUTF)) if os.path.exists(OUTF) else {}
for arg in sys.argv[sys.argv.index('--') + 1:]:
    lab, pf = arg.split('='); P = json.load(open(pf)); agg = {}; res = {}; t0 = time.time()
    for nm in ORDER:
        xlr = AUD[nm]; ev = detect_drums(xlr.mean(1), SR, P, x_lr=xlr); det = {c: [e[0] for e in ev[c]] for c in ev}; res[nm] = {}
        for tag, c, gp, k in (('kick_v2', 'kick', f'{ANA}/gt_drums_{nm}_v2.json', 'kick'), ('snare_v1', 'snare', f'{ANA}/gt_drums_{nm}.json', 'snare'), ('snare_v2', 'snare', f'{ANA}/gt_snare_{nm}_v2.json', 'snare'), ('hat_v1', 'hat', f'{ANA}/gt_drums_{nm}.json', 'hat')):
            r = evaluate({c: ev_(gp, k)}, {c: det[c]}, len(xlr) / SR, .05)[c]; res[nm][tag] = dict(n_gt=r['n_truth'], n_det=r['n_pred'], p=r['precision'], r=r['recall'], f1=r['f1'], err_med_ms=(r['err_ms'] or {}).get('median'))
            a = agg.setdefault(f'{SPLIT[nm]}|{tag}', [0, 0, 0]); a[0] += r['tp']; a[1] += r['fp']; a[2] += r['fn']
    summ = {k: [round(tp / max(1, tp + fp), 3), round(tp / max(1, tp + fn), 3), round(2 * tp / max(1, 2 * tp + fp + fn), 3)] for k, (tp, fp, fn) in sorted(agg.items())}
    J[lab] = dict(params=os.path.basename(pf), tol_s=.05, agregado_P_R_F1=summ, por_faixa=res); json.dump(J, open(OUTF, 'w'), indent=1)
    print('S1E', lab, ' '.join(f"{k} {v[2]:.3f}" for k, v in summ.items()), f'({time.time() - t0:.0f}s)', flush=True)
    for tg in ('snare_v1', 'snare_v2'): print('S1E', lab, tg, {nm: res[nm][tg]['f1'] for nm in ORDER}, flush=True)
