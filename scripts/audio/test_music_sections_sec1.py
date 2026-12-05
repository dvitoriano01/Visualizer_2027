# SEC1: varre variantes de novidade/secoes sobre features em cache (test_music_sections_cache.py). EXPERIMENT 2026-12-05.
# Gabarito: troca do conjunto de stems ativos persistente 2 compassos (Freaky, Love Missile, Mambo, Idaho = 35 fronteiras) + Sweet (3 principais 8/16/24).
# Uso: blender -b --factory-startup --python test_music_sections_sec1.py -- <pasta_cache> <saida.json>
import sys, json, glob, pickle, os, itertools
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import structure as S
D, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
TR = {os.path.basename(f)[:-4]: pickle.load(open(f, 'rb')) for f in sorted(glob.glob(D + '/*.pkl'))}
for k, t in TR.items():
    dbi, _, _ = S.downbeat_track(t['F']); t['dbi'] = dbi; t['B'] = S.bar_features(t['F'], dbi)
    F = t['F']; ed = list(dbi) + [min(len(F['rms']), dbi[-1] + 4)]; seg = [(a, b) for a, b in zip(ed[:-1], ed[1:]) if b > a]
    lv = lambda M: np.array([[np.log1p(r[a:b].mean() / (np.median(r) + 1e-9)) for r in M] for a, b in seg])
    t['bl'] = np.array([F['bands'][:, a:b].mean(1) for a, b in seg]); t['bf'] = lv(F['bflux'])   # nivel (dB log1p) e densidade de ataques por banda
    t['bl'] = (t['bl'] - t['bl'].mean(0)) / (t['bl'].std(0) + 1e-9); t['bf'] = (t['bf'] - t['bf'].mean(0)) / (t['bf'].std(0) + 1e-9)

def base_X(B, tw=0.25):
    E = (B['energy'] - B['energy'].mean(0)) / (B['energy'].std(0) + 1e-9); X = np.c_[E, 2 * B['chroma'], B['bchroma']]
    T = B['timbre'][:, S.TIMBRE_SEL['contrast']]; return np.c_[X, tw * T * np.sqrt(6.0 / T.shape[1])] if tw > 0 else X

def nov_diff(X, k=4):
    n = len(X); nov = np.zeros(n)
    for i in range(1, n):
        a, b = X[max(0, i - k):i], X[i:min(n, i + k)]
        if len(a) and len(b): nov[i] = np.linalg.norm(a.mean(0) - b.mean(0))
    return nov

def nov_ssm(X, ks=(4,), metric='cos', gauss=True):
    """novidade por autossimilaridade: kernel xadrez (opcionalmente tapered por gaussiana) sobre SSM(cos ou eucl); soma multi-escala."""
    n = len(X)
    if metric == 'cos': Xn = X - X.mean(0); Xn = Xn / (np.linalg.norm(Xn, axis=1, keepdims=True) + 1e-9); SM = Xn @ Xn.T
    else: d = np.linalg.norm(X[:, None] - X[None], axis=2); SM = 1 - d / (d.max() + 1e-9)
    tot = np.zeros(n)
    for k in ks:
        u = np.arange(-k, k) + 0.5; w = np.exp(-0.5 * (u / (0.5 * k)) ** 2) if gauss else np.ones(2 * k); K = np.outer(w, w) * np.outer(np.sign(u), np.sign(u))
        P = np.pad(SM, k, mode='edge'); nv = np.array([(P[i:i + 2 * k, i:i + 2 * k] * K).sum() for i in range(n)]) / K.__abs__().sum()   # centro na fronteira entre i-1 e i
        tot += np.maximum(nv, 0) / (np.max(np.maximum(nv, 0)) + 1e-9)
    nv = np.r_[0, tot[1:]] if False else tot; nv[0] = 0; return nv

SKW = {}; GRID = None
def score(est_fn, verbose=False):
    res = {}; H = M = NE = NG = 0
    for k, t in TR.items():
        B = t['B']; nov = est_fn(t); nov = nov / (nov.max() + 1e-9); q, Ld, _ = S.phrase_grid(nov)
        if GRID: q, Ld, _ = S.phrase_grid(nov_diff(base_X(B)) / nov_diff(base_X(B)).max())   # q da novidade larga (k4), mais estavel
        if GRID: ii = np.arange(len(nov)); r = (ii - q) % 16; nov = nov * (1 + GRID[0] * (r % 4 == 0) + GRID[1] * (r % 8 == 0) + GRID[2] * (r == 0)) / (1 + sum(GRID)); nov = nov / (nov.max() + 1e-9)
        sec = S.sections(B, nov, q, Ld, **SKW); bt = B['t']; P = float(np.median(np.diff(bt)))
        est = np.array([float(bt[s['bar0']]) if s['bar0'] < len(bt) else float(bt[-1] + P) for s in sec[1:]]); g = t['g']
        if k == 'Sweet':
            bar = 4 * 60 / 128.91; main = np.array([g.get('downbeats_s', [0] * 30)[i] for i in (8, 16, 24)]) if 'downbeats_s' in g else None
            res[k] = None; continue
        act = np.array([g['bar_activity'][n] for n in ('Bass', 'Other', 'Vocals', 'Drums')]).T; db = np.array(g['downbeats_s']); bar = 4 * 60 / g['bpm_label'] * g.get('beat_octave_vs_label', 1.0) ** -1
        gb = [i for i in range(2, len(act) - 2) if (act[i] != act[i - 1]).any() and (act[i] == act[i + 1]).all() and (act[i - 1] == act[i - 2]).all()]; gt = db[gb]
        h = int(sum(np.min(np.abs(est - v)) <= 1.05 * bar for v in gt)) if len(est) and len(gt) else 0; m = int(sum(np.min(np.abs(gt - v)) <= 1.05 * bar for v in est)) if len(est) and len(gt) else 0
        res[k] = (h, len(gt), m, len(est)); H += h; NG += len(gt); M += m; NE += len(est)
    return H, NG, M, NE, res

if __name__ == '__main__':
    MODE = (sys.argv[sys.argv.index('--') + 3:] or ['r1'])[0]
    runs = {}
    def add(name, fn):
        H, NG, M, NE, r = score(fn); runs[name] = dict(hit=H, gt=NG, prec_hit=M, est=NE, per={k: v for k, v in r.items() if v}); print('%-34s rec %2d/%d  prec %2d/%d  %s' % (name, H, NG, M, NE, ' '.join('%s:%d/%d(%d/%d)' % (k[:4], *v) for k, v in r.items() if v)), flush=True)
    if MODE == 'r2':   # (b) canais por banda: nivel (bl) e densidade de ataques (bf)
        for k in (2, 3, 4):
            for wl, wf, tw in itertools.product((0, 0.5, 1.0), (0, 0.5, 1.0), (0, 0.25)):
                if wl == wf == 0 and tw == 0: continue
                add('diff k%d bl%.1f bf%.1f tw%.2f' % (k, wl, wf, tw), lambda t, k=k, wl=wl, wf=wf, tw=tw: nov_diff(np.c_[base_X(t['B'], tw), wl * t['bl'], wf * t['bf']], k))
    if MODE == 'r3':   # limiar/distancia minima/produto de escalas
        mix = lambda t, ks, tw: np.exp(np.mean([np.log(nov_diff(base_X(t['B'], tw), k) / (nov_diff(base_X(t['B'], tw), k).max() + 1e-9) + 0.05) for k in ks], 0))
        for pct, fl, mg in itertools.product((60, 75, 90), (0.06, 0.12, 0.2), (3, 4, 6)):
            S.SEC_PCT, S.SEC_FLOOR = pct, fl; SKW.clear(); SKW['min_gap'] = mg
            add('k2 tw0 pct%d fl%.2f gap%d' % (pct, fl, mg), lambda t: nov_diff(base_X(t['B'], 0), 2))
        S.SEC_PCT, S.SEC_FLOOR = 75, 0.12; SKW.clear()
        for ks in ((2, 4), (2, 3), (2, 6), (2, 4, 8)):
            add('prodgeo %s tw0' % (ks,), lambda t, ks=ks: mix(t, ks, 0)); add('prodgeo %s tw.25' % (ks,), lambda t, ks=ks: mix(t, ks, .25))
    if MODE == 'r4':   # (c) bonus de grade de frases 4/8/16 compassos
        for pct, mg in ((75, 4), (75, 3), (60, 4)):
            S.SEC_PCT = pct; SKW.clear(); SKW['min_gap'] = mg
            for G in (None, (0.5, 0, 0), (1, 0, 0), (1, 0.5, 0), (1, 1, 1), (2, 0, 0), (3, 1, 0), (0.5, 0.5, 0.5)):
                GRID = G; add('k2 tw0 pct%d gap%d grid%s' % (pct, mg, G), lambda t: nov_diff(base_X(t['B'], 0), 2))
    json.dump(runs, open(OUT, 'w'), indent=1)
