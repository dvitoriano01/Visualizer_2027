# FE2 (EXPERIMENT 2026-12-05): compara dois export.json (saida de test_perf_export.py --out=...) campo a campo. So numpy/json.
# blender -b --factory-startup --python scripts/audio/test_perf_diff.py -- lab/fe2/p0/export.json lab/fe2/p1/export.json
# Curvas: correlacao e erro maximo absoluto; demais campos: igual / diferente (com tamanho).
import sys, json
import numpy as np
ROOT = 'F:/Projetos_2/Visualizer_2027/'
a, b = [json.load(open(ROOT + p)) for p in sys.argv[sys.argv.index('--') + 1:][:2]]
IGN = {'meta'}

def num(v):
    try:
        z = np.asarray(v, float); return z if z.dtype.kind == 'f' and z.size > 1 else None
    except Exception: return None

def walk(x, y, path, out):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in sorted(set(x) | set(y)):
            if k in IGN and not path: continue
            if k not in x or k not in y: out.append((path + '/' + str(k), 'SO EM UM')); continue
            walk(x[k], y[k], path + '/' + str(k), out)
        return
    zx, zy = num(x), num(y)
    if zx is not None and zy is not None and zx.shape == zy.shape:
        m = np.isfinite(zx) & np.isfinite(zy); d = np.abs(zx[m] - zy[m]).max() if m.any() else 0.0
        if d > 0 or (np.isfinite(zx) != np.isfinite(zy)).any():
            c = np.corrcoef(zx[m].ravel(), zy[m].ravel())[0, 1] if m.sum() > 2 and zx[m].std() > 0 and zy[m].std() > 0 else float('nan')
            out.append((path, 'maxabs %.4g corr %.6f nan_dif %d' % (d, c, int((np.isfinite(zx) != np.isfinite(zy)).sum()))))
        return
    if x != y: out.append((path, 'DIFERENTE (%s x %s)' % (str(x)[:60], str(y)[:60])))

out = []; walk(a, b, '', out)
print('DIFERENCAS: %d' % len(out))
for p, s in out[:80]: print('  %-50s %s' % (p, s))
