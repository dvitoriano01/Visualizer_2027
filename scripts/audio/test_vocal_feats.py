# V1 (EXPERIMENT 2026-12-05): extrai os atributos de analyser/vocal.features da MIX ESTEREO e o GABARITO dos stems (so medicao) para cada faixa,
# a 50 qps, e grava um cache .npz por faixa (as fusoes sao medidas depois em test_vocal.py / test_vocal_leads.py sem recalcular).
# Uso: blender -b --factory-startup --python scripts/audio/test_vocal_feats.py -- <pasta_cache> [faixa ...]
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import vocal as V
ROOT = 'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
TR = {'Sweet': (SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', SD)}
for nm in ('Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho'):
    g = json.load(open(A + 'gt_%s.json' % nm)); TR[nm] = (g['mix'], ROOT + 'reference/Audio Reference/Stems/' + g['stems'] + '/')
def stem(d, k):
    p = [q for q in glob.glob(d + '*') if ('-' + k + '-') in os.path.basename(q) or os.path.basename(q).startswith(k + '-')]
    return librosa.load(p[0], sr=V.SR_AN, mono=True)[0]
a = sys.argv[sys.argv.index('--') + 1:]; cache = a[0]; names = a[1:] or list(TR)
for nm in names:
    t0 = time.time(); mix, d = TR[nm]
    y, _ = librosa.load(mix, sr=V.SR_AN, mono=False); y = y if y.ndim == 2 else np.vstack([y, y])
    voc, oth = stem(d, 'Vocals'), stem(d, 'Leads' if nm == 'Sweet' else 'Other'); dr, bs = stem(d, 'Drums'), stem(d, 'Bass')
    m = min(y.shape[1], len(voc), len(oth), len(dr), len(bs)); y = y[:, :m]; voc, oth, dr, bs = voc[:m], oth[:m], dr[:m], bs[:m]
    F = V.features(y, V.SR_AN); n = len(F['v_ms']); f = librosa.fft_frequencies(sr=V.SR_AN, n_fft=V.NFFT)
    st = lambda s: np.abs(librosa.stft(s, n_fft=V.NFFT, hop_length=V.HOP))
    G = dict(gt_voc=V.band_rms(st(voc), f, *V.VB), gt_oth=V.band_rms(st(oth), f, *V.LB), gt_drums=V.band_rms(st(dr), f, 30, 11000), gt_bass=V.band_rms(st(bs), f, 30, 250))
    G = {k: V._fit(v, n) for k, v in G.items()}
    # alinhamento mix x soma dos stems (envelope de energia)
    e1 = np.log1p(V._fit(V.band_rms(st((y[0] + y[1]) / 2), f, 30, 11000), n)); e2 = np.log1p(V._fit(V.band_rms(st(voc + oth + dr + bs), f, 30, 11000), n))
    lags = {k: float(np.corrcoef(e1[max(0, k):n + min(0, k)], e2[max(0, -k):n - max(0, k)])[0, 1]) for k in range(-5, 6)}; lag = max(lags, key=lags.get)
    # altura da voz no stem (pYIN) e chroma do stem Other
    f0, vf, vp = librosa.pyin(voc, fmin=70, fmax=1000, sr=V.SR_AN, frame_length=2048, hop_length=V.HOP)
    G['gt_voc_midi'] = V._fit(np.where(vf, librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), 0), n); G['gt_voc_vprob'] = V._fit(vp, n)
    Co = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(oth, margin=2.0), sr=V.SR_AN, hop_length=512, fmin=librosa.note_to_hz('C3'), n_octaves=5)
    tco = librosa.frames_to_time(np.arange(Co.shape[1]), sr=V.SR_AN, hop_length=512); tg = np.arange(n) / V.FPS_AN
    G['gt_oth_chroma'] = np.array([np.interp(tg, tco, r) for r in Co])
    Cm = librosa.feature.chroma_cqt(y=librosa.effects.harmonic((y[0] + y[1]) / 2, margin=2.0), sr=V.SR_AN, hop_length=512, fmin=librosa.note_to_hz('C3'), n_octaves=5)
    F['chroma_base'] = np.array([np.interp(tg, tco[:Cm.shape[1]] if Cm.shape[1] <= len(tco) else librosa.frames_to_time(np.arange(Cm.shape[1]), sr=V.SR_AN, hop_length=512), r) for r in Cm])
    np.savez_compressed(os.path.join(cache, nm + '.npz'), **F, **G)
    print('FEATS %-14s n=%d dur=%.0fs lag_mix_stems=%d (r=%.3f) %.0fs' % (nm, n, n / 50, lag, lags[lag], time.time() - t0), flush=True)
