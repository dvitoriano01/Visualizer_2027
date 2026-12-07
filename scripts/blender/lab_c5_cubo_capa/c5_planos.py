# Profundidade PLANA por partes: parede, piso e fundo da foto viram planos de verdade.
# Num plano, a disparidade (1/z) e afim em (x, y) da imagem; com isso retas da foto continuam retas quando a camera anda.
import numpy as np


def exposicao(P, ref=0.133, expoente=1.3):
    """Foto clara recebe menos luz nossa (12-07: carro estourado, texto sumia). Escala as potencias do cubo e das fontes."""
    import bpy
    im = bpy.data.images.load(P.FOTO, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    lum = float((a.reshape(-1, 4)[::97, :3] @ np.array([0.2126, 0.7152, 0.0722])).mean())
    f = float(np.clip((ref / max(lum, 1e-3)) ** expoente, 0.25, 1.2))
    for k in ('cubo', 'baixo', 'kick', 'drop'):
        P.LUZ[k] *= f
    P.TEMA['foto']['diffuse'] *= f; P.TEMA['foto']['emit'] *= f ** 0.25
    for k in ('base', 'pico'):
        P.FONTES[k] *= f
    print('C5 exposicao: foto %.3f -> luz x%.2f' % (lum, f), flush=True)
    return f


def caixa(d, fx, fy, planos=None, fundo_larg=0.16, iteracoes=8):
    """CAIXA de planos (tecnica 'entrar na foto' pelo ponto de fuga): chao, duas paredes, teto e fundo.
    A superficie visivel e a mais proxima entre os planos: continua, sem rasgo nem ondulacao; so ha vinco nas quinas.
    d = disparidade com LINHA 0 = BAIXO; (fx, fy) = fundo da cena em 0..1, fy medido de baixo. -> (disparidade, planos usados)."""
    h, w = d.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx / w - 0.5).astype(np.float32); y = (yy / h - 0.5).astype(np.float32)
    cx, cy = fx - 0.5, fy - 0.5
    dx, dy = x - cx, y - cy
    # regioes pelas diagonais que saem do fundo ate os cantos do quadro
    alcance_x = np.where(dx < 0, cx + 0.5, 0.5 - cx); alcance_y = np.where(dy < 0, cy + 0.5, 0.5 - cy)
    nx, ny = np.abs(dx) / np.maximum(alcance_x, 0.05), np.abs(dy) / np.maximum(alcance_y, 0.05)
    meio = np.maximum(nx, ny) < fundo_larg
    regioes = dict(chao=(ny >= nx) & (dy < 0) & ~meio, teto=(ny >= nx) & (dy >= 0) & ~meio,
                   esq=(nx > ny) & (dx < 0) & ~meio, dir=(nx > ny) & (dx >= 0) & ~meio)
    d_fundo = float(np.percentile(d[meio], 35)) if meio.any() else float(np.percentile(d, 5))
    out = np.full(d.shape, d_fundo, np.float32)
    usados = []
    # cada plano cresce do fundo para a borda: disparidade = d_fundo + inclinacao * afastamento (positiva por construcao)
    eixo = dict(chao=-y + cy, teto=y - cy, esq=-x + cx, dir=x - cx)
    for nome, m in regioes.items():
        if m.sum() < 0.03 * h * w or (planos is not None and nome not in planos):
            continue
        a = np.stack([eixo[nome][m], (x if nome in ('chao', 'teto') else y)[m]], 1)[::7]
        z = (d[m] - d_fundo)[::7]
        peso = np.ones(len(z))
        for _ in range(iteracoes):                                   # ajuste robusto (objetos soltos pesam pouco)
            s = np.linalg.lstsq(a * peso[:, None], z * peso, rcond=None)[0]
            peso = 1.0 / np.sqrt(np.maximum(np.abs(a @ s - z), 0.01))
        k, t = float(max(s[0], 0.0)), float(s[1])
        if k < 0.05:
            continue
        t = float(np.clip(t, -0.5 * k, 0.5 * k))
        plano = d_fundo + k * eixo[nome] + t * (x - cx if nome in ('chao', 'teto') else y - cy)
        out = np.maximum(out, plano.astype(np.float32))
        usados.append(nome)
    return np.clip(out, 0.0, 1.0), usados


def planifica(d, max_planos=7, tol=0.010, tol_rel=0.05, min_frac=0.04, cola=2.2, tentativas=300, semente=3):
    """d = disparidade 0..1 (qualquer orientacao). -> (disparidade com os planos ajustados, fracao da imagem em planos)."""
    from scipy import ndimage as ndi
    rng = np.random.default_rng(semente)
    h, w = d.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx / w - 0.5).astype(np.float32); y = (yy / h - 0.5).astype(np.float32)
    sel = rng.choice(h * w, min(h * w, 12000), replace=False)
    P = np.stack([x.ravel()[sel], y.ravel()[sel], np.ones(len(sel))], 1); z = d.ravel()[sel]
    lim = tol + tol_rel * z
    livre = np.ones(len(sel), bool)
    planos = []
    for _ in range(max_planos):
        idx = np.nonzero(livre)[0]
        if len(idx) < min_frac * len(sel):
            break
        melhor, quem = 0, None
        for _t in range(tentativas):
            c = rng.choice(idx)
            viz = idx[(np.abs(P[idx, 0] - P[c, 0]) < 0.18) & (np.abs(P[idx, 1] - P[c, 1]) < 0.12)]   # amostra local
            if len(viz) < 3:
                continue
            tri = rng.choice(viz, 3, replace=False)
            try:
                s = np.linalg.solve(P[tri], z[tri])
            except np.linalg.LinAlgError:
                continue
            dentro = np.abs(P[idx] @ s - z[idx]) < lim[idx]
            if dentro.sum() > melhor:
                melhor, quem = dentro.sum(), idx[dentro]
        if quem is None or melhor < min_frac * len(sel):
            break
        for _r in range(3):
            s = np.linalg.lstsq(P[quem], z[quem], rcond=None)[0]
            quem = idx[np.abs(P[idx] @ s - z[idx]) < lim[idx]]
        planos.append(s)
        livre[quem] = False
    if not planos:
        return d, 0.0
    pred = np.stack([s[0] * x + s[1] * y + s[2] for s in planos])
    erro = np.abs(pred - d[None])
    rot = erro.argmin(0)
    rot = ndi.median_filter(rot, 9)
    plano = np.take_along_axis(pred, rot[None], 0)[0]
    e = np.abs(plano - d) / (cola * (tol + tol_rel * d))
    peso = np.clip(2.0 - 2.0 * ndi.gaussian_filter(e.astype(np.float32), 3.0), 0, 1)   # 1 = cola no plano; objeto fora do plano fica
    return (d * (1 - peso) + plano * peso).astype(np.float32), float((peso > 0.5).mean())
