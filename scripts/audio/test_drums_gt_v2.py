"""QUAL1a (EXPERIMENT 2026-12-05): GABARITO DE KICK v2, conservador, a partir do stem Drums (nunca entrada do produto).
Motivo: o gabarito NMF do D1 marcava grave de baixo/vazamento (Sweet 72 e Love Missile 87 'kicks' em 15 s, intervalo mediano 0,13 s).
Regra (precisao antes de recall): candidato = pico do FLUXO positivo da banda 40-120 Hz (STFT 2048/220) acima de limiar local e de fracao do topo;
 (a) SUBIDA: o envelope grave (Butterworth 40-120 Hz + retificacao + suavizacao 12 ms) sobe >= RISE_DB entre o minimo dos 60 ms antes e o pico ate PEAK_MS depois (o pico do 40-120 Hz chega tarde, 70-100 ms, pelo varrido de altura; subida em < 10 ms nao e mensuravel nessa banda, vale o fluxo STFT);
 (a2) CLIQUE: fluxo 2-5 kHz coincidente (+-CLK_MS) acima de limiar local (>= CLK_K MADs);
 (b) intervalo minimo de 90 ms (gulosa por forca); (c) grade de semicolcheias (tempo.track) so como diagnostico: fracao dentro de +-GRID_TOL da grade.
Uso: blender -b --factory-startup --python test_drums_gt_v2.py -- [faixas...]  (grava gt_drums_<Nome>_v2.json e drums_v2_eval.json)"""
import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from scipy.signal import butter, sosfiltfilt
from analyser.dsp import stft_mag, local_thresh, pick_peaks
V2 = dict(n=2048, hop=220, lag=2, g=100.0, low=(40, 120), clk=(2000, 5000), k_low=4.0, floor=0.5, k_clk=4.0, clk_ms=25,
          rise_db=9.0, rise_ms=999, peak_ms=130, gap_ms=90, lat_ms=-10.0, clk_need=2, nms_ms=250, nms_ratio=1.25)

def band_flux(S, fr, lo, hi, P):
    m = (fr >= lo) & (fr < hi); b = S[:, m].sum(1); L = np.log1p(P['g'] * b / (np.percentile(b, 99.9) + 1e-9)); lag = P['lag']
    ref = np.concatenate([np.repeat(L[:1], lag), L[:-lag]]); return np.maximum(L - ref, 0), L

def low_env(x, sr, lo, hi, ms=12):
    sos = butter(4, [lo, hi], 'bandpass', fs=sr, output='sos'); y = np.abs(sosfiltfilt(sos, x)); k = max(1, int(sr * ms / 1000))
    e = np.convolve(y, np.ones(k) / k, 'same'); return e

def extract_v2(x, sr, P=V2, with_diag=False):
    S, fr = stft_mag(x, sr, P['n'], P['hop']); fps = sr / P['hop']
    fl, _ = band_flux(S, fr, *P['low'], P); fc, _ = band_flux(S, fr, *P['clk'], P)
    top = np.percentile(fl, 99.5) + 1e-9; thr = np.maximum(local_thresh(fl, fps, P['k_low']), P['floor'] * top)
    pk = pick_peaks(fl, thr, fps, 0.04); cthr = local_thresh(fc, fps, P['k_clk']); cw = int(round(P['clk_ms'] / 1000 * fps))
    env = low_env(x, sr, *P['low']); evd = 1.0 / 1000 * sr; out = []; rej = dict(rise=0, clk=0)
    for k in pk:
        t = (k * P['hop'] + P['n'] / 2) / sr; i = int(t * sr)
        a, b = max(0, k - cw), min(len(fc), k + cw + 1)
        if (fc[a:b] > cthr[a:b]).sum() < P['clk_need']: rej['clk'] += 1; continue
        # subida: minimo do envelope grave nos 60 ms antes -> maximo nos PEAK_MS depois; o minimo e o maximo guiam o ganho em dB
        j0 = max(0, i - int(.06 * sr)); j1 = min(len(env), i + int(P['peak_ms'] / 1000 * sr))
        seg = env[j0:j1]
        if len(seg) < 10: continue
        ip = int(np.argmax(seg)); lo_v = seg[:ip + 1].min() + 1e-9; hi_v = seg[ip]; il = int(np.argmin(seg[:ip + 1]))
        gain = 20 * np.log10(hi_v / lo_v); rise_ms = (ip - il) / sr * 1000
        if gain < P['rise_db']: rej['rise'] += 1; continue
        out.append((t - P['lat_ms'] / 1000.0, float(fl[k] / top), gain))
    # intervalo minimo (gulosa por forca)
    out.sort(key=lambda e: -e[1]); keep = []
    for e in out:
        if all(abs(e[0] - q[0]) >= P['gap_ms'] / 1000 for q in keep): keep.append(e)
    if P.get('nms_ms'):     # supressao por vizinho mais forte: kick fraco a < nms_ms de outro >= nms_ratio vezes mais forte e vazamento/eco de grave
        keep = [e for e in keep if not any(q is not e and abs(q[0] - e[0]) < P['nms_ms'] / 1000 and q[1] >= P['nms_ratio'] * e[1] for q in keep)]
    keep.sort(); res = [(round(float(t), 4), round(float(min(1, s)), 3)) for t, s, _ in keep]
    return (res, rej) if with_diag else res

def stats(ts, dur):
    ts = np.array(ts); d = np.diff(ts)
    return dict(n=len(ts), por_s=round(len(ts) / max(dur, 1e-9), 2), int_med_s=round(float(np.median(d)), 3) if len(d) else None, abaixo_90ms=int((d < 0.09).sum()))

def grid_frac(ts, beats, tol=0.04):
    """Diagnostico (nao filtro): fracao dos kicks a <= tol de um ponto da grade de semicolcheias e de colcheias (batida/4 e batida/2) do tempo.track da MIX."""
    b = np.asarray(beats); g16 = np.concatenate([b[:-1, None] + (b[1:] - b[:-1])[:, None] * np.arange(4) / 4]).ravel(); g8 = g16[::2]
    f = lambda g: float(np.mean([np.abs(g - t).min() <= tol for t in ts])) if len(ts) else None
    return dict(grade_16=round(f(g16), 3), grade_8=round(f(g8), 3), grade_4=round(f(b), 3))

if __name__ == '__main__':
    from test_drums_common import ORDER, track_paths, load, ANA
    import test_drums_gt_v2_synth as S
    from analyser import tempo
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; res = {}
    for nm in (a or ORDER):
        mp, sp = track_paths(nm); x = load(sp); ev, rej = extract_v2(x, 44100, V2, True); dur = len(x) / 44100
        v1 = [e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos']['kick']]; t2 = [t for t, _ in ev]
        tr = tempo.track(load(mp), 44100); bpm = float(tr['bpm'])
        res[nm] = dict(v1=stats(v1, dur), v2=stats(t2, dur), rejeitados=rej, bpm=round(bpm, 1), batida_s=round(60 / bpm, 3), grade_v1=grid_frac(v1, tr['beats']), grade_v2=grid_frac(t2, tr['beats']))
        print(nm, res[nm], flush=True)
        json.dump({'nome': nm, 'stem': sp, 'dur_s': round(dur, 2), 'metodo': 'test_drums_gt_v2.py: pico 40-120 Hz + subida + clique 2-5 kHz + gap 90 ms + NMS 250 ms', 'params': V2,
                   'eventos': {'kick': [{'t': t, 's': s} for t, s in ev]}}, open(f'{ANA}/gt_drums_{nm}_v2.json', 'w'), indent=0)
    if not a: res['_sintetico_solo_P_R_F1_errms'] = S.run(V2, quiet=True); json.dump(res, open(f'{ANA}/drums_v2_eval.json', 'w'), indent=1)
