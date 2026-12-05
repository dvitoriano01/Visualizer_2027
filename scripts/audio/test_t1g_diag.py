# T1G: diagnostico dos candidatos de deslize de grade (periodos, intervalos do trecho irregular, suporte de pulso/banda larga da grade estendida x rastreada no trecho).
import sys, glob, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo
for f in sorted(glob.glob(r'F:/Projetos_2/Visualizer_2027/lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=d['trecho'][0], duration=None if d['trecho'][1] is None else d['trecho'][1] - d['trecho'][0])
    tr = tempo.track(x, sr); pulse, env = tempo.onset_envs(x, sr); b = tr['beats']; dd = np.diff(b); med = np.median(dd)
    sup = lambda e, ts: float(np.mean([e[min(len(e) - 1, max(0, int(round(t * 100))))] for t in ts])) if len(ts) else 0.0
    print('TRK', d['name'], 'med', round(med, 3), 'bpm', round(60 / med, 1), 'frac_irreg', round(float(np.mean(np.abs(dd / med - 1) > 0.06)), 3), flush=True)
    runs = tempo._runs(b, 0.06, 4)
    for (a0, c0), r in zip(runs[:-1], runs[1:]):
        if not 0 < r[0] - c0 <= 8: continue
        P0 = float(np.median(np.diff(b[a0:c0 + 1]))); P1 = float(np.median(np.diff(b[r[0]:r[1] + 1]))); dev = (b[r[0]] - b[a0]) / P0; dev -= np.round(dev)
        w = b[c0:r[0] + 1]; wi = np.diff(w)   # trecho irregular
        ext = b[c0] + P0 * np.arange(0, int(round((b[r[0]] - b[c0]) / P0)) + 1)  # grade anterior estendida
        back = b[r[0]] - P1 * np.arange(int(round((b[r[0]] - b[c0]) / P1)), -1, -1)  # grade seguinte para tras
        print('  CAND t=%.1f-%.1f-%.1f-%.1f dev=%.2f P0=%.3f P1=%.3f dP=%.3f nW=%d Wint=%s | pulse trk %.2f ext0 %.2f back1 %.2f | env trk %.2f ext0 %.2f back1 %.2f | runsup p %.2f %.2f e %.2f %.2f' % (
            b[a0], b[c0], b[r[0]], b[r[1]], dev, P0, P1, P1 / P0 - 1, len(wi), np.round(wi, 2).tolist(), sup(pulse, w), sup(pulse, ext), sup(pulse, back), sup(env, w), sup(env, ext), sup(env, back),
            sup(pulse, b[a0:c0 + 1]), sup(pulse, b[r[0]:r[1] + 1]), sup(env, b[a0:c0 + 1]), sup(env, b[r[0]:r[1] + 1])), flush=True)
