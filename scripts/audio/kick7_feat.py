# KICK7 (2026-12-05): extrai candidatos + atributos do kick2 em TODO o GT1 (treino/validacao/teste) e no ACOMPANHAMENTO SOZINHO
# (mesmos trechos, sem bateria = negativos explicitos). Cache: lab/kick7/feat/<id>.npz. So le o GT1. EXPERIMENT.
# blender -b --factory-startup --python scripts/audio/kick7_feat.py -- <shard> <nshards> [mix|acc]
import sys, os, json, glob, wave, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import kick2

ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; WAV = ROOT + 'lab/gt1/'; OUT = ROOT + 'lab/kick7/feat/'
os.makedirs(OUT, exist_ok=True)

def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    return x.reshape(-1, ch), sr

def save(fid, xs, sr):
    t0 = time.time(); t, F, names, aux = kick2.features(xs.mean(1), sr, xs)
    np.savez(OUT + fid + '.npz', t=t, F=F, names=np.array(names), peak=aux['peak']); return time.time() - t0, len(t)

def main():
    a = sys.argv[sys.argv.index('--') + 1:]; sh, ns = int(a[0]), int(a[1]); mode = a[2] if len(a) > 2 else 'mix'
    files = sorted(glob.glob(GT + 'gt1_*_*_[0-9][0-9].json')); Js = [json.load(open(f)) for f in files]
    if mode == 'mix':
        for k, J in enumerate(Js):
            if k % ns != sh: continue
            fid = J['arquivo'][:-4]
            if os.path.exists(OUT + fid + '.npz'): continue
            xs, sr = read(WAV + J['arquivo']); dt, nc = save(fid, xs, sr); print(fid, 'cand', nc, '%.1fs' % dt, flush=True)
    else:
        import gt1_render as G
        tracks = sorted({J['acompanhamento'] for J in Js})
        for k, tn in enumerate(tracks):
            if k % ns != sh: continue
            folder, keys = G.TRACKS[tn][0], G.TRACKS[tn][1]; acc = sum(G.load_st(G.find_stem(folder, kk)) for kk in keys)
            for J in [J for J in Js if J['acompanhamento'] == tn]:
                fid = 'acc_' + J['arquivo'][:-4]
                if os.path.exists(OUT + fid + '.npz'): continue
                i0 = int(J['acc_offset_s'] * G.SR); seg = acc[i0:i0 + int(J['dur_s'] * G.SR)]; seg = (seg / (np.abs(seg).max() + 1e-9) * .89).astype(np.float32)
                dt, nc = save(fid, seg, G.SR); print(fid, 'cand', nc, '%.1fs' % dt, flush=True)

if __name__ == '__main__':
    main()
