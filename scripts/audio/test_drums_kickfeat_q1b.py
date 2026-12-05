# QUAL1b (precisao do kick na mix): extrai UMA vez os kicks que o tuned6 aceita (mesma logica de onsets.detect_drums_nmf) nas 6 mixes
# reais + 24 arquivos do bench sintetico, com atributos por candidato e os gabaritos (v2 nas reais, verdade exata no bench).
# Cache em lab/q1b/kickfeat_q1b.json (fora do Git); as regras sao testadas sem audio em test_drums_kickrule_q1b.py.
# Uso: blender -b --factory-startup --python test_drums_kickfeat_q1b.py -- [so_bench|so_real]
import sys, os, json, glob, wave, time
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
from analyser.onsets import nmf_front, kick_feats, local_thresh, pick_peaks, NMF_CORE
from analyser import tempo
from test_drums_common import ORDER, SPLIT, SR, ANA, track_paths, load
ROOT = 'F:/Projetos_2/Visualizer_2027'; OUT = ROOT + '/lab/q1b'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(ROOT + '/assets/audio/bench/tuned6.json')); q = P['kick']
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
which = a[0] if a else 'tudo'

def one(x):
    edges, c, B, V, H = nmf_front(x, SR, P); fps = SR / P['hop']; h = H[0]; top = np.percentile(h, 99.5) + 1e-9
    thr = np.maximum(local_thresh(h, fps, q['k']), q['floor'] * top); pk = pick_peaks(h, thr, fps, q['gap'])
    cv = V[(edges[:-1] >= NMF_CORE['kick'][0]) & (edges[1:] <= NMF_CORE['kick'][1])].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
    pk = np.array([k for k in pk if cv[max(0, k - 2):k + 3].max() >= q['gate'] * ref], int)
    tk = (pk * P['hop'] + P['n'] / 2) / SR - q['lat_ms'] / 1000.0; bts = tempo.track(x, SR)['beats']
    Fk = kick_feats(B, V, edges, pk, fps, tk, None, bts); ak = h[pk] / top
    keep = ~((Fk['dec'] >= q['dec_veto'][0]) & (ak < q['dec_veto'][1])); keep &= (Fk['grid'] <= q['grid_prior'][0]) | (ak >= q['grid_prior'][1])
    pk = pk[keep]; t = tk[keep]
    # atributos extras
    dh = V[(c >= 2000) & (c < 5000)].sum(0); med = local_thresh(dh, fps, 0.0); sd = (local_thresh(dh, fps, 1.0) - med) + 1e-9
    w25 = int(round(.025 * fps)); clk = np.array([((dh[max(0, k - w25):k + w25 + 1] - med[max(0, k - w25):k + w25 + 1]) / sd[max(0, k - w25):k + w25 + 1]).max() for k in pk])
    eb = (B[:, (edges[:-1] >= 40) & (edges[1:] <= 120)] ** 2).sum(1) + 1e-12; i60, i130 = int(round(.06 * fps)), int(round(.13 * fps))
    rise = np.array([10 * np.log10(eb[k:k + i130 + 1].max() / eb[max(0, k - i60):k + 1].min()) for k in pk])
    hs = H[1]; ts = np.percentile(hs, 99.5) + 1e-9; sn = np.array([hs[max(0, k - 3):k + 4].max() / ts for k in pk])
    return dict(t=t, act=h[pk] / top, gv=np.array([cv[max(0, k - 2):k + 3].max() / ref for k in pk]), clk=clk, rise=rise, sn=sn,
                dec=Fk['dec'][keep], grid=Fk['grid'][keep]), bts

def rnd(F): return {k: [round(float(v), 4) for v in vv] for k, vv in F.items()}
R = json.load(open(OUT + '/kickfeat_q1b.json')) if os.path.exists(OUT + '/kickfeat_q1b.json') else {}
if which in ('tudo', 'so_real'):
    for nm in ORDER:
        t0 = time.time(); xs = load(track_paths(nm)[0], True); x = xs.mean(1)
        gk = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']]
        f, bts = one(x); R[nm] = dict(grupo=SPLIT[nm], dur=len(x) / SR, gt=[round(v, 4) for v in gk], beats=[round(float(v), 4) for v in bts], f=rnd(f))
        print('KF', nm, len(f['t']), 'kicks tuned6', len(gk), 'gt', f'{time.time() - t0:.0f}s', flush=True)
        json.dump(R, open(OUT + '/kickfeat_q1b.json', 'w'))
if which in ('tudo', 'so_bench'):
    D = ROOT + '/assets/audio/bench'
    for jf in sorted(glob.glob(f'{D}/bench_*.json')):
        m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
        f, bts = one(x); R[os.path.basename(jf)[6:-5]] = dict(grupo='bench_' + m['conjunto'], nivel=m['nivel'], dur=m['dur_s'], gt=m['verdade']['kick'], f=rnd(f))
    json.dump(R, open(OUT + '/kickfeat_q1b.json', 'w')); print('KF bench ok', flush=True)
print('KF FIM', flush=True)
