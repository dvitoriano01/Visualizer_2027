# SNARE1a: pool frouxo de candidatos de caixa + atributos fisicos, no STEM (6 faixas) e no bench solo (verdade exata). Cache lab/snare1/gtpool.json.
# Atributos: fm (fluxo 1,5-8 kHz / topo), body (subida 150-300 Hz, dB), tilt (dB 1,5-5 kHz - 8-16 kHz no pico), sus (energia 1,5-8 kHz a +100..+200 ms - pico, dB),
# kk (fluxo 40-120 Hz / topo = kick junto), nb (ruido de banda larga: fracao de bandas de 1/3 oitava 1-8 kHz com subida >= 6 dB), grid (distancia a meia-batida, so stem).
import sys, json, glob, wave
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser.dsp import stft_mag, local_thresh, pick_peaks
from analyser import tempo
from test_drums_common import ORDER, track_paths, load, ANA, SR
OUT = 'F:/Projetos_2/Visualizer_2027/lab/snare1'; BD = 'F:/Projetos_2/Visualizer_2027/assets/audio/bench'
def bandE(S, fr, lo, hi): m = (fr >= lo) & (fr < hi); return (S[:, m] ** 2).sum(1) + 1e-12
def flux(S, fr, lo, hi, lag=2):
    b = np.sqrt(bandE(S, fr, lo, hi)); L = np.log1p(100 * b / (np.percentile(b, 99.9) + 1e-9)); ref = np.concatenate([np.repeat(L[:1], lag), L[:-lag]]); return np.maximum(L - ref, 0)
def pool(x, sr=SR, beats=None):
    S, fr = stft_mag(x, sr, 1024, 220); S2, fr2 = stft_mag(x, sr, 2048, 220); n = min(len(S), len(S2)); S, S2 = S[:n], S2[:n]; fps = sr / 220
    fm = flux(S, fr, 1500, 8000); top = np.percentile(fm, 99.5) + 1e-9; thr = np.maximum(local_thresh(fm, fps, 1.0), 0.1 * top); pk = pick_peaks(fm, thr, fps, .04)
    eb = 10 * np.log10(bandE(S2, fr2, 150, 300)); em = 10 * np.log10(bandE(S, fr, 1500, 8000)); e1 = 10 * np.log10(bandE(S, fr, 1500, 5000)); e2 = 10 * np.log10(bandE(S, fr, 8000, 16000))
    fk = flux(S2, fr2, 40, 120); topk = np.percentile(fk, 99.5) + 1e-9
    edges = 1000 * 2 ** (np.arange(0, 9) / 3.0); edges = edges[edges <= 8000]; bb = [10 * np.log10(bandE(S, fr, a, b)) for a, b in zip(edges[:-1], edges[1:])]
    i60, i80, i100, i200 = [int(round(v * fps)) for v in (.06, .08, .1, .2)]; F = {k: [] for k in ('t', 'fm', 'body', 'tilt', 'sus', 'kk', 'nb', 'grid', 'bodyabs')}
    bts = np.asarray(beats if beats is not None else [], float)
    for k in pk:
        t = (k * 220 + 512) / sr; a = max(0, k - i60)
        F['t'].append(t); F['fm'].append(fm[k] / top); F['body'].append(eb[k:k + i80 + 1].max() - eb[a:k + 1].min()); F['bodyabs'].append(eb[k:k + i80 + 1].max() - np.median(eb[max(0, k - int(2 * fps)):k + int(2 * fps)]))
        F['tilt'].append(e1[k:k + 5].max() - e2[k:k + 5].max()); F['sus'].append(em[min(n - 1, k + i200)] - em[k:k + 5].max()); F['kk'].append(fk[max(0, k - 3):k + 4].max() / topk)
        F['nb'].append(float(np.mean([b[k:k + 5].max() - b[a:k + 1].min() >= 6 for b in bb])))
        if len(bts) > 1:
            i = int(np.clip(np.searchsorted(bts, t) - 1, 0, len(bts) - 2)); T = bts[i + 1] - bts[i]; ph = (t - bts[i]) / T * 2; F['grid'].append(abs(ph - round(ph)) / 2)
        else: F['grid'].append(0.0)
    return {k: [round(float(v), 4) for v in vv] for k, vv in F.items()}
R = {}
for nm in ORDER:
    mp, sp = track_paths(nm); x = load(sp); mix = load(mp); bts = tempo.track(mix, SR)['beats']
    R[nm] = dict(dur=len(x) / SR, f=pool(x, SR, bts), beats=[round(float(b), 4) for b in bts]); print('S1F', nm, len(R[nm]['f']['t']), flush=True)
for jf in sorted(glob.glob(f'{BD}/bench_*_solo.json')):
    m = json.load(open(jf)); w = wave.open(jf[:-5] + '.wav', 'rb'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    R['B_' + m['padrao']] = dict(dur=m['dur_s'], conj=m['conjunto'], gt=m['verdade']['snare'], f=pool(x)); print('S1F', m['padrao'], len(R['B_' + m['padrao']]['f']['t']), flush=True)
json.dump(R, open(OUT + '/gtpool.json', 'w'))
