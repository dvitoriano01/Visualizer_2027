import numpy as np
from .dsp import stft_mag, log_mag, superflux, local_thresh, pick_peaks

DEFAULT = {
    'hop': 220,
    # competicao assimetrica: rmat[c][o] = quanto o escore normalizado de c precisa superar o de o (na vizinhanca de +-3 quadros)
    # para c ser mantido. 0 = sem restricao. Vazamento do kick nos medios/agudos e o principal falso positivo de snare/hat.
    'rmat': {'kick': {'snare': 0.5, 'hat': 0.5}, 'snare': {'kick': 0.5, 'hat': 0.5}, 'hat': {'kick': 0.5, 'snare': 0.5}},
    'kick':  dict(n=2048, lo=35,   hi=120,   lag=2, maxw=0, k=2.0, floor=0.5, gap=.06, lat_ms=0.0),
    'snare': dict(n=1024, lo=1500, hi=5500,  lag=2, maxw=1, k=8.0, floor=0.5, gap=.07, lat_ms=0.0),   # bandas largas (media geometrica): testadas, piores
    'hat':   dict(n=512,  lo=8000, hi=16000, lag=2, maxw=1, k=2.0, floor=0.3, gap=.03, lat_ms=0.0),
}
CLASSES = ('kick', 'snare', 'hat')

def curves(x, sr, P):
    """Curvas de onset (superflux) por classe, no passo hop."""
    out = {}
    for c in CLASSES:
        q = P[c]; S, fr = stft_mag(x, sr, q['n'], P['hop']); L = log_mag(S)
        if q.get('bands'):
            fl = [superflux(L, fr, lo, hi, q['lag'], q['maxw']) for lo, hi in q['bands']]
            fl = [np.clip(f / (np.percentile(f, 99.5) + 1e-9), 1e-3, None) for f in fl]; out[c] = np.exp(np.mean(np.log(fl), axis=0))
        else: out[c] = superflux(L, fr, q['lo'], q['hi'], q['lag'], q['maxw'])
    return out

def candidates(cur, sr, P):
    """Picos por classe (indices) e curvas normalizadas. Independente da competicao -> permite varrer rmat sem recalcular."""
    fps = sr / P['hop']; norm = {c: cur[c] / (np.percentile(cur[c], 99.5) + 1e-9) for c in CLASSES}; pk = {}
    for c in CLASSES:
        q = P[c]; f = cur[c]; thr = np.maximum(local_thresh(f, fps, q['k']), q['floor'] * np.percentile(f, 99.5)); pk[c] = pick_peaks(f, thr, fps, q['gap'])
    return pk, norm

def compete(pk, norm, rmat, w=3):
    out = {}
    for c in CLASSES:
        keep = []
        for i in pk[c]:
            ok = True
            for o, r in (rmat.get(c) or {}).items():
                seg = norm[o][max(0, i - w):i + w + 1]   # guarda (2026-12-05): curvas de classes com comprimentos diferentes quebravam no fim do audio (Hey Ya)
                if r > 0 and len(seg) and norm[c][i] < r * seg.max(): ok = False; break
            if ok: keep.append(i)
        out[c] = np.array(keep, int)
    return out

def to_events(idx, cur, sr, P):
    hop = P['hop']; out = {}
    for c in CLASSES:
        q = P[c]; t = (idx[c] * hop + q['n'] / 2) / sr - q['lat_ms'] / 1000.0; sc = np.percentile(cur[c], 99.5) + 1e-9
        out[c] = [(float(ti), float(min(1.0, cur[c][i] / sc))) for ti, i in zip(t, idx[c])]
    return out

def peaks_from_curves(cur, sr, P):
    pk, norm = candidates(cur, sr, P); return to_events(compete(pk, norm, P.get('rmat', {})), cur, sr, P)

# ---------------- D1 (2026-12-05): caminho 'nmf_flux' (opcional; ativado por params['method'] == 'nmf_flux', ex.: tuned5.json) ----------------
# Fluxo positivo em bandas de 1/4 de oitava decomposto por NMF-KL com modelos espectrais FIXOS (kick, snare, hat + "corpo/tom" nao reportado).
# NMF e aditiva: eventos coincidentes (kick+hat) aparecem nas duas ativacoes. Mesmo metodo do gabarito de stems (test_drums_gt.py).
NMF_CORE = {'kick': (30, 110), 'snare': (1500, 6000), 'hat': (6000, 16000)}

def band_edges(lo=30.0, hi=16000.0, per_oct=4):
    n = int(np.ceil(np.log2(hi / lo) * per_oct)); return lo * 2 ** (np.arange(n + 1) / per_oct)

def to_bands(S, fr, edges):
    B = np.zeros((S.shape[0], len(edges) - 1), np.float32)
    for b in range(len(edges) - 1):
        m = (fr >= edges[b]) & (fr < edges[b + 1])
        if not m.any(): m = np.zeros_like(m); m[np.argmin(abs(fr - np.sqrt(edges[b] * edges[b + 1])))] = True
        B[:, b] = S[:, m].mean(1)
    return B

def nmf_priors(edges, click=0.3, kw=0.6, body=0.1, tom=1):
    lc = np.log2(np.sqrt(edges[:-1] * edges[1:]))
    def bump(f0, w): return np.exp(-0.5 * ((lc - np.log2(f0)) / w) ** 2)
    def plateau(a, b, w=0.5): return 1 / (1 + np.exp(-(lc - np.log2(a)) / (w / 4))) * 1 / (1 + np.exp((lc - np.log2(b)) / (w / 4)))
    comps = [bump(60, kw) + click * plateau(150, 5000), body * bump(200, 0.5) + plateau(1200, 9000) + 0.3 * plateau(9000, 14000),
             plateau(6500, 18000) + 0.25 * plateau(3000, 6500)] + ([bump(220, 0.5) + 0.02 * plateau(400, 3000)] if tom else [])
    W = np.stack(comps, 1).astype(np.float32) + 1e-4; return W / W.sum(0, keepdims=True)

def nmf_kl_fixed(V, W, iters=60, seed=0):
    """Ativacoes H >= 0 com W fixo (KL, atualizacao multiplicativa)."""
    H = np.random.default_rng(seed).uniform(.1, 1, (W.shape[1], V.shape[1])).astype(np.float32) * V.mean(); ws = W.sum(0)[:, None] + 1e-9
    for _ in range(iters + 1): H *= (W.T @ (V / (W @ H + 1e-9))) / ws
    return H

def nmf_kl_partial(V, W0, nfree, mask, iters=60, seed=0):
    """KL-NMF: as primeiras colunas de W0 ficam FIXAS (bateria); as 'nfree' ultimas aprendem com a faixa (baixo), restritas pela mascara."""
    rng = np.random.default_rng(seed); W = W0.copy(); H = rng.uniform(.1, 1, (W.shape[1], V.shape[1])).astype(np.float32) * V.mean(); f = W.shape[1] - nfree
    for _ in range(iters):
        H *= (W.T @ (V / (W @ H + 1e-9))) / (W.sum(0)[:, None] + 1e-9)
        Wf = W[:, f:] * ((V / (W @ H + 1e-9)) @ H[f:].T) / (H[f:].sum(1)[None, :] + 1e-9) * mask[:, None]; W[:, f:] = Wf / (Wf.sum(0, keepdims=True) + 1e-9)
    H *= (W.T @ (V / (W @ H + 1e-9))) / (W.sum(0)[:, None] + 1e-9)
    return H

def _log_flux(B, g, lag):
    L = np.log1p(g * B / (np.percentile(B, 99.9) + 1e-9)); return np.maximum(L - np.vstack([np.repeat(L[:1], lag, 0), L[:-lag]]), 0).T

def nmf_front(x, sr, P, x_lr=None):
    """Parte comum do caminho nmf_flux: -> (edges, c, B, V, H). B = magnitude media por banda (quadros x bandas); V = fluxo log (bandas x quadros)."""
    S, fr = stft_mag(x, sr, P['n'], P['hop']); edges = band_edges(); B = to_bands(S, fr, edges); V = _log_flux(B, P['g'], P['lag'])
    c = np.sqrt(edges[:-1] * edges[1:])
    if x_lr is not None and P.get('side_hat', 0) > 0:        # hats/percussao costumam estar abertos no estereo: soma o fluxo do canal lateral nos agudos
        Ss, _ = stft_mag((x_lr[:, 0] - x_lr[:, 1]) * 0.5, sr, P['n'], P['hop']); Vs = _log_flux(to_bands(Ss, fr, edges), P['g'], P['lag'])
        hm = c >= P.get('side_lo', 3000)
        if Vs.shape == V.shape: V[hm] += P['side_hat'] * Vs[hm]
    W0 = nmf_priors(edges, P['click'], P['kw'], P['body'], P['tom']); nb = int(P.get('bass_comps', 0))
    if nb:                                  # componentes livres p/ o baixo (ataques de nota sem clique): serie harmonica inicial, suporte < bass_hi
        lc = np.log2(c); m = (c < P.get('bass_hi', 1000)).astype(np.float32)
        Wb = [sum(np.exp(-0.5 * ((lc - np.log2(f0 * h)) / 0.15) ** 2) / h for h in range(1, 7)) * m + 1e-4 for f0 in np.geomspace(41, 110, nb)]
        Wb = np.stack(Wb, 1).astype(np.float32); W0 = np.hstack([W0, Wb / Wb.sum(0, keepdims=True)]); H = nmf_kl_partial(V, W0, nb, m, P['iters'])
    else: H = nmf_kl_fixed(V, W0, P['iters'])
    return edges, c, B, V, H

def kick_feats(B, V, edges, pk, fps, t=None, bass_notes=None, beats=None):
    """D2: atributos por candidato de kick (indices de quadro pk). dec = energia 30-110 Hz media em [+60,+150] ms apos o pico / pico (kick decai,
    nota de baixo sustenta); clk = fluxo >= 1 kHz na vizinhanca / mediana local (+-0,5 s) (clique de banda larga); bass_dt/bass_len = distancia
    ao inicio de nota do baixo mais proximo e duracao dela (notes.transcribe_bass); grid = distancia a meia-batida mais proxima (fracao da batida)."""
    c = np.sqrt(edges[:-1] * edges[1:]); core = (edges[:-1] >= NMF_CORE['kick'][0]) & (edges[1:] <= NMF_CORE['kick'][1])
    eb = (B[:, core] ** 2).sum(1); n = len(eb); hb = V[c >= 1000].sum(0); hmed = local_thresh(hb, fps, 0.0) + 1e-9
    i60, i150, w = int(round(.06 * fps)), int(round(.15 * fps)), int(round(.04 * fps))
    F = {k: np.zeros(len(pk)) for k in ('dec', 'clk', 'bass_dt', 'bass_len', 'grid')}
    bt0 = np.array([b[0] for b in bass_notes]) if bass_notes else np.zeros(0); bl = np.array([b[1] - b[0] for b in bass_notes]) if bass_notes else np.zeros(0)
    bts = np.asarray(beats if beats is not None else [], float)
    for j, k in enumerate(pk):
        e = k + int(np.argmax(eb[k:min(n, k + w + 1)])); pe = eb[e] + 1e-12
        F['dec'][j] = eb[min(n - 1, e + i60):min(n, e + i150 + 1)].mean() / pe if e + i60 < n else 0.0
        F['clk'][j] = (hb[max(0, k - 2):k + 3] / hmed[max(0, k - 2):k + 3]).max()
        if t is not None and len(bt0):
            i = int(np.argmin(np.abs(bt0 - t[j]))); F['bass_dt'][j] = t[j] - bt0[i]; F['bass_len'][j] = bl[i]
        else: F['bass_dt'][j] = 9.0
        if t is not None and len(bts) > 1:
            i = int(np.clip(np.searchsorted(bts, t[j]) - 1, 0, len(bts) - 2)); T = bts[i + 1] - bts[i]; ph = (t[j] - bts[i]) / T * 2
            F['grid'][j] = abs(ph - round(ph)) / 2
        else: F['grid'][j] = 0.0
    return F

def kick_precision(pk, a, B, V, edges, c, fps, q):
    """QUAL1b (precisao do kick na mix; opcoes do kick, todas desligadas por padrao):
    rise_db: subida da energia 40-120 Hz (minimo dos 60 ms anteriores -> maximo ate +130 ms) >= dB (kick sobe; nota de baixo ligada/vazamento nao);
    click_bonus [cb, cz]: escore = ativacao * (1 + cb * min(z_clique, cz) / cz), z_clique = fluxo 2-5 kHz em +-25 ms acima da mediana local, em MADs
      (BONUS de escore, nao portao: o portao de clique foi NEGATIVO no D2);
    ns [W, R]: supressao por vizinho mais forte: sai o candidato que tem outro a < W s com escore >= R x o seu (simultaneo, apos rise_db)."""
    keep = np.ones(len(pk), bool); s = a[pk].copy()
    if q.get('rise_db'):
        eb = (B[:, (edges[:-1] >= 40) & (edges[1:] <= 120)] ** 2).sum(1) + 1e-12; i60, i130 = int(round(.06 * fps)), int(round(.13 * fps))
        rise = np.array([10 * np.log10(eb[k:k + i130 + 1].max() / eb[max(0, k - i60):k + 1].min()) for k in pk]); keep &= rise >= q['rise_db']
    if q.get('click_bonus'):
        cb, cz = q['click_bonus']; dh = V[(c >= 2000) & (c < 5000)].sum(0); med = local_thresh(dh, fps, 0.0); sd = (local_thresh(dh, fps, 1.0) - med) + 1e-9
        w = int(round(.025 * fps)); z = np.array([((dh[max(0, k - w):k + w + 1] - med[max(0, k - w):k + w + 1]) / sd[max(0, k - w):k + w + 1]).max() for k in pk])
        s = s * (1 + cb * np.clip(z, 0, cz) / cz)
    if q.get('ns'):
        W, R = q['ns']; idx = np.where(keep)[0]; tt = pk[idx] / fps; ss = s[idx]; drop = np.zeros(len(idx), bool)
        for j in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[j] - W), np.searchsorted(tt, tt[j] + W); nb = np.r_[lo:j, j + 1:hi]
            if len(nb) and (ss[nb] >= R * ss[j]).any(): drop[j] = True
        keep[idx[drop]] = False
    return pk[keep]

def kick_lr(x, sr, P, q, edges, c, B, V, H, h, top, cv, ref, fps):
    """KICK3 (kick na mix por escore logistico; opcao q['lr'], desligada por padrao): pool frouxo de candidatos (limiar local k_pool, piso f_pool, SEM portao de banda) ->
    atributos por candidato (act, gv, clk, rise, rel, dcen, cvar, grid, dec, sn; ver test_drums_kick3_lr.py) -> p = sigmoide(w . feats + bias) -> p >= th ->
    supressao por vizinho mais forte (ns [W, R]) usando p. dcen = queda de altura (centroide log-freq 30-160 Hz) entre 0..+20 ms e +50..+100 ms: kick varre para baixo,
    nota de baixo mantem a altura; rel = pico do sub 40-120 Hz acima da mediana local (+-2 s), em dB. Pesos treinados SO no ajuste (Sweet, Candy, Love Missile)."""
    from .tempo import track
    L = q['lr']; thr = np.maximum(local_thresh(h, fps, L.get('k_pool', 1.0)), L.get('f_pool', 0.06) * top); pk = pick_peaks(h, thr, fps, q['gap'])
    if not len(pk): return pk
    n = B.shape[0]; t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0; Fk = kick_feats(B, V, edges, pk, fps, t, None, track(x, sr)['beats'])
    dh = V[(c >= 2000) & (c < 5000)].sum(0); med = local_thresh(dh, fps, 0.0); sd = (local_thresh(dh, fps, 1.0) - med) + 1e-9; w25 = int(round(.025 * fps))
    clk = np.array([((dh[max(0, k - w25):k + w25 + 1] - med[max(0, k - w25):k + w25 + 1]) / sd[max(0, k - w25):k + w25 + 1]).max() for k in pk])
    eb = (B[:, (edges[:-1] >= 40) & (edges[1:] <= 120)] ** 2).sum(1) + 1e-12; i60, i130, w2 = int(round(.06 * fps)), int(round(.13 * fps)), int(2 * fps)
    ebdb = 10 * np.log10(eb); rise = np.array([10 * np.log10(eb[k:k + i130 + 1].max() / eb[max(0, k - i60):k + 1].min()) for k in pk])
    lm = np.array([np.median(ebdb[max(0, k - w2):k + w2]) for k in pk]); pkdb = np.array([ebdb[k:k + i130 + 1].max() for k in pk])
    sb = (edges[:-1] >= 30) & (edges[1:] <= 160); lf = np.log2(c[sb]); Bs = B[:, sb] ** 2; ii = lambda o: (o + 4) // 2
    cen = np.zeros((len(pk), 21)); en = np.zeros((len(pk), 21))
    for j, k in enumerate(pk):
        idx = [min(n - 1, max(0, k + o)) for o in range(-4, 37, 2)]; cen[j] = (Bs[idx] * lf).sum(1) / (Bs[idx].sum(1) + 1e-12); en[j] = 10 * np.log10(Bs[idx].sum(1) + 1e-12)
    hs = H[1]; ts = np.percentile(hs, 99.5) + 1e-9
    d = dict(act=np.clip(h[pk] / top, 0, 2), gv=np.clip(np.array([cv[max(0, k - 2):k + 3].max() / ref for k in pk]), 0, 2), clk=np.clip(clk, 0, 20) / 10, rise=np.clip(rise, 0, 40) / 20,
             rel=np.clip(pkdb - lm, -10, 30) / 15, dcen=np.clip(cen[:, ii(0):ii(4) + 1].mean(1) - cen[:, ii(10):ii(20) + 1].mean(1), -0.5, 1.5),
             cvar=np.clip(cen[:, ii(6):ii(24) + 1].std(1), 0, 0.6) * 3, grid=Fk['grid'] * 4, dec=np.clip(Fk['dec'], 0, 1.5), sn=np.clip(np.array([hs[max(0, k - 3):k + 4].max() / ts for k in pk]), 0, 1.5),
             dec20=np.clip(en[:, ii(0):ii(2) + 1].max(1) - en[:, ii(20)], -20, 30) / 15, dec36=np.clip(en[:, ii(0):ii(2) + 1].max(1) - en[:, ii(36)], -20, 30) / 15, c0=cen[:, ii(0)] - 6.5)
    d['gridc'] = np.clip(d['grid'], 0, 0.3); d['act2'] = d['act'] ** 2; d['dcenXact'] = d['dcen'] * d['act']
    if L.get('lr2'):    # KICK4: atributos extras (so modelo B)
        d['risec'] = np.minimum(d['rise'], 0.6); d['relc'] = np.minimum(d['rel'], 1.0); d['jump'] = np.clip(en[:, ii(0):ii(8) + 1].max(1) - en[:, ii(-4)], -5, 25) / 10
        d['jump2'] = np.clip(en[:, ii(0):ii(4) + 1].max(1) - en[:, ii(-4):ii(-2) + 1].mean(1), -5, 25) / 10
    wv = np.asarray(L['w'], float); z = np.stack([d[k] for k in L['feats']], 1) @ wv[:-1] + wv[-1]; p = 1 / (1 + np.exp(-z)); keep = p >= L['th']
    if L.get('lr2'):     # KICK4 (modo OU, padrao ausente = tuned8 bit a bit): modelo B (feats/w/th proprios, treinado com 808) aceita tambem o que A rejeita; escore p = pA onde A aceita, senao pB
        L2_ = L['lr2']; w2v = np.asarray(L2_['w'], float); pB = 1 / (1 + np.exp(-(np.stack([d[k] for k in L2_['feats']], 1) @ w2v[:-1] + w2v[-1])))
        keep = keep | (pB >= L2_['th']); p = np.where(p >= L['th'], p, pB)
    idx = np.where(keep)[0]
    if L.get('ns') and len(idx):
        W, Rr = L['ns']; tt, ss = t[idx], p[idx]; drop = np.zeros(len(idx), bool)
        for k in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
            if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
        keep[idx[drop]] = False
    return pk[keep]

def snare_feats(x, sr, P, q, edges, c, B, V, H, h, top, fps, L):
    """SNARE1 (atributos fisicos da caixa na mix, por candidato do pool frouxo de H[1]). body = subida da energia 150-300 Hz (dB, min dos 60 ms antes -> max ate +80 ms);
    bodyabs = pico 150-300 Hz acima da mediana local (+-2 s); tilt = dB(1,5-5 kHz) - dB(8-16 kHz) no pico (hat tem tilt negativo); nb = fracao das bandas de 1/4 de oitava em 1-8 kHz que
    sobem >= 6 dB (ruido de banda larga); sus = energia 1,5-8 kHz a +200 ms menos o pico (dB); kk/hh = ativacao NMF de kick/hat junto; gridc = distancia a meia-batida (teto 0,3)."""
    from .tempo import track
    thr = np.maximum(local_thresh(h, fps, L.get('k_pool', 1.0)), L.get('f_pool', 0.06) * top); pk = pick_peaks(h, thr, fps, q['gap'])
    if not len(pk): return pk, {}
    n = B.shape[0]; t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0; Fk = kick_feats(B, V, edges, pk, fps, t, None, track(x, sr)['beats'])
    E = lambda lo, hi: 10 * np.log10((B[:, (edges[:-1] >= lo) & (edges[1:] <= hi)] ** 2).sum(1) + 1e-12)
    eb, em, e1, e2 = E(150, 300), E(1500, 8000), E(1500, 5000), E(8000, 16000)
    i60, i80, i200, w2 = int(round(.06 * fps)), int(round(.08 * fps)), int(round(.2 * fps)), int(2 * fps); i5 = 5
    bb = [E(a, b) for a, b in zip(edges[:-1], edges[1:]) if a >= 1000 and b <= 8000]
    cv = V[(edges[:-1] >= NMF_CORE['snare'][0]) & (edges[1:] <= NMF_CORE['snare'][1])].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
    kx, kt = H[0], np.percentile(H[0], 99.5) + 1e-9; hx, ht = H[2], np.percentile(H[2], 99.5) + 1e-9
    body = np.array([eb[k:k + i80 + 1].max() - eb[max(0, k - i60):k + 1].min() for k in pk]); babs = np.array([eb[k:k + i80 + 1].max() - np.median(eb[max(0, k - w2):k + w2]) for k in pk])
    d = dict(act=np.clip(h[pk] / top, 0, 2), gv=np.clip(np.array([cv[max(0, k - 2):k + 3].max() / ref for k in pk]), 0, 2), body=np.clip(body, 0, 60) / 30, babs=np.clip(babs, -10, 60) / 30,
             tilt=np.clip(np.array([e1[k:k + i5].max() - e2[k:k + i5].max() for k in pk]), -20, 40) / 20, sus=np.clip(np.array([em[min(n - 1, k + i200)] - em[k:k + i5].max() for k in pk]), -40, 10) / 20,
             nb=np.array([np.mean([b[k:k + i5].max() - b[max(0, k - i60):k + 1].min() >= 6 for b in bb]) for k in pk]), kk=np.clip(np.array([kx[max(0, k - 3):k + 4].max() / kt for k in pk]), 0, 1.5),
             hh=np.clip(np.array([hx[max(0, k - 3):k + 4].max() / ht for k in pk]), 0, 1.5), gridc=np.clip(Fk['grid'] * 4, 0, 0.3))
    d['bodyXact'] = d['body'] * d['act']; return pk, d

def snare_lr(x, sr, P, q, edges, c, B, V, H, h, top, fps):
    """SNARE1 (caixa na mix por escore logistico; opcao q['lr'], desligada por padrao = tuned9 bit a bit): pool frouxo -> atributos (snare_feats) -> p = sigmoide(w.feats + bias) >= th -> supressao por vizinho mais forte (ns [W, R]) com p."""
    L = q['lr']; pk, d = snare_feats(x, sr, P, q, edges, c, B, V, H, h, top, fps, L)
    if not len(pk): return pk
    wv = np.asarray(L['w'], float); p = 1 / (1 + np.exp(-(np.stack([d[k] for k in L['feats']], 1) @ wv[:-1] + wv[-1]))); keep = p >= L['th']; idx = np.where(keep)[0]
    t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0
    if L.get('ns') and len(idx):
        W, Rr = L['ns']; tt, ss = t[idx], p[idx]; drop = np.zeros(len(idx), bool)
        for k in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W); nb = np.r_[lo:k, k + 1:hi]
            if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
        keep[idx[drop]] = False
    return pk[keep]

def detect_drums_nmf(x, sr, P, x_lr=None, return_curves=False):
    edges, c, B, V, H = nmf_front(x, sr, P, x_lr)
    fps = sr / P['hop']; out = {}; cur = {}
    if P.get('click_gate'):
        hi = (c >= 2000) & (c < 8000); dh = V[hi].sum(0); dh = dh / (np.percentile(dh, 99.5) + 1e-9)
    for i, cl in enumerate(CLASSES):
        h = H[i]; top = np.percentile(h, 99.5) + 1e-9; cur[cl] = h; q = P[cl]
        if cl == 'kick' and q.get('lr'):     # KICK3: caminho por escore logistico (substitui portao/limiar/vetos/precisao do kick)
            cv = V[(edges[:-1] >= NMF_CORE['kick'][0]) & (edges[1:] <= NMF_CORE['kick'][1])].sum(0); pk = kick_lr(x, sr, P, q, edges, c, B, V, H, h, top, cv, np.percentile(cv, 99.5) + 1e-9, fps)
            t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0; out[cl] = [(float(a), float(min(1.0, h[k] / top))) for a, k in zip(t, pk)]; continue
        if cl == 'snare' and q.get('lr'):     # SNARE1: caminho por escore logistico (substitui limiar/portao/decay/mid_ratio da caixa)
            pk = snare_lr(x, sr, P, q, edges, c, B, V, H, h, top, fps)
            t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0; out[cl] = [(float(a), float(min(1.0, h[k] / top))) for a, k in zip(t, pk)]; continue
        thr = np.maximum(local_thresh(h, fps, q['k']), q['floor'] * top); pk = pick_peaks(h, thr, fps, q['gap'])
        if q.get('gate'):          # portao de banda nucleo: ataque observado na banda propria da classe
            cv = V[(edges[:-1] >= NMF_CORE[cl][0]) & (edges[1:] <= NMF_CORE[cl][1])].sum(0); ref = np.percentile(cv, 99.5) + 1e-9
            pk = np.array([k for k in pk if cv[max(0, k - 2):k + 3].max() >= q['gate'] * ref], int)
        if q.get('decay'):         # portao de decaimento: energia da banda nucleo a +ms / pico <= razao (sibilantes/sustentados ficam fora)
            ms, rmax = q['decay']; d = int(round(ms / 1000 * fps)); eb = B[:, (edges[:-1] >= NMF_CORE[cl][0]) & (edges[1:] <= NMF_CORE[cl][1])].sum(1)
            pk = np.array([k for k in pk if eb[min(len(eb) - 1, k + d)] <= rmax * eb[k:k + 5].max()], int)
        if cl == 'snare' and q.get('mid_ratio'):   # snare x prato: fluxo 1,5-6 kHz / fluxo 6-16 kHz (cada um normalizado pela faixa) >= razao
            def _nb(lo, hi): v = V[(edges[:-1] >= lo) & (edges[1:] <= hi)].sum(0); return v / (np.percentile(v, 99.5) + 1e-9)
            vm, vh = _nb(*NMF_CORE['snare']), _nb(*NMF_CORE['hat'])
            pk = np.array([k for k in pk if vm[max(0, k - 2):k + 3].max() >= q['mid_ratio'] * vh[max(0, k - 2):k + 3].max()], int)
        if cl == 'kick' and P.get('click_gate'):
            pk = np.array([k for k in pk if dh[max(0, k - 2):k + 3].max() >= P['click_gate']], int)
        if cl == 'kick' and len(pk) and (q.get('dec_veto') or q.get('grid_prior')):   # D2: kick x nota de baixo (so candidatos FRACOS sao vetados)
            tk = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0; bts = None
            if q.get('grid_prior'):
                from .tempo import track; bts = track(x, sr)['beats']
            Fk = kick_feats(B, V, edges, pk, fps, tk, None, bts); ak = h[pk] / top; keep = np.ones(len(pk), bool)
            if q.get('dec_veto'):      # [D, a]: energia 30-110 Hz em +60..150 ms >= D x pico (sustenta = baixo) e ativacao < a -> fora
                keep &= ~((Fk['dec'] >= q['dec_veto'][0]) & (ak < q['dec_veto'][1]))
            if q.get('grid_prior'):    # [g, a]: fora da meia-batida (> g da batida) so fica com ativacao >= a (desempate, nao filtro duro)
                keep &= (Fk['grid'] <= q['grid_prior'][0]) | (ak >= q['grid_prior'][1])
            pk = pk[keep]
        if cl == 'kick' and len(pk) and (q.get('rise_db') or q.get('ns')):
            pk = kick_precision(pk, h / top, B, V, edges, c, fps, q)
        t = (pk * P['hop'] + P['n'] / 2) / sr - q['lat_ms'] / 1000.0
        out[cl] = [(float(a), float(min(1.0, h[k] / top))) for a, k in zip(t, pk)]
    return (out, cur) if return_curves else out

def detect_drums(x, sr, params=None, return_curves=False, x_lr=None):
    """API estavel. x: mono (n,). x_lr: estereo opcional (n, 2), usado so pelo caminho 'nmf_flux'. params sem 'method' = detector antigo (tuned4)."""
    P = params or DEFAULT
    if P.get('method') == 'nmf_flux': return detect_drums_nmf(x, sr, P, x_lr, return_curves)
    cur = curves(x, sr, P); out = peaks_from_curves(cur, sr, P)
    return (out, cur) if return_curves else out
