# QUAL1b: detector completo na MIX para varios arquivos de parametros. Kick contra o gabarito v2 (gt_drums_<Nome>_v2.json),
# snare/hat contra o gabarito do stem (gt_drums_<Nome>.json). Tolerancia 50 ms. Agrega por ajuste/teste e grava
# assets/audio/analysis/drums_q1b_eval.json (chave = rotulo). Uso: blender ... --python test_drums_eval_q1b.py -- <rotulo>=<params.json> ...
import sys, json, os, time
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
from eval_onsets import evaluate
from analyser.onsets import detect_drums
from test_drums_common import ORDER, SPLIT, track_paths, load, ANA, SR
CL = ('kick', 'snare', 'hat'); OUTF = f'{ANA}/drums_q1b_eval.json'
def gt(nm):
    g = {c: [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos'][c]] for c in CL}
    g['kick'] = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']]; return g
AUD = {nm: load(track_paths(nm)[0], True) for nm in ORDER}
J = json.load(open(OUTF)) if os.path.exists(OUTF) else {}
for arg in sys.argv[sys.argv.index('--') + 1:]:
    lab, pf = arg.split('='); P = json.load(open(pf)); res = {}; agg = {}; t0 = time.time()
    for nm in ORDER:
        xlr = AUD[nm]; ev = detect_drums(xlr.mean(1), SR, P, x_lr=xlr)
        r = evaluate(gt(nm), {c: [e[0] for e in ev[c]] for c in CL}, len(xlr) / SR, .05)
        res[nm] = {c: dict(n_gt=r[c]['n_truth'], n_det=r[c]['n_pred'], p=r[c]['precision'], r=r[c]['recall'], f1=r[c]['f1'], err_med_ms=(r[c]['err_ms'] or {}).get('median')) for c in CL}
        for c in CL:
            a = agg.setdefault(f'{SPLIT[nm]}|{c}', [0, 0, 0]); a[0] += r[c]['tp']; a[1] += r[c]['fp']; a[2] += r[c]['fn']
    summ = {k: [round(tp / max(1, tp + fp), 3), round(tp / max(1, tp + fn), 3), round(2 * tp / max(1, 2 * tp + fp + fn), 3)] for k, (tp, fp, fn) in sorted(agg.items())}
    J[lab] = dict(params=os.path.basename(pf), gabarito='kick: gt_drums_<Nome>_v2.json; snare/hat: gt_drums_<Nome>.json', tol_s=.05, agregado_P_R_F1=summ, por_faixa=res)
    json.dump(J, open(OUTF, 'w'), indent=1)
    print('Q1B', lab, ' '.join(f"{k} {v[2]:.3f}" for k, v in summ.items()), f'({time.time() - t0:.0f}s)', flush=True)
    print('Q1B', lab, 'kick por faixa', {nm: res[nm]['kick']['f1'] for nm in ORDER}, flush=True)
