"""D1 (EXPERIMENT): GABARITO de bateria a partir do stem Drums LIMPO (nunca entrada do produto).
Metodo: espectrograma de FLUXO positivo (so ataques) em bandas log (1/4 de oitava, 30 Hz-16 kHz), decomposto por NMF-KL
semi-adaptativa com modelos espectrais por classe (kick: ataque 30-150 Hz; snare: corpo 150-300 Hz + ruido 1,5-8 kHz; hat: 6-16 kHz).
NMF e aditiva: eventos coincidentes (kick+hat, kick+snare) aparecem nas duas ativacoes -> NADA e descartado por proximidade
(corrige ISSUE-2026-12-04-02). Picos por classe com limiar relativo a propria classe. Tempo calibrado no bench sintetico exato.
Uso: blender -b --factory-startup --python test_drums_gt.py -- [faixas...]   (grava assets/audio/analysis/gt_drums_<Nome>.json)"""
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.dsp import stft_mag, local_thresh, pick_peaks

CL = ('kick', 'snare', 'hat')
CORE = {'kick': (30, 110), 'snare': (1500, 6000), 'hat': (6000, 16000)}
GT = dict(n=2048, hop=220, lag=2, g=100.0, iters=60, alpha=1.0, click=0.3, kw=0.6, body=0.1, tom=1,   # validado no bench sintetico solo (M1)
          k={'kick': 2.0, 'snare': 2.0, 'hat': 2.0}, floor={'kick': 0.2, 'snare': 0.12, 'hat': 0.08},
          gate={'kick': 0.4, 'snare': 0.4, 'hat': 0.1},
          gap={'kick': .05, 'snare': .05, 'hat': .03}, lat_ms={'kick': -10.0, 'snare': 0.0, 'hat': -4.0})

def band_edges(lo=30.0, hi=16000.0, per_oct=4):
    n = int(np.ceil(np.log2(hi / lo) * per_oct)); return lo * 2 ** (np.arange(n + 1) / per_oct)

def to_bands(S, fr, edges):
    B = np.zeros((S.shape[0], len(edges) - 1), np.float32)
    for b in range(len(edges) - 1):
        m = (fr >= edges[b]) & (fr < edges[b + 1])
        if not m.any(): m = np.zeros_like(m); m[np.argmin(abs(fr - np.sqrt(edges[b] * edges[b + 1])))] = True
        B[:, b] = S[:, m].mean(1)
    return B

def priors(edges, click=0.08, kw=0.8, body=0.5, tom=0.0):
    c = np.sqrt(edges[:-1] * edges[1:]); lc = np.log2(c)
    def bump(f0, w): return np.exp(-0.5 * ((lc - np.log2(f0)) / w) ** 2)
    def plateau(a, b, w=0.5): return 1 / (1 + np.exp(-(lc - np.log2(a)) / (w / 4))) * 1 / (1 + np.exp((lc - np.log2(b)) / (w / 4)))
    kick = bump(60, kw) + click * plateau(150, 5000)
    snare = body * bump(200, 0.5) + plateau(1200, 9000) + 0.3 * plateau(9000, 14000)
    hat = plateau(6500, 18000) + 0.25 * plateau(3000, 6500)
    comps = [kick, snare, hat] + ([bump(220, 0.5) + 0.02 * plateau(400, 3000)] if tom else [])   # 4o componente (corpo/tom): nao reportado
    W = np.stack(comps, 1).astype(np.float32) + 1e-4
    return W / W.sum(0, keepdims=True)

def flux_bands(x, sr, P=GT):
    S, fr = stft_mag(x, sr, P['n'], P['hop']); edges = band_edges(); B = to_bands(S, fr, edges)
    L = np.log1p(P['g'] * B / (np.percentile(B, 99.9) + 1e-9)); lag = P['lag']
    ref = np.vstack([np.repeat(L[:1], lag, 0), L[:-lag]]); D = np.maximum(L - ref, 0)
    return D.T, edges          # (bandas, quadros)

def nmf(V, W0, iters=60, alpha=0.3, seed=0, mask=None):
    """KL-NMF semi-adaptativa: W e atualizada e puxada para o modelo a priori (W <- (1-a)W + a W0) a cada passo."""
    rng = np.random.default_rng(seed); W = W0.copy(); H = rng.uniform(.1, 1, (W.shape[1], V.shape[1])).astype(np.float32) * V.mean()
    eps = 1e-9
    for it in range(iters):
        R = V / (W @ H + eps); H *= (W.T @ R) / (W.sum(0)[:, None] + eps)
        R = V / (W @ H + eps); W *= (R @ H.T) / (H.sum(1)[None, :] + eps)
        if mask is not None: W *= mask
        W /= W.sum(0, keepdims=True) + eps; W = (1 - alpha) * W + alpha * W0     # alpha pode ser vetor (por componente)
    R = V / (W @ H + eps); H *= (W.T @ R) / (W.sum(0)[:, None] + eps)
    return W, H

def extract(x, sr, P=GT, return_act=False):
    V, edges = flux_bands(x, sr, P); W0 = priors(edges, P.get("click", 0.08), P.get("kw", 0.8), P.get("body", 0.5), P.get("tom", 0)); al = np.full(W0.shape[1], P['alpha'], np.float32); mask = None
    if P.get('hat_adapt') is not None:     # so o modelo do hat aprende com a faixa (suporte 1-16 kHz): pratos reais tem medios
        al[2] = P['hat_adapt']; c = np.sqrt(edges[:-1] * edges[1:]); mask = np.ones_like(W0); mask[:, 2] = (c >= 1000)
    W, H = nmf(V, W0, P['iters'], al[None, :], mask=mask)
    fps = sr / P['hop']; out = {}
    for i, c in enumerate(CL):
        h = H[i]; top = np.percentile(h, 99.5) + 1e-9
        thr = np.maximum(local_thresh(h, fps, P['k'][c]), P['floor'][c] * top); pk = pick_peaks(h, thr, fps, P['gap'][c])
        if P.get('gate', {}).get(c):          # portao de banda nucleo: precisa haver ataque observado na banda propria da classe
            lo, hi = CORE[c]; cm = (edges[:-1] >= lo) & (edges[1:] <= hi); cv = V[cm].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
            pk = np.array([k for k in pk if cv[max(0, k - 2):k + 3].max() >= P['gate'][c] * ref], int)
        t = (pk * P['hop'] + P['n'] / 2) / sr - P['lat_ms'][c] / 1000.0
        out[c] = [(round(float(a), 4), round(float(min(1.0, h[k] / top)), 3)) for a, k in zip(t, pk)]
    return (out, H, W) if return_act else out

if __name__ == '__main__':
    from test_drums_common import ORDER, track_paths, load, ANA, SPLIT
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for nm in (a or ORDER):
        mp, sp = track_paths(nm); x = load(sp); ev = extract(x, 44100)
        json.dump({'nome': nm, 'stem': sp, 'mix': mp, 'conjunto': SPLIT[nm], 'dur_s': round(len(x) / 44100, 2),
                   'metodo': 'test_drums_gt.py: NMF-KL semi-adaptativa no fluxo em bandas log do stem Drums; sem descarte de coincidentes',
                   'params': GT, 'eventos': {c: [{'t': t, 's': s} for t, s in ev[c]] for c in CL}},
                  open(f'{ANA}/gt_drums_{nm}.json', 'w'), indent=0)
        print(nm, {c: len(ev[c]) for c in CL})
