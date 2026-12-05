# VOZ3: avaliacao PONTA A PONTA (a partir da mix, via vocal._lean/_lean_v3) do padrao vs variantes v3/v3all. Uso: ... -- synth | <faixas...>
import sys, os, json, time, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, test_vocal as T
from scipy.io import wavfile
from analyser import vocal as V
ROOT = 'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
MIX = {'Sweet': SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'}
for nm in ('Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho'): MIX[nm] = json.load(open(A + 'gt_%s.json' % nm))['mix']
a = sys.argv[sys.argv.index('--') + 1:]; res = {}
def pool(v, k): v = np.asarray(v, float); n = len(v) // k * k; return np.sqrt((v[:n].reshape(-1, k) ** 2).mean(1))
def run(x, sr):
    t0 = time.time(); F0 = V._lean(x, sr); t1 = time.time(); F3 = V._lean_v3(x, sr); t2 = time.time()
    o = {'padrao': V.vocal_activity(x, sr, 100, _F=F0), 'v3': V.vocal_activity(x, sr, 100, _F=F3, variant='v3'), 'v3all': V.vocal_activity(x, sr, 100, _F=F3, variant='v3all')}
    for nm in ('v3', 'v3all'): o['mix_' + nm] = dict(env=(o['padrao']['env'] + o[nm]['env']) / 2, conf=(o['padrao']['conf'] + o[nm]['conf']) / 2)
    return o, dict(t_lean=round(t1 - t0, 1), t_lean_v3=round(t2 - t1, 1))
if a[0] == 'synth':
    for i in range(8):
        sr, x = wavfile.read(ROOT + 'lab/voz2/mix_%02d.wav' % i); x = x.astype(np.float32) / 32768; t = np.load(ROOT + 'lab/voz2/truth_%02d.npz' % i)
        o, tm = run(x, sr); g = pool(t['gt_voz'], 10); pr = pool(t['pres_voz'], 10)[:len(g)] > 0.5; r = {}
        for k, v in o.items():
            e = pool(v['env'], 10)[:len(g)]; ee = np.log1p(np.maximum(e, 0) * 10) if False else e
            gl = T.env(g); pe = T.env(e * np.percentile(g, 95) * 0 + e) if False else None
            z = np.convolve(e, np.ones(3) / 3, "same")
            r[k] = dict(corr=float(np.corrcoef(z, gl)[0, 1]), auc_pres=T.auc(z, pr), conf_auc=T.auc(pool(v['conf'], 10)[:len(g)], pr))
        res['mix_%02d' % i] = dict(r=r, **tm); print(i, {k: (round(v['corr'], 3), round(v['auc_pres'], 3)) for k, v in r.items()}, tm, flush=True)
    json.dump(res, open(ROOT + 'lab/voz3/final_synth.json', 'w'), indent=1)
else:
    for nm in a:
        y, sr = librosa.load(MIX[nm], sr=V.SR_AN, mono=False); y = y if y.ndim == 2 else np.vstack([y, y]); D = np.load(ROOT + 'lab/v2/cache/%s.npz' % nm)
        o, tm = run(y, sr); g = T.pool10(D['gt_voc']); lab = g > 0.15 * np.percentile(g, 95); r = {}
        for k, v in o.items():
            e = pool(v['env'], 10); m = min(len(e), len(g)); e = e[:m]
            z = np.log1p(e / (np.percentile(e, 95) + 1e-9) * 10) if False else e
            # igual a exportacao: env do preditor (0..1, ja em dominio log) comparado direto a env(gt)
            ge = T.env(g)[:m]; zz = np.convolve(e, np.ones(3) / 3, 'same'); r[k] = dict(corr=float(np.corrcoef(zz, ge)[0, 1]), auc=T.auc(zz, lab[:m]), conf_auc=T.auc(pool(v['conf'], 10)[:m], lab[:m]))
        res[nm] = dict(r=r, **tm); print(nm, {k: (round(v['corr'], 3), round(v['auc'], 3)) for k, v in r.items()}, tm, flush=True)
        json.dump(res, open(ROOT + 'lab/voz3/final_%s.json' % '_'.join(a), 'w'), indent=1)
