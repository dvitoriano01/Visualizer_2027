# Rastreador de batida (EXPERIMENT): fluxo log multibanda -> BPM global (comb) -> programacao dinamica (estilo Ellis 2007) -> batidas.
# BPM refinado por regressao linear tempo x indice de batida; deriva = desvio do BPM local entre trechos de 8 batidas.
# Uso: blender -b --factory-startup --python beat_track.py -- <eval_noref.py> <tempo_test.py> <saida.json> nome=bpm_ref=arquivo [...]
import sys, os, json
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
exec(open(a[0], encoding='utf-8').read().split('res = {}')[0].replace("a = sys.argv[sys.argv.index('--') + 1:]; OUT, FILES = a[0], a[1:]", ""))
exec('def est_bpm' + open(a[1], encoding='utf-8').read().split('def est_bpm')[1].split('for spec in')[0])
OUT = a[2]
def onset_env(x):
    S, fr = stft(x, 2048, 441); m = (fr >= 30) & (fr < 8000); L = np.log1p(30 * S[:, m])
    d = np.maximum(np.diff(L, axis=0, prepend=L[:1]), 0).sum(1)
    d = d - np.convolve(d, np.ones(51) / 51, mode='same'); d = np.maximum(d, 0); return d / (d.std() + 1e-9)
def dp_beats(o, bpm, tight=100.0):
    T = 6000.0 / bpm; n = len(o); C = o.copy(); P = -np.ones(n, int)
    lag = np.arange(int(round(T * .5)), int(round(T * 2)) + 1); pen = -tight * np.log(lag / T) ** 2
    for t in range(n):
        idx = t - lag; ok = idx >= 0
        if ok.any():
            s = C[idx[ok]] + pen[ok]; j = np.argmax(s)
            if s[j] > 0 or True: C[t] = o[t] + s[j]; P[t] = idx[ok][j]
    t = int(np.argmax(C[-int(T * 2):]) + n - int(T * 2)); b = [t]
    while P[b[-1]] >= 0: b.append(P[b[-1]])
    return np.array(b[::-1]) / 100.0
res = {}
for spec in a[3:]:
    name, ref, f = spec.split('=', 2); ref = float(ref)
    x = load(f); o = onset_env(x); fl = ours(x)[2]; g = est_bpm(fl)
    b = dp_beats(o, g); k = np.arange(len(b)); sl = np.polyfit(k, b, 1)[0]; bpm = 60 / sl
    loc = np.array([60 / (np.polyfit(np.arange(8), b[i:i+8], 1)[0]) for i in range(0, len(b) - 8, 4)])
    cands = [ref, ref * 2, ref / 2]; r = min(cands, key=lambda c: abs(bpm - c))
    res[name] = dict(ref=ref, global_comb=round(float(g), 2), dp_bpm=round(float(bpm), 2), dif_dp=round(float(bpm - r), 2), dif_comb=round(float(g - min(cands, key=lambda c: abs(g - c))), 2),
                     deriva_std=round(float(loc.std()), 2), batidas=len(b), beats=[round(float(v), 3) for v in b])
    print(f"{name[:34]:34s} ref {ref:6.1f} comb {g:6.2f} ({res[name]['dif_comb']:+.2f})  DP {bpm:6.2f} ({res[name]['dif_dp']:+.2f})  deriva {res[name]['deriva_std']:.2f}")
json.dump(res, open(OUT, 'w'))
