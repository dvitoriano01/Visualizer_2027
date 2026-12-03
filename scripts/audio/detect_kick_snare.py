# Detector proprio de kick/snare (EXPERIMENT). Sem instalar nada: roda no Python embutido do Blender (numpy).
# Uso: blender -b --factory-startup --python detect_kick_snare.py -- <entrada.wav> <saida.json> [fps=30]
# Fluxo espectral positivo por banda + limiar adaptativo + pico local. kick: 30-120 Hz; snare: 1.5-6 kHz (rajada de ruido, sem kick coincidente).
import sys, json, wave
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
WAV, OUT = a[0], a[1]; FPS = float(a[2]) if len(a) > 2 else 30.0
w = wave.open(WAV, 'rb'); sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
raw = w.readframes(n); w.close()
if sw == 2: x = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
elif sw == 3:
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3); x = ((b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16)) << 8 >> 8).astype(np.float32) / 8388608
elif sw == 4: x = np.frombuffer(raw, '<i4').astype(np.float32) / 2147483648
else: raise SystemExit('bits nao suportado')
x = x.reshape(-1, ch).mean(axis=1)
N, HOP = 2048, int(sr / 100)                     # 100 quadros/s de analise
win = np.hanning(N).astype(np.float32); nfr = (len(x) - N) // HOP
S = np.empty((nfr, N // 2 + 1), np.float32)
for i in range(nfr): S[i] = np.abs(np.fft.rfft(x[i * HOP:i * HOP + N] * win))
fr = np.fft.rfftfreq(N, 1.0 / sr)
def band(lo, hi): return np.log1p(30 * S[:, (fr >= lo) & (fr < hi)]).sum(axis=1)
def flux(e): d = np.maximum(np.diff(e, prepend=e[0]), 0); return d
def peaks(f, k=float(__import__("os").environ.get("DK","2.6")), win_s=0.6, min_gap=0.2):
    W = int(win_s * 100); out = []; last = -1e9
    for i in range(2, len(f) - 2):
        lo, hi = max(0, i - W), min(len(f), i + W)
        thr = f[lo:hi].mean() + k * f[lo:hi].std()
        if f[i] > thr and f[i] >= f[i - 1] and f[i] >= f[i + 1] and (i - last) / 100 > min_gap:
            out.append((i, float(f[i] / (thr + 1e-9)))); last = i
    return out
fk, fs = flux(band(30, 120)), flux(band(1500, 6000))
K, Sn = peaks(fk), peaks(fs)
kset = {i for i, _ in K}
Sn = [(i, s) for i, s in Sn if not any(abs(i - j) <= 3 for j in kset)]    # snare nao coincide com kick
def norm(L): m = max(s for _, s in L) if L else 1; return [(i / 100.0, min(1.0, 0.5 + 0.5 * s / m)) for i, s in L]
res = {'fonte': __import__('os').path.basename(WAV), 'sr': sr, 'dur_s': len(x) / sr, 'fps_saida': FPS,
       'kicks': [{'t': round(t, 3), 'f': round(f, 2)} for t, f in norm(K)], 'snares': [{'t': round(t, 3), 'f': round(f, 2)} for t, f in norm(Sn)]}
json.dump(res, open(OUT, 'w'), indent=1)
kt = np.array([t for t, _ in norm(K)]); st = np.array([t for t, _ in norm(Sn)])
print('DUR', res['dur_s'], 'KICKS', len(kt), 'SNARES', len(st))
for nome, T in (('kick', kt), ('snare', st)):
    if len(T) > 1: d = np.diff(T); print(nome, 'intervalo mediano', float(np.median(d)), 's; primeiros', [round(float(v), 2) for v in T[:12]])
