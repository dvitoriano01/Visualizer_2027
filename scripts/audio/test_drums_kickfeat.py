# D2 (kick x baixo): extrai, UMA vez, atributos de todos os candidatos de kick (conjunto frouxo) nas 6 mixes reais + 24 arquivos do bench
# sintetico, com rotulo TP/FP (+-50 ms) e se passariam no tuned5. Cache em lab/d2/kickfeat.json (fora do Git); as regras sao testadas
# depois, sem audio, em test_drums_kickrule.py. Uso: blender -b --factory-startup --python test_drums_kickfeat.py -- [so_bench|so_real]
import sys, os, json, glob, wave, time
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
from analyser.onsets import nmf_front, kick_feats, local_thresh, pick_peaks, NMF_CORE
from analyser import notes, tempo
from test_drums_common import ORDER, SPLIT, SR, ANA, track_paths, load
ROOT = 'F:/Projetos_2/Visualizer_2027'; OUT = ROOT + '/lab/d2'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(ROOT + '/assets/audio/bench/tuned5.json')); q = P['kick']
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
which = a[0] if a else 'tudo'

def match(t, g, tol=.05):
    g = np.asarray(g, float); lab = np.zeros(len(t), int); used = np.zeros(len(g), bool)
    pairs = sorted((abs(ti - g[j]), i, j) for i, ti in enumerate(t) for j in np.where(np.abs(g - ti) <= tol)[0])
    for d, i, j in pairs:
        if not lab[i] and not used[j]: lab[i] = 1; used[j] = True
    return lab

def one(x, gk):
    edges, c, B, V, H = nmf_front(x, SR, P); fps = SR / P['hop']; h = H[0]; top = np.percentile(h, 99.5) + 1e-9
    med = local_thresh(h, fps, 0.0); sd = (local_thresh(h, fps, 1.0) - med) + 1e-9            # 1,4826*MAD
    pk = pick_peaks(h, np.maximum(med + 1.0 * sd, 0.08 * top), fps, q['gap'])
    cv = V[(edges[:-1] >= NMF_CORE['kick'][0]) & (edges[1:] <= NMF_CORE['kick'][1])].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
    t = (pk * P['hop'] + P['n'] / 2) / SR - q['lat_ms'] / 1000.0
    bn = notes.transcribe_bass(x, SR)['notes']; bt = tempo.track(x, SR)['beats']
    F = kick_feats(B, V, edges, pk, fps, t, bn, bt)
    F.update(t=t, act=h[pk] / top, z=(h[pk] - med[pk]) / sd[pk], gv=np.array([cv[max(0, k - 2):k + 3].max() / ref for k in pk]), tp=match(t, gk))
    return {k: [round(float(v), 4) for v in vv] for k, vv in F.items()}, len(bn)

R = json.load(open(OUT + '/kickfeat.json')) if os.path.exists(OUT + '/kickfeat.json') else {}
if which in ('tudo', 'so_real'):
    for nm in ORDER:
        t0 = time.time(); x = load(track_paths(nm)[0]); gk = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos']['kick']]
        f, nb = one(x, gk); R[nm] = dict(grupo=SPLIT[nm], n_gt=len(gk), f=f)
        print('KF', nm, len(f['t']), 'cand', sum(f['tp']), 'tp', nb, 'notas', f'{time.time() - t0:.0f}s', flush=True)
        json.dump(R, open(OUT + '/kickfeat.json', 'w'))
if which in ('tudo', 'so_bench'):
    D = ROOT + '/assets/audio/bench'
    for jf in sorted(glob.glob(f'{D}/bench_*.json')):
        m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
        f, nb = one(x, m['verdade']['kick']); R[os.path.basename(jf)[6:-5]] = dict(grupo='bench_' + m['conjunto'], nivel=m['nivel'], n_gt=len(m['verdade']['kick']), f=f)
    json.dump(R, open(OUT + '/kickfeat.json', 'w')); print('KF bench ok', flush=True)
print('KF FIM', flush=True)
