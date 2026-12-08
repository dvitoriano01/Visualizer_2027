# C6 / camadas — foto -> cenario em MULTIPLANO, sem modelo novo (so a profundidade que ja temos, Depth Anything V2 Small).
#   1. CHAO: um plano 3D de verdade (a disparidade de um plano e linear na imagem) -> nao entorta e recebe sombra certa.
#   2. CARTOES: so o que tem SALTO de profundidade no contorno vira camada rigida (nao deforma), com recorte nas bordas da foto.
#   3. FUNDO: o resto, suavizado, com o que ficava atras dos cartoes refeito por textura espelhada.
# Entradas e saidas com a linha 0 = BAIXO (convencao do C1).
import numpy as np
from scipy import ndimage as ndi

X = dict(
    chao_v=0.45, chao_tol=0.022, chao_min=0.07, chao_base=0.5, ransac=400,          # chao: faixa de baixo, folga e area minima
    salto=0.11, janela=7,                                            # salto relativo de disparidade que conta como borda
    niveis=16, area=(0.004, 0.42), nota_min=0.58, borda_min=0.35,    # cartoes: tamanho e quanto do contorno e salto/apoio
    destaque=0.045, max_cartoes=9,                                   # quanto o cartao esta a frente do que o cerca
    guia_raio=0.006, guia_eps=6e-4,                                  # recorte guiado pelas bordas da foto
    fundo_sig=0.085, chao_sig=0.05, folga_fundo=0.035,                              # suavizacao do fundo (fracao da largura)
)
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _redim(a, h, w, ordem=1):
    z = (h / a.shape[0], w / a.shape[1]) + (1,) * (a.ndim - 2)
    return ndi.zoom(a, z, order=ordem, mode='nearest', grid_mode=True)


def chao(d):
    """RANSAC de um plano de disparidade d = a*u + b*v + c nas linhas de baixo (v = 0 em baixo, d cai ao subir)."""
    h, w = d.shape; rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:h, 0:w]; u, v = xx / w, yy / h
    base = v < X['chao_v']; bu, bv, bd = u[base][::7], v[base][::7], d[base][::7]
    melhor, n_melhor = None, 0
    A = np.stack([bu, bv, np.ones_like(bu)], 1)
    for _ in range(X['ransac']):
        i = rng.choice(len(bd), 3, replace=False)
        try:
            p = np.linalg.solve(A[i], bd[i])
        except np.linalg.LinAlgError:
            continue
        if p[1] > -0.25 or abs(p[0]) > 0.45 * -p[1]:          # chao: cai para cima, quase sem inclinacao lateral
            continue
        n = int((np.abs(A @ p - bd) < X['chao_tol']).sum())
        if n > n_melhor:
            melhor, n_melhor = p, n
    if melhor is None:
        return np.zeros_like(d, bool), np.zeros_like(d), None, np.zeros_like(d, bool)
    dentro = np.abs(A @ melhor - bd) < X['chao_tol']
    melhor = np.linalg.lstsq(A[dentro], bd[dentro], rcond=None)[0]
    plano = (melhor[0] * u + melhor[1] * v + melhor[2]).astype(np.float32)
    m = (np.abs(d - plano) < X['chao_tol'] * 1.4) & (plano > 0.04)
    m = ndi.binary_opening(m, iterations=2)
    rot, n = ndi.label(m)
    if n:
        areas = ndi.sum_labels(m, rot, range(1, n + 1))
        m = np.isin(rot, 1 + np.nonzero(areas > 0.01 * h * w)[0])
    if m.mean() < X['chao_min'] or m[:int(0.16 * h)].mean() < X['chao_base']:    # chao de verdade enche o pe do quadro
        return np.zeros_like(d, bool), np.zeros_like(d), None, m     # nao serve como plano, mas separa os objetos
    return m, plano, melhor, m


def cartoes(d, m_chao):
    """Regioes cujo contorno e salto de profundidade (ou apoio no chao) e que estao a frente do que as cerca."""
    h, w = d.shape
    hi, lo = ndi.maximum_filter(d, X['janela']), ndi.minimum_filter(d, X['janela'])
    borda = (hi - lo) / (hi + 0.05) > X['salto']
    borda = ndi.binary_dilation(borda, iterations=2)
    apoio = ndi.binary_dilation(m_chao, iterations=4)
    cands = []
    for t in np.linspace(np.percentile(d, 35), np.percentile(d, 96), X['niveis']):
        m = ndi.binary_opening((d > t) & ~m_chao, iterations=2)
        rot, n = ndi.label(m)
        for k, caixa in enumerate(ndi.find_objects(rot), 1):
            if caixa is None:
                continue
            sy, sx = (slice(max(s.start - 14, 0), s.stop + 14) for s in caixa)
            c = rot[sy, sx] == k
            area = c.sum() / (h * w)
            if not X['area'][0] <= area <= X['area'][1]:
                continue
            cont = c & ~ndi.binary_erosion(c, border_value=1)
            if cont.sum() < 25:
                continue
            e_borda = borda[sy, sx][cont]
            nota = float((e_borda | apoio[sy, sx][cont]).mean())
            anel = ndi.binary_dilation(c, iterations=10) & ~ndi.binary_dilation(c, iterations=3) & ~m_chao[sy, sx]
            if anel.sum() < 20:
                continue
            destaque = float(np.median(d[sy, sx][c]) - np.median(d[sy, sx][anel]))
            if nota >= X['nota_min'] and e_borda.mean() >= X['borda_min'] and destaque >= X['destaque']:
                cands.append((nota * destaque ** 0.5 * area ** 0.35, nota, destaque, sy, sx, c))
    usado = np.zeros((h, w), bool); saida = []
    for _, nota, destaque, sy, sx, c in sorted(cands, key=lambda z: -z[0]):
        if (usado[sy, sx] & c).sum() > 0.08 * c.sum():
            continue
        m = np.zeros((h, w), bool); m[sy, sx] = c
        usado |= ndi.binary_dilation(m, iterations=4)
        saida.append(dict(mascara=m, nota=nota, destaque=destaque, d=float(np.median(d[m]))))
        if len(saida) >= X['max_cartoes']:
            break
    return saida


def recorte(guia, p):
    """Filtro guiado: a borda grossa da profundidade gruda na borda real da foto."""
    r = max(3, int(X['guia_raio'] * guia.shape[1])) * 2 + 1
    f = lambda a: ndi.uniform_filter(a, r)
    mg, mp = f(guia), f(p)
    a = (f(guia * p) - mg * mp) / (f(guia * guia) - mg * mg + X['guia_eps'])
    q = f(a) * guia + f(mp - a * mg)
    t = np.clip((q - 0.35) / 0.3, 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def espelha(rgb, buraco, d):
    """Refaz o que fica atras dos cartoes: cada linha do buraco recebe a textura vizinha espelhada (o lado mais longe pesa mais)."""
    out = rgb.copy(); w = rgb.shape[1]
    dobra = lambda k, n: np.where(k % (2 * n) < n, k % (2 * n), 2 * n - 1 - k % (2 * n))
    for y in np.nonzero(buraco.any(1))[0]:
        m = np.concatenate(([False], buraco[y], [False]))
        ini = np.nonzero(~m[:-1] & m[1:])[0]; fim = np.nonzero(m[:-1] & ~m[1:])[0]
        for i, (a, b) in enumerate(zip(ini, fim)):
            xs = np.arange(a, b)
            ne = a - (fim[i - 1] if i else 0); nd = (ini[i + 1] if i + 1 < len(ini) else w) - b
            lados, pesos = [], []
            if ne > 0:
                lados.append(rgb[y, a - 1 - dobra(xs - a, ne)])
                pesos.append((b - xs) / (b - a + 1) * np.exp(-14 * d[y, max(a - 6, 0):a].mean()))
            if nd > 0:
                lados.append(rgb[y, b + dobra(b - 1 - xs, nd)])
                pesos.append((xs - a + 1) / (b - a + 1) * np.exp(-14 * d[y, b:b + 6].mean()))
            if lados:
                p = np.stack(pesos); p = p / np.maximum(p.sum(0, keepdims=True), 1e-9)
                out[y, a:b] = sum(l * q[:, None] for l, q in zip(lados, p))
    suave = ndi.gaussian_filter1d(out, 1.6, axis=0)
    out[buraco] = suave[buraco]
    return out


def monta(rgb_hi, d):
    """-> dict(fundo_d, fundo_cor, cartao_d, cartao_alfa, cartoes, chao)."""
    h, w = d.shape; H, W = rgb_hi.shape[:2]
    m_chao, plano, coef, apoio = chao(d)
    lista = cartoes(d, apoio)
    guia = rgb_hi @ LUM
    alfa = np.zeros((H, W), np.float32); cartao_d = np.zeros((h, w), np.float32); todos = np.zeros((h, w), bool)
    for c in sorted(lista, key=lambda z: z['d']):                    # do longe para o perto: o perto cobre
        a = recorte(guia, _redim(c['mascara'].astype(np.float32), H, W))
        alfa = np.maximum(alfa, a)
        larga = ndi.binary_dilation(c['mascara'], iterations=5)      # geometria passa da borda; quem recorta e o alfa
        cartao_d[larga] = c['d']; todos |= c['mascara']
    buraco = ndi.binary_dilation(todos, iterations=5)
    cheio = d.copy()
    if buraco.any() and not buraco.all():                            # atras do cartao: o vizinho visivel mais proximo
        _, (iy, ix) = ndi.distance_transform_edt(buraco, return_indices=True)
        cheio[buraco] = d[iy[buraco], ix[buraco]]
    fundo_d = ndi.gaussian_filter(cheio, X['fundo_sig'] * w)
    if coef is not None:                                             # o chao volta como plano exato
        peso = ndi.gaussian_filter(ndi.binary_dilation(m_chao, iterations=4).astype(np.float32), X['chao_sig'] * w)
        fundo_d = fundo_d * (1 - peso) + np.clip(plano, 0, 1) * peso
    if lista:                                                        # o fundo fica sempre atras do cartao, sem degrau
        teto = np.ones((h, w), np.float32)
        for c in lista:
            teto[c['mascara']] = max(c['d'] - X['folga_fundo'], 0.0)
        s = 0.05 * w
        teto = ndi.gaussian_filter(ndi.minimum_filter(teto, int(2 * s) | 1), s * 0.6)
        fundo_d = np.minimum(fundo_d, teto)
    fundo_d = ndi.gaussian_filter(fundo_d, 0.02 * w)
    buraco_hi = _redim(ndi.binary_dilation(todos, iterations=3).astype(np.float32), H, W) > 0.25
    buraco_hi |= alfa > 0.05
    d_hi = _redim(cheio, H, W)
    fundo_cor = espelha(rgb_hi, buraco_hi, d_hi) if lista else rgb_hi
    if not lista:                                                    # sem cartao: 2a camada igual ao fundo e invisivel
        cartao_d = fundo_d.copy()
    return dict(fundo_d=np.clip(fundo_d, 0, 1).astype(np.float32), fundo_cor=fundo_cor, cartao_d=cartao_d,
                cartao_alfa=alfa, cartoes=lista, chao=m_chao, coef=coef)


def paralaxe(sc, cam, obj, S, q0, q1, n=(72, 128)):
    """Quanto a foto muda alem de um zoom/giro plano, em px de uma tela com 1080 no lado menor: (fundo+cartoes p95, cartoes p95)."""
    import bpy
    rw, rh = sc.render.resolution_x, sc.render.resolution_y
    k = 1080.0 / min(rw, rh); W, H = rw * k, rh * k
    h, w = S['fundo_d'].shape; Ha, Wa = S['cartao_alfa'].shape
    u, v = np.meshgrid(np.linspace(0.02, 0.98, n[0]), np.linspace(0.02, 0.98, n[1]))
    u, v = u.ravel(), v.ravel()
    iy, ix = (v * (h - 1)).astype(int), (u * (w - 1)).astype(int)
    na_frente = S['cartao_alfa'][(v * (Ha - 1)).astype(int), (u * (Wa - 1)).astype(int)] > 0.5
    d = np.where(na_frente, S['cartao_d'][iy, ix], S['fundo_d'][iy, ix])
    z = 1.0 / (d * (1 / S['perto'] - 1 / S['longe']) + 1 / S['longe'])
    p = np.stack([(u - 0.5) * S['sensor'] / S['lente'] * z, (v - 0.5) * S['sensor'] * S['aspecto'] / S['lente'] * z, -z, np.ones_like(z)], 1)
    telas = []
    for q in (q0, q1):
        sc.frame_set(q); bpy.context.view_layer.update()
        c = p @ np.array(cam.matrix_world.inverted() @ obj.matrix_world).T
        f = cam.data.lens / cam.data.sensor_width * max(W, H)
        telas.append(np.stack([c[:, 0] / -c[:, 2] * f + W / 2, H / 2 - c[:, 1] / -c[:, 2] * f], 1))
    a, b = telas
    visivel = (a[:, 0] > 0) & (a[:, 0] < W) & (a[:, 1] > 0) & (a[:, 1] < H)
    usa = visivel & ~na_frente
    for _ in range(3):                                               # homografia do fundo (aparada)
        x, y = a[usa, 0] / W, a[usa, 1] / H; t = b[usa]
        M = np.zeros((2 * len(x), 8))
        M[0::2, 0], M[0::2, 1], M[0::2, 2] = x, y, 1; M[1::2, 3], M[1::2, 4], M[1::2, 5] = x, y, 1
        M[0::2, 6], M[0::2, 7] = -x * t[:, 0], -y * t[:, 0]; M[1::2, 6], M[1::2, 7] = -x * t[:, 1], -y * t[:, 1]
        m = np.linalg.lstsq(M, t.ravel(), rcond=None)[0]
        xx, yy = a[:, 0] / W, a[:, 1] / H; den = m[6] * xx + m[7] * yy + 1
        res = np.hypot((m[0] * xx + m[1] * yy + m[2]) / den - b[:, 0], (m[3] * xx + m[4] * yy + m[5]) / den - b[:, 1])
        usa = visivel & ~na_frente & (res <= np.percentile(res[visivel & ~na_frente], 80))
    geral = float(np.percentile(res[visivel], 95))
    cart = visivel & na_frente
    return geral, float(np.percentile(res[cart], 95)) if cart.sum() > 10 else 0.0
