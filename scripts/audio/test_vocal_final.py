# V2 (EXPERIMENT 2026-12-05): avaliacao PONTA A PONTA de vocal.vocal_activity / lead_activity a partir da MIX (sem cache de atributos), contra o
# gabarito do cache (gt_voc, gt_oth, gt_oth_chroma a 50 qps). Mede tempo de relogio (1x tempo real = duracao do audio). Metrica = test_vocal.score_lin.
# Uso: blender -b --factory-startup --python scripts/audio/test_vocal_final.py -- <cache> [faixa ...]  -> assets/audio/analysis/vocal_final_eval.json
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
import test_vocal as T, test_vocal_leads as TL
from analyser import vocal as V
SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'; MIX = {'Sweet': SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'}
for _n in ('Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho'): MIX[_n] = json.load(open(T.ROOT + 'assets/audio/analysis/gt_%s.json' % _n))['mix']
a = sys.argv[sys.argv.index('--') + 1:]; cache = a[0]; names = a[1:] or T.NAMES; out = {}
for nm in names:
    D = dict(np.load(os.path.join(cache, nm + '.npz'))); y, _ = librosa.load(MIX[nm], sr=V.SR_AN, mono=False)
    t0 = time.time(); F = V._lean(y, V.SR_AN); voc = V.vocal_activity(y, V.SR_AN, 100, _F=F); led = V.lead_activity(y, V.SR_AN, 100, _F=F); dt = time.time() - t0
    dur = y.shape[1] / V.SR_AN
    gv, go = T.pool10(D['gt_voc']), T.pool10(D['gt_oth'])
    # env a 100 qps -> 10 qps (media de 10 quadros), alinhado ao gabarito
    m10 = lambda v: np.asarray(v[:len(v) // 10 * 10], float).reshape(-1, 10).mean(1)
    ev, el = m10(voc['env']), m10(led['env']); k = min(len(ev), len(gv)); k2 = min(len(el), len(go))
    # o avaliador aplica log1p(e/p95*10) em env(); aqui o env ja esta em escala de dominio-log normalizada -> usa score_lin (corr direta) para ambos
    rv = T.score_lin(ev[:k], gv[:k]); rl = T.score_lin(el[:k2], go[:k2])
    act = gv[:k] > 0.15 * np.percentile(gv, 95); acc = float(np.mean((m10(voc['active'].astype(float))[:k] > 0.5) == act)); f1p = float(np.sum((m10(voc['active'].astype(float))[:k] > 0.5) & act))
    ch = TL.chroma_score(led['chroma'][:, ::2], D)
    out[nm] = dict(dur_s=round(dur, 1), tempo_s=round(dt, 1), rtf=round(dt / dur, 3), voz=rv, voz_active_acc=round(acc, 3), lead=rl, chroma=ch)
    print('FINAL %-14s dur %.0fs tempo %.0fs (%.2fx) | voz %.2f/%.2f acc_active %.2f | lead %.2f/%.2f | chroma acc %.2f top3 %.2f' % (nm, dur, dt, dt / dur, rv['corr'], rv['auc'], acc, rl['corr'], rl['auc'], ch['acc'], ch['top3']), flush=True)
mean = lambda s, k: round(float(np.mean([out[n][s][k] for n in out])), 3)
out['_media'] = dict(voz=dict(corr=mean('voz', 'corr'), auc=mean('voz', 'auc')), lead=dict(corr=mean('lead', 'corr'), auc=mean('lead', 'auc')), chroma=dict(acc=mean('chroma', 'acc'), top3=mean('chroma', 'top3')))
print('MEDIA', out['_media']); json.dump(out, open(T.ROOT + 'assets/audio/analysis/vocal_final_eval.json', 'w'), indent=1)
