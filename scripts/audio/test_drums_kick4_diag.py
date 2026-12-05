# KICK4 diagnostico: com o modelo joint (ajuste + k808_tr), P/R por caso 808 e distribuicao dos atributos em TP x FP x FN nos 808 de validacao.
import sys, json
import numpy as np
sys.argv = [sys.argv[0], '--', 'diag', 'act,gv,clk,risec,relc,dcen,cvar,gridc,dec,sn,dec20,dec36,c0', '3', '1']
src = open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick4_lr.py', encoding='utf-8').read().split('GROUPS = (')[0]
exec(compile(src, 'k4lr', 'exec'))
from eval_onsets import match
for nm, e in R.items():
    if not (e['grupo'].startswith('k808') or e['grupo'] == 'ajuste'): continue
    k = sel(e, .5, .2, 1.1); t = e['t']; gt = sorted(e['gt']); y = e['y'] > 0
    tp = int((k & y).sum()); fp = int((k & ~y).sum()); fn = int(len(gt) - len(match(gt, list(t[k]), .05)))
    print('K4D', nm, e['grupo'], 'TP', tp, 'FP', fp, 'FN', fn, ' media atributos (TP|FP|perdidos-no-pool):', flush=True)
    miss = y & ~k
    for j, f in enumerate(FEATS):
        print('   ', f, *[round(float(v[:, j].mean()), 2) if len(v) else None for v in (e['X'][k & y], e['X'][k & ~y], e['X'][miss])])
