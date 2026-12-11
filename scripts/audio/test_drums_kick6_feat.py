# KICK6: atributos de "pulso grave sem ataque" por candidato do pool (mesmos candidatos de lab/kick3/pool.json e lab/kick4/pool808.json), extraidos do espectrograma de bandas B (40-120 Hz).
# Para cada banda (40-60, 60-90, 90-120 Hz) ajusta-se o decaimento exponencial (dB/quadro, reta nos 150 ms antes de k-4, limitada a [-1,0]), extrapola-se a cauda do kick anterior sobre 0..+80 ms e mede-se
# o residuo (energia observada - cauda prevista). Saida lab/kick6/extra.json: por caso, listas alinhadas a f['t']. Uso: blender -b --factory-startup --python test_drums_kick6_feat.py
import sys, os, json, glob, wave
import numpy as np
src = open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick3_feat.py', encoding='utf-8').read().split('def rnd(F)')[0]
src = src.replace("    return dict(t=t, act=h[pk] / top", "    EX6.update(extra6(B, edges, pk, fps))\n    return dict(t=t, act=h[pk] / top")
EX6 = {}
def extra6(B, edges, pk, fps):
    n = B.shape[0]; bands = [(40, 60), (60, 90), (90, 120)]; out = dict(res=[], slow=[], resb=[], tflux=[], sl=[])
    Ebs = [(B[:, (edges[:-1] >= lo) & (edges[1:] <= hi)] ** 2).sum(1) + 1e-12 for lo, hi in bands]; Et = sum(Ebs); Edbs = [10 * np.log10(e) for e in Ebs]; Edt = 10 * np.log10(Et); w2 = int(2 * fps)
    def resid(Ed, k, jlo, jhi):
        a = max(0, k - 34); xs = np.arange(a, k - 3); y = Ed[a:k - 3]
        s = float(np.clip(np.polyfit(xs, y, 1)[0], -1.0, 0.0)) if len(xs) >= 6 else 0.0
        base = Ed[max(0, k - 5):max(1, k - 2)].mean(); js = np.arange(jlo, jhi + 1); idx = np.minimum(n - 1, k + js)
        return Ed[idx] - (base + s * (js + 3.5)), s, base
    for k in pk:
        k = int(k); r_all = max(resid(Ed, k, 0, 16)[0].max() for Ed in Edbs); r_tot = resid(Edt, k, 0, 16)[0].max(); r_slow = resid(Edt, k, 6, 16)[0].max()
        r_b = max(resid(Ed, k, 0, 16)[0].max() for Ed in Edbs); r, s, base = resid(Edt, k, 0, 16); js = np.arange(0, 17); pred = 10 ** ((base + s * (js + 3.5)) / 10); obs = Et[np.minimum(n - 1, k + js)]
        flux = np.maximum(0, obs - pred).sum(); med = np.median(Et[max(0, k - w2):k + w2]); tfl = 10 * np.log10(1 + flux / (med + 1e-12))
        sl = Edt[min(n - 1, k + 6):min(n, k + 17)].max() - Edt[max(0, k - 10):k + 1].min() if k + 6 < n else 0.0
        out['res'].append(float(r_tot)); out['slow'].append(float(r_slow)); out['resb'].append(float(r_b)); out['tflux'].append(float(tfl)); out['sl'].append(float(sl))
    return {k: np.array(v) for k, v in out.items()}
exec(compile(src, 'kick3_feat', 'exec'))
def rr(d): return {k: [round(float(v), 3) for v in vv] for k, vv in d.items()}
RX = {}; R3 = json.load(open(ROOT + '/lab/kick3/pool.json')); R4 = json.load(open(ROOT + '/lab/kick4/pool808.json'))
def chk(nm, f, ref):
    ok = len(f['t']) == len(ref[nm]['f']['t']) and np.allclose(f['t'], ref[nm]['f']['t'], atol=2e-4)
    print('K6', nm, len(f['t']), 'ok' if ok else 'DIVERGE', flush=True)
for nm in ORDER:
    xs = load(track_paths(nm)[0], True); x = xs.mean(1); f, bts, cen, en = one(x, False); chk(nm, f, R3); RX[nm] = rr(EX6)
D = ROOT + '/assets/audio/bench'
for jf in sorted(glob.glob(f'{D}/bench_*.json')):
    w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); nm = os.path.basename(jf)[6:-5]
    f, bts, cen, en = one(x, False); chk(nm, f, R3); RX[nm] = rr(EX6)
from scipy.io import wavfile
B2 = ROOT + '/lab/baixo2/'
for cid in sorted(R4):
    sr, m = wavfile.read(B2 + 'mix_%s.wav' % cid); x = (m.astype(np.float32) / 32768); x = x.mean(1) if x.ndim == 2 else x
    if sr != SR: import librosa; x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    f, bts, cen, en = one(x, False); chk(cid, f, R4); RX[cid] = rr(EX6)
json.dump(RX, open(ROOT + '/lab/kick6/extra.json', 'w')); print('K6 FIM', flush=True)
