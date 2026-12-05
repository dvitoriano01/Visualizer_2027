# Audio Analyser por STEMS (EXPERIMENT). Sem instalar nada: roda no Python do Blender (aud + numpy).
# Uso: blender -b --factory-startup --python stem_analyzer.py -- <pasta_stems> <saida.json> [fps=30]
# Espera arquivos que comecem por Bass, Drums, Leads, Vocals (e opcional Metronome, usado so como gabarito de beat).
# Saida: onsets por instrumento (kick, snare, hat, bass_note, lead_note, vocal_onset) + curvas por quadro
# (env_*, chroma de bass/leads, f0 do baixo) no contrato AUDIO_BANDS. Tudo normalizado 0..1.
import sys, os, glob, json
import numpy as np
import aud

a = sys.argv[sys.argv.index('--') + 1:]
DIR, OUT = a[0], a[1]; FPS = float(a[2]) if len(a) > 2 else 30.0
SR = 44100; AN = 100                                   # analise a 100 quadros/s
HOP = SR // AN

def load(prefix):
    fs = [f for f in glob.glob(os.path.join(DIR, prefix + '*')) if f.lower().endswith(('.mp3', '.wav', '.flac', '.ogg'))]
    if not fs: return None
    s = aud.Sound(fs[0]).resample(SR, False)
    x = s.data().astype(np.float32)
    return x.mean(axis=1) if x.ndim > 1 else x

def stft(x, N):
    win = np.hanning(N).astype(np.float32); nfr = (len(x) - N) // HOP
    S = np.empty((nfr, N // 2 + 1), np.float32)
    for i in range(nfr): S[i] = np.abs(np.fft.rfft(x[i * HOP:i * HOP + N] * win))
    return S, np.fft.rfftfreq(N, 1.0 / SR)

def band(S, fr, lo, hi): return np.log1p(30 * S[:, (fr >= lo) & (fr < hi)]).sum(axis=1)
def flux(e): return np.maximum(np.diff(e, prepend=e[0]), 0)
def norm01(v): v = np.asarray(v, np.float32); lo, hi = np.percentile(v, 2), np.percentile(v, 99.5); return np.clip((v - lo) / (hi - lo + 1e-9), 0, 1)

def peaks(f, k, win_s=0.5, min_gap=0.08):
    W = int(win_s * AN); out = []; last = -1e9
    for i in range(2, len(f) - 2):
        lo, hi = max(0, i - W), min(len(f), i + W)
        thr = f[lo:hi].mean() + k * f[lo:hi].std()
        if f[i] > thr and f[i] >= f[i - 1] and f[i] >= f[i + 1] and (i - last) / AN > min_gap:
            out.append((i, float(f[i] / (thr + 1e-9)))); last = i
    return out

def refine(i, e):                                      # ancora o onset no inicio do ataque (sobe ate o vale anterior)
    j = i
    while j > 1 and e[j - 1] < e[j] and i - j < 6: j -= 1
    return j

def events(P, fl, e, cap=None, n_win=2048):
    if not P: return []
    m = max(s for _, s in P)
    return [{'t': round((i * HOP + n_win / 2) / SR, 4), 'f': round(min(1.0, 0.4 + 0.6 * s / m), 2)} for i, s in P]   # tempo = CENTRO da janela (sem recuo); validado no benchmark sintetico

def chroma(S, fr, lo, hi):
    m = (fr >= lo) & (fr < hi); pc = (np.round(12 * np.log2(fr[m] / 440.0) + 69).astype(int)) % 12
    C = np.zeros((S.shape[0], 12), np.float32)
    for k in range(12): C[:, k] = S[:, m][:, pc == k].sum(axis=1)
    C /= (C.max(axis=1, keepdims=True) + 1e-9); return C

def to_fps(v, how='max'):                              # 100 quadros/s -> FPS de saida
    n = int(len(v) / AN * FPS); out = np.empty((n,) + v.shape[1:], np.float32)
    for i in range(n):
        s, e = int(i * AN / FPS), max(int(i * AN / FPS) + 1, int((i + 1) * AN / FPS))
        out[i] = v[s:e].max(axis=0) if how == 'max' else v[s:e].mean(axis=0)
    return out

res = {'fps_saida': FPS, 'sr': SR, 'stems': {}, 'onsets': {}, 'curves': {}}
st = {n: load(n) for n in ('Drums', 'Bass', 'Leads', 'Vocals', 'Metronome')}
for n, x in st.items():
    if x is not None: res['stems'][n] = round(len(x) / SR, 3)

# ---- DRUMS: kick / snare / hat (sobre o stem isolado) ----
if st['Drums'] is not None:
    S, fr = stft(st['Drums'], 2048)
    ek, es, eh = band(S, fr, 30, 130), band(S, fr, 1500, 6000), band(S, fr, 7000, 16000)
    K = peaks(flux(ek), 2.2); Sn = peaks(flux(es), 2.4); H = peaks(flux(eh), 2.0, min_gap=0.06)
    kset = {i for i, _ in K}
    Sn = [(i, s) for i, s in Sn if not any(abs(i - j) <= 2 for j in kset)]
    sset = {i for i, _ in Sn}
    H = [(i, s) for i, s in H if not any(abs(i - j) <= 2 for j in kset | sset)]
    res['onsets'].update(kick=events(K, None, ek), snare=events(Sn, None, es), hat=events(H, None, eh))
    res['curves'].update(env_kick=norm01(to_fps(ek, 'mean')).round(3).tolist(), env_snare=norm01(to_fps(es, 'mean')).round(3).tolist(), env_hat=norm01(to_fps(eh, 'mean')).round(3).tolist())

# ---- BASS: envelope, notas, f0, chroma ----
if st['Bass'] is not None:
    S, fr = stft(st['Bass'], 8192)
    e = band(S, fr, 30, 400); B = peaks(flux(e), 1.6, win_s=0.8, min_gap=0.10)
    res['onsets']['bass_note'] = events(B, None, e, n_win=8192)
    m = (fr >= 30) & (fr < 300); idx = S[:, m].argmax(axis=1); f0 = fr[m][idx]
    res['curves'].update(env_bass=norm01(to_fps(e, 'mean')).round(3).tolist(), bass_f0_hz=to_fps(f0, 'mean').round(1).tolist(),
                         bass_chroma=to_fps(chroma(S, fr, 30, 400), 'mean').round(2).tolist())

# ---- LEADS ----
if st['Leads'] is not None:
    S, fr = stft(st['Leads'], 8192)
    e = band(S, fr, 150, 5000); L = peaks(flux(e), 1.8, win_s=0.8, min_gap=0.08)
    res['onsets']['lead_note'] = events(L, None, e, n_win=8192)
    res['curves'].update(env_leads=norm01(to_fps(e, 'mean')).round(3).tolist(), leads_chroma=to_fps(chroma(S, fr, 150, 4000), 'mean').round(2).tolist())

# ---- VOCALS ----
if st['Vocals'] is not None:
    S, fr = stft(st['Vocals'], 4096)
    e = band(S, fr, 150, 6000); V = peaks(flux(e), 2.0, win_s=0.8, min_gap=0.12)
    res['onsets']['vocal_onset'] = events(V, None, e, n_win=4096)
    res['curves']['env_vocals'] = norm01(to_fps(e, 'mean')).round(3).tolist()

# ---- Gabarito: Metronome (batidas) ----
if st['Metronome'] is not None:
    S, fr = stft(st['Metronome'], 1024); e = band(S, fr, 500, 12000); M = peaks(flux(e), 3.0, win_s=1.0, min_gap=0.2)
    mt = np.array([refine(i, e) / AN for i, _ in M]); res['onsets']['metronome'] = [{'t': round(float(t), 3), 'f': 1.0} for t in mt]
    if len(mt) > 3: res['bpm_metronome'] = round(60.0 / float(np.median(np.diff(mt))), 2)
    if 'kick' in res['onsets'] and len(mt):
        kt = np.array([k['t'] for k in res['onsets']['kick']])
        d = np.array([np.min(np.abs(mt - t)) for t in kt]); res['kick_vs_metronome_ms'] = {'mediana': round(float(np.median(d) * 1000), 1), 'p90': round(float(np.percentile(d, 90) * 1000), 1)}

json.dump(res, open(OUT, 'w'))
print('STEMS', res['stems'], 'BPM', res.get('bpm_metronome'))
for k, v in res['onsets'].items():
    t = np.array([x['t'] for x in v]); print(k, len(t), 'mediana intervalo', round(float(np.median(np.diff(t))), 3) if len(t) > 1 else None)
print('kick_vs_metronome_ms', res.get('kick_vs_metronome_ms'))
