# QUAL1a: varredura de parametros do gabarito de kick v2 (kicks/s e intervalo mediano nas 6 faixas + F1 sintetico). Uso: blender -b ... test_drums_gt_v2_sweep.py
import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, test_drums_gt_v2 as G, test_drums_gt_v2_synth as S
from test_drums_common import ORDER, track_paths, load
X = {nm: load(track_paths(nm)[1]) for nm in ORDER}
B = dict(floor=.5, k_low=4, k_clk=4, rise_db=9, clk_need=2)
CFG = [dict(B, nms_ms=180), dict(B, nms_ms=250), dict(B, nms_ms=250, nms_ratio=1.25), dict(B, floor=.4, nms_ms=250, nms_ratio=1.25), dict(B, floor=.6, nms_ms=250)]
for c in CFG:
    P = dict(G.V2); P.update(c); line = []
    for nm in ORDER:
        ev = G.extract_v2(X[nm], 44100, P); st = G.stats([t for t, _ in ev], len(X[nm]) / 44100); line.append(f"{nm[:5]} {st['por_s']}/{st['int_med_s']}")
    print({k: v for k, v in c.items() if k not in B or B[k] != v}, ' | '.join(line), 'SINT', S.run(P, quiet=True), flush=True)
