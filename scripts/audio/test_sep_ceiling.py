# E1 (EXPERIMENT, so laboratorio): teto da separacao por modelo (Demucs htdemucs em lab/sep) vs a curva do mix que o exportador gera hoje, ambos contra o stem REAL.
# Envelopes: mesmas medidas/metricas de test_export_envelopes.py (copiadas; aquele arquivo nao e editado). Eventos de bateria: onsets.detect_drums (API publica, params tuned4)
# no mix e no stem drums SEPARADO vs gabarito gt_drums_<Nome>.json (D1, so leitura), F1 +-50 ms.
# blender -b --factory-startup --python test_sep_ceiling.py -- [faixa ...]  -> assets/audio/analysis/sep_ceiling_eval.json
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import export
from analyser.onsets import detect_drums
from eval_onsets import evaluate
from test_sep_common import *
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
    n = min(len(e), len(g)); e = np.asarray(e[:n], float); g = np.asarray(g[:n], float); res = {}
    for k in range(-maxlag, maxlag + 1):
        a = e[max(0, k):n + min(0, k)]; b = g[max(0, -k):n - max(0, k)]
        res[k] = float(np.corrcoef(lg(a), lg(b))[0, 1]) if len(a) > 100 else -9
    lag = max(res, key=res.get); gs = smooth(g); thr = 0.15 * np.percentile(gs, 95)
    return dict(corr=round(res[0], 3), auc=round(auc(smooth(e[:n]), gs > thr), 3), lag=lag, corr_lag=round(res[lag], 3))
def curves_from(b, o, v, dr):   # a mesma medida do gabarito, aplicada a (stems reais ou separados)
    return dict(bass_env=rms_band(b, 30, 250), lead_env=rms_band(o, 300, 4000), vocal_env=rms_band(v, 300, 3400), kick_env=flux_band(dr, 30, 150),
                snare_env=flux_band(dr, 1500, 5000), hat_env=flux_band(dr, 6000, 16000))
CH = ['bass_env', 'lead_env', 'vocal_env', 'kick_env', 'snare_env', 'hat_env']; CL = ('kick', 'snare', 'hat')
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; names = a or ORDER
P = json.load(open(ROOT + '/assets/audio/bench/tuned4.json')); ev = ANA + '/sep_ceiling_eval.json'
out = json.load(open(ev)) if os.path.exists(ev) else {}
for nm in names:
    d = stem_dir(nm); mp = mix_path(nm)
    xs = librosa.load(mp, sr=SR, mono=False)[0]; xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); x = xs.mean(0)
    cv = export.export_full(x, SR, P, source=dict(filename=os.path.basename(mp), channels=2, decoder='x'), x_lr=xs)['curves']
    oth = 'Leads' if nm == 'Sweet' else 'Other'
    G = curves_from(L(d, 'Bass'), L(d, oth), L(d, 'Vocals'), L(d, 'Drums'))
    sp = f'{SEP}/{nm}'; S = {k: librosa.load(f'{sp}/{k}.wav', sr=SR, mono=True)[0] for k in ('bass', 'other', 'vocals', 'drums')}
    SC = curves_from(S['bass'], S['other'], S['vocals'], S['drums'])
    r = dict(mix_hoje={c: comp(cv[c], G[c]) for c in CH if c in cv}, separado={c: comp(SC[c], G[c]) for c in CH})
    gt = json.load(open(f'{ANA}/gt_drums_{nm}.json', encoding='utf-8'))['eventos']; T = {c: [e['t'] for e in gt[c]] for c in CL}; dur = len(x) / SR
    fe = lambda sig: evaluate(T, {c: [e[0] for e in detect_drums(sig, SR, P)[c]] for c in CL}, dur, .05)
    r['eventos'] = dict(mix=fe(x), separado=fe(S['drums']))
    out[nm] = r
    print(nm, 'corr/auc mix|sep: ' + ' '.join(f"{c[:-4]} {r['mix_hoje'][c]['corr']:.2f}/{r['mix_hoje'][c]['auc']:.2f}|{r['separado'][c]['corr']:.2f}/{r['separado'][c]['auc']:.2f}" for c in CH if c in r['mix_hoje']),
          ' F1 mix|sep: ' + ' '.join(f"{c} {r['eventos']['mix'][c]['f1']:.2f}|{r['eventos']['separado'][c]['f1']:.2f}" for c in CL), flush=True)
    json.dump(out, open(ev, 'w'), indent=1)
trs = [n for n in ORDER if n in out]; med = {}
for m in ('mix_hoje', 'separado'): med[m] = {c: {k: round(float(np.nanmean([out[n][m][c][k] for n in trs if c in out[n][m]])), 3) for k in ('corr', 'auc', 'lag')} for c in CH}
med['f1'] = {m: {c: round(float(np.mean([out[n]['eventos'][m][c]['f1'] for n in trs])), 3) for c in CL} for m in ('mix', 'separado')}
out['_media'] = med; print('MEDIA', json.dumps(med)); json.dump(out, open(ev, 'w'), indent=1)
