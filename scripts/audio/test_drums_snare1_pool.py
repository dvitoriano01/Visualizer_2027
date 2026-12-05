# SNARE1b: extrai UMA vez o pool frouxo + atributos da caixa (onsets.snare_feats) nas 6 mixes e no bench inteiro. Cache lab/snare1/pool.json (fora do Git).
import sys, json, glob, wave, time
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser.onsets import nmf_front, snare_feats
from test_drums_common import ORDER, SPLIT, SR, ANA, track_paths, load
ROOT = 'F:/Projetos_2/Visualizer_2027'; P = json.load(open(ROOT + '/assets/audio/bench/tuned9.json')); q = P['snare']; fps = SR / P['hop']
def one(x):
    edges, c, B, V, H = nmf_front(x, SR, P); h = H[1]; top = np.percentile(h, 99.5) + 1e-9; pk, d = snare_feats(x, SR, P, q, edges, c, B, V, H, h, top, fps, {})
    t = (pk * P['hop'] + P['n'] / 2) / SR - q['lat_ms'] / 1000.0; return dict(t=[round(float(v), 4) for v in t], **{k: [round(float(v), 4) for v in vv] for k, vv in d.items()})
R = {}
for nm in ORDER:
    t0 = time.time(); xs = load(track_paths(nm)[0], True); x = xs.mean(1); f = one(x)
    g1 = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos']['snare']]; g2 = [e['t'] for e in json.load(open(f'{ANA}/gt_snare_{nm}_v2.json'))['eventos']['snare']]
    R[nm] = dict(grupo=SPLIT[nm], dur=len(x) / SR, gt=g2, gt1=g1, f=f); print('S1P', nm, len(f['t']), f'{time.time() - t0:.0f}s', flush=True)
for jf in sorted(glob.glob(ROOT + '/assets/audio/bench/bench_*.json')):
    m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    R['B_' + jf.split('bench_')[-1][:-5]] = dict(grupo='bench_' + m['conjunto'], nivel=m['nivel'], dur=m['dur_s'], gt=m['verdade']['snare'], gt1=m['verdade']['snare'], f=one(x))
json.dump(R, open(ROOT + '/lab/snare1/pool.json', 'w')); print('S1P FIM', flush=True)
