# SNARE2 prep (2026-12-05): por arquivo do GT1, grade de batidas + kicks (tuned4, pipeline.analyse, so leitura) e atributos A (frequencia) em cache.
# blender -b --factory-startup --python scripts/audio/snare2_prep.py -- <worker> <nworkers>      Cache: lab/snare2/feat/<id>.npz, lab/snare2/ctx/<id>.json
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import pipeline, snare2
import gt1_baseline as GB
ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; OUT = ROOT + 'lab/snare2/'
os.makedirs(OUT + 'feat', exist_ok=True); os.makedirs(OUT + 'ctx', exist_ok=True)

def prep_wav(path, fid):
    xs, sr = GB.read(path); x = xs.mean(1); t0 = time.time()
    cf = OUT + 'ctx/%s.json' % fid
    if not os.path.exists(cf):
        P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json')); r = pipeline.analyse(x, sr, P, x_lr=xs)
        json.dump(dict(beats=r['beats_s'], kicks=[e['t'] for e in r['events']['kick']], bpm=r['bpm']), open(cf, 'w'))
    ff = OUT + 'feat/%s.npz' % fid
    if not os.path.exists(ff):
        t, F, names, _ = snare2.features_a(x, sr, xs, {}); np.savez(ff, t=t, F=F, names=np.array(names))
    return time.time() - t0

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; w, nw = int(a[0]), int(a[1])
    files = sorted(glob.glob(GT + 'gt1_*_[0-9][0-9].json'))[w::nw]
    for f in files:
        J = json.load(open(f)); fid = J['arquivo'][:-4]; s = prep_wav(GB.WAV + J['arquivo'], fid); print(fid, '%.1fs' % s, flush=True)
    print('FIM', w)
