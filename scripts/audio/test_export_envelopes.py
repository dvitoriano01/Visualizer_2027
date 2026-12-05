# B2: valida os envelopes por instrumento do exportador contra stems (gabarito; o produto nunca le stems). EXPERIMENT 2026-12-05.
# blender -b --factory-startup --python scripts/audio/test_export_envelopes.py -- [tag] [faixa ...]  -> assets/audio/analysis/export_envelopes_eval.json (chave = tag)
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import export
ROOT = 'F:/Projetos_2/Visualizer_2027/'; FPS = 100; SR = 44100
SW = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
ST = ROOT + 'reference/Audio Reference/Stems/'
TR = {'Sweet': (SW + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', SW, dict(bass='Bass', drums='Drums', other='Leads')),
      'Candy_Shop': (None, 'Candy Shop _Sample_-Gb minor-98bpm-441hz', None), 'Freaky_1': (None, 'Freaky 1 _Sample_-D minor-129bpm-440hz', None),
      'Love_Missile': (None, 'Love Missile F111 _Re-Recording Part II_-E major-96bpm-440hz', None), 'Mambo': (None, 'Mambo _Sample_-B major-74bpm-443hz', None),
      'Private_Idaho': (None, 'Private Idaho _Remix _-E minor-166bpm-442hz', None)}
def L(d, k):
    g = [p for p in glob.glob(d + '/*') if ('-' + k + '-') in os.path.basename(p) or os.path.basename(p).startswith(k + '-')]
    return librosa.load(g[0], sr=SR, mono=True)[0]
def smooth(v, k=5): return np.convolve(v, np.ones(k) / k, mode='same')
def lg(v):
    v = smooth(v); v = v / (np.percentile(v, 99.5) + 1e-12); return np.log(v + 1e-3)
def stft(x): 
    S = np.abs(librosa.stft(x, n_fft=2048, hop_length=441, center=True)); return S, np.fft.rfftfreq(2048, 1 / SR)
def rms_band(x, lo, hi):
    S, f = stft(x); m = (f >= lo) & (f < hi); return np.sqrt((S[m] ** 2).sum(0))
def flux_band(x, lo, hi):
    S, f = stft(x); m = (f >= lo) & (f < hi); S = np.log1p(100 * S[m] / (S.max() + 1e-9))
    d = np.maximum(S[:, 1:] - S[:, :-1], 0).sum(0); return np.concatenate([[0], d])
def auc(score, lab):
    lab = np.asarray(lab, bool); n1 = lab.sum(); n0 = len(lab) - n1
    if n1 == 0 or n0 == 0: return float('nan')
    r = np.argsort(np.argsort(score)) + 1.0; return float((r[lab].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
def comp(e, g, maxlag=5):
    n = min(len(e), len(g)); e = np.asarray(e[:n], float); g = np.asarray(g[:n], float)
    ge = g; res = {}
    for k in range(-maxlag, maxlag + 1):
        a = e[max(0, k):n + min(0, k)]; b = g[max(0, -k):n - max(0, k)]   # a[i]=e[i+k] vs b[i]=g[i]
        res[k] = float(np.corrcoef(lg(a), lg(b))[0, 1]) if len(a) > 100 else -9
    lag = max(res, key=res.get)
    gs = smooth(g); thr = 0.15 * np.percentile(gs, 95)
    a0 = auc(smooth(e[:n]), gs > thr)
    return dict(corr=round(res[0], 3), auc=round(a0, 3), lag=lag, corr_lag=round(res[lag], 3))
def env10(e):
    e = np.log1p(np.maximum(e, 0) / (np.percentile(e, 95) + 1e-9) * 10); return np.convolve(e, np.ones(3) / 3, 'same')
def comp10(e, g, logdom):
    """INT1: metrica a 10 qps (a do V2/test_vocal.score_lin): preditor e gabarito reduzidos a 10 qps (rms de 10 quadros); gabarito em log1p(g/p95*10);
    preditor em dominio-log (vocal_activity/lead_activity) comparado direto; preditor linear passa pelo mesmo log. Sem log duplo."""
    n = min(len(e), len(g)) // 10 * 10; e = np.asarray(e[:n], float); g = np.asarray(g[:n], float)
    p = lambda v: np.sqrt((v.reshape(-1, 10) ** 2).mean(1)); e10, g10 = p(e), p(g)
    z = np.convolve(e10 if logdom else env10(e10), np.ones(3) / 3, 'same'); ge = env10(g10)
    return dict(corr=round(float(np.corrcoef(z, ge)[0, 1]), 3), auc=round(auc(z, g10 > 0.15 * np.percentile(g10, 95)), 3))
def gt_curves(d, nm):
    if nm == 'Sweet': b, dr, o = L(d, 'Bass'), L(d, 'Drums'), L(d, 'Leads')
    else: b, dr, o = L(d, 'Bass'), L(d, 'Drums'), L(d, 'Other')
    v = rms_band(L(d, 'Vocals'), 300, 3400)
    return dict(bass_env=rms_band(b, 30, 250), lead_env=rms_band(o, 300, 4000), lead_env2=rms_band(o, 300, 4000), lead_env3=rms_band(o, 300, 4000), vocal_env=v, kick_env=flux_band(dr, 30, 150),
                snare_env=flux_band(dr, 1500, 5000), hat_env=flux_band(dr, 6000, 16000))
a = sys.argv[sys.argv.index('--') + 1:]; tag = a[0]; names = a[1:] or list(TR)
P = json.load(open(ROOT + 'assets/audio/bench/' + os.environ.get('ENV_TUNED', 'tuned4') + '.json'))   # ENV_TUNED=tuned9 = parametros da exportacao (2026-12-05); padrao tuned4 = comparavel com as tags antigas
ev = ROOT + 'assets/audio/analysis/export_envelopes_eval.json'; out = json.load(open(ev)) if os.path.exists(ev) else {}
res = out.setdefault(tag, {})
for nm in names:
    mix, d, _ = TR[nm]
    if nm != 'Sweet':
        mix = json.load(open(ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']; d = ST + d
    xs, sr = librosa.load(mix, sr=SR, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); x = xs.mean(0)
    t0 = time.time(); J = export.export_full(x, sr, P, source=dict(filename=os.path.basename(mix), channels=2, decoder='x'), x_lr=xs); tm = time.time() - t0; cv = J['curves']
    G = gt_curves(d, nm); res[nm] = {k: comp(cv[k], G[k]) for k in G if k in cv}
    for k, ld in dict(vocal_env=True, lead_env3=True, lead_env2=False, lead_env=False).items():
        if k in cv: res[nm][k + '_10'] = comp10(cv[k], G[k], ld)
    res[nm]['_tempo_s'] = round(tm, 1); res[nm]['_rtf'] = round(tm / (len(x) / sr), 2)
    print(tag, nm, json.dumps(res[nm]), flush=True)
    json.dump(out, open(ev, 'w'), indent=1)
chs = ['bass_env', 'lead_env', 'lead_env2', 'lead_env3', 'vocal_env', 'vocal_env_10', 'lead_env2_10', 'lead_env3_10', 'lead_env_10', 'kick_env', 'snare_env', 'hat_env']
res['_media'] = {c: {m: round(float(np.nanmean([res[n][c][m] for n in TR if n in res])), 3) for m in ('corr', 'auc', 'corr_lag') if m in res[next(iter(n for n in TR if n in res))][c]} for c in chs if all(c in res[n] for n in TR if n in res)}
res['_lags'] = {c: [res[n][c]['lag'] for n in TR if n in res] for c in chs if all(c in res[n] for n in TR if n in res) and 'lag' in res[next(iter(n for n in TR if n in res))][c]}
print(tag, 'MEDIA', json.dumps(res['_media']), 'LAGS', json.dumps(res['_lags'])); json.dump(out, open(ev, 'w'), indent=1)
