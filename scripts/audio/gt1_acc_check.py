# GT1: quantas deteccoes o detector produz no ACOMPANHAMENTO SOZINHO (mesmos trechos dos arquivos de teste, sem bateria). Diagnostico do
# piso de FP: se a taxa no acompanhamento ~ taxa de FP no mix, os FP vem do baixo/leads/voz (ou de residuo de bateria nos stems). So mede.
# blender -b --factory-startup --python scripts/audio/gt1_acc_check.py -- [conjunto=teste]
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import gt1_render as G
from analyser import pipeline
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; split = a[0] if a else 'teste'
Js = [json.load(open(f)) for f in sorted(glob.glob(G.OUT_JSON + 'gt1_%s_*.json' % split))]
P = {c: json.load(open(G.ROOT + 'assets/audio/bench/%s.json' % c)) for c in ('tuned4', 'tuned9')}; res = {}
for tn in sorted({J['acompanhamento'] for J in Js}):
    folder, keys = G.TRACKS[tn][0], G.TRACKS[tn][1]; acc = sum(G.load_st(G.find_stem(folder, k)) for k in keys)
    for J in [J for J in Js if J['acompanhamento'] == tn][:6]:
        i0 = int(J['acc_offset_s'] * G.SR); seg = acc[i0:i0 + int(J['dur_s'] * G.SR)]; seg = seg / (np.abs(seg).max() + 1e-9) * .89
        for c, p in P.items():
            r = pipeline.analyse(seg.mean(1), G.SR, p, x_lr=seg)
            for k, v in r['events'].items(): res.setdefault((tn, c, k), []).append(len(v) / (J['dur_s'] / 60))
for (tn, c, k), v in sorted(res.items()): print('ACC %-8s %-7s %-6s %.0f deteccoes/min (media de %d trechos)' % (tn, c, k, np.mean(v), len(v)))
