# Teste de tempo (EXPERIMENT): estimador de BPM por comb de autocorrelacao com prior, contra BPM conhecido; grade com BPM real.
# Uso: blender -b --factory-startup --python tempo_test.py -- <eval_noref.py> nome=bpm=arquivo [...]
import sys, os
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
src = open(a[0], encoding='utf-8').read().split('res = {}')[0].replace("a = sys.argv[sys.argv.index('--') + 1:]; OUT, FILES = a[0], a[1:]", "")
exec(src)
def est_bpm(flux, lo=70, hi=180):
    f = flux - flux.mean(); n = len(f); ac = np.correlate(f, f, 'full')[n - 1:]; ac /= ac[0] + 1e-9
    def A(lag):                                    # interpola linear (lag em quadros de 10 ms)
        i = int(lag); return ac[i] * (1 - (lag - i)) + ac[i + 1] * (lag - i) if i + 1 < n else 0
    best = (-1, 0)
    for bpm in np.arange(lo, hi, .25):
        L = 6000 / bpm; s = sum(A(m * L) / m ** .5 for m in (1, 2, 3, 4)) * np.exp(-.5 * (np.log2(bpm / 120) / 0.9) ** 2)
        if s > best[0]: best = (s, bpm)
    return best[1]
for spec in a[1:]:
    name, true, f = spec.split('=', 2); true = float(true)
    x = load(f); K, Sn, fl = ours(x); est = est_bpm(fl); T = 60 / true
    ph = max(np.arange(0, T, .005), key=lambda p: np.mean(abs(((K - p + T / 2) % T) - T / 2) < .03))
    d = ((K - ph + T / 2) % T) - T / 2; e8 = ((K - ph + T / 4) % (T / 2)) - T / 4
    print(f'{name}: real {true} estimado {est:.1f} (erro {100*(est/true-1):+.1f}%)  kicks na grade real (+-30ms) {np.mean(abs(d)<.03):.2f}  em 1/8 {np.mean(abs(e8)<.03):.2f}  em 1/4 {np.mean(abs(((K-ph+T/8)%(T/4))-T/8)<.03):.2f}')
