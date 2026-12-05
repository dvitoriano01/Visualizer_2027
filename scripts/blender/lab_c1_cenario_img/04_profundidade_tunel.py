# C1 / 04 — PROFUNDIDADE PROCEDURAL "TUNEL" (sem IA): para imagens de ponto de fuga unico (corredor, beco, caverna,
# estrada), a cena vira uma caixa-tunel vista de dentro. Um ponto das paredes laterais tem x_img = f*a/z e do chao/teto
# y_img = f*b/z; a superficie visivel e a mais proxima -> z = k / max(|dx|/a, |dy|/b). O fundo (perto do ponto de fuga)
# fica no FAR. Parametros: ponto de fuga (fracao da imagem, 0,0 = canto inferior esquerdo) e proporcao largura/altura do tunel.
import numpy as np
import c1_params as P


def tunnel_disparity(W, H, vp=(0.5, 0.5), aspect=None, near=P.NEAR, far=P.FAR):
    """Disparidade [0,1] (1 = NEAR) HxW, linha 0 = BAIXO. aspect = largura/altura da secao do tunel (padrao: do quadro)."""
    aspect = aspect or (W / H)
    xs = (np.arange(W) + 0.5 - vp[0] * W) / (W / 2); ys = (np.arange(H) + 0.5 - vp[1] * H) / (W / 2)
    X, Y = np.meshgrid(xs, ys); r = np.maximum(np.abs(X) / aspect, np.abs(Y)) + 1e-6
    z = np.minimum(far, near * r.max() / r)          # borda mais distante do ponto de fuga = NEAR
    return np.clip((1 / z - 1 / far) / (1 / near - 1 / far), 0, 1)
