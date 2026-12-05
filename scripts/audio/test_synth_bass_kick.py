# BAIXO2 (EXPERIMENT 2026-12-05): BENCH SINTETICO baixo x kick com VERDADE EXATA (ao lado do VOZ2; o antigo nao muda) + avaliacao de variantes
# de bass.bass_activity (kick_sub) em 3 conjuntos: bench novo (lab/baixo2), bench VOZ2 antigo (lab/voz2, so baixo) e as 6 faixas reais (stem Bass, lab/b3).
# Casos (2 variantes cada, 32 s, 22,05 kHz): 808_longo (808 com glide e choke + baixo real), kick_cauda (kick com cauda tonal fixa + baixo real),
# sidechain (kick curto + baixo real com ducking), staccato (kick curto + baixo SINTETICO curto travado no kick), sem_baixo (808 longo, sem baixo),
# 808_sint (808 longo + baixo SINTETICO sustentado). Caixa/chimbal sinteticos + 'Other' real (pan +-0,4) como enchimento; baixo liga/desliga em blocos.
# Verdade = RMS 30-250 Hz do baixo JA mixado (ganho/gate/ducking), presenca = bloco ligado E audivel (>10% p95) — mesma do VOZ2.
# Kicks = onsets.detect_drums com tuned7 (como na exportacao, a 44,1 kHz), cache em lab/baixo2/kicks_*.json.
# Uso: blender -b --factory-startup --python scripts/audio/test_synth_bass_kick.py -- [build|eval]  -> assets/audio/analysis/baixo2_eval.json
import sys, os, json, time, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt
from scipy.io import wavfile
from analyser import bass as B, onsets
ROOT = 'F:/Projetos_2/Visualizer_2027/'; SR = 22050; OUT = ROOT + 'lab/baixo2/'; os.makedirs(OUT, exist_ok=True)
SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'; DUR = 32.0
P7 = json.load(open(ROOT + 'assets/audio/bench/tuned7.json'))
TIPOS = ['808_longo', 'kick_cauda', 'sidechain', 'staccato', 'sem_baixo', '808_sint']
import copy
P7R = copy.deepcopy(P7); [P7R['kick'].pop(k, None) for k in ('dec_veto', 'rise_db')]   # 'relax': tuned7 sem os portoes que descartam 808 longos
EVP = dict(t7=P7, relax=P7R)
if os.path.exists(ROOT + 'assets/audio/bench/tuned8.json'): EVP['t8'] = json.load(open(ROOT + 'assets/audio/bench/tuned8.json'))   # KICK3 (escore logistico)
if os.path.exists(ROOT + 'assets/audio/bench/tuned9.json'): EVP['t9'] = json.load(open(ROOT + 'assets/audio/bench/tuned9.json'))   # KICK4 (808 por 2o modelo; treinou nos 808 *_0 deste bench)
if os.environ.get('B2_EVS'): EVP = {k: v for k, v in EVP.items() if k in os.environ['B2_EVS'].split(',')}
VARIANTES = {   # nome -> (eventos, kick_sub); kick_sub None = saida atual
    'atual': ('t7', None),
    'abs_q25': ('t7', dict(q=0.25, L_s=0.8, mode='abs')),
    'abs_q25_a15': ('t7', dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5)),
    'R_abs_q25': ('relax', dict(q=0.25, L_s=0.8, mode='abs')),
    'R_abs_q25_pre8': ('relax', dict(q=0.25, L_s=0.8, mode='abs', pre=8)),
    'R_abs_q25_a15': ('relax', dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5)),
    'R_abs_q40': ('relax', dict(q=0.40, L_s=0.8, mode='abs')),
    'R_flat_q25': ('relax', dict(q=0.25, L_s=0.8, mode='flat')),
    'T8_abs_q25': ('t8', dict(q=0.25, L_s=0.8, mode='abs')),
    'T8_abs_q25_a15': ('t8', dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5)),
    'T9_abs_q25': ('t9', dict(q=0.25, L_s=0.8, mode='abs')),
    'T9_abs_q25_a15': ('t9', dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5)),
}
if os.environ.get('B2_VARS'): VARIANTES = {k: v for k, v in VARIANTES.items() if k in os.environ['B2_VARS'].split(',') or k == 'atual'}

# ---------------- helpers copiados do VOZ2 (test_synth_mix.py; aquele script roda main() ao importar) ----------------
def find_stems():
    S = {}
    for d in sorted(glob.glob(ROOT + 'reference/Audio Reference/Stems/*')):
        nm = os.path.basename(d).split(' _')[0].replace(' ', '_'); S[nm] = {k: glob.glob(d + '/*-%s-*.mp3' % k)[0] for k in ('Bass', 'Other')}
    S['Sweet'] = {k: glob.glob(SD + '%s-*.mp3' % kk)[0] for k, kk in (('Bass', 'Bass'), ('Other', 'Leads'))}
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
def band_rms100(x, lo, hi):
    sos = butter(4, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'); p = np.mean([sosfiltfilt(sos, c) ** 2 for c in x], 0)
    pw = np.convolve(p, np.ones(441) / 441, 'same'); idx = np.round(np.arange(int(x.shape[1] / SR * 100)) * SR / 100).astype(int)
    return np.sqrt(pw[np.minimum(idx, len(pw) - 1)])
def env_t(e):
    e = np.log1p(np.maximum(e, 0) / (np.percentile(e, 95) + 1e-9) * 10); return np.convolve(e, np.ones(3) / 3, 'same')
def auc(s, lab):
    pos, neg = s[lab], s[~lab]
    if len(pos) < 5 or len(neg) < 5: return float('nan')
    r = np.argsort(np.argsort(np.r_[pos, neg])); return float((r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg)))
def pool(v, k): n = len(v) // k * k; return np.asarray(v[:n], float).reshape(-1, k).mean(1)
def prms(v, k): n = len(v) // k * k; return np.sqrt((np.asarray(v[:n], float).reshape(-1, k) ** 2).mean(1))

# ---------------- sintese ----------------
def tone(f_t, amp_t):
    return np.sin(2 * np.pi * np.cumsum(f_t) / SR) * amp_t
def kick(kind, rng):
    if kind == '808':
        tau = rng.uniform(0.5, 0.8); t = np.arange(int(1.8 * SR)) / SR; f0 = rng.choice([43.0, 46.0, 49.0])
        x = tone(f0 + 18 * np.exp(-t / 0.15), np.exp(-t / tau) * (1 - np.exp(-t / 0.002))); x = np.tanh(1.8 * x) / np.tanh(1.8)
    elif kind == 'cauda':
        t = np.arange(int(1.3 * SR)) / SR; f0 = rng.choice([50.0, 55.0, 62.0])
        x = tone(50 + 100 * np.exp(-t / 0.03), np.exp(-t / 0.08)) + 0.6 * tone(np.full(len(t), f0), np.exp(-t / rng.uniform(0.25, 0.4)) * (1 - np.exp(-t / 0.01)))
    else:
        t = np.arange(int(0.5 * SR)) / SR; x = tone(50 + 100 * np.exp(-t / 0.03), np.exp(-t / 0.12))
    t = np.arange(len(x)) / SR; x = x + 0.25 * rng.standard_normal(len(x)) * np.exp(-t / 0.004)
    return x / np.abs(x).max()
def kick_times(rng, bpm, n, var):
    bt = 60.0 / bpm; pat = [0, 1, 2, 3] if var == 0 else [0, 0.75, 2, 2.5]; T = []; b = 0
    while (b * 4 * bt) < n / SR:
        T += [(b * 4 + p) * bt for p in pat]; b += 1
    return np.array([t for t in T if t < n / SR - 0.05])
def render_kicks(kw, T, n, choke):
    y = np.zeros(n); fade = int(0.005 * SR)
    for i, t in enumerate(T):
        s = int(t * SR); L = len(kw)
        if choke and i + 1 < len(T): L = min(L, int(T[i + 1] * SR) - s)
        w = kw[:L].copy(); w[-fade:] *= np.linspace(1, 0, fade); e = min(n, s + L); y[s:e] += w[:e - s]
    return y
def snare_hat(rng, bpm, n):
    bt = 60.0 / bpm; y = np.zeros((2, n)); sos_s = butter(2, [200, 6000], 'bandpass', fs=SR, output='sos'); sos_h = butter(2, 7000, 'highpass', fs=SR, output='sos')
    t = np.arange(int(0.25 * SR)) / SR; sn = sosfiltfilt(sos_s, rng.standard_normal(len(t))) * np.exp(-t / 0.08) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    th = np.arange(int(0.08 * SR)) / SR; ht = sosfiltfilt(sos_h, rng.standard_normal(len(th))) * np.exp(-th / 0.02)
    sn /= np.abs(sn).max(); ht /= np.abs(ht).max(); k = 0
    while k * bt / 2 < n / SR - 0.3:
        s = int(k * bt / 2 * SR)
        if k % 4 == 2: y[:, s:s + len(sn)] += 0.6 * sn[:min(len(sn), n - s)]
        y[:, s:s + len(ht)] += pan(0.15 * ht[None, :min(len(ht), n - s)].repeat(2, 0), 0.2)
        k += 1
    return y
NOTAS = 41.2 * 2 ** (np.array([0, 3, 5, 7, 10, 12, 15]) / 12.0)
def saw_note(f0, dur, nh=8, att=0.005, rel=0.03):
    t = np.arange(int(dur * SR)) / SR; x = sum(np.sin(2 * np.pi * f0 * h * t) / h for h in range(1, nh + 1) if f0 * h < 2000)
    a = np.minimum(1, t / att) * np.minimum(1, np.maximum(0, (dur - t) / rel)); return x * a
def synth_bass(rng, T_k, bpm, n, kind):
    y = np.zeros(n); bt = 60.0 / bpm
    if kind == 'staccato':
        for t in T_k:
            w = saw_note(rng.choice(NOTAS), rng.uniform(0.12, 0.2)); s = int(t * SR); e = min(n, s + len(w)); y[s:e] += w[:e - s]
    else:
        t = 0.0
        while t < n / SR:
            d = bt * rng.choice([1, 2, 2, 4]); w = saw_note(rng.choice(NOTAS), d, nh=6, att=0.01, rel=0.02); s = int(t * SR); e = min(n, s + len(w)); y[s:e] += w[:e - s]; t += d
    return y
def rms(x): return float(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)

def build():
    S = find_stems(); names = sorted(S); rng = np.random.default_rng(20271205); n = int(DUR * SR); meta = {}
    for ti, tipo in enumerate(TIPOS):
        for var in (0, 1):
            cid = '%s_%d' % (tipo, var); bpm = float(rng.uniform(88, 136)); T = kick_times(rng, bpm, n, var)
            kk = dict(sem_baixo='808', **{'808_longo': '808', '808_sint': '808', 'kick_cauda': 'cauda'}).get(tipo, 'curto')
            kd = render_kicks(kick(kk, rng), T, n, choke=(kk == '808')) * 0.7; drums = np.vstack([kd, kd]) + snare_hat(rng, bpm, n)
            bsrc = None
            if tipo in ('808_longo', 'kick_cauda', 'sidechain'):
                bsrc = names[rng.integers(len(names))]; y = load(S[bsrc]['Bass']); off = int(rng.uniform(0, y.shape[1] - n)); bass = y[:, off:off + n].mean(0)
            elif tipo in ('staccato', '808_sint'): bass = synth_bass(rng, T, bpm, n, 'staccato' if tipo == 'staccato' else 'sust')
            else: bass = np.zeros(n)
            gate = blocks(rng, n, 0.6) if tipo != 'sem_baixo' else np.zeros(n)
            if tipo == 'sidechain':
                tt = np.arange(n) / SR; duck = np.ones(n)
                for t in T:
                    s = int(t * SR); e = min(n, s + int(0.6 * SR)); duck[s:e] = np.minimum(duck[s:e], 1 - 0.85 * np.exp(-(tt[s:e] - t) / 0.12))
                bass = bass * duck
            if tipo != 'sem_baixo': bass = bass / (rms(bass[gate > 0.5]) + 1e-9) * rms(kd) * rng.uniform(0.7, 1.3)
            bass_st = np.vstack([bass, bass]) * gate
            osrc = names[rng.integers(len(names))]; yo = load(S[osrc]['Other']); off = int(rng.uniform(0, yo.shape[1] - n)); other = pan(yo[:, off:off + n], float(rng.choice([-.4, .4])))
            other = other / rms(other) * rms(kd) * rng.uniform(0.5, 0.9)
            mix = drums + bass_st + other; pk = np.abs(mix).max(); sc = 0.9 / pk if pk > 0.9 else 1.0; mix *= sc
            wavfile.write(OUT + 'mix_%s.wav' % cid, SR, (mix.T * 32767).astype(np.int16))
            gt = band_rms100(bass_st * sc, 30, 250); gm = np.interp(np.arange(len(gt)) / 100.0, np.arange(n) / SR, gate)
            pres = ((gm > 0.5) & (gt > 0.10 * np.percentile(gt[gm > 0.5], 95))).astype(float) if gate.max() > 0 else np.zeros(len(gt))
            np.savez_compressed(OUT + 'truth_%s.npz' % cid, gt_bass=gt, pres_bass=pres, kicks_true=T)
            meta[cid] = dict(bpm=round(bpm, 1), padrao='4x4' if var == 0 else 'sincopado', kick=kk, baixo=bsrc or ('sintetico' if tipo in ('staccato', '808_sint') else 'nenhum'), other=osrc, n_kicks=len(T))
            print('build', cid, meta[cid], flush=True)
    json.dump(meta, open(OUT + 'meta.json', 'w'), indent=1)

def kicks_for(key, xs, sr, ev='t7'):
    p = OUT + 'kicks_%s%s.json' % (key, '' if ev == 't7' else '_' + ev)
    if os.path.exists(p): return json.load(open(p))
    if sr != 44100: xs = librosa.resample(xs, orig_sr=sr, target_sr=44100)
    out = onsets.detect_drums(xs.mean(0), 44100, EVP[ev], x_lr=xs); k = [[round(t, 4), round(a, 3)] for t, a in out['kick']]; json.dump(k, open(p, 'w')); return k

def score_synth(env, conf, gt, pres):
    k = 10; p = pool(env, k); g = prms(gt, k); n = min(len(p), len(g)); p, g = p[:n], g[:n]; pr = pool(pres, k)[:n] > 0.5; c = pool(conf, k)[:n]
    r = dict(falso_med=round(float(p[~pr].mean()), 3) if (~pr).any() else None, falso_frac=round(float((p[~pr] > 0.25).mean()), 3) if (~pr).any() else None)
    if pr.sum() >= 5:
        z = env_t(p); r.update(corr=round(float(np.corrcoef(z, env_t(g))[0, 1]), 3), auc_pres=round(auc(z, pr), 3), conf_auc=round(auc(c, pr), 3), acerto=round(float(np.mean((p > 0.25) == pr)), 3))
    else: r.update(conf_med=round(float(np.median(c)), 3))
    return r

def evaluate():
    R = dict(novo={}, voz2={}, reais={})
    sets = []
    for p in sorted(glob.glob(OUT + 'mix_*.wav')):
        cid = os.path.basename(p)[4:-4]; sets.append(('novo', cid, p, OUT + 'truth_%s.npz' % cid))
    for p in sorted(glob.glob(ROOT + 'lab/voz2/mix_*.wav')):
        cid = os.path.basename(p)[4:-4]; sets.append(('voz2', cid, p, ROOT + 'lab/voz2/truth_%s.npz' % cid))
    for st, cid, p, tp in sets:
        xs, sr = librosa.load(p, sr=None, mono=False); KT = {e: kicks_for(st + '_' + cid, xs, sr, e) for e in EVP}; tr = np.load(tp)
        R[st][cid] = {'n_kicks_det': {e: len(v) for e, v in KT.items()}}
        for vn, (ev, ks) in VARIANTES.items():
            o = B.bass_activity(xs, sr, 100, kick_times=KT[ev] if ks else None, kick_sub=ks); R[st][cid][vn] = score_synth(o['env'], o['conf'], tr['gt_bass'], tr['pres_bass'])
        print(st, cid, R[st][cid]['n_kicks_det'], {vn: (R[st][cid][vn].get('corr'), R[st][cid][vn].get('falso_med'), R[st][cid][vn].get('conf_med')) for vn in VARIANTES}, flush=True)
    import test_bass_eval as E, test_bass_feats as T
    for nm in E.NAMES:
        mix, d = T.TR[nm]
        if nm != 'Sweet': mix = json.load(open(ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']
        xs, sr = librosa.load(mix, sr=44100, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); KT = {e: kicks_for('real_' + nm, xs, sr, e) for e in EVP}
        gt = np.load(ROOT + 'lab/b3/%s.npz' % nm)['gt']; R['reais'][nm] = {'n_kicks_det': {e: len(v) for e, v in KT.items()}}
        for vn, (ev, ks) in VARIANTES.items():
            t0 = time.time(); o = B.bass_activity(xs, sr, kick_times=KT[ev] if ks else None, kick_sub=ks); dt = time.time() - t0
            r = E.comp_z(E.zlin(o['env']), gt); r.update(conf_med=round(float(np.median(o['conf'])), 2), t_s=round(dt, 1)); R['reais'][nm][vn] = r
        print('real', nm, {vn: (R['reais'][nm][vn]['corr'], R['reais'][nm][vn]['auc']) for vn in VARIANTES}, flush=True)
    med = {}
    for vn in VARIANTES:
        m = {}
        for st in ('novo', 'voz2'):
            cs = R[st]
            for q in ('corr', 'auc_pres', 'conf_auc', 'falso_med', 'falso_frac'):
                v = [c[vn].get(q) for c in cs.values() if c[vn].get(q) is not None]; m['%s_%s' % (st, q)] = round(float(np.mean(v)), 3) if v else None
            if st == 'novo':
                for tipo in TIPOS:
                    cc = [c[vn] for k, c in cs.items() if k.startswith(tipo)]
                    m['tipo_' + tipo] = {q: round(float(np.mean([c[q] for c in cc if c.get(q) is not None])), 3) for q in ('corr', 'auc_pres', 'falso_med', 'conf_auc') if any(c.get(q) is not None for c in cc)}
        m['voz2_caso04_corr'] = R['voz2'].get('04', {}).get(vn, {}).get('corr')
        m['reais_corr'] = round(float(np.mean([R['reais'][nm][vn]['corr'] for nm in R['reais']])), 3); m['reais_auc'] = round(float(np.mean([R['reais'][nm][vn]['auc'] for nm in R['reais']])), 3)
        med[vn] = m
    R['_media'] = med; R['_variantes'] = {k: [e, v] for k, (e, v) in VARIANTES.items()}
    json.dump(R, open(ROOT + 'assets/audio/analysis/baixo2_eval%s.json' % os.environ.get('B2_TAG', ''), 'w'), indent=1); print(json.dumps(med, indent=1))

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not a or a[0] == 'build': build()
    if not a or a[0] == 'eval': evaluate()
