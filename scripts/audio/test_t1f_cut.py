# T1F: Turn The Lights Off, 10-20 s: ha corte de edicao no arquivo? salto de amostra, fluxo espectral por quadro, picos do envelope de onset (intervalos) e fase da grade.
import sys
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
x, sr = librosa.load(r'F:/Projetos_2/Visualizer_2027/reference/Audio Reference/Turn The Lights Off [Sample].mp3', sr=44100, mono=True, duration=30)
a = int(10 * sr); seg = x[a:a + 10 * sr]; d = np.abs(np.diff(seg)); thr = np.median(d) * 40
print('CUT sample-jumps', [(round(10 + i / sr, 3), round(float(d[i]), 3)) for i in np.argsort(-d)[:6]])
S = np.abs(librosa.stft(x, n_fft=2048, hop_length=256)); L = np.log1p(30 * S); fl = np.maximum(np.diff(L, axis=1), 0).sum(0); t = np.arange(len(fl)) * 256 / sr
m = (t > 10) & (t < 20); print('CUT top flux frames', [(round(float(t[m][i]), 3), round(float(fl[m][i]), 0)) for i in np.argsort(-fl[m])[:6]], 'median', round(float(np.median(fl)), 0))
e = librosa.onset.onset_strength(y=x, sr=sr, hop_length=256); tt = librosa.times_like(e, sr=sr, hop_length=256); pk = librosa.util.peak_pick(e, pre_max=20, post_max=20, pre_avg=40, post_avg=40, delta=np.percentile(e, 80) * 0.5, wait=30)
p = tt[pk]; p = p[(p > 8) & (p < 22)]; print('CUT onset peaks', np.round(p, 2).tolist()); print('CUT onset gaps', np.round(np.diff(p), 2).tolist())
# autocorrelacao local do envelope (periodo 0,455 s): fase do pulso em janelas de 3 s
for w0 in range(8, 22, 2):
    mm = (tt >= w0) & (tt < w0 + 3); ee = e[mm]; ph = np.angle(np.sum(ee * np.exp(-2j * np.pi * tt[mm] / 0.4553))); print('CUT fase_pulso %2d-%2ds %.2f (frac. de batida) forca %.2f' % (w0, w0 + 3, (ph / (2 * np.pi)) % 1, abs(np.sum(ee * np.exp(-2j * np.pi * tt[mm] / 0.4553))) / (ee.sum() + 1e-9)))
