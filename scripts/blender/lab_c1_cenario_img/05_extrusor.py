# C2 / 05 — EXTRUSOR PROCEDURAL DE PROFUNDIDADE (qualquer imagem, sem IA). EXPERIMENT 2026-12-05.
# Ideia (classica "tour into the picture" + "photo pop-up"): toda foto e modelada como uma CAIXA vista de dentro a partir do
# PONTO DE FUGA (chao, teto, paredes) + CEU no infinito + OBJETOS em pe sobre o chao destacados em camadas na profundidade
# do ponto em que tocam o chao. Isso cria OCLUSAO (camadas na frente de camadas): os elementos 3D podem ficar DENTRO da foto.
#   1. ponto de fuga automatico: votacao das retas da imagem (gradiente), ignorando retas quase verticais/horizontais.
#   2. ceu: regiao lisa e clara/azulada ligada a borda de cima e acima do horizonte -> FAR.
#   3. caixa: z = min(f*h_chao/(vy-y), f*h_teto/(y-vy), f*w/|x-vx|); cena aberta (muito ceu) -> sem teto, paredes longe.
#   4. objetos: superpixels (k-means cor+posicao); segmento sobre o chao e "em pe" (alto ou passando do horizonte) vira
#      cartao frontal na profundidade de contato com o chao.
#   5. micro-relevo: passa-alta da luminancia (pequeno), so para textura.
# Coordenadas: linha 0 = BAIXO (como Image.pixels). Saida: z (unidades: altura da camera = 1) e um dicionario de diagnostico.
import sys, numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env  # noqa: E402  (scipy do laboratorio)
from scipy import ndimage as ndi  # noqa: E402

X = dict(work_w=480, f_n=35.0 / 18.0,        # largura de analise; focal normalizada (lente 35 mm / meio sensor 18 mm)
         vp_edges=0.92, vp_max_pts=6000, vp_tol=0.0015, vp_excl_deg=8.0,
         sky_smooth_pct=55, sky_bright_pct=65, sky_open=0.12, sky_sim=0.35, sky_val=0.45, sky_loose_pct=85, sky_min=0.004, vp_min_conf=0.07,
         h_floor=1.0, h_ceil=1.2, wall_mult=1.0, open_wall_mult=4.0, far_mult=60.0,
         k_seg=110, seg_xy=0.9, seg_iter=7, stand_hw=0.8, micro=0.015)


def load_small(path, work_w=None):
    import bpy
    work_w = work_w or X['work_w']; img = bpy.data.images.load(path, check_existing=False); W, H = img.size
    w, h = work_w, max(8, int(round(work_w * H / W))); img.scale(w, h)
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[..., :3]


def vanishing_point(lum):
    H, W = lum.shape; g = ndi.gaussian_filter(lum, 1.5); gy, gx = np.gradient(g); mag = np.hypot(gx, gy)
    thr = np.percentile(mag, X['vp_edges'] * 100); ys, xs = np.nonzero(mag > thr)
    if len(xs) > X['vp_max_pts']:
        sel = np.random.default_rng(0).choice(len(xs), X['vp_max_pts'], replace=False); ys, xs = ys[sel], xs[sel]
    m = mag[ys, xs]; tx, ty = -gy[ys, xs] / (m + 1e-9), gx[ys, xs] / (m + 1e-9)   # direcao da reta (perpendicular ao gradiente)
    s = np.sin(np.radians(X['vp_excl_deg'])); ok = (np.abs(tx) > s) & (np.abs(ty) > s); xs, ys, tx, ty, m = xs[ok], ys[ok], tx[ok], ty[ok], m[ok]
    cx = np.linspace(0.05, 0.95, 28) * W; cy = np.linspace(0.12, 0.88, 20) * H; best, vp = -1, (0.5 * W, 0.5 * H)
    for yv in cy:
        vx = cx[:, None] - xs[None, :]; vy = yv - ys[None, :]; n = np.hypot(vx, vy) + 1e-9
        cosd = np.abs(vx * tx[None, :] + vy * ty[None, :]) / n
        sc = (m[None, :] * np.exp(-(1 - cosd) / X['vp_tol']) * (n > 0.05 * W)).sum(1); i = int(sc.argmax())
        if sc[i] > best: best, vp = sc[i], (cx[i], yv)
    return vp, float(best / (m.sum() + 1e-9))


def sky_mask(rgb, lum, vy):
    H, W = lum.shape; g = ndi.gaussian_filter(lum, 2.0); mag = ndi.gaussian_filter(np.hypot(*np.gradient(g)), 1.5)
    smooth = mag < np.percentile(mag, X['sky_smooth_pct']); r, gg, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    bright = lum > np.percentile(lum, X["sky_bright_pct"]); blue = (b > r * 1.15) & (b >= gg) & (rgb.max(-1) > X["sky_val"])   # ceu azul pode ser mais escuro que areia/chao
    ct = np.median(rgb[-max(2, H // 25):].reshape(-1, 3), 0); top_ok = (ct @ np.array([0.2126, 0.7152, 0.0722]) > np.percentile(lum, 50)) or (ct[2] > ct[0] * 1.15)
    loose = mag < np.percentile(mag, X["sky_loose_pct"])   # nuvens tem textura: criterio de lisura mais frouxo para a cor do topo
    similar = ((np.abs(rgb - ct).sum(-1) < X["sky_sim"]) & loose) if top_ok else np.zeros_like(smooth)   # cor da faixa de cima (por-do-sol, nublado)
    rows = np.arange(H)[:, None].repeat(W, 1); cand = (smooth & (bright | blue)) | similar; cand &= rows > vy - 0.03 * H; cand = cand & (rows > vy - 0.03 * H)
    cand = ndi.binary_closing(ndi.binary_opening(cand, iterations=1), iterations=5); lab, n = ndi.label(cand)
    top = {t for t in set(np.unique(lab[-max(4, H // 20):, :])) - {0} if (lab == t).mean() > X["sky_min"]}; sky = np.isin(lab, list(top)) if top else np.zeros_like(cand)
    return (ndi.binary_fill_holes(sky) & (rows > vy - 0.03 * H)) if sky.any() else sky


def box_depth(H, W, vp, sky, open_frac):
    f = X['f_n']; xs = (np.arange(W) + 0.5 - vp[0]) / (W / 2); ys = (np.arange(H) + 0.5 - vp[1]) / (W / 2)
    Xn, Yn = np.meshgrid(xs, ys); inf = 1e9; wall = (W / H) * (X['open_wall_mult'] if open_frac > X['sky_open'] else X['wall_mult'])
    zf = np.where(Yn < -1e-4, f * X['h_floor'] / np.maximum(-Yn, 1e-4), inf)
    zc = np.where(Yn > 1e-4, f * X['h_ceil'] / np.maximum(Yn, 1e-4), inf) if open_frac <= X['sky_open'] else np.full_like(Xn, inf)
    zw = f * wall * (H / W) / np.maximum(np.abs(Xn), 1e-4)
    Z = np.stack([zf, zc, zw]); side = Z.argmin(0); z = Z.min(0)
    near = float(np.percentile(z, 1)); far = near * X['far_mult']; z = np.minimum(z, far); z[sky] = far; side[sky] = 3
    return z, side, near, far


def superpixels(rgb, k=None):
    H, W = rgb.shape[:2]; k = k or X['k_seg']; yy, xx = np.mgrid[0:H, 0:W]; s = X['seg_xy'] / max(H, W)
    F = np.concatenate([rgb.reshape(-1, 3) * 2.0, np.stack([xx.ravel() * s, yy.ravel() * s], 1) * 2.0], 1).astype(np.float32)
    gk = int(np.ceil(np.sqrt(k * W / H))); gr = int(np.ceil(k / gk))
    cxs = ((np.arange(gk) + 0.5) * W / gk).astype(int); cys = ((np.arange(gr) + 0.5) * H / gr).astype(int)
    C = np.array([F[cy * W + cx] for cy in cys for cx in cxs], np.float32)
    for _ in range(X['seg_iter']):
        d = (F ** 2).sum(1)[:, None] - 2 * F @ C.T + (C ** 2).sum(1)[None, :]; lab = d.argmin(1)
        for j in range(len(C)):
            m = lab == j
            if m.any(): C[j] = F[m].mean(0)
    return lab.reshape(H, W)


def extrude(path):
    rgb = load_small(path); lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32); H, W = lum.shape
    vp, vconf = vanishing_point(lum)
    if vconf < X["vp_min_conf"]: vp = (0.5 * W, 0.5 * H)   # retas fracas (textura organica): centro; o horizonte do ceu corrige a altura
    sky = sky_mask(rgb, lum, vp[1]); open_frac = float(sky.mean())
    if open_frac > X['sky_open'] and sky.any():   # cena aberta: horizonte = base do ceu (mediana por coluna)
        rows = np.where(sky, np.arange(H)[:, None], H).min(0); hz = float(np.median(rows[rows < H])) if (rows < H).any() else vp[1]
        vp = (vp[0], min(vp[1], hz))
    z, side, near, far = box_depth(H, W, vp, sky, open_frac)
    seg = superpixels(rgb); zf_row = X['f_n'] * X['h_floor'] / np.maximum((vp[1] - (np.arange(H) + 0.5)) / (W / 2), 1e-4); n_pop = 0
    for j in np.unique(seg):
        m = seg == j
        if (side[m] == 0).mean() < 0.5 or sky[m].mean() > 0.5: continue
        ys, xs = np.nonzero(m); h = ys.max() - ys.min() + 1; w = xs.max() - xs.min() + 1
        if h / max(w, 1) > X['stand_hw'] or ys.max() > vp[1]:
            yc = int(np.percentile(ys, 3)); zc = float(min(zf_row[yc], far)) if yc < vp[1] else far
            z[m & ~sky] = np.minimum(far, zc); n_pop += 1
    d = (1 / z - 1 / far) / (1 / near - 1 / far)
    hp = lum - ndi.gaussian_filter(lum, 3.0); d = np.clip(ndi.gaussian_filter(d, 0.8) + X['micro'] * hp / (np.abs(hp).max() + 1e-6), 0, 1)
    return d, dict(vp=(round(vp[0] / W, 3), round(vp[1] / H, 3)), vp_conf=round(vconf, 4), ceu=round(open_frac, 3), objetos=n_pop, near=round(near, 3), far=round(far, 2), shape=(H, W))


X.update(back_win=31, back_ratio=0.8, inpaint_sig=(1.5, 3, 6, 12, 24, 48), back_push=1.02)


def inpaint(rgb, known):
    """Preenche os pixels desconhecidos por convolucao normalizada multi-escala (cor do entorno, do fino ao grosso)."""
    out = rgb.copy(); todo = ~known; k = known.astype(np.float32)
    for s in X['inpaint_sig']:
        if not todo.any(): break
        wsum = ndi.gaussian_filter(k, s); fill = np.stack([ndi.gaussian_filter(rgb[..., c] * k, s) for c in range(3)], -1) / (wsum[..., None] + 1e-9)
        ok = todo & (wsum > 0.15); out[ok] = fill[ok]; todo &= ~ok
    out[todo] = rgb[known].mean(0) if known.any() else 0.5
    return out


def layers(path):
    """CAMADAS (imagem de profundidade em camadas): frente = profundidade do extrusor; fundo = profundidade 'afastada' (maximo
    local) com a foto SEM os objetos da frente (inpainting). A frente e cortada nas bordas; o fundo aparece so pelos buracos,
    entao a camera pode andar sem 'borrao' atras dos objetos. Devolve (disp_frente, disp_fundo, rgb_fundo, info)."""
    d, info = extrude(path); near, far = info['near'], info['far']
    z = 1.0 / (d * (1 / near - 1 / far) + 1 / far); zb = ndi.maximum_filter(z, size=X['back_win'])
    fg = z < zb * X['back_ratio']; fgd = ndi.binary_dilation(fg, iterations=3)
    zb = np.minimum(far, ndi.gaussian_filter(np.where(fgd, zb, z), 3.0) * X['back_push'])
    db = np.clip((1 / zb - 1 / far) / (1 / near - 1 / far), 0, 1)
    rgb = load_small(path); rb = inpaint(rgb, ~fgd)
    info.update(frente_pct=round(float(fg.mean()) * 100, 1)); return d, db, rb, info
