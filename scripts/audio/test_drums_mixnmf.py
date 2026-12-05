# D1: variantes do detector na MIX (NMF fixa no fluxo do gabarito aplicada a mix; HPSS por mediana nas bandas). So resumo; detalhes em JSON.
# Uso: blender -b --factory-startup --python test_drums_mixnmf.py -- <rotulo> '<json params extras>' [ajuste|teste|todas]
import sys, json, copy
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import test_drums_gt as G
from analyser.dsp import stft_mag, local_thresh, pick_peaks
from test_drums_common import ORDER, SPLIT, SR
import test_drums_eval as E
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; X = json.loads(a[1]) if len(a) > 1 else {}; which = a[2] if len(a) > 2 else 'todas'
P = copy.deepcopy(G.GT)
for k, v in X.items():
    if isinstance(v, dict) and isinstance(P.get(k), dict): P[k].update(v)
    else: P[k] = v
def medfilt_t(B, w):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    pad = w // 2; out = np.empty_like(B)
    for b in range(B.shape[1]): out[:, b] = np.median(sw(np.pad(B[:, b], pad, mode='edge'), w), axis=1)
    return out
def medfilt_f(B, w):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    pad = w // 2; return np.median(sw(np.pad(B, ((0, 0), (pad, pad)), mode='edge'), w, axis=1), axis=2)
def bands_of(x):
    S, fr = stft_mag(x, SR, P['n'], P['hop']); e = G.band_edges(); return G.to_bands(S, fr, e), e
def detect(x, xlr):
    B, edges = bands_of(x)
    if P.get('hpss_t'):
        H_ = medfilt_t(B, P['hpss_t']); Pp = medfilt_f(B, P['hpss_f']) if P.get('hpss_f') else B
        B = B * (Pp ** 2 / (Pp ** 2 + H_ ** 2 + 1e-12))
    L = np.log1p(P['g'] * B / (np.percentile(B, 99.9) + 1e-9)); lag = P['lag']
    V = np.maximum(L - np.vstack([np.repeat(L[:1], lag, 0), L[:-lag]]), 0).T
    W0 = G.priors(edges, P['click'], P['kw'], P['body'], P['tom']); W, H = G.nmf(V, W0, P['iters'], P['alpha'])
    fps = SR / P['hop']; out = {}
    for i, c in enumerate(G.CL):
        h = H[i]; top = np.percentile(h, 99.5) + 1e-9
        thr = np.maximum(local_thresh(h, fps, P['k'][c]), P['floor'][c] * top); pk = pick_peaks(h, thr, fps, P['gap'][c])
        if P['gate'].get(c):
            lo, hi = G.CORE[c]; cm = (edges[:-1] >= lo) & (edges[1:] <= hi); cv = V[cm].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
            pk = np.array([k for k in pk if cv[max(0, k - 2):k + 3].max() >= P['gate'][c] * ref], int)
        out[c] = [((k * P['hop'] + P['n'] / 2) / SR - P['lat_ms'][c] / 1000.0,) for k in pk]
    return out
names = [n for n in ORDER if which == 'todas' or SPLIT[n] == which]
if X.get('gt_kgate') is not None:      # sensibilidade: gabarito alternativo (portao do kick diferente), calculado na hora
    from test_drums_common import track_paths, load
    _GP = copy.deepcopy(G.GT); _GP['gate']['kick'] = X['gt_kgate']; _cache = {}
    def _gt(nm):
        if nm not in _cache:
            ev = G.extract(load(track_paths(nm)[1]), SR, _GP); _cache[nm] = {c: [t for t, _ in ev[c]] for c in G.CL}
        return _cache[nm]
    E.gt = _gt
res, summ = E.run(detect, label, names, quiet=True)
for nm in names: print(label, nm[:8], ' '.join(f"{c[0]} {res[nm][c]['precision']:.2f}/{res[nm][c]['recall']:.2f}/{res[nm][c]['f1']:.2f}" for c in G.CL))
print(label, 'AGG', ' '.join(f"{k} {v[2]:.3f}" for k, v in sorted(summ.items())), flush=True)
if X.get('diag'):     # fonte dos FPs: evento do gabarito mais proximo (<=40 ms) ou 'nada'; e se o FP cai na grade de 16 avos
    for nm in names:
        from test_drums_common import track_paths, load
        g = E.gt(nm); xlr = load(track_paths(nm)[0], True); ev = detect(xlr.mean(1), xlr); line = []
        for c in G.CL:
            T = {o: np.array(g[o]) for o in G.CL}; src = {}
            for (t,) in ev[c]:
                if len(T[c]) and np.min(abs(T[c] - t)) <= .05: continue
                d = [(np.min(abs(T[o] - t)), o) for o in G.CL if len(T[o]) and o != c]; d = min(d); k = d[1] if d[0] <= .04 else 'nada'; src[k] = src.get(k, 0) + 1
            line.append(c[0] + ':' + ','.join(f'{k}{v}' for k, v in src.items()))
        print('DIAG', nm[:8], ' '.join(line))
if X.get('feat'):     # atributos dos candidatos a kick (TP x FP) so nas faixas pedidas: decaimento, clique, pre-nivel
    from test_drums_common import track_paths, load
    F = {'tp': [], 'fp': []}
    for nm in names:
        g = np.array(E.gt(nm)['kick']); xlr = load(track_paths(nm)[0], True); x = xlr.mean(1); B, edges = bands_of(x); ev = detect(x, xlr)
        c = np.sqrt(edges[:-1] * edges[1:]); lo = (c >= 30) & (c < 110); hi = (c >= 2000) & (c < 8000); Bl = B[:, lo].sum(1); Lh = np.log1p(100 * B[:, hi].sum(1) / np.percentile(B[:, hi].sum(1), 99.9))
        dh = np.maximum(Lh - np.concatenate([Lh[:2], Lh[:-2]]), 0); dh /= np.percentile(dh, 99.5) + 1e-9
        for (t,) in ev['kick']:
            k = int(round((t + P['lat_ms']['kick'] / 1000) * SR - P['n'] / 2) / P['hop']); pk = Bl[k:k + 5].max() + 1e-9
            f = (Bl[min(len(Bl) - 1, k + 24)] / pk, dh[max(0, k - 2):k + 3].max(), Bl[max(0, k - 6)] / pk)
            F['tp' if len(g) and np.min(abs(g - t)) <= .05 else 'fp'].append(f)
    for nmf_, i in (('decai120', 0), ('clique', 1), ('pre', 2)):
        print('FEAT', nmf_, 'tp', np.round(np.percentile([f[i] for f in F['tp']], [10, 25, 50, 75, 90]), 2), 'fp', np.round(np.percentile([f[i] for f in F['fp']], [10, 25, 50, 75, 90]), 2))
