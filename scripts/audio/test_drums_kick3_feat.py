# KICK3: extrai UMA vez um POOL FROUXO de candidatos de kick (sem portao/limiar do tuned7) + atributos + flag t7 (aceito pelo tuned7) nas 6 mixes e no bench.
# Cache lab/kick3/pool.json (fora do Git). Uso: blender -b --factory-startup --python test_drums_kick3_feat.py -- [so_bench|so_real]
import sys, os, json, glob, wave, time
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import lab_env  # noqa: F401
from analyser.onsets import nmf_front, kick_feats, kick_precision, local_thresh, pick_peaks, NMF_CORE
from analyser import tempo
from test_drums_common import ORDER, SPLIT, SR, ANA, track_paths, load
ROOT = 'F:/Projetos_2/Visualizer_2027'; OUT = ROOT + '/lab/kick3'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(ROOT + '/assets/audio/bench/tuned7.json')); q = P['kick']
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
which = a[0] if a else 'tudo'

def one(x, want_beats=True):
    edges, c, B, V, H = nmf_front(x, SR, P); fps = SR / P['hop']; h = H[0]; top = np.percentile(h, 99.5) + 1e-9
    cv = V[(edges[:-1] >= NMF_CORE['kick'][0]) & (edges[1:] <= NMF_CORE['kick'][1])].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
    # cadeia tuned7 exata
    thr = np.maximum(local_thresh(h, fps, q['k']), q['floor'] * top); pk7 = pick_peaks(h, thr, fps, q['gap'])
    pk7 = np.array([k for k in pk7 if cv[max(0, k - 2):k + 3].max() >= q['gate'] * ref], int)
    bts = tempo.track(x, SR)['beats'] if want_beats else []
    tk = (pk7 * P['hop'] + P['n'] / 2) / SR - q['lat_ms'] / 1000.0
    Fk = kick_feats(B, V, edges, pk7, fps, tk, None, bts); ak = h[pk7] / top
    keep = ~((Fk['dec'] >= q['dec_veto'][0]) & (ak < q['dec_veto'][1])); keep &= (Fk['grid'] <= q['grid_prior'][0]) | (ak >= q['grid_prior'][1])
    pk7 = kick_precision(pk7[keep], h / top, B, V, edges, c, fps, q); S7 = set(int(k) for k in pk7)
    # pool frouxo
    thr2 = np.maximum(local_thresh(h, fps, 1.0), 0.06 * top); pkL = pick_peaks(h, thr2, fps, q['gap'])
    pk = np.array(sorted(set(int(k) for k in pkL) | S7), int)
    t = (pk * P['hop'] + P['n'] / 2) / SR - q['lat_ms'] / 1000.0
    Fk = kick_feats(B, V, edges, pk, fps, t, None, bts)
    dh = V[(c >= 2000) & (c < 5000)].sum(0); med = local_thresh(dh, fps, 0.0); sd = (local_thresh(dh, fps, 1.0) - med) + 1e-9
    w25 = int(round(.025 * fps)); clk = np.array([((dh[max(0, k - w25):k + w25 + 1] - med[max(0, k - w25):k + w25 + 1]) / sd[max(0, k - w25):k + w25 + 1]).max() for k in pk])
    sub = (edges[:-1] >= 40) & (edges[1:] <= 120); eb = (B[:, sub] ** 2).sum(1) + 1e-12; n = len(eb); i60, i130 = int(round(.06 * fps)), int(round(.13 * fps))
    rise = np.array([10 * np.log10(eb[k:k + i130 + 1].max() / eb[max(0, k - i60):k + 1].min()) for k in pk])
    # nivel local do sub: mediana e percentil 90 do eb (dB) em +-2 s
    ebdb = 10 * np.log10(eb); w2 = int(2 * fps); lm = np.array([np.median(ebdb[max(0, k - w2):k + w2]) for k in pk]); l90 = np.array([np.percentile(ebdb[max(0, k - w2):k + w2], 90) for k in pk])
    pkdb = np.array([ebdb[k:k + i130 + 1].max() for k in pk]); base = np.array([ebdb[max(0, k - i60):k + 1].min() for k in pk])
    # trilhas do sub (30-160 Hz): centroide log-freq e energia em dB, de k-4 a k+36 quadros, passo 2
    sb = (edges[:-1] >= 30) & (edges[1:] <= 160); lf = np.log2(c[sb]); Bs = B[:, sb] ** 2
    cen = []; en = []
    for k in pk:
        idx = [min(n - 1, max(0, k + o)) for o in range(-4, 37, 2)]
        e = Bs[idx].sum(1) + 1e-12; cen.append([round(float((Bs[i] * lf).sum() / (Bs[i].sum() + 1e-12)), 3) for i in idx]); en.append([round(float(10 * np.log10(v)), 1) for v in e])
    hs = H[1]; ts = np.percentile(hs, 99.5) + 1e-9; sn = np.array([hs[max(0, k - 3):k + 4].max() / ts for k in pk])
    return dict(t=t, act=h[pk] / top, gv=np.array([cv[max(0, k - 2):k + 3].max() / ref for k in pk]), clk=clk, rise=rise, lm=lm, l90=l90, pkdb=pkdb, base=base, sn=sn,
                dec=Fk['dec'], grid=Fk['grid'], t7=np.array([1.0 if int(k) in S7 else 0.0 for k in pk])), bts, cen, en

def rnd(F): return {k: [round(float(v), 4) for v in vv] for k, vv in F.items()}
fn = OUT + '/pool.json'; R = json.load(open(fn)) if os.path.exists(fn) else {}
if which in ('tudo', 'so_real'):
    for nm in ORDER:
        t0 = time.time(); xs = load(track_paths(nm)[0], True); x = xs.mean(1)
        gk = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']]
        f, bts, cen, en = one(x); R[nm] = dict(grupo=SPLIT[nm], dur=len(x) / SR, gt=[round(v, 4) for v in gk], beats=[round(float(v), 4) for v in bts], f=rnd(f), cen=cen, en=en)
        print('K3', nm, len(f['t']), 'pool;', int(sum(f['t7'])), 't7; gt', len(gk), f'{time.time() - t0:.0f}s', flush=True)
        json.dump(R, open(fn, 'w'))
if which in ('tudo', 'so_bench'):
    D = ROOT + '/assets/audio/bench'
    for jf in sorted(glob.glob(f'{D}/bench_*.json')):
        m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
        f, bts, cen, en = one(x, True); R[os.path.basename(jf)[6:-5]] = dict(grupo='bench_' + m['conjunto'], nivel=m['nivel'], dur=m['dur_s'], gt=m['verdade']['kick'], f=rnd(f), cen=cen, en=en)
    json.dump(R, open(fn, 'w')); print('K3 bench ok', flush=True)
print('K3 FIM', flush=True)
