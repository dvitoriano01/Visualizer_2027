# O que os templates de capa da Zentraw tem A MAIS que o motor. Luz, poeira, brilho, malha, material, canais e ligacao com a musica sao os de tpl_core.py:
# nada daqui repete o que existe la (Zentraw E125, dono, 23/12: "simplicar com o aprendizado do Visualizer"; conferido por teste_capa_motor.py).
#   Palco            liga as medidas da planta da capa ao mundo (1 unidade = raio da peca)
#   cameras          as 3 cameras do motor (cam, cam_baixa, cam_macro): poucas chaves por plano e um alvo, para o dono ler e editar
#   painel, grava    AUDIO_BANDS do motor com os canais do template e um botao por familia de reacao (r_...)
#   solido, busto, volume, tinta, borra, pixels: titulo da capa em solido, artista em relevo, silhueta inflada e medidas da foto
#   imprime, vira_imagem   as camadas do kit viram uma imagem impressa na cena
#   vidro            camadas do kit num vidro aceso, na profundidade pedida (ficha, titulo)
#   reta             um plano de camera em linha reta
#   Geo              o que se move na malha, em Geometry Nodes, ligado aos canais
#   Filme            base de toda familia: tempo, planos, canais comuns e a regra do rosto
import math, os
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector
import capa_cortes as CC, capa_lib as CL, tpl_core as K, tpl_params as C


def ciclos():
    """Ajustes de Cycles dos filmes aprovados, por cima do que o motor ja ligou (placa, amostras, resolucao). Desfoque de movimento ligado."""
    sc = bpy.context.scene; c, r = sc.cycles, sc.render
    c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = True, True, 0.03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.volume_bounces = 6, 2, 4, 16, 0
    c.sample_clamp_indirect, c.sample_clamp_direct, c.caustics_reflective, c.caustics_refractive = 4, 0, False, False
    r.use_persistent_data, r.use_motion_blur, r.motion_blur_shutter = True, True, 0.5
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'


def lin(h):
    c = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mistura(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def suave(x):
    return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def ruido_de(semente):
    """Ruido liso de 0 a 1, em duas dimensoes, igual em toda maquina."""
    tab = np.random.default_rng(semente).random((512, 512))

    def ruido(x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        fx, fy = x - xi, y - yi
        fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        a, b, c, d = (tab[(yi + j) % 512, (xi + i) % 512] for j, i in ((0, 0), (0, 1), (1, 0), (1, 1)))
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
    return ruido


class Palco:
    """`foco` (fração da largura) fica na origem do mundo; 1 unidade do mundo = raio da peça na capa. Câmera principal em -Y."""

    def __init__(self, proporcao, foco, raio, dist=8.0, no_eixo=False):
        self.s, self.foco, self.h, self.d = 1 / raio, foco, proporcao, dist
        self.cam = Vector(((0.5 - foco[0]) * self.s, -dist, (foco[1] - proporcao / 2) * self.s))
        self.desvio = 0.0
        if no_eixo:  # câmera em frente ao foco, quadro deslocado pela lente (como nas cenas olho.py e eclipse.py)
            self.cam, self.desvio = Vector((0, -dist, 0)), foco[1] - proporcao / 2
        self.largura = self.s
        self.lente = 36 * dist / self.s

    def ponto(self, x, y, prof=0.0):
        return self.alinha(Vector(((x - self.foco[0]) * self.s, 0, (self.foco[1] - y) * self.s)), prof)

    def alinha(self, p, prof):
        return self.cam + (p - self.cam) * ((self.d + prof) / self.d)

    def escala(self, prof):
        return (self.d + prof) / self.d


def material(nome, cor=(0.8, 0.8, 0.8), rug=0.5):
    m = K.pbr(nome, cor, rug=rug)
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']


def no(n, tipo, **k):
    x = n.new('ShaderNode' + tipo)
    for a, v in k.items():
        setattr(x, a, v)
    return x


def conta(n, l, op, a, b=None, c=None, prende=False):
    x = no(n, 'Math', operation=op, use_clamp=prende)
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            x.inputs[i].default_value = v
        else:
            l.new(v, x.inputs[i])
    return x.outputs[0]


def faixa(n, l, ent, de, para, macio=False):
    x = no(n, 'MapRange', interpolation_type='SMOOTHSTEP' if macio else 'LINEAR')
    for k, v in enumerate((*de, *para)):
        x.inputs[k + 1].default_value = v
    l.new(ent, x.inputs[0])
    return x.outputs[0]


def mancha(n, l, vetor, escala, detalhe, rug=0.5):
    x = no(n, 'TexNoise')
    x.inputs['Scale'].default_value, x.inputs['Detail'].default_value, x.inputs['Roughness'].default_value = escala, detalhe, rug
    l.new(vetor, x.inputs['Vector'])
    return x.outputs[0]


def canal(n, l, onde, nome, expr):
    """Um valor do material (onde = a arvore de nos) ligado aos canais da musica."""
    a = no(n, 'Value', name=nome); K.driver(onde, 'nodes["%s"].outputs[0].default_value' % nome, expr)
    return a.outputs[0]


def acesa(nome, luzes, alfa=None, soma=False):
    """Material que so emite. luzes = [(cor, forca)]; forca e alfa sao funcoes (n, l, arvore) que devolvem a saida ligada. soma = a luz se soma ao que esta atras."""
    m, n, l, bs = material(nome); n.remove(bs); sai, ant = n['Material Output'].inputs[0], None
    for cor, forca in luzes:
        em = no(n, 'Emission'); l.new(forca(n, l, m.node_tree), em.inputs[1])
        if isinstance(cor, tuple): em.inputs[0].default_value = (*cor, 1)
        else: l.new(cor(n, l, m.node_tree), em.inputs[0])
        if ant: a = no(n, 'AddShader'); l.new(ant, a.inputs[0]); l.new(em.outputs[0], a.inputs[1]); ant = a.outputs[0]
        else: ant = em.outputs[0]
    if soma: tr, a = no(n, 'BsdfTransparent'), no(n, 'AddShader'); l.new(tr.outputs[0], a.inputs[0]); l.new(ant, a.inputs[1]); ant = a.outputs[0]
    if alfa:
        tr, mx = no(n, 'BsdfTransparent'), no(n, 'MixShader')
        for a, z in ((alfa(n, l, m.node_tree), mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (ant, mx.inputs[2])): l.new(a, z)
        ant = mx.outputs[0]
    l.new(ant, sai)
    return m


def nuvem(nome, cor, larg, alt, onde, forca, relogio):
    """Nevoa acesa num cartao macio, que muda de desenho com o relogio (canal que so avanca). ORIGEM: estudio.bruma da Zentraw (filme aprovado Eclipse)."""
    def alfa(n, l, nt):
        tc, mp, ln, x = no(n, 'TexCoord').outputs['Object'], no(n, 'Mapping'), no(n, 'VectorMath', operation='LENGTH'), no(n, 'TexNoise', noise_dimensions='4D')
        mp.inputs['Scale'].default_value = (2 / larg, 1, 2 / alt); l.new(tc, mp.inputs[0]); l.new(mp.outputs[0], ln.inputs[0]); l.new(tc, x.inputs['Vector'])
        x.inputs['Scale'].default_value, x.inputs['Detail'].default_value, x.inputs['Distortion'].default_value = 1.6, 6, 0.8
        l.new(canal(n, l, nt, 'ANDA', '0.35*%s+%r' % (relogio, float(onde[0] * 3 + onde[1]))), x.inputs['W'])
        return conta(n, l, 'MULTIPLY', conta(n, l, 'POWER', conta(n, l, 'SUBTRACT', 1.0, ln.outputs['Value'], prende=True), 1.5), conta(n, l, 'ADD', 0.25, x.outputs[0]), prende=True)
    a, b = larg / 2, alt / 2
    o = K.obj(nome, K.malha(nome, [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b)], [(0, 1, 2, 3)], acesa(nome, [(cor, lambda n, l, nt: canal(n, l, nt, 'FORCA', forca))], alfa)), 'atmosfera', loc=onde)
    o.visible_shadow = False
    return o


def pixels(im):
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1]


def vira_imagem(nome, p, dados=False):
    """Matriz RGBA (linha 0 em cima) -> imagem guardada dentro do .blend."""
    h, w = p.shape[:2]
    im = bpy.data.images.new(nome, w, h, alpha=True, is_data=dados)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(p[::-1], 0, 1).astype(np.float32).ravel())
    im.pack()
    return im


def camada(kit, c):
    """Pixels de uma camada do kit visual."""
    im = bpy.data.images.load(os.path.join(kit, c['arquivo']).replace('\\', '/'))
    p = pixels(im).copy()
    bpy.data.images.remove(im)
    return p


def imprime(folhas):
    """Empilha [(pixels RGBA, opacidade)] como a impressao faz. Devolve RGBA com a cor inteira."""
    imp = None
    for p, op in folhas:
        if imp is None: imp = np.zeros_like(p)
        ys, xs = np.where(p[..., 3].any(1))[0], np.where(p[..., 3].any(0))[0]
        if not len(ys): continue
        onde = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]          # so onde a camada tem tinta
        p, base = p[onde], imp[onde]; a_ = p[..., 3:] * op
        base[..., :3] = p[..., :3] * a_ + base[..., :3] * (1 - a_)
        base[..., 3:] = a_ + base[..., 3:] * (1 - a_)
    imp[..., :3] /= np.maximum(imp[..., 3:], 1e-4)
    return imp


def vidro(palco, nome, ids, kit, prof, forca, luz='0', ver='1', pivo=None):
    """Camadas do kit num vidro aceso, no lugar exato da capa, na profundidade pedida. forca = brilho parado; luz e ver = contas do driver (quanto brilha a mais;
    0 apagado a 1 aceso). ORIGEM: estudio.painel da Zentraw (filmes aprovados Iris e Eclipse). Devolve o objeto, ou None se o kit nao tem as camadas."""
    cs = [c for i in ids for c in kit['man']['camadas'] if c['id'] == i]
    if not cs: return None
    p = imprime((camada(kit['kit'], c), c['opacidade']) for c in cs); al = p[..., 3]; H, W = al.shape
    ys, xs = np.where(al.max(1) > 0.02)[0], np.where(al.max(0) > 0.02)[0]
    if not len(ys): return None
    y0, y1, x0, x1 = max(0, ys[0] - 4), min(H, ys[-1] + 5), max(0, xs[0] - 4), min(W, xs[-1] + 5)
    cant = [palco.ponto(x / W, y / W, prof) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    ce = sum(cant, Vector()) / 4 if pivo is None else Vector(pivo)
    m, n, l, bs = material(nome); n.remove(bs)
    o = K.obj(nome, K.malha(nome, [c - ce for c in cant], [(0, 1, 2, 3)], m), 'ficha', loc=ce)
    uv = o.data.uv_layers.new(name='uv')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    t, em, tr, mx, g = no(n, 'TexImage', image=vira_imagem(nome, p[y0:y1, x0:x1]), interpolation='Cubic', extension='CLIP'), no(n, 'Emission', name='LUZ'), no(n, 'BsdfTransparent'), no(n, 'MixShader'), no(n, 'Value', name='VER')
    K.driver(m.node_tree, 'nodes["LUZ"].inputs[1].default_value', luz, forca, forca); K.driver(m.node_tree, 'nodes["VER"].outputs[0].default_value', ver)
    for a, z in ((t.outputs['Color'], em.inputs[0]), (conta(n, l, 'MULTIPLY', t.outputs['Alpha'], g.outputs[0]), mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], n['Material Output'].inputs[0])): l.new(a, z)
    o.visible_shadow = o.visible_diffuse = False
    return o


def borra(a, r):
    """Média em caixa, três vezes: perto de um desfoque gaussiano."""
    for _ in range(3):
        for e in (0, 1):
            p = [(0, 0), (0, 0)]
            p[e] = (r + 1, r)
            c = np.cumsum(np.pad(a, p, mode='edge'), axis=e)
            a = (np.take(c, range(2 * r + 1, c.shape[e]), e) - np.take(c, range(0, c.shape[e] - 2 * r - 1), e)) / (2 * r + 1)
    return a


def tinta(alfa, retrato):
    """Caixa, eixo e largura da cabeça, em frações da imagem: as mesmas contas de `tinta()` em orbita.ts."""
    N = 100
    H, W = alfa.shape
    a = alfa[(np.arange(N) + 0.5).astype(float).__mul__(H / N).astype(int)][:, ((np.arange(N) + 0.5) * W / N).astype(int)] > 0.5
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
    ate = int(y0 + (y1 - y0) * (0.4 if retrato else 0.5))
    col = a[y0:ate].sum(0)
    eixo = float(np.interp(col.sum() / 2, np.cumsum(col), np.arange(1, N + 1)))
    cabeca = 0
    for n in a[y0:ate].sum(1):
        if n < cabeca * 0.8:
            break
        cabeca = max(cabeca, n)
    return {'x0': x0 / N, 'x1': x1 / N, 'y0': y0 / N, 'y1': y1 / N, 'eixo': eixo / N, 'cabeca': cabeca / N}


def volume(alfa, nx, ny):
    """Infla a silhueta (equação de Poisson): centro alto, borda a pique, sem degrau. 0 na borda."""
    H, W = alfa.shape
    m = alfa[((np.arange(ny) + 0.5) * H / ny).astype(int)][:, ((np.arange(nx) + 0.5) * W / nx).astype(int)] > 0.5
    z = np.zeros((ny, nx))
    for _ in range(4000):
        p = np.pad(z, 1)
        p[-1] = p[-2]  # a foto corta o corpo embaixo: ali ele continua
        z = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4 + 1.0) * m
    return np.sqrt(z)


def busto(palco, arquivo, ret, b, funda=0.30, emite=0.1, prof=0.0, pe=(0.80, 0.985)):
    """O artista em relevo, com a foto. ret = (x, y, w, h) da imagem, em fracoes da largura da capa. Cada ponto anda na linha ate a camera principal: de frente
    a foto fica identica. ORIGEM: estudio.busto da Zentraw (filmes aprovados Iris, Eclipse, Lacre e Orbita)."""
    im = bpy.data.images.load(arquivo.replace('\\', '/')); im.alpha_mode = 'CHANNEL_PACKED'
    px = pixels(im); H, W = px.shape[:2]; X, Y, w, h = ret; nx = 110; ny = int(nx * H / W)
    z = volume(px[..., 3], nx, ny)
    cab = z[int(b['y0'] * ny):int((b['y0'] + b['cabeca'] * W / H * 1.3) * ny)].max()
    z = funda * 1.5 * np.tanh(z / cab / 1.5) / math.tanh(1 / 1.5)
    mx, my = nx * 3, ny * 3                                       # malha mais fina que a conta
    gx, gy = np.linspace(0, nx - 1, mx), np.linspace(0, ny - 1, my)
    zi = np.array([np.interp(gx, range(nx), l) for l in z])
    zi = borra(np.array([np.interp(gy, range(ny), c) for c in zi.T]).T, 2)
    u, v = np.meshgrid((gx + 0.5) / nx, (gy + 0.5) / ny)
    P = np.stack([(X + u * w - palco.foco[0]) * palco.s, np.zeros_like(u), (palco.foco[1] - Y - v * h) * palco.s], -1).reshape(-1, 3)
    c, f = np.array(palco.cam), ((palco.d - zi.reshape(-1) + funda * 0.35) / palco.d * palco.escala(prof))[:, None]
    i = np.arange(mx * my).reshape(my, mx)
    F = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    me = K.malha('ARTISTA', (c + (P - c) * f).tolist(), F.tolist())
    uv, idx = me.uv_layers.new(name='foto'), np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', idx)
    uv.data.foreach_set('uv', np.stack([u.ravel()[idx], 1 - v.ravel()[idx]], -1).ravel().astype(np.float32))
    o = K.obj('ARTISTA', me, 'heroi', suave=True)
    # dissolve onde a foto corta o corpo; o recorte vem com 99,6% de opacidade e peca acesa atras aparecia atraves dele
    vv, uu = np.mgrid[0:H, 0:W]; vv, uu = vv / H, uu / W; entre = lambda a, p, q: suave((a - p) / (q - p)); alt = b['y1'] - b['y0']
    al = np.clip((px[..., 3] - 0.02) / 0.94, 0, 1) * (1 - entre(vv, b['y0'] + alt * pe[0], b['y0'] + alt * pe[1]))
    if b['x0'] < 0.015: al = al * entre(uu, 0.0, 0.16)
    if b['x1'] > 0.985: al = al * (1 - entre(uu, 0.84, 1.0))
    m, n, l, bs = material('ARTISTA', rug=0.52)
    t, ta, ht = no(n, 'TexImage', image=im, interpolation='Cubic'), no(n, 'TexImage', image=vira_imagem('ARTISTA_ALFA', np.repeat(al[..., None], 4, 2), True)), no(n, 'HueSaturation')
    ht.inputs['Saturation'].default_value = 0.92
    l.new(t.outputs['Color'], ht.inputs['Color'])
    for x in ('Base Color', 'Emission Color'): l.new(ht.outputs[0], bs.inputs[x])
    bs.inputs['Specular IOR Level'].default_value, bs.inputs['Emission Strength'].default_value = 0.35, emite
    cz, bp, tr, mx_ = no(n, 'RGBToBW'), no(n, 'Bump'), no(n, 'BsdfTransparent'), no(n, 'MixShader')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.22, 0.012
    for a, z_ in ((t.outputs['Color'], cz.inputs[0]), (cz.outputs[0], bp.inputs['Height']), (bp.outputs[0], bs.inputs['Normal']), (ta.outputs['Color'], mx_.inputs[0]),
                  (tr.outputs[0], mx_.inputs[1]), (bs.outputs[0], mx_.inputs[2]), (mx_.outputs[0], n['Material Output'].inputs[0])): l.new(a, z_)
    me.materials.append(m)
    return o


CLARO = 0.48                                              # claridade do meio do rosto que uma foto comum tem (0 a 1, em sRGB)


def clareia(o, arquivo, b):
    """Foto escura: a luz do rosto sobe ate a leitura de uma foto comum; foto clara fica como esta. o = o busto. Devolve o ganho."""
    im = bpy.data.images.load(arquivo.replace('\\', '/')); px = pixels(im); H, W = px.shape[:2]; y0, m = int(b['y0'] * H), 0.3 * b['cabeca']
    r = px[y0:y0 + int(b['cabeca'] * 1.2 * W), int((b['eixo'] - m) * W):int((b['eixo'] + m) * W)]; claro = float(np.median((r[..., :3] @ (0.21, 0.72, 0.07))[r[..., 3] > 0.5]))
    ganho = min(2.2, max(1.0, (CLARO / max(claro, 0.02)) ** 1.8))
    next(x for x in o.data.materials[0].node_tree.nodes if x.type == 'HUE_SAT').inputs['Value'].default_value = ganho
    return ganho


def atributo(o, nome, valores):
    v = np.asarray(valores, np.float32)
    a = o.data.attributes.new(nome, 'FLOAT' if v.ndim == 1 else 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('value' if v.ndim == 1 else 'vector', v.ravel())


class Geo:
    """O que se move numa malha, em Geometry Nodes: campos da malha (atributos) e valores ligados aos canais da musica."""

    def __init__(self, nome):
        self.ng = bpy.data.node_groups.new(nome, 'GeometryNodeTree')
        for e in ('INPUT', 'OUTPUT'): self.ng.interface.new_socket('Geometry', in_out=e, socket_type='NodeSocketGeometry')
        self.n, self.l = self.ng.nodes, self.ng.links

    def campo(self, nome, tipo='FLOAT'):
        a = self.n.new('GeometryNodeInputNamedAttribute')
        a.data_type = tipo
        a.inputs['Name'].default_value = nome
        return a.outputs['Attribute']

    def valor(self, nome, expr):
        a = no(self.n, 'Value', name=nome)
        K.driver(self.ng, 'nodes["%s"].outputs[0].default_value' % nome, expr)
        return a.outputs[0]

    def conta(self, op, a, b=None, c=None, prende=False):
        return conta(self.n, self.l, op, a, b, c, prende)

    def vezes(self, vetor, f):
        a = no(self.n, 'VectorMath', operation='SCALE')
        if isinstance(vetor, tuple): a.inputs[0].default_value = vetor
        else: self.l.new(vetor, a.inputs[0])
        self.l.new(f, a.inputs['Scale'])
        return a.outputs['Vector']

    def soma(self, a, b):
        x = no(self.n, 'VectorMath', operation='ADD')
        self.l.new(a, x.inputs[0]); self.l.new(b, x.inputs[1])
        return x.outputs['Vector']

    def pulso(self, onde, frente, largura):
        """1 na frente da onda, 0 longe dela."""
        c = self.conta
        return c('EXPONENT', c('MULTIPLY', c('POWER', c('ABSOLUTE', c('DIVIDE', c('SUBTRACT', onde, frente), largura)), 2.0), -1.0))

    def move(self, o, desloca=None, posicao=None):
        """Liga na malha: desloca (soma) ou posicao (no lugar da atual)."""
        ent, sai, sp = self.n.new('NodeGroupInput'), self.n.new('NodeGroupOutput'), self.n.new('GeometryNodeSetPosition')
        self.l.new(ent.outputs[0], sp.inputs['Geometry'])
        self.l.new(desloca if posicao is None else posicao, sp.inputs['Offset' if posicao is None else 'Position'])
        self.l.new(sp.outputs[0], sai.inputs[0])
        o.modifiers.new('MOVE', 'NODES').node_group = self.ng


def contornos(al, minimo=60):
    """Linhas fechadas em al = 0,5, com precisão menor que um pixel (marching squares). Devolve listas de pontos (x, y) em pixels."""
    a = np.pad(al.astype(np.float64), 1)
    d = a > 0.5
    caso = d[:-1, :-1] * 1 + d[:-1, 1:] * 2 + d[1:, 1:] * 4 + d[1:, :-1] * 8
    # lados da célula: 0 cima, 1 direita, 2 baixo, 3 esquerda
    liga = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(0, 2)], 10: [(0, 1), (2, 3)], 11: [(1, 2)], 12: [(1, 3)], 13: [(0, 1)], 14: [(3, 0)]}
    viz = {}
    for y, x in zip(*np.where((caso > 0) & (caso < 15))):
        lado = ((y, x, 0), (y, x + 1, 1), (y + 1, x, 0), (y, x, 1))  # (linha, coluna, 0 = deitado, 1 = em pé)
        for i, j in liga[int(caso[y, x])]:
            viz.setdefault(lado[i], []).append(lado[j])
            viz.setdefault(lado[j], []).append(lado[i])

    def ponto(k):
        y, x, pe = k
        p, r = a[y, x], a[y + 1, x] if pe else a[y, x + 1]
        f = (0.5 - p) / (r - p)
        return (x - 1 + (0 if pe else f), y - 1 + (f if pe else 0))
    voltas, vistos = [], set()
    for k in viz:
        if k in vistos:
            continue
        volta, ant, at = [k], None, k
        vistos.add(k)
        while True:
            prox = next((z for z in viz[at] if z != ant and z not in vistos), None)
            if prox is None:
                break
            volta.append(prox)
            vistos.add(prox)
            ant, at = at, prox
        p = np.array([ponto(z) for z in volta])
        x, y = p[:, 0], p[:, 1]
        if abs((x * np.roll(y, -1) - y * np.roll(x, -1)).sum()) / 2 > minimo:
            voltas.append(p)
    return voltas


def solido(palco, arquivo, texto, prof, mat, grossura=0.2, chanfro=0.02):
    """A camada do título do kit, com a forma que tiver (arco, concha, gasto), vira peças sólidas no lugar exato. Devolve [(objeto, palavra, letra)]."""
    im = bpy.data.images.load(arquivo.replace('\\', '/'))
    al = pixels(im)[..., 3]
    W, e, k = al.shape[1], palco.s / al.shape[1], palco.escala(prof)
    voltas = []
    for p in contornos(al):
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        voltas.append(p[::2])

    def dentro(q, p):
        x, y = p[:, 0], p[:, 1]
        x2, y2 = np.roll(x, -1), np.roll(y, -1)
        c = (y > q[1]) != (y2 > q[1])
        return (c & (q[0] < (x2 - x) * (q[1] - y) / np.where(c, y2 - y, 1) + x)).sum() % 2 == 1
    nivel = [sum(dentro(p[0], o) for j, o in enumerate(voltas) if j != i) for i, p in enumerate(voltas)]
    fora = sorted([i for i in range(len(voltas)) if nivel[i] % 2 == 0], key=lambda i: voltas[i][:, 0].min())
    caixa = [(voltas[i][:, 0].min(), voltas[i][:, 0].max()) for i in fora]
    vaos = sorted(range(1, len(fora)), key=lambda i: caixa[i - 1][1] - caixa[i][0])[:len(texto.split()) - 1]

    def limpa(i):
        """O desenho da letra sem as lascas do desgaste (elas ficam na pintura): com lasca no contorno o Blender deixa a face da letra aberta."""
        (x0, y0), (x1, y1) = np.floor(voltas[i].min(0)).astype(int), np.ceil(voltas[i].max(0)).astype(int) + 1
        r = max(1, int(round(0.03 * (y1 - y0))))
        x0, y0, x1, y1 = max(0, x0 - 2 * r), max(0, y0 - 2 * r), min(W, x1 + 2 * r), min(al.shape[0], y1 + 2 * r)
        a = np.zeros((y1 - y0, x1 - x0))
        p, q = voltas[i], np.roll(voltas[i], -1, 0)
        for y in range(y0, y1):                                   # so o que esta dentro desta letra
            c = (p[:, 1] > y) != (q[:, 1] > y)
            xs = np.sort((q[c, 0] - p[c, 0]) * (y - p[c, 1]) / (q[c, 1] - p[c, 1]) + p[c, 0])
            for a_, b_ in zip(xs[::2], xs[1::2]):
                ia, ib = max(x0, int(a_) - 1), min(x1, int(b_) + 3)
                a[y - y0, ia - x0:ib - x0] = al[y, ia:ib]
        disco = [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dy * dy + dx * dx <= r * r + 0.5]
        for op in (np.maximum, np.minimum):                       # fecha rachadura mais fina que 6% da altura da letra
            b = np.pad(a, r)
            a = op.reduce([b[r + dy:b.shape[0] - r + dy, r + dx:b.shape[1] - r + dx] for dy, dx in disco])
        area = lambda v: abs((v[:, 0] * np.roll(v[:, 1], -1) - v[:, 1] * np.roll(v[:, 0], -1)).sum()) / 2
        vs = sorted(contornos(a, 20), key=area, reverse=True)
        if not vs:
            return [voltas[i]], area(voltas[i])
        lisas = []
        for v in vs:
            v = (np.roll(v, 2, 0) + 2 * np.roll(v, 1, 0) + 3 * v + 2 * np.roll(v, -1, 0) + np.roll(v, -2, 0)) / 9
            lisas.append(v[::2] + (x0, y0))
        furos = [v for j, v in enumerate(lisas[1:]) if area(v) > 0.02 * area(lisas[0]) and sum(dentro(v[0], o) for m, o in enumerate(lisas) if m != j + 1) == 1]
        return [lisas[0]] + furos, area(lisas[0]) - sum(area(v) for v in furos)

    def letra(linhas, ce, ch):
        cu = bpy.data.curves.new('solido', 'CURVE')
        cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution = '2D', 'BOTH', grossura / 2 - ch, ch, -ch, 3
        for v in linhas:
            s = cu.splines.new('POLY')
            s.points.add(len(v) - 1)
            xy = (v - ce) * (1, -1) * e * k
            s.points.foreach_set('co', np.column_stack([xy, np.zeros(len(xy)), np.ones(len(xy))]).ravel())
            s.use_cyclic_u = True
        o = K.obj('solido', cu, 'titulo')
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        return me, sum(f.area for f in me.polygons if f.normal.z > 0.99)
    pecas = []
    for li, i in enumerate(fora):
        ce = (voltas[i].min(0) + voltas[i].max(0)) / 2
        linhas, certa = limpa(i)
        certa *= (e * k) ** 2
        volta = sum(np.linalg.norm(v - np.roll(v, -1, 0), axis=1).sum() for v in linhas) * e * k
        for ch in (chanfro, chanfro / 2, chanfro / 8):            # a face da letra tem de estar inteira: confere pela area
            me, face = letra(linhas, ce, ch)
            if abs(face - (certa - volta * ch)) < 0.08 * certa:
                break
        else:
            raise ValueError('letra %d do titulo com a face aberta (%.0f%% da area)' % (li, 100 * face / certa))
        me.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        me.materials.clear()
        me.materials.append(mat)
        pv = sum(li >= z for z in vaos)
        me.name = 'LETRA_%d_%02d' % (pv, li)
        ob = K.obj(me.name, me, 'titulo')
        ob.location = palco.ponto((ce[0] + 0.5) / W, (ce[1] + 0.5) / W, prof)
        pecas.append((ob, pv, li))
    return pecas


# ---------------- a musica: AUDIO_BANDS do motor ----------------
BOTOES = ('batida', 'caixa', 'agudos', 'baixo', 'voz', 'drop', 'camera', 'giro', 'velocidade')
MODOS = {'calmo': 50, 'padrao': 100, 'intenso': 200}


def ganhos(nivel):
    """O clarão do drop e a velocidade contínua andam menos que o resto: no zero ainda há drop e giro."""
    n = min(200.0, max(0.0, float(nivel))) / 100
    return {f: {'drop': 0.4 + 0.6 * n, 'velocidade': 0.3 + 0.7 * n}.get(f, n) for f in BOTOES}


def painel(canais, nivel):
    """Abre o AUDIO_BANDS do motor com os canais deste template. Chamar antes das ligacoes (K.driver)."""
    C.CANAIS = tuple(canais) + tuple('r_' + f for f in BOTOES)
    e = K.bands()
    for f, v in ganhos(nivel).items():
        e['r_' + f] = v
        e.id_properties_ui('r_' + f).update(min=0.0, max=2.0, soft_min=0.0, soft_max=2.0, description='Reatividade: ' + f)


def reage(tabela, nome):
    """Conta do driver para um elemento da tabela do designer: sinal x dose x botao da familia, com teto."""
    e = tabela[nome]
    return 'min(%s*%r*r_%s,%r)' % (e['sinal'], e['dose'], e['familia'], e['teto'])


def grava(valores):
    """Um valor por quadro em cada canal, por K.estado. Chamar por ultimo: os botoes ficam sem chave, para o dono mexer."""
    C.CANAIS = tuple(valores)
    for i in range(len(next(iter(valores.values())))):
        K.estado({c: v[i] for c, v in valores.items()}, i + 1)


# ---------------- as tres cameras do motor ----------------
CAMERAS = ('cam', 'cam_baixa', 'cam_macro')               # as de job_anim.animar


def reta(f, p0, p1, a0, a1, f0, f1, l0, l1=None, rola=(0, 0), n=2, ritmo='LINEAR', curva=lambda u: u):
    """Um plano em linha reta, na forma que `cameras` pede. f = abertura; p = onde esta; a = para onde olha; f0, f1 = onde foca; l = lente."""
    def onde(u):
        u = curva(u); vai = lambda x, y: x + (y - x) * u; g = vai(*rola)
        return vai(p0, p1), vai(a0, a1), vai(f0, f1), np.array((math.sin(g), 0, math.cos(g))), l0 * ((l1 or l0) / l0) ** u, f
    return onde, n, ritmo


def trajeto(passos, tempos, inteiro=False):
    """Um movimento so por varios enquadramentos, sem corte. passos = [(f, de, ate)]: f como em `reta`, inteiro no quadro de `de` a `ate` (0 a 1); entre um e outro a camera viaja.
    tempos = duracao em tempos da musica. inteiro = f recebe o u do plano todo, e nao o do seu pedaco."""
    def onde(u):
        r = None
        for i, (f, de, ate) in enumerate(passos):
            a, z = passos[i - 1][2] if i else 0.0, passos[i + 1][1] if i + 1 < len(passos) else 1.0
            v = f(u if inteiro else min(1.0, max(0.0, (u - a) / max(1e-6, z - a))))
            if r is None: r = v; continue
            w = float(suave((u - a) / max(1e-6, de - a)))
            if w > 0: r = tuple(np.asarray(x) + (np.asarray(y) - np.asarray(x)) * w for x, y in zip(r[:4], v[:4])) + tuple(float(x) * (float(y) / float(x)) ** w for x, y in zip(r[4:], v[4:]))
        return r
    return onde, max(9, int(round(tempos * 2.5)) + 1), 'BEZIER'


def cedo(f, ate=0.6):
    """O mesmo movimento, feito na 1a parte do plano e parando sem tranco: a passada pelo titulo termina antes de a camera sair dele."""
    return lambda u: f(math.sin(math.pi / 2 * min(1.0, u / ate)))


def cameras(planos, pose):
    """planos = [(tipo, 1o quadro, ultimo, camera)]. pose(tipo, a, z) = (f, chaves, ritmo), com f(u de 0 a 1) -> (posicao, para onde olha, onde foca, cima, lente, abertura).
    Cada camera segue o seu alvo, que tambem e o foco. Devolve os cortes [(quadro, camera)]."""
    sc, cams, cortes = bpy.context.scene, [], []
    for k, nome in enumerate(CAMERAS):
        cd, al = bpy.data.cameras.new(nome), K.obj('alvo_' + nome, None, 'camera')
        o = K.obj(nome, cd, 'camera')
        cd.sensor_fit, cd.clip_start, al.rotation_mode, al.empty_display_size = 'HORIZONTAL', 0.002, 'QUATERNION', 0.1
        K.configura_lente(cd, al, 4.0)
        t = o.constraints.new('TRACK_TO')
        t.target, t.track_axis, t.up_axis, t.use_target_z = al, 'TRACK_NEGATIVE_Z', 'UP_Y', True
        K.driver(cd, 'sensor_width', '(0.008*kick+0.012*drop)*r_camera', -36.0, 36.0)     # o soco leve de lente
        for eixo, v in (('shift_x', 31), ('shift_y', 37)):
            K.driver(cd, eixo, 'aceso*r_camera*(0.010*drop+0.002*kick)*sin(%d*drop_t)' % v)
        for eixo in (0, 2):                                                                # camera na mao
            K.driver(o, 'delta_location', '0.004*sin(1.1*drop_t+%d)' % (eixo + k), idx=eixo)
        cams.append((o, cd, al, {}))
    for i, (tipo, a, z, c) in enumerate(planos):
        (o, cd, al, ritmos), (f, n, ritmo) = cams[c], pose(tipo, a, z)
        quando = [(float(round(a + (z - a) * u)), u) for u in np.linspace(0, 1, n)]
        if i == 0 or planos[i - 1][3] != c: quando.insert(0, (a - 1.0, 0.0))              # um quadro parada antes e depois: o desfoque de movimento nao borra o corte
        if i + 1 == len(planos) or planos[i + 1][3] != c: quando.append((z + 1.0, 1.0))
        for q, u in quando:
            pos, olha, foco, cima, lente, fstop = f(u)
            eixo = (olha - pos) / np.linalg.norm(olha - pos)
            o.location, cd.lens, cd.dof.aperture_fstop = pos, lente, fstop
            al.location = pos + eixo * max(0.004, (foco - pos) @ eixo)                      # no eixo da lente, na distancia do foco
            giro = Vector(cima).to_track_quat('Z', 'Y')
            if ritmos: giro.make_compatible(al.rotation_quaternion)
            al.rotation_quaternion, ritmos[q] = giro, ritmo
            for dono, campo in ((o, 'location'), (al, 'location'), (al, 'rotation_quaternion'), (cd, 'lens'), (cd.dof, 'aperture_fstop')):
                dono.keyframe_insert(campo, frame=q)
        sc.timeline_markers.new('corte_%05d_%s' % (a, tipo), frame=a).camera = o
        cortes.append((a, o.name))
    for o, cd, al, ritmos in cams:
        for x in (o, cd, al):
            ad = x.animation_data
            for fc in anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves if ad and ad.action else ():
                for p in fc.keyframe_points:
                    p.interpolation, p.easing = ritmos[float(round(p.co.x))], 'EASE_IN_OUT'
    sc.camera = bpy.data.objects[cortes[0][1]]
    return cortes


# ---------------- base de toda familia ----------------
class Filme:
    """O que todo filme de capa tem igual. A familia escreve: os planos dela, a historia (canais proprios) e pose(tipo, a, z)."""
    CANAIS, DE_FRENTE, FACE = (), (), (0, -0.1, 0)           # DE_FRENTE: planos em que o rosto aparece; FACE: onde ele esta

    def __init__(self, ctx, D):
        self.D, self.fps, self.NF = D, ctx.fps, ctx.nf
        self.t, self.q = np.arange(self.NF) / self.fps, np.arange(1, self.NF + 1)
        self.quadro = lambda x: int(np.clip(round(x * self.fps) + 1, 1, self.NF))
        self.m = CC.musica(ctx.S, ctx.t0, self.fps, self.NF)
        self.QD = self.quadro(CC.revelacoes(self.m)[0])
        self.td, self.depois = (self.QD - 1) / self.fps, (self.q >= self.QD).astype(float)
        self.ch = {k: np.asarray(x, float) for k, x in ctx.ch.items()}
        self._pulso(ctx.S)

    def _pulso(self, S):
        """O pulso do bumbo, batida por batida (dono, 24/12: nao pode parecer loop). self.pulso = um valor por quadro; self.golpes = [(t, forca)]."""
        b = np.array(self.m['batidas'], float); f, cauda = CL.peso_das_batidas(S.j, S.beats)
        # a frase de 4 compassos cresce ate o fim dela
        fr = np.array(sorted(self.m['frases']) or [0.0]); u = CC.tempo(self.m)
        f = f * (0.86 + 0.14 * np.clip((b - fr[np.maximum(np.searchsorted(fr, b + 0.06) - 1, 0)]) / (16 * u), 0, 1))
        # na subida a historia pede presenca: vale tambem o quanto a batida se destaca das vizinhas. Do drop em diante, so a musica manda
        perto = np.array([f[max(0, i - 8):i + 9].max() for i in range(len(f))]); f = np.where(b < self.td - 0.1, np.maximum(f, 0.6 * f / np.maximum(perto, 1e-6)), f)
        self.golpes, self.pulso = list(zip(b, f)), np.zeros(self.NF)
        for x, k, s in zip(b, f, cauda):                              # o pico cai num quadro inteiro: sem isso a forca mudaria pelo arredondamento, e nao pela musica
            i = int(round(x * self.fps)); d = (np.arange(max(i, 0), min(self.NF, i + int(8 * s * self.fps) + 2)) - i) / self.fps
            if len(d): a = max(i, 0); self.pulso[a:a + len(d)] = np.maximum(self.pulso[a:a + len(d)], k * np.exp(-d / s))

    def partes(self, cs):
        """Os cortes da politica da revelacao em diante. Os de antes: `antes_do_drop`."""
        lim = 0.51 / self.fps                                         # td esta no quadro inteiro e o corte, no tempo exato da musica: menos de meio quadro e o mesmo instante
        pos = [c for c in cs if c[0] >= self.td - lim]
        if not pos or pos[0][0] > self.td + lim: pos = [(self.td, CC.PRINCIPAL, 'drop')] + pos
        return pos

    def fecha(self, fora):
        """fora = [(tipo, 1o quadro, camera)] -> self.planos = [(tipo, 1o quadro, ultimo, camera)]."""
        fora[0] = (fora[0][0], 1, fora[0][2])
        fins = [a for _, a, _ in fora[1:]] + [self.NF + 1]
        self.planos = [(t, a, z - 1, c) for (t, a, c), z in zip(fora, fins) if z - 1 >= a]
        assert self.planos[-1][2] == self.NF and all(z + 1 == a for (_, _, z, _), (_, a, _, _) in zip(self.planos, self.planos[1:])), 'planos fora de ordem ou um por cima do outro'
        for (_, _, _, a), (_, _, _, b) in zip(self.planos, self.planos[1:]):
            assert a != b or a == CC.PRINCIPAL, 'mesma camera dos dois lados de um corte'

    def calmo(self, x):
        """A secao da musica em x e calma?"""
        return CL.TP.PARAMS['section_gain'].get(next((r for a, z, r in self.m['secoes'] if a <= x < z), 'main'), 0.85) < 0.6

    def comuns(self):
        """Os canais que valem para qualquer template, na forma que os drivers usam."""
        t, on, ch = self.t, self.depois, self.ch
        cheio = lambda x: np.clip(x / max(1e-6, np.percentile(x, 95)), 0, 1)
        secao = np.where(on > 0, 0.25 + 0.75 * ch['secao'], 1.0)      # na subida os sinais valem inteiros
        c = dict(kick=self.pulso.copy(), caixa=ch['caixa'] * secao, **{k: cheio(ch[k]) * secao for k in ('hat', 'baixo', 'voz') if k in self.CANAIS})
        ch['drop'][self.QD - 1] = 1.0                                 # o clarao comeca no quadro da revelacao, nao no seguinte
        c['drop'], c['secao'], c['aceso'], c['drop_t'] = ch['drop'], secao, on, np.maximum(t - self.td, 0)
        c['golpe_t'] = np.where(ch['drop'] > 1e-4, -0.7 * np.log(np.maximum(ch['drop'], 1e-4)), 99.0)     # o canal drop do motor cai em exp(-t/0,7)
        b = np.array([x for x in self.m['batidas'] if x > self.td + 0.3] or [1e9])
        k = np.searchsorted(b, t + 1e-6) - 1
        c['bate_t'] = np.where(k >= 0, t - b[np.maximum(k, 0)], 99.0)
        if 'bate_f' in self.CANAIS: c['bate_f'] = self.forca_agora()
        return c

    def forca_agora(self):
        """Em cada quadro, a forca da ultima batida."""
        b, f = (np.array(x) for x in zip(*self.golpes)) if self.golpes else (np.array([0.0]), np.array([0.0]))
        return f[np.maximum(np.searchsorted(b, self.t + 1e-6) - 1, 0)]

    def desde(self, quando):
        """Em cada quadro, os segundos desde o ultimo instante da lista; 99 antes do primeiro."""
        b = np.array(sorted(quando) or [1e9]); k = np.searchsorted(b, self.t + 1e-6) - 1
        return np.where(k >= 0, self.t - b[np.maximum(k, 0)], 99.0)

    def linha(self, y, dx=0, dz=0):
        """Um ponto na linha entre o rosto e a camera principal, na profundidade y, com um desvio."""
        casa, face = np.array(self.D['cam'], float), np.array(self.FACE, float)
        return face + (casa - face) * ((y - face[1]) / (casa[1] - face[1])) + np.array((dx, 0, dz), float)

    def antes_do_drop(self, cs, meio):
        """Os planos ate o drop. O 1o passa pelo titulo (dono, 24/12); o ultimo CHEGA no lugar da capa e atravessa o drop; um so faz as duas coisas ('passa'). meio = {camera: tipo} dos outros."""
        ab = [c for c in cs if c[0] < self.td - 0.51 / self.fps]
        if len(ab) == 1: return [('passa', self.quadro(ab[0][0]), ab[0][1])]
        return [('titulo' if i == 0 else 'chega' if i == len(ab) - 1 else meio[c], self.quadro(x), c) for i, (x, c, _) in enumerate(ab)]

    CHEGAM, TERMINA = ('passa', 'chega'), 1.5                      # quem chega, e a quantos graus do rosto pode terminar

    def cameras(self):
        """REGRA do rosto (dono, 19/12), no nosso limite mais duro: onde ele aparece, ate 6 graus da frente dele. Quem CHEGA vem do titulo ou de uma peca: na metade final, ate 18 (20% do angulo, a regra dele), e termina de frente."""
        face = np.array(self.FACE, float); casa = np.array(self.D['cam'], float) - face
        angulo = lambda v: math.degrees(math.acos(min(1.0, v @ casa / np.linalg.norm(v) / np.linalg.norm(casa))))
        self.graus = max([angulo(self.pose(t, a, z)[0](u)[0] - face) for t, a, z, _ in self.planos if t in self.DE_FRENTE for u in np.linspace(0, 1, 13)] or [0.0])
        for t, a, z, _ in self.planos:
            if t in self.CHEGAM and t not in self.DE_FRENTE:
                g = [angulo(self.pose(t, a, z)[0](u)[0] - face) for u in np.linspace(0.62, 1, 9)]
                if max(g) > 18 or g[-1] > self.TERMINA: raise ValueError('a camera que chega ao rosto passa a %.1f graus e termina a %.1f: %s' % (max(g), g[-1], t))
        if self.graus > 6.0: raise ValueError('camera a %.1f graus do rosto (limite 6): %s' % (self.graus, [(t, a, round(max(angulo(self.pose(t, a, z)[0](u)[0] - face) for u in np.linspace(0, 1, 13)), 1)) for t, a, z, _ in self.planos if t in self.DE_FRENTE]))
        self.cortes = cameras(self.planos, self.pose)
