# HAT2: hats FALSOS/min no ACOMPANHAMENTO SOZINHO (sem bateria; pratos/shakers/sibilancia de voz sao os interferentes). Mesmos trechos do gt1_acc_check (teste).
# blender -b --factory-startup --python scripts/audio/hat2_acc_check.py   -> assets/audio/gt1/hat2_acc.json. So mede.
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import gt1_render as G
from analyser import pipeline, hat2
Js = [json.load(open(f)) for f in sorted(glob.glob(G.OUT_JSON + 'gt1_teste_*_[0-9][0-9].json'))]
P4 = json.load(open(G.ROOT + 'assets/audio/bench/tuned4.json')); res = {}
for tn in sorted({J['acompanhamento'] for J in Js}):
    folder, keys = G.TRACKS[tn][0], G.TRACKS[tn][1]; acc = sum(G.load_st(G.find_stem(folder, k)) for k in keys)
    for J in [J for J in Js if J['acompanhamento'] == tn][:6]:
        i0 = int(J['acc_offset_s'] * G.SR); seg = acc[i0:i0 + int(J['dur_s'] * G.SR)]; seg = seg / (np.abs(seg).max() + 1e-9) * .89
        r = pipeline.analyse(seg.mean(1), G.SR, P4, x_lr=seg); R = hat2.detect_hat(seg.mean(1), G.SR, np.array(r['beats_s']), seg)
        per = {k: sum(1 for e in R['events'] if e['rotulo'] == k) / (J['dur_s'] / 60) for k in ('hat_closed', 'hat_open', 'hat_roll')}
        res.setdefault(tn, []).append(dict(total=sum(per.values()), **per))
out = {tn: {k: round(float(np.mean([v[k] for v in L])), 1) for k in L[0]} | {'trechos': len(L)} for tn, L in res.items()}
print('ACC hat2 (falsos/min)', json.dumps(out)); json.dump(out, open(G.OUT_JSON + 'hat2_acc.json', 'w'), indent=1)
