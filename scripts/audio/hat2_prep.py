# HAT2 prep (2026-12-05): atributos A (6-16 kHz) por arquivo do GT1 em cache lab/hat2/feat/<id>.npz. Grade de batidas: cache do SNARE2 (lab/snare2/ctx, so leitura).
# blender -b --factory-startup --python scripts/audio/hat2_prep.py -- <worker> <nworkers>
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import hat2
import gt1_baseline as GB
ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; OUT = ROOT + 'lab/hat2/'
os.makedirs(OUT + 'feat', exist_ok=True)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; w, nw = int(a[0]), int(a[1])
    for f in sorted(glob.glob(GT + 'gt1_*_[0-9][0-9].json'))[w::nw]:
        J = json.load(open(f)); fid = J['arquivo'][:-4]; ff = OUT + 'feat/%s.npz' % fid
        if os.path.exists(ff): continue
        t0 = time.time(); xs, sr = GB.read(GB.WAV + J['arquivo']); t, F, names, _ = hat2.features_a(xs.mean(1), sr, xs)
        np.savez(ff, t=t, F=F, names=np.array(names)); print(fid, len(t), '%.1fs' % (time.time() - t0), flush=True)
    print('FIM', w)
