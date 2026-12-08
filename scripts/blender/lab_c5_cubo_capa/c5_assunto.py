# ASSUNTO DA FOTO: onde esta o que chama o olho, para o cubo nao cobrir; e quanto a luz do cubo pode tingir a cena.
# Sem modelo: cor que destoa da media (saliencia por frequencia) + detalhe, com peso para o meio do quadro.
import bpy, numpy as np


def _foto(P, larg=90, alt=160):
    """Recorte central 9:16 da foto em (alt, larg, 3), linha 0 = topo."""
    im = bpy.data.images.load(P.FOTO, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[::-1, :, :3]
    razao = P.RENDER['res'][0] / P.RENDER['res'][1]
    cw, ch = (int(h * razao), h) if w / h > razao else (w, int(w / razao))
    a = a[(h - ch) // 2:(h - ch) // 2 + ch, (w - cw) // 2:(w - cw) // 2 + cw]
    ys = np.linspace(0, a.shape[0], alt + 1).astype(int); xs = np.linspace(0, a.shape[1], larg + 1).astype(int)
    a = np.add.reduceat(a, ys[:-1], 0) / np.diff(ys)[:, None, None]
    return np.add.reduceat(a, xs[:-1], 1) / np.diff(xs)[None, :, None]


def _borra(m, r):
    for eixo in (0, 1):
        pad = [(r + 1, r) if i == eixo else (0, 0) for i in range(m.ndim)]
        c = np.cumsum(np.pad(m, pad, mode='edge'), axis=eixo, dtype=np.float64)
        n = m.shape[eixo]
        m = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), eixo) - np.take(c, np.arange(n), eixo)) / (2 * r + 1)
    return m


def saliencia(img):
    """-> mapa (alt, larg) >= 0; so o que se destaca fica acima de zero."""
    cor = np.sqrt(((_borra(img, 3) - img.reshape(-1, 3).mean(0)) ** 2).sum(-1))
    g = img @ np.array([0.2126, 0.7152, 0.0722])
    det = _borra(np.hypot(*np.gradient(g)), 5)
    norm = lambda m: np.clip(m / max(np.percentile(m, 98), 1e-6), 0, 1)
    h, w = g.shape
    v, u = np.mgrid[0:h, 0:w]
    meio = np.exp(-(((u / w - 0.5) / 0.32) ** 2 + ((v / h - 0.46) / 0.34) ** 2))
    s = (0.55 * norm(cor) + 0.45 * norm(det)) * meio
    return np.clip(s - np.percentile(s, 60), 0, None)


def lugar_do_cubo(S, over, A):
    """Escolhe (altura na tela, escala): cobrir pouco o assunto, sem encolher nem fugir do padrao a toa."""
    h, w = S.shape
    total = max(float(S.sum()), 1e-6)
    cand = []
    for esc in A['escalas']:
        for y in A['alturas']:
            bw, bh = A['pegada'][0] * esc, A['pegada'][1] * esc
            if y - bh / 2 < A['topo'] or y + bh / 2 > A['base']:
                continue
            tela = lambda t, n: int(np.clip((0.5 + (t - 0.5) * over) * n, 0, n))   # a tela mostra o miolo da foto
            cob = float(S[tela(y - bh / 2, h):tela(y + bh / 2, h), tela(0.5 - bw / 2, w):tela(0.5 + bw / 2, w)].sum()) / total
            nota = cob + A['custo_encolher'] * (1 - esc) + A['custo_mover'] * abs(y - A['padrao'])
            cand.append((nota, y, esc, cob))
    return min(cand)


def aplica(P):
    """Ajusta P.CAM['mira_z'] e P.CUBO['aresta']; guarda a saturacao da foto para a cor da luz."""
    A = P.ASSUNTO
    vis = P.RENDER['res'][1] / max(P.RENDER['res'])   # 1 em retrato, 0,5625 em 16:9
    deitado = vis < 1
    if deitado:
        H = A['horizontal']; A.update(posicoes=H['posicoes'], topo=H['topo'], base=H['base'], escala_fixa=A['escala_fixa'] * H['escala'],
                                      escalas=tuple(e * H['escala'] for e in A['escalas']))
    img = _foto(P)
    mx, mn = img.max(-1), img.min(-1)
    P.CENA['foto_sat'] = float(((mx - mn) / np.maximum(mx, 1e-3) * mx).sum() / max(mx.sum(), 1e-6))
    # fundo claro atras das particulas: peca escura vira sujeira -> menor e mais acesa (fagulha)
    claro = float((img[:int(img.shape[0] * 0.6)] @ np.array([0.2126, 0.7152, 0.0722])).mean())
    k = float(np.clip((claro - A['claro'][0]) / (A['claro'][1] - A['claro'][0]), 0, 1))
    P.PART['emit'] += A['fagulha_emit'] * k
    P.PART['tam'] = tuple(t * (1 - A['fagulha_encolhe'] * k) for t in P.PART['tam'])
    print('C5 particulas: fundo %.2f -> fagulha %.2f' % (claro, k), flush=True)
    if P.POSICAO == 'auto':
        _, y, esc, cob = lugar_do_cubo(saliencia(img), P.CENA['over'], A)
    else:
        y, esc, cob = A['posicoes'][P.POSICAO], A['escala_fixa'], 0.0
    P.CAM['mira_z'] = (y - 0.5) * A['altura_visivel'] * vis   # altura na tela -> mira da camera
    P.CUBO['aresta'] *= esc
    print('C5 assunto: cubo %s em y=%.2f escala %.2f; saturacao da foto %.2f' % (P.POSICAO, y, esc, P.CENA['foto_sat']), flush=True)


def cor_da_luz(P, capa):
    """A luz que tinge a foto: cena neutra recebe luz quase branca; cena colorida mistura capa e matiz da foto."""
    A = P.ASSUNTO
    if P.CENA['foto_sat'] < A['sat_neutra']:
        alvo, k = np.array(A['branco']), A['k_neutra']
    else:
        import c5_fontes
        alvo, k = np.array(c5_fontes.plano_de(P)['paleta']['destaque']), A['k_cor']
    cor = tuple(float(c) for c in np.array(capa) * (1 - k) + alvo * k)
    print('C5 luz do cubo', tuple(round(c, 2) for c in cor), flush=True)
    return cor


def cabe(P, sc, cam, raiz, quadros):
    """Mede a projecao REAL do cubo ao longo do clipe (zoom, kick e drop inclusos) e encolhe se sair da area util."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    A, h = P.ASSUNTO, P.CUBO['aresta'] / 2
    cantos = [Vector((x, y, z)) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
    f, caixa = 1.0, [1.0, 0.0, 1.0, 0.0]
    for q in quadros:
        sc.frame_set(q)
        pts = [world_to_camera_view(sc, cam, raiz.matrix_world @ c) for c in cantos]
        c = world_to_camera_view(sc, cam, raiz.matrix_world.translation)
        xs = [p.x for p in pts]; ys = [1 - p.y for p in pts]; cx, cy = c.x, 1 - c.y
        caixa = [min(caixa[0], min(xs)), max(caixa[1], max(xs)), min(caixa[2], min(ys)), max(caixa[3], max(ys))]
        for centro, ponta, lim in ((cx, min(xs), A['lado']), (cx, max(xs), 1 - A['lado']), (cy, min(ys), A['topo']), (cy, max(ys), A['base'])):
            if abs(ponta - centro) > 1e-4:
                f = min(f, max((lim - centro) / (ponta - centro), 0.0))
    f = float(np.clip(f, A['encolhe_min'], 1.0))
    raiz.delta_scale = (f, f, f)
    print('C5 cabe: cubo ocupou x %.2f-%.2f, y %.2f-%.2f -> escala x%.2f' % (*caixa, f), flush=True)
    return f
