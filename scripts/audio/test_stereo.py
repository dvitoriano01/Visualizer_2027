# Medicao do panorama estereo por instrumento (mix L/R) contra os stems (frente L1, 2026-12-05).
# GT: pan/width do stem correspondente por banda (Drums: kick 30-150, snare 150-5k, hat 6k+; Bass 30-250; Vocals 300-3400; Other/Leads 300-4000).
# Metricas onde GT tem energia (> 15% do p95) e estimativa valida: MAE do pan, corr da curva, erro do pan medio estatico, largura GT vs est.
# Uso: blender -b --factory-startup --python test_stereo.py -- [variante ...]   -> assets/audio/analysis/stereo_eval.json
import sys, json, glob, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio/analyser')
import numpy as np, librosa, stereo
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
SR = 22050; FPS = 10
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
VARIANTS = args or ['base', 'thr', 'coh']
SETS = [dict(name='Sweet', mix=SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', drums=glob.glob(SD + 'Drums-*')[0], bass=glob.glob(SD + 'Bass-*')[0], vocal=glob.glob(SD + 'Vocals-*')[0], other=glob.glob(SD + 'Leads-*')[0])]
for f in sorted(glob.glob(A + 'gt_*.json')):
    if 'escuta' in f: continue
    g = json.load(open(f)); d = [p for p in glob.glob(ROOT + 'reference/Audio Reference/Stems/*') if os.path.basename(p).startswith(g['name'])][0]
    G = lambda k: glob.glob(os.path.join(d, '*-%s-*' % k))[0]
    SETS.append(dict(name=g['name'], mix=g['mix'], drums=G('Drums'), bass=G('Bass'), vocal=G('Vocals'), other=G('Other')))
GTB = dict(kick=('drums', [(30, 150)]), snare=('drums', [(150, 5000)]), hat=('drums', [(6000, 10500)]), bass=('bass', [(30, 250)]), vocal=('vocal', [(300, 3400)]), lead=('other', [(300, 4000)]))
def load(p):
    y, _ = librosa.load(p, sr=SR, mono=False); return y if y.ndim == 2 else np.vstack([y, y]), (np.ndim(y) == 2)
def metrics(est, gt):
    ok = gt['valid'] & est['valid'] & (gt['conf'] > 0.15); n = min(len(ok), len(est['pan']), len(gt['pan'])); ok = ok[:n]
    if ok.sum() < 20: return None
    pe, pg = est['pan'][:n][ok], gt['pan'][:n][ok]; w = gt['energy'][:n][ok]
    st = lambda p, e: float((p * e).sum() / e.sum())
    we, wg = est['width'][:n][ok], gt['width'][:n][ok]
    return dict(mae=round(float(np.abs(pe - pg).mean()), 3), corr=round(float(np.corrcoef(pe, pg)[0, 1]), 3) if pg.std() > 1e-3 and pe.std() > 1e-3 else None,
                static_err=round(abs(st(pe, w) - st(pg, w)), 3), pan_gt=round(st(pg, w), 3), pan_est=round(st(pe, w), 3),
                width_gt=round(st(wg, w), 3), width_est=round(st(we, w), 3), gt_std=round(float(pg.std()), 3), n=int(ok.sum()))
out = dict(variants={v: {} for v in VARIANTS}, stems_stereo={}, gt={})
for g in SETS:
    mix, _ = load(g['mix']); st = {}; stem = {}
    for k in ('drums', 'bass', 'vocal', 'other'):
        stem[k], _ = load(g[k]); n = min(mix.shape[1], stem[k].shape[1]); mix = mix[:, :n]
        d = np.abs(stem[k][0, :n] - stem[k][1, :n]).mean() / (np.abs(stem[k][0, :n]).mean() + 1e-9); st[k] = round(float(d), 4)   # ~0 => mono
    out['stems_stereo'][g['name']] = st; pass
    gt = {ch: stereo.band_curves(stem[s], SR, b, FPS) for ch, (s, b) in GTB.items()}
    out['gt'][g['name']] = stereo.static_summary(gt)
    for v in VARIANTS:
        est = stereo.pan_curves(mix, SR, FPS, v); out['variants'][v][g['name']] = {ch: metrics(est[ch], gt[ch]) for ch in gt}
        print(v, g['name'], 'ok')
res = {}
for v in VARIANTS:
    res[v] = {}
    for ch in GTB:
        ms = [out['variants'][v][n][ch] for n in out['variants'][v] if out['variants'][v][n][ch]]
        if ms: res[v][ch] = dict(mae=round(float(np.mean([m['mae'] for m in ms])), 3), corr=round(float(np.mean([m['corr'] for m in ms if m['corr'] is not None] or [np.nan])), 3), static_err=round(float(np.mean([m['static_err'] for m in ms])), 3), n_tracks=len(ms))
    res[v]['_mean_mae'] = round(float(np.mean([x['mae'] for x in res[v].values()])), 3); res[v]['_mean_static'] = round(float(np.mean([x['static_err'] for k, x in res[v].items() if k[0] != '_'])), 3)
out['RESUMO'] = res
json.dump(out, open(A + 'stereo_eval.json', 'w'), indent=1)
