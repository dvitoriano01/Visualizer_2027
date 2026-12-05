# VOZ2 (EXPERIMENT 2026-12-05): BENCH SINTETICO com VERDADE CONHECIDA para voz, baixo e leads.
# Mistura stems de faixas DIFERENTES (e 3 casos da mesma faixa) com ganho/panorama conhecidos e liga/desliga por blocos de 4-8 s.
# Verdade = RMS de cada stem (ja com ganho/pan/gate) na banda do contrato (voz 300-3400, leads 300-4000, baixo 30-250) + mascara de presenca.
# Avalia SO LENDO: vocal.vocal_activity (env/conf/active), vocal.lead_activity (env), bass.bass_activity (env/conf) com a mix estereo.
# Uso: blender -b --factory-startup --python scripts/audio/test_synth_mix.py -- [dur_s] [n_casos]  -> assets/audio/analysis/synth_mix_eval.json
import sys, os, json, time, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt
from scipy.io import wavfile
from analyser import vocal as V, bass as B
ROOT = 'F:/Projetos_2/Visualizer_2027/'; SR = V.SR_AN; OUT = ROOT + 'lab/voz2/'; os.makedirs(OUT, exist_ok=True)
SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
BANDS = dict(voz=(300, 3400), lead=(300, 4000), bass=(30, 250))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; DUR = float(a[0]) if a else 64.0; NC = int(a[1]) if len(a) > 1 else 8

def find_stems():
    S = {}
    for d in sorted(glob.glob(ROOT + 'reference/Audio Reference/Stems/*')):
        nm = os.path.basename(d).split(' _')[0].replace(' ', '_'); S[nm] = {k: glob.glob(d + '/*-%s-*.mp3' % k)[0] for k in ('Bass', 'Drums', 'Other', 'Vocals')}
    S['Sweet'] = {k: glob.glob(SD + '%s-*.mp3' % kk)[0] for k, kk in (('Bass', 'Bass'), ('Drums', 'Drums'), ('Other', 'Leads'), ('Vocals', 'Vocals'))}
    return S
def load(p):
    y, _ = librosa.load(p, sr=SR, mono=False)
    return np.vstack([y, y]) if y.ndim == 1 else y
def pan(x, p):
    th = (p + 1) * np.pi / 4; return x * np.array([[np.cos(th) * np.sqrt(2)], [np.sin(th) * np.sqrt(2)]])
def blocks(rng, n, p_on=0.55):
    """mascara por amostra: blocos de 4-8 s ligados/desligados (alternancia aleatoria, garante >=2 blocos de cada)."""
    while True:
        edges = [0]
        while edges[-1] < n: edges.append(edges[-1] + int(rng.uniform(4, 8) * SR))
        st = rng.random(len(edges) - 1) < p_on
        if st.sum() >= 2 and (~st).sum() >= 2: break
    m = np.zeros(n)
    for i, s in enumerate(st):
        if s: m[edges[i]:min(edges[i + 1], n)] = 1
    k = int(0.05 * SR); return np.convolve(m, np.hanning(k) / np.hanning(k).sum(), 'same')   # fade de 50 ms
def band_rms100(x, lo, hi):
    """RMS na banda, quadros de 20 ms a 100 qps; x: 2 x n (potencia media L/R)."""
    sos = butter(4, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'); p = np.mean([sosfiltfilt(sos, c) ** 2 for c in x], 0)
    pw = np.convolve(p, np.ones(441) / 441, 'same'); idx = np.round(np.arange(int(x.shape[1] / SR * 100)) * SR / 100).astype(int)
    return np.sqrt(pw[np.minimum(idx, len(pw) - 1)])

def env_t(e):  # mesma transformacao do avaliador base (test_vocal.env)
    e = np.log1p(np.maximum(e, 0) / (np.percentile(e, 95) + 1e-9) * 10); return np.convolve(e, np.ones(3) / 3, 'same')
def auc(s, lab):
    pos, neg = s[lab], s[~lab]
    if len(pos) < 5 or len(neg) < 5: return float('nan')
    r = np.argsort(np.argsort(np.r_[pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg)))
def pool(v, k): n = len(v) // k * k; return np.asarray(v[:n], float).reshape(-1, k).mean(1)
def prms(v, k): n = len(v) // k * k; return np.sqrt((np.asarray(v[:n], float).reshape(-1, k) ** 2).mean(1))
def score(pred, gt, pres, log_pred, k):
    """pred (0..1; log_pred=True para dominio linear) e gt (RMS) a 100/k... k = fator de agrupamento (1 -> 100 qps, 10 -> 10 qps). Retorna corr, auc_pres, auc_limiar."""
    p = pool(pred, k) if k > 1 else np.asarray(pred, float); g = prms(gt, k) if k > 1 else np.asarray(gt, float); n = min(len(p), len(g)); p, g = p[:n], g[:n]
    pr = pool(pres, k)[:n] > 0.5 if k > 1 else pres[:n] > 0.5
    z = env_t(p) if log_pred else np.convolve(p, np.ones(3) / 3, 'same')
    c = float(np.corrcoef(z, env_t(g))[0, 1]); c_lin = float(np.corrcoef(p, g)[0, 1])
    return dict(corr=round(c, 3), corr_lin=round(c_lin, 3), auc_pres=round(auc(z, pr), 3), auc_limiar=round(auc(z, g > 0.15 * np.percentile(g, 95)), 3)), p, pr, z

def main():
    S = find_stems(); names = sorted(S); rng = np.random.default_rng(2027); cache = {}
    def get(tr, k):
        if (tr, k) not in cache: cache[(tr, k)] = load(S[tr][k])
        return cache[(tr, k)]
    n = int(DUR * SR); cases = []
    # 5 casos cruzados (bateria de A, baixo de B, voz de C, other de D) + 3 casos da MESMA faixa
    for i in range(NC):
        if i < NC - 3:
            t = list(rng.permutation(names)); src = dict(Drums=t[0], Bass=t[1], Vocals=t[2], Other=t[3]); same = False
        else:
            tr = ['Sweet', 'Candy_Shop', 'Private_Idaho'][i - (NC - 3)]; src = dict(Drums=tr, Bass=tr, Vocals=tr, Other=tr); same = True
        cases.append((src, same))
    out = {}; t_all = 0; d_all = 0
    for ci, (src, same) in enumerate(cases):
        off0 = None; st = {}; gate = {}; meta = dict(src=src, same_track=same, stems={})
        gains = dict(Drums=rng.uniform(.8, 1.0), Bass=rng.uniform(.8, 1.2), Vocals=rng.uniform(.7, 1.1), Other=rng.uniform(.5, 1.0))
        pans = dict(Drums=0.0, Bass=0.0, Vocals=float(rng.uniform(-.1, .1)), Other=float(rng.choice([-.4, .4])))
        for k in ('Drums', 'Bass', 'Vocals', 'Other'):
            y = get(src[k], k)
            if y.shape[1] < n: y = np.tile(y, (1, int(np.ceil(n / y.shape[1]))))
            if same:
                if off0 is None: off0 = int(rng.uniform(0, max(1, min(get(src[kk], kk).shape[1] for kk in src) - n)))
                off = min(off0, y.shape[1] - n)
            else: off = int(rng.uniform(0, y.shape[1] - n))
            x = pan(y[:, off:off + n], pans[k]) * gains[k]
            g = np.ones(n) if k == 'Drums' else blocks(rng, n, 0.6)
            gate[k] = g; st[k] = x * g; meta['stems'][k] = dict(gain=round(float(gains[k]), 3), pan=round(pans[k], 3), off_s=round(off / SR, 1))
        mix = sum(st.values()); pk = np.abs(mix).max(); sc = 0.9 / pk if pk > 0.9 else 1.0; mix = mix * sc
        wavfile.write(OUT + 'mix_%02d.wav' % ci, SR, (mix.T * 32767).astype(np.int16))
        # verdade
        gt = {}; pres = {}
        for ch, k in (('voz', 'Vocals'), ('lead', 'Other'), ('bass', 'Bass')):
            gt[ch] = band_rms100(st[k] * sc, *BANDS[ch])
            gm = gate[k][::int(SR / 100)] if False else np.interp(np.arange(len(gt[ch])) / 100.0, np.arange(n) / SR, gate[k])
            pres[ch] = ((gm > 0.5) & (gt[ch] > 0.10 * np.percentile(gt[ch][gm > 0.5], 95))).astype(float)   # presenca real = bloco ligado E stem audivel (>10% do p95)
        np.savez_compressed(OUT + 'truth_%02d.npz' % ci, **{'gt_' + c: v for c, v in gt.items()}, **{'pres_' + c: v for c, v in pres.items()})
        # API (so leitura)
        t0 = time.time(); F = V._lean(mix, SR); voc = V.vocal_activity(mix, SR, 100, _F=F); led = V.lead_activity(mix, SR, 100, _F=F); bas = B.bass_activity(mix, SR, 100); dt = time.time() - t0
        t_all += dt; d_all += n / SR
        res = {}
        for ch, pred, lg, extra in (('voz', voc['env'], False, voc), ('lead', led['env'], False, None), ('bass', bas['env'], True, bas)):
            r = {}
            for k, tag in ((10, '10qps'), (1, '100qps')):
                s, p, pr, z = score(pred, gt[ch], pres[ch], lg, k); r[tag] = s
            # acerto de presenca (limiar fixo no env normalizado 0..1: 0,25 ; voz tambem pela 'active')
            e10 = pool(pred, 10); pr10 = pool(pres[ch], 10)[:len(e10)] > 0.5; e10 = e10[:len(pr10)]
            r['acerto_presenca_env>0.25'] = round(float(np.mean((e10 > 0.25) == pr10)), 3)
            if ch == 'voz': a10 = pool(voc['active'].astype(float), 10)[:len(pr10)] > 0.5; r['acerto_presenca_active'] = round(float(np.mean(a10 == pr10[:len(a10)])), 3)
            if ch == 'bass':
                c10 = pool(bas['conf'], 10)[:len(pr10)]; r['conf_auc_presenca'] = round(auc(c10, pr10[:len(c10)]), 3)
            if ch == 'voz': c10 = pool(voc['conf'], 10)[:len(pr10)]; r['conf_auc_presenca'] = round(auc(c10, pr10[:len(c10)]), 3)
            r['presenca_frac'] = round(float(pr10.mean()), 2); res[ch] = r
        out['caso_%02d' % ci] = dict(meta, tempo_s=round(dt, 1), res=res)
        print('CASO %d %s | voz %.2f/%.2f lead %.2f/%.2f bass %.2f/%.2f (corr/auc_pres 10qps) %.0fs' % (ci, 'MESMA' if same else 'cruz', res['voz']['10qps']['corr'], res['voz']['10qps']['auc_pres'], res['lead']['10qps']['corr'], res['lead']['10qps']['auc_pres'], res['bass']['10qps']['corr'], res['bass']['10qps']['auc_pres'], dt), flush=True)
    med = {}
    for ch in ('voz', 'lead', 'bass'):
        for sub, cs in (('todos', out), ('cruzados', {k: v for k, v in out.items() if not v['same_track']}), ('mesma_faixa', {k: v for k, v in out.items() if v['same_track']})):
            m = {}
            for tag in ('10qps', '100qps'):
                for q in ('corr', 'auc_pres', 'auc_limiar'): m['%s_%s' % (q, tag)] = round(float(np.nanmean([v['res'][ch][tag][q] for v in cs.values()])), 3)
            for q in [x for x in out['caso_00']['res'][ch] if x.startswith('acerto') or x.startswith('conf')]: m[q] = round(float(np.nanmean([v['res'][ch][q] for v in cs.values()])), 3)
            med.setdefault(ch, {})[sub] = m
    out['_media'] = med; out['_rtf'] = round(t_all / d_all, 3); out['_cfg'] = dict(dur_s=DUR, n_casos=NC, sr=SR, bandas=BANDS)
    json.dump(out, open(ROOT + 'assets/audio/analysis/synth_mix_eval.json', 'w'), indent=1); print(json.dumps(med, indent=1)); print('RTF', out['_rtf'])
main()
