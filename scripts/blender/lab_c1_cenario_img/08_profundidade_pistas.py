# C3 / 08 — PROFUNDIDADE POR PISTAS (sem IA) + RELEVO (passa-alta). EXPERIMENT 2026-12-06.
# Estrutura (perto/longe) por pistas classicas de imagem unica, somadas e "coladas" nas bordas da foto:
#   1. caixa/tunel pelo PONTO DE FUGA automatico (05.vanishing_point): longe do ponto de fuga = perto da camera.
#      Cena aberta (muito ceu, 05.sky_mask): sem teto, paredes bem mais longe, chao vale.
#   2. neblina (dark channel): regiao lavada/clara-sem-cor = longe.
#   3. nitidez (energia do laplaciano): em foco = um pouco mais perto (pista fraca).
#   4. ceu = infinito (disparidade 0).
#   -> soma ponderada, filtro GUIADO pela luminancia (as bordas da profundidade seguem as bordas da foto), normaliza.
# Relevo (detalhe fino): passa-alta da luminancia, normalizado em [0,1] (0,5 = plano). Vai para o deslocamento fino do
# Foto3D (entrada Relevo) e para o Bump do material (a luz dos nossos elementos "pega" na textura da foto).
# Saidas em disparidade [0,1], 1 = perto, linha 0 = BAIXO (convencao do C1).
import os, sys, importlib.util, numpy as np
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env  # noqa: E402,F401
from scipy import ndimage as ndi  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
_sp = importlib.util.spec_from_file_location('ext05', os.path.join(HERE, '05_extrusor.py')); F05 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F05)

X = dict(work_w=640, w_box=0.6, w_haze=0.25, w_sharp=0.15, open_wall_div=4.0, haze_win=15, sharp_sigma=12.0,
         gf_r=10, gf_eps=0.004, sky_min_lum=0.3, sky_rel_lum=1.3, pct_lo=2, pct_hi=98, hp_sigma=5.0, hp_pct=99)
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _norm(a, lo=None, hi=None):
    lo = np.percentile(a, X['pct_lo']) if lo is None else lo; hi = np.percentile(a, X['pct_hi']) if hi is None else hi
    return np.clip((a - lo) / (hi - lo + 1e-9), 0, 1)


def guided(I, p, r, eps):
    """Filtro guiado (He et al.) com guia cinza: p suavizado, mas com as bordas de I."""
    box = lambda a: ndi.uniform_filter(a, 2 * r + 1, mode='reflect')
    mI, mp = box(I), box(p); a = (box(I * p) - mI * mp) / (box(I * I) - mI * mI + eps); b = mp - a * mI
    return box(a) * I + box(b)


def depth_cues(path):
    """Devolve (disparidade HxW, relevo HxW, diagnostico)."""
    rgb = F05.load_small(path, X['work_w']).astype(np.float32); H, W = rgb.shape[:2]; lum = rgb @ LUM
    (vx, vy), conf = F05.vanishing_point(lum)
    if conf < F05.X['vp_min_conf']: vx, vy = 0.5 * W, 0.5 * H   # sem ponto de fuga confiavel: centro
    sky = F05.sky_mask(rgb, lum, vy)
    if sky.any() and lum[sky].mean() < max(X['sky_min_lum'], X['sky_rel_lum'] * float(np.median(lum))): sky[:] = False   # teto escuro de caverna/sala nao e ceu
    open_frac = float(sky.mean()); aberto = open_frac > F05.X['sky_open']
    Xn = (np.arange(W)[None, :] + 0.5 - vx) / (W / 2); Yn = (np.arange(H)[:, None] + 0.5 - vy) / (W / 2); asp = W / H
    wall = np.abs(Xn) / asp * np.ones_like(Yn)
    if aberto:   # chao vale, sem teto, paredes longe
        n_box = np.maximum(np.where(Yn < 0, -Yn, 0), wall / X['open_wall_div'])
    else:        # tunel/caixa
        n_box = np.maximum(wall, np.abs(Yn) * np.ones_like(Xn))
    n_box = n_box / (n_box.max() + 1e-9)
    dc = ndi.minimum_filter(rgb.min(-1), X['haze_win']); haze = _norm(dc)   # 1 = lavado = longe
    sharp = _norm(ndi.gaussian_filter(np.abs(ndi.laplace(ndi.gaussian_filter(lum, 1.0))), X['sharp_sigma']))
    n = X['w_box'] * n_box + X['w_haze'] * (1 - haze) + X['w_sharp'] * sharp
    n[sky] = 0.0
    d = _norm(guided(lum, n, X['gf_r'], X['gf_eps'])); d[sky] = 0.0
    hp = lum - ndi.gaussian_filter(lum, X['hp_sigma']); s = np.percentile(np.abs(hp), X['hp_pct']) + 1e-9
    rel = np.clip(0.5 + 0.5 * hp / s, 0, 1)
    return d.astype(np.float32), rel.astype(np.float32), dict(vp=(round(vx / W, 3), round(vy / H, 3)), conf=round(conf, 3), ceu=round(open_frac, 3), aberto=aberto)
