# FE2 (EXPERIMENT 2026-12-05): confere o RECORTE EM FREQUENCIA do HPSS (analyser/frontend.py) contra o HPSS completo num trecho da faixa.
# blender -b --factory-startup --python scripts/audio/test_perf_crop.py -- [audio] [inicio_s] [dur_s]
# Imprime, por produto: tempo completo x recortado, correlacao e erro maximo relativo (ao maximo da curva) das curvas lidas pelos modulos.
import sys, os, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import frontend as FE, vocal as V, export as E
ROOT = 'F:/Projetos_2/Visualizer_2027/'
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F = A[0] if A else ROOT + 'reference/Audio Reference/Musicas/The B-52S - Private Idaho (Remix ).mp3'
t0s, ds = (float(A[1]), float(A[2])) if len(A) > 2 else (60.0, 60.0)
xs, sr = librosa.load(F, sr=44100, mono=False, offset=t0s, duration=ds); x = xs.mean(0)

def cmp(a, b):
    a, b = np.asarray(a, float).ravel(), np.asarray(b, float).ravel()
    return 'corr %.6f  maxrel %.2e' % (np.corrcoef(a, b)[0, 1] if a.std() > 0 and b.std() > 0 else float('nan'), np.abs(a - b).max() / (np.abs(b).max() + 1e-12))

def timed(f):
    t = time.perf_counter(); r = f(); return r, time.perf_counter() - t

# 1) HPSS direto da exportacao (44,1 kHz, n 2048): bandas 30-250 e 300-4000
S, f = E._spec(x, sr)
(Hf, _), tf = timed(lambda: librosa.decompose.hpss(S, kernel_size=31, margin=1.0))
(Hc, _), tc = timed(lambda: FE.hpss_crop(S, sr, 4000, kernel_size=31, margin=1.0))
print('export.hpss  %.2f -> %.2f s | bass %s | lead %s' % (tf, tc, cmp(E._band(Hc, f, 30, 250), E._band(Hf, f, 30, 250)), cmp(E._band(Hc, f, 300, 4000), E._band(Hf, f, 300, 4000))), flush=True)

# 2) two_stage no mid 22,05 kHz, varios fmax1 (fmax2 = 3400)
y = V.prep(xs, sr); m = (y[0] + y[1]) / 2
ref, tr = timed(lambda: V.two_stage(m, librosa))
v_ref = V.band_rms(ref['H2'], ref['f2'], *V.VB); l_ref = V.band_rms(ref['H1'], ref['f1'], *V.LB)
for f1 in (4000.0, 4400.0, 5000.0):
    T, tt = timed(lambda: V.two_stage(m, librosa, fmax1=f1, fmax2=V.VB[1]))
    print('two_stage fmax1 %.0f  %.2f -> %.2f s | v_2s %s | l_h1 %s' % (f1, tr, tt, cmp(V.band_rms(T['H2'], T['f2'], *V.VB), v_ref), cmp(V.band_rms(T['H1'], T['f1'], *V.LB), l_ref)), flush=True)

# 3) _lean completo: CROP False x True (todas as chaves)
FE.CROP = False; (F0, _, _), t0 = timed(lambda: V._lean(xs, sr))
FE.CROP = True; (F1, _, _), t1 = timed(lambda: V._lean(xs, sr))
print('_lean  %.2f -> %.2f s' % (t0, t1))
for k in F0: print('   %-10s %s' % (k, cmp(F1[k], F0[k])))

# 4) chroma harmonico (C3, 5 oitavas): harmonic completo x recortado
def chroma(fmax):
    FE.CROP = fmax is not None
    C = librosa.feature.chroma_cqt(y=FE.harmonic(m, V.SR_AN, 2.0, fmax), sr=V.SR_AN, hop_length=512, fmin=librosa.note_to_hz('C3'), n_octaves=5)
    FE.CROP = True; return C / (C.sum(0, keepdims=True) + 1e-9)
C0, tc0 = timed(lambda: chroma(None))
for fm in (5000.0, 6000.0):
    C1, tc1 = timed(lambda: chroma(fm))
    print('chroma fmax %.0f  %.2f -> %.2f s | maxabs %.2e | argmax igual %.4f' % (fm, tc0, tc1, np.abs(C1 - C0).max(), (C1.argmax(0) == C0.argmax(0)).mean()), flush=True)
