# V2 (EXPERIMENT 2026-12-05): ajusta e FIXA os coeficientes finais de voz (ridge+logistica, e2_min) e leads (ridge, l_side+mid) a partir do cache v2,
# mede TESTE (deixa-uma-faixa-fora) e AJUSTE por faixa, junto com a base da exportacao (v_ms p/ voz, l_side_h p/ leads).
# Uso: blender -b --factory-startup --python scripts/audio/test_vocal_fit.py -- <cache> ; grava assets/audio/analysis/vocal_coefs.json
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import test_vocal as T, test_vocal_leads as TL
VK = ['v_cen2', 'v_2s_m', 'v_2s_c1', 'v_2s_s', 'ctx_mid', 'ctx_side']
LK = ['l_side_h', 'l_h1_s', 'l_h1_m', 'l_base', 'ctx_side', 'ctx_all']
a = sys.argv[sys.argv.index('--') + 1:]; DS = T.load(a[0]); out = {}
base_v = {nm: T.score(T.pool10(D['v_ms']), T.pool10(D['gt_voc'])) for nm, D in DS.items()}
base_l = {nm: T.score(T.pool10(D['l_side_h']), T.pool10(D['gt_oth'])) for nm, D in DS.items()}
m = lambda r, k: round(float(np.mean([v[k] for v in r.values()])), 3)
rv = T.loto(DS, VK, kind='ridge'); lv = T.loto(DS, VK, kind='logit'); rl = TL.loto_l(DS, LK)
coef = lambda md: dict(mu=[round(float(x), 6) for x in md['mu']], sd=[round(float(x), 6) for x in md['sd']], w=[round(float(x), 6) for x in md['w']])
out['voz_keys'] = VK; out['lead_keys'] = LK; out['voz_ridge'] = coef(rv['model']); out['voz_logit'] = coef(lv['model']); out['lead_ridge'] = coef(rl['model'])
for tag, r in (('voz_ridge', rv), ('voz_logit', lv), ('lead_ridge', rl)):
    r.pop('model'); out['eval_' + tag] = r
    print(tag, 'teste', r['teste_media'], 'ajuste', r['ajuste_media'], r['teste'])
out['base_voz_v_ms'] = dict(media=dict(corr=m(base_v, 'corr'), auc=m(base_v, 'auc')), **base_v); out['base_lead_l_side_h'] = dict(media=dict(corr=m(base_l, 'corr'), auc=m(base_l, 'auc')), **base_l)
print('base voz', out['base_voz_v_ms']['media'], base_v); print('base lead', out['base_lead_l_side_h']['media'], base_l)
json.dump(out, open(T.ROOT + 'assets/audio/analysis/vocal_coefs.json', 'w'), indent=1)
