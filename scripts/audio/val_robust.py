# VAL (EXPERIMENT 2026-12-05): robustez no bench sintetico (verdade exata relativa aos stems) por NIVEL de mixagem e por tipo de ACOMPANHAMENTO.
# Variantes da exportacao: voz v3mix, leads lead3all, baixo padrao (kick_sub desligado). So le a API; nao altera nada.
# Uso: blender -b --factory-startup --python scripts/audio/val_robust.py -- [dur_s] [n_combos]  -> assets/audio/analysis/val_robust.json
import sys, os, json, time, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt
from analyser import vocal as V, bass as B
ROOT = 'F:/Projetos_2/Visualizer_2027/'; SR = V.SR_AN
SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
BANDS = dict(voz=(300, 3400), lead=(300, 4000), bass=(30, 250)); CH = dict(voz='Vocals', lead='Other', bass='Bass')
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; DUR = float(a[0]) if a else 40.0; NC = int(a[1]) if len(a) > 1 else 4

def find_stems():
    S = {}
    for d in sorted(glob.glob(ROOT + 'reference/Audio Reference/Stems/*')):
        nm = os.path.basename(d).split(' _')[0].replace(' ', '_'); S[nm] = {k: glob.glob(d + '/*-%s-*.mp3' % k)[0] for k in ('Bass', 'Drums', 'Other', 'Vocals')}
    S['Sweet'] = {k: glob.glob(SD + '%s-*.mp3' % kk)[0] for k, kk in (('Bass', 'Bass'), ('Drums', 'Drums'), ('Other', 'Leads'), ('Vocals', 'Vocals'))}
    return S
def load(p):
    y, _ = librosa.load(p, sr=SR, mono=False); return np.vstack([y, y]) if y.ndim == 1 else y
def pan(x, p):
    th = (p + 1) * np.pi / 4; return x * np.array([[np.cos(th) * np.sqrt(2)], [np.sin(th) * np.sqrt(2)]])
def blocks(rng, n, p_on=0.6):
    while True:
        edges = [0]
        while edges[-1] < n: edges.append(edges[-1] + int(rng.uniform(4, 8) * SR))
        st = rng.random(len(edges) - 1) < p_on
        if st.sum() >= 2 and (~st).sum() >= 2: break
    m = np.zeros(n)
    for i, s in enumerate(st):
        if s: m[edges[i]:min(edges[i + 1], n)] = 1
    k = int(0.05 * SR); return np.convolve(m, np.hanning(k) / np.hanning(k).sum(), 'same')
def band_pow(x, lo, hi):
    sos = butter(4, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'); p = np.mean([sosfiltfilt(sos, c) ** 2 for c in x], 0)
    return np.convolve(p, np.ones(441) / 441, 'same')
def rms100(p, n):
    idx = np.round(np.arange(int(n / SR * 100)) * SR / 100).astype(int); return np.sqrt(p[np.minimum(idx, len(p) - 1)])
def env_t(e):
    e = np.log1p(np.maximum(e, 0) / (np.percentile(e, 95) + 1e-9) * 10); return np.convolve(e, np.ones(3) / 3, 'same')
def auc(s, lab):
    pos, neg = s[lab], s[~lab]
    if len(pos) < 5 or len(neg) < 5: return float('nan')
    r = np.argsort(np.argsort(np.r_[pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg)))
def pool(v, k): n = len(v) // k * k; return np.asarray(v[:n], float).reshape(-1, k).mean(1)
def prms(v, k): n = len(v) // k * k; return np.sqrt((np.asarray(v[:n], float).reshape(-1, k) ** 2).mean(1))
def score(pred, gt, pres, log_pred):   # 10 qps, mesma metrica da exportacao/VOZ2
    p = pool(pred, 10); g = prms(gt, 10); n = min(len(p), len(g)); p, g = p[:n], g[:n]; pr = pool(pres, 10)[:n] > 0.5
    z = env_t(p) if log_pred else np.convolve(p, np.ones(3) / 3, 'same')
    return float(np.corrcoef(z, env_t(g))[0, 1]), auc(z, pr)

# condicoes: (nome, ganhos multiplicativos por stem, stems removidos)
CONDS = [('full', {}, [])]
for k, nm in (('Drums', 'bateria'), ('Bass', 'baixo'), ('Vocals', 'voz'), ('Other', 'other')): CONDS.append(('sem_' + nm, {}, [k]))
for k, nm in (('Vocals', 'voz'), ('Other', 'other'), ('Bass', 'baixo'), ('Drums', 'bateria')):
    for g, tag in ((0.25, '-12dB'), (0.5, '-6dB'), (2.0, '+6dB')): CONDS.append(('%s%s' % (nm, tag), {k: g}, []))

def main():
    S = find_stems(); names = sorted(S); rng = np.random.default_rng(7); cache = {}
    def get(tr, k):
        if (tr, k) not in cache: cache[(tr, k)] = load(S[tr][k])
        return cache[(tr, k)]
    n = int(DUR * SR); out = []; t0 = time.time()
    for ci in range(NC):
        t = list(rng.permutation(names)); src = dict(Drums=t[0], Bass=t[1], Vocals=t[2], Other=t[3])
        gains = dict(Drums=rng.uniform(.8, 1.0), Bass=rng.uniform(.8, 1.2), Vocals=rng.uniform(.7, 1.1), Other=rng.uniform(.5, 1.0))
        pans = dict(Drums=0.0, Bass=0.0, Vocals=float(rng.uniform(-.1, .1)), Other=float(rng.choice([-.4, .4])))
        base = {}; gate = {}
        for k in ('Drums', 'Bass', 'Vocals', 'Other'):
            y = get(src[k], k)
            if y.shape[1] < n: y = np.tile(y, (1, int(np.ceil(n / y.shape[1]))))
            off = int(rng.uniform(0, y.shape[1] - n)); base[k] = pan(y[:, off:off + n], pans[k]) * gains[k]
            gate[k] = np.ones(n) if k == 'Drums' else blocks(rng, n)
        for cname, gm, rem in CONDS:
            st = {k: base[k] * gate[k] * gm.get(k, 1.0) * (0.0 if k in rem else 1.0) for k in base}
            mix = sum(st.values()); pk = np.abs(mix).max(); sc = 0.9 / pk if pk > 0.9 else 1.0; mix = mix * sc
            F = V._lean_v3(mix, SR); voc = V.vocal_activity(mix, SR, 100, _F=F, variant='v3mix'); led = V.lead_activity(mix, SR, 100, _F=F, variant='lead3all'); bas = B.bass_activity(mix, SR, 100)
            preds = dict(voz=(voc['env'], False), lead=(led['env'], False), bass=(bas['env'], True)); r = {}
            for ch, kk in CH.items():
                if kk in rem: continue
                lo, hi = BANDS[ch]; ps = band_pow(st[kk] * sc, lo, hi); gt = rms100(ps, n)
                gm_ = np.interp(np.arange(len(gt)) / 100.0, np.arange(n) / SR, gate[kk])
                pres = ((gm_ > 0.5) & (gt > 0.10 * np.percentile(gt[gm_ > 0.5], 95))).astype(float)
                po = band_pow((mix - st[kk] * sc), lo, hi); on = pres > 0   # SNR do canal na sua banda (potencia do alvo vs resto da mix), so onde presente
                snr = float(10 * np.log10(np.mean(rms100(ps, n)[on] ** 2) / (np.mean(rms100(po, n)[on] ** 2) + 1e-12) + 1e-12))
                c, au = score(preds[ch][0], gt, pres, preds[ch][1]); r[ch] = dict(corr=round(c, 3), auc=round(au, 3), snr_db=round(snr, 1))
            out.append(dict(combo=ci, src=src, cond=cname, res=r)); print(ci, cname, {c: (v['corr'], v['auc'], v['snr_db']) for c, v in r.items()}, round(time.time() - t0), flush=True)
            json.dump(out, open(ROOT + 'assets/audio/analysis/val_robust.json', 'w'), indent=1)
main()
