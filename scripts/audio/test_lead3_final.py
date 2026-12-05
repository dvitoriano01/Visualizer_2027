# LEAD3: avaliacao ponta a ponta (da mix, API real) do padrao vs lead3/lead3all. Uso: ... -- synth | <faixas...>
import sys, os, json, time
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
    d0 = V.lead_activity(x, sr, 100, _F=F0)['env']; d0b = V.lead_activity(x, sr, 100, _F=F3)['env']; t3 = time.time()
    o = {'padrao': d0, 'lead3': V.lead_activity(x, sr, 100, _F=F3, variant='lead3')['env'], 'lead3all': V.lead_activity(x, sr, 100, _F=F3, variant='lead3all')['env']}
    return o, dict(t_lean=round(t1 - t0, 1), t_lean_v3=round(t2 - t1, 1), padrao_ident_v3F=bool(np.array_equal(d0, d0b)))
if a[0] == 'synth':
    for i in range(8):
        sr, x = wavfile.read(ROOT + 'lab/voz2/mix_%02d.wav' % i); x = x.astype(np.float32) / 32768; t = np.load(ROOT + 'lab/voz2/truth_%02d.npz' % i)
        o, tm = run(x, sr); g = pool(t['gt_lead'], 10); pr = pool(t['pres_lead'], 10)[:len(g)] > 0.5; r = {}
        for k, e in o.items():
            e = pool(e, 10)[:len(g)]; z = np.convolve(e, np.ones(3) / 3, 'same'); r[k] = dict(corr=float(np.corrcoef(z, T.env(g)[:len(z)])[0, 1]), auc=T.auc(z, pr[:len(z)]))
        res['mix_%02d' % i] = dict(r=r, **tm); print(i, {k: (round(v['corr'], 3), round(v['auc'], 3)) for k, v in r.items()}, tm, flush=True)
    for k in ('padrao', 'lead3', 'lead3all'): print('MEDIA', k, round(np.mean([v['r'][k]['corr'] for v in res.values()]), 3), round(np.mean([v['r'][k]['auc'] for v in res.values()]), 3))
else:
    for nm in a:
        y, sr = librosa.load(MIX[nm], sr=V.SR_AN, mono=False); y = y if y.ndim == 2 else np.vstack([y, y]); D = np.load(ROOT + 'lab/v2/cache/%s.npz' % nm)
        o, tm = run(y, sr); g = T.pool10(D['gt_oth']); lab = g > 0.15 * np.percentile(g, 95); r = {}
        for k, e in o.items():
            e = pool(e, 10); m = min(len(e), len(g)); zz = np.convolve(e[:m], np.ones(3) / 3, 'same'); r[k] = dict(corr=float(np.corrcoef(zz, T.env(g)[:m])[0, 1]), auc=T.auc(zz, lab[:m]))
        res[nm] = dict(r=r, **tm); print(nm, {k: (round(v['corr'], 3), round(v['auc'], 3)) for k, v in r.items()}, tm, flush=True)
json.dump(res, open(ROOT + 'lab/lead3/final_%s.json' % '_'.join(a), 'w'), indent=1)
