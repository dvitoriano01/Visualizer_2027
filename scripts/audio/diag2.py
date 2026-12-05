import sys, os, json, glob, wave, copy
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import DEFAULT, curves, peaks_from_curves
a = sys.argv[sys.argv.index('--') + 1:]; DIR = a[0]; P = json.load(open(a[1]))
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
cnt = {c: {'real': 0, 'fp_kick': 0, 'fp_snare': 0, 'fp_hat': 0, 'fp_nada': 0, 'fn': 0} for c in ('kick', 'snare', 'hat')}; fnb = {}
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); o = peaks_from_curves(curves(x, sr, P), sr, P)
    for c in cnt:
        t = np.array([tt for tt, _ in o[c]]); T = np.array(m['verdade'][c])
        for ti in t:
            if len(T) and np.min(abs(T - ti)) <= .05: cnt[c]['real'] += 1; continue
            oth = [oc for oc in ('kick', 'snare', 'hat') if oc != c and len(m['verdade'][oc]) and np.min(abs(np.array(m['verdade'][oc]) - ti)) <= .03]
            cnt[c]['fp_' + (oth[0] if oth else 'nada')] += 1
        miss = sum(1 for tt in T if not len(t) or np.min(abs(t - tt)) > .05); cnt[c]['fn'] += miss; fnb[(c, m['padrao'])] = fnb.get((c, m['padrao']), 0) + miss
for c, v in cnt.items(): print(c, v)
print('FN por padrao', {k: v for k, v in fnb.items() if v > 20})
