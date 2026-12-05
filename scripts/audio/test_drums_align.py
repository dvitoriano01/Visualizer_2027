# D1: confere duracao, canais e alinhamento mix x stem Drums nas 6 faixas. Uso: blender -b --factory-startup --python test_drums_align.py
import sys; sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
import numpy as np
from test_drums_common import ORDER, track_paths, load, lag_ms, SR
for nm in ORDER:
    mp, sp = track_paths(nm); m = load(mp, True); s = load(sp, True)
    corr_lr = float(np.corrcoef(m[:, 0], m[:, 1])[0, 1]); side = float(np.sqrt(np.mean((m[:, 0] - m[:, 1]) ** 2) / np.mean((m[:, 0] + m[:, 1]) ** 2)))
    l, c = lag_ms(m.mean(1), s.mean(1))
    print(f'{nm:14s} mix {len(m)/SR:6.1f}s stem {len(s)/SR:6.1f}s  lag_stem {l:+.0f} ms corr {c:.2f}  L/R corr {corr_lr:.3f} side/mid {side:.3f}')
