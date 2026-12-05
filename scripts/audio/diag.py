# Diagnostico de falsos positivos: com que evento verdadeiro (de outra classe) cada FP coincide (+-30 ms)? EXPERIMENT.
import sys, os, json, glob, wave
import numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.dsp import local_thresh, pick_peaks
from analyser.onsets import DEFAULT, detect_drums
a = sys.argv[sys.argv.index('--') + 1:]; DIR = a[0]; PAR = json.load(open(a[1]))
def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close(); return x, sr
fps = 44100 / DEFAULT['hop']; cnt = {c: {'real': 0, 'fp_kick': 0, 'fp_snare': 0, 'fp_hat': 0, 'fp_nada': 0, 'fn': 0} for c in ('kick', 'snare', 'hat')}
for jf in sorted(glob.glob(os.path.join(DIR, 'bench_*.json'))):
    m = json.load(open(jf)); x, sr = read(jf[:-5] + '.wav'); P = dict(DEFAULT)
    for c in P_ if False else ('kick', 'snare', 'hat'): P[c] = dict(P[c], k=1e9)
    _, cur = detect_drums(x, sr, P, True)
    for c in cnt:
        f = cur[c]; thr = np.maximum(local_thresh(f, fps, PAR[c]['k']), PAR[c]['floor'] * np.percentile(f, 99.5)); pk = pick_peaks(f, thr, fps, DEFAULT[c]['gap'])
        t = (pk * DEFAULT['hop'] + DEFAULT[c]['n'] / 2) / sr - (0 if c != 'kick' else 0.0); T = np.array(m['verdade'][c])
        for ti in t:
            if len(T) and np.min(abs(T - ti)) <= .05: cnt[c]['real'] += 1; continue
            o = [oc for oc in ('kick', 'snare', 'hat') if oc != c and len(m['verdade'][oc]) and np.min(abs(np.array(m['verdade'][oc]) - ti)) <= .03]
            cnt[c]['fp_' + (o[0] if o else 'nada')] += 1
        p = np.array(t); cnt[c]['fn'] += sum(1 for tt in T if not len(p) or np.min(abs(p - tt)) > .05)
for c, v in cnt.items(): print(c, v)
