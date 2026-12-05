# B3 (EXPERIMENT 2026-12-05): extrai atributos de baixo (100 qps) da mix estereo + gabarito (stem Bass, so no avaliador) e cacheia em lab/b3/<faixa>.npz
# blender -b --factory-startup --python scripts/audio/test_bass_feats.py -- [faixa ...]
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import onsets
from analyser.vocal import center_mask
ROOT = 'F:/Projetos_2/Visualizer_2027/'; SR = 44100; SRL = 12000; HOPL = 120; NF = 2048
SW = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
ST = ROOT + 'reference/Audio Reference/Stems/'
TR = {'Sweet': (SW + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', SW),
      'Candy_Shop': (None, 'Candy Shop _Sample_-Gb minor-98bpm-441hz'), 'Freaky_1': (None, 'Freaky 1 _Sample_-D minor-129bpm-440hz'),
      'Love_Missile': (None, 'Love Missile F111 _Re-Recording Part II_-E major-96bpm-440hz'), 'Mambo': (None, 'Mambo _Sample_-B major-74bpm-443hz'),
      'Private_Idaho': (None, 'Private Idaho _Remix _-E minor-166bpm-442hz')}
def L(d, k):
    g = [p for p in glob.glob(d + '/*') if ('-' + k + '-') in os.path.basename(p) or os.path.basename(p).startswith(k + '-')]
    return librosa.load(g[0], sr=SR, mono=True)[0]
def rms_band44(x, lo, hi):
    S = np.abs(librosa.stft(x, n_fft=2048, hop_length=441, center=True)); f = np.fft.rfftfreq(2048, 1 / SR); m = (f >= lo) & (f < hi); return np.sqrt((S[m] ** 2).sum(0))
def bnd(P, f, lo, hi):
    m = (f >= lo) & (f < hi); return np.sqrt((np.abs(P[m]) ** 2).sum(0))
def extract(xs, kickc=None):
    """xs 2 x n (44.1k) -> dict de atributos a 100 qps"""
    F = {}; x = xs.mean(0)
    S = np.abs(librosa.stft(x, n_fft=2048, hop_length=441, center=True)); f44 = np.fft.rfftfreq(2048, 1 / SR)
    H, _ = librosa.decompose.hpss(S, kernel_size=31, margin=1.0); F['base'] = bnd(H, f44, 30, 250); n = S.shape[1]
    y = librosa.resample(xs, orig_sr=SR, target_sr=SRL); f = np.fft.rfftfreq(NF, 1 / SRL)
    SL, SRr = (librosa.stft(y[i], n_fft=NF, hop_length=HOPL, center=True)[:, :n] for i in (0, 1))
    M = (SL + SRr) / 2; Sd = (SL - SRr) / 2; sel = f <= 600; f = f[sel]
    SL, SRr, M, Sd = SL[sel], SRr[sel], M[sel], Sd[sel]
    cm = {p: center_mask(SL, SRr, p) for p in (1, 4)}
    sig = {'m': np.abs(M), 'c1': np.abs(M) * cm[1], 'c4': np.abs(M) * cm[4], 's': np.abs(Sd)}
    for tg, A in sig.items():
        for kn, ks in (('h31', (31, 31)), ('h61', (61, 31)), ('h101', (101, 41))):
            if tg in ('s',) and kn != 'h31': continue
            Hh, Pp = librosa.decompose.hpss(A, kernel_size=ks, margin=1.0)
            F['%s_%s_all' % (tg, kn)] = bnd(Hh, f, 30, 250); F['%s_%s_40_200' % (tg, kn)] = bnd(Hh, f, 40, 200)
            if kn == 'h61' or tg == 'm' and kn == 'h31':
                for lo, hi in ((30, 60), (60, 100), (100, 160), (160, 250)): F['%s_%s_%d_%d' % (tg, kn, lo, hi)] = bnd(Hh, f, lo, hi)
            if kn == 'h31': F['%s_p_30_150' % tg] = bnd(Pp, f, 30, 150)
        F['%s_raw_40_200' % tg] = bnd(A, f, 40, 200); F['%s_raw_30_250' % tg] = bnd(A, f, 30, 250)
    F['ctx_hi'] = bnd(np.abs(M), np.fft.rfftfreq(NF, 1 / SRL)[:len(np.abs(M))] if False else f, 250, 600)
    # centro: razao de coerencia media na banda do baixo
    F['coh_bass'] = bnd(cm[1], f, 40, 200) / np.sqrt(((f >= 40) & (f < 200)).sum())
    return F, n
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; names = a or list(TR)
    P6 = json.load(open(ROOT + 'assets/audio/bench/tuned6.json')); os.makedirs(ROOT + 'lab/b3', exist_ok=True)
    for nm in names:
        t0 = time.time(); mix, d = TR[nm]
        if nm != 'Sweet': mix = json.load(open(ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']; d = ST + d
        xs, sr = librosa.load(mix, sr=SR, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs])
        F, n = extract(xs); t1 = time.time(); dur = xs.shape[1] / SR
        out, cur = onsets.detect_drums(xs.mean(0), SR, P6, return_curves=True, x_lr=xs); t2 = time.time()
        h = np.asarray(cur['kick'], float); tt = (np.arange(len(h)) * P6['hop'] + P6['n'] / 2) / SR - P6['kick'].get('lat_ms', 0) / 1000.0
        idx = np.clip(np.round(tt * 100).astype(int), 0, n - 1); kc = np.zeros(n); np.maximum.at(kc, idx, np.maximum(h, 0)); F['kick_act'] = kc
        gt = rms_band44(L(d, 'Bass'), 30, 250)
        np.savez_compressed(ROOT + 'lab/b3/%s.npz' % nm, gt=gt, **F)
        print(nm, 'dur %.1f s; feats %.1f s (%.2fx); kick-detector %.1f s' % (dur, t1 - t0, (t1 - t0) / dur, t2 - t1), len(F), flush=True)
