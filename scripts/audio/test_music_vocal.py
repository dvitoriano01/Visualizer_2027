# Canal de VOZ (vocal_env) a partir da MIX ESTEREO, contra o stem Vocals como gabarito (frente A, EXPERIMENT 2026-12-05).
# Candidatos (so DSP, sem modelo): harm = energia HARMONICA (HPSS) 300-3400 Hz da mix mono; mid_side = harmonica do mid menos a do side;
# centro = mascara de "painel central" por bin (2|L R*| / (|L|^2+|R|^2), elevada a 4) aplicada ao mid harmonico, 300-3400 Hz.
# Gabarito: RMS do stem Vocals em 300-3400 Hz. Metricas a 10 qps: correlacao de Pearson dos log-envelopes (suav. 0,3 s) e AUC de atividade
# (voz ativa = gabarito > 15% do p95). Uso: blender -b --factory-startup --python test_music_vocal.py -> assets/audio/analysis/music_vocal_eval.json
import sys, json, glob, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
SETS = [dict(name='Sweet', mix=SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', voc=glob.glob(SD + 'Vocals-*')[0])]
for f in sorted(glob.glob(A + 'gt_*.json')):
    if 'escuta' in f: continue
    g = json.load(open(f)); d = [p for p in glob.glob(ROOT + 'reference/Audio Reference/Stems/*') if os.path.basename(p).startswith(g['name'])][0]
    SETS.append(dict(name=g['name'], mix=g['mix'], voc=glob.glob(os.path.join(d, '*-Vocals-*'))[0]))
SR, NF, HOP = 22050, 2048, 2205   # 10 qps
HOP2 = 220   # 100 qps p/ a modulacao silabica
def band(Sx, lo=300, hi=3400):
    f = librosa.fft_frequencies(sr=SR, n_fft=NF); return Sx[(f >= lo) & (f < hi)]
def env(e):
    e = np.log1p(e / (np.percentile(e, 95) + 1e-9) * 10); k = 3; return np.convolve(e, np.ones(k) / k, 'same')
def auc(score, lab):
    pos, neg = score[lab], score[~lab]
    if not len(pos) or not len(neg): return None
    r = np.argsort(np.argsort(np.r_[pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg)))
out = {}
for g in SETS:
    y, _ = librosa.load(g['mix'], sr=SR, mono=False); y = y if y.ndim == 2 else np.vstack([y, y]); L, R = y
    v, _ = librosa.load(g['voc'], sr=SR, mono=True); n = min(len(L), len(v)); L, R, v = L[:n], R[:n], v[:n]
    st = lambda s: librosa.stft(s, n_fft=NF, hop_length=HOP)
    SL, SR_, SV = st(L), st(R), st(v); M = (SL + SR_) / 2; Sd = (SL - SR_) / 2
    Hm, _ = librosa.decompose.hpss(np.abs(M), margin=2.0); Hs, _ = librosa.decompose.hpss(np.abs(Sd), margin=2.0)
    mask = (2 * np.abs(SL * np.conj(SR_)) / (np.abs(SL) ** 2 + np.abs(SR_) ** 2 + 1e-12)) ** 4
    gt = np.sqrt((band(np.abs(SV)) ** 2).sum(0)); cand = dict(harm=np.sqrt((band(Hm) ** 2).sum(0)), mid_side=np.maximum(np.sqrt((band(Hm) ** 2).sum(0)) - np.sqrt((band(Hs) ** 2).sum(0)), 0),
                                                       centro=np.sqrt((band(Hm * mask) ** 2).sum(0)))
    S2L, S2R = librosa.stft(L, n_fft=1024, hop_length=HOP2), librosa.stft(R, n_fft=1024, hop_length=HOP2); f2 = librosa.fft_frequencies(sr=SR, n_fft=1024); bb = (f2 >= 300) & (f2 < 3400)
    Hm2, _ = librosa.decompose.hpss(np.abs((S2L + S2R) / 2), margin=2.0); Hs2, _ = librosa.decompose.hpss(np.abs((S2L - S2R) / 2), margin=2.0)
    e2 = np.log1p(np.maximum(np.sqrt((Hm2[bb] ** 2).sum(0)) - np.sqrt((Hs2[bb] ** 2).sum(0)), 0)); import scipy.signal as ss
    bp = ss.butter(2, [3 / 50, 8 / 50], 'band', output='sos'); mod = np.abs(ss.sosfiltfilt(bp, e2)); mod = np.convolve(mod, np.ones(50) / 50, 'same')   # energia de modulacao 3-8 Hz, janela 0,5 s
    mod10 = mod[::10][:len(gt)]; mod10 = np.r_[mod10, np.zeros(len(gt) - len(mod10))]; cand['silabico'] = mod10; ms = cand['mid_side']
    cand['ms_x_silab'] = np.sqrt(ms / (np.percentile(ms, 95) + 1e-9) * mod10 / (np.percentile(mod10, 95) + 1e-9))
    ge = env(gt); lab = gt > 0.15 * np.percentile(gt, 95); r = dict(voz_ativa_frac=round(float(lab.mean()), 2))
    for k, c in cand.items(): ce = env(c); r[k] = dict(corr=round(float(np.corrcoef(ce, ge)[0, 1]), 3), auc=None if auc(ce, lab) is None else round(auc(ce, lab), 3))
    out[g['name']] = r; print('VOC %-13s' % g['name'], json.dumps(r))
summ = {k: dict(corr=round(float(np.mean([out[n][k]['corr'] for n in out])), 3), auc=round(float(np.mean([out[n][k]['auc'] for n in out if out[n][k]['auc'] is not None])), 3)) for k in ('harm', 'mid_side', 'centro', 'silabico', 'ms_x_silab')}
out['RESUMO'] = summ; print('RESUMO', json.dumps(summ)); json.dump(out, open(A + 'music_vocal_eval.json', 'w'), indent=1)
