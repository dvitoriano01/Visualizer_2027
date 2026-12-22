# Pecas comuns das familias capa_* (templates de capa da Zentraw no motor). EXPERIMENT, 2026-12-22 (Zentraw E114/E118).
# PORTADO de Zentraw_2027/labs/artstudio-spike/scripts/ponte (estudio.py e procedural/controle.py), congelado la: peca nova nasce AQUI.
#   Palco          liga as medidas da planta da capa ao mundo (1 unidade = raio da peca); alinha(): peca em qualquer profundidade que, vista da camera
#                  principal, cai no lugar dela na capa. Aqui aceita foco fora do meio (16x9: a peca fica de um lado e o texto do outro)
#   driver/canais  AUDIO_BANDS com os canais da musica e um botao por familia de reacao (r_...)
#   solido, volume, tinta, poeira, halo: titulo em solido, silhueta inflada, medidas da foto, pontos de luz, brilho de lente
# Camera, corte, leitura de audio e render NAO ficam aqui (capa_cortes, capa_lib, rodar_job).
import math, re
import bpy
import numpy as np
from mathutils import Matrix, Vector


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


def novo(nome, dado=None, pai=None):
    o = bpy.data.objects.new(nome, dado)
    bpy.context.scene.collection.objects.link(o)
    o.parent = pai
    return o


def material(nome):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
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


def luz(nome, tipo, cor, energia, pos, alvo=(0, 0, 0), tam=1.0, pai=None, **k):
    d = bpy.data.lights.new(nome, tipo)
    d.color, d.energy = cor, energia
    if tipo == 'AREA':
        d.shape, d.size, d.size_y = 'RECTANGLE', *(tam if isinstance(tam, tuple) else (tam, tam))
    else:
        d.shadow_soft_size = tam
    for a, v in k.items():
        setattr(d, a, v)
    o = novo(nome, d, pai)
    o.location = pos
    o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = o.visible_volume_scatter = False  # só o facho acende a névoa
    return o


def pixels(im):
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1]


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


def poeira(n, x, y, z, cores, forcas, semente=4, tam=1.0, livre=None):
    """Pontos de luz soltos, em nuvens que podem andar diferente. x e z são dados a 8 da câmera principal, e abrem com a distância."""
    npr, fora = np.random.default_rng(semente), []
    for g, (cor, forca) in enumerate(zip(cores, forcas)):
        py = npr.uniform(*y, n)
        c = np.column_stack([npr.uniform(*x, n), py, npr.uniform(*z, n)])
        if livre:  # (x0, x1, y): nada flutua entre a câmera e o rosto; o ponto vai para trás de y
            na_frente = (c[:, 0] > livre[0]) & (c[:, 0] < livre[1]) & (c[:, 1] < livre[2])
            c[na_frente, 1] = livre[2] + (c[na_frente, 1] - y[0]) / (livre[2] - y[0]) * (y[1] - livre[2])
        r = (0.0022 + 0.006 * npr.random(n) ** 4) * tam
        tet = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) * 0.6
        i = np.arange(n)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)])[None]
        me = bpy.data.meshes.new('POEIRA_%d' % g)
        me.from_pydata((c[:, None, :] + tet[None] * r[:, None, None]).reshape(-1, 3).tolist(), [], i.reshape(-1, 3).tolist())
        m, _, _, bs = material('POEIRA_%d' % g)
        bs.inputs['Base Color'].default_value, bs.inputs['Emission Color'].default_value, bs.inputs['Emission Strength'].default_value = (0.8, 0.8, 0.8, 1), (*cor, 1), forca
        me.materials.append(m)
        o = novo('POEIRA_%d' % g, me)
        o.visible_shadow = False
        fora.append(o)
    return fora


def halo(forca=0.5, limiar=1.2, tam=0.5):
    """Brilho de lente sobre o que é muito aceso, no compositor do próprio Blender (antes da curva de cor)."""
    g = bpy.data.node_groups.new('halo', 'CompositorNodeTree')
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    r, b, s = g.nodes.new('CompositorNodeRLayers'), g.nodes.new('CompositorNodeGlare'), g.nodes.new('NodeGroupOutput')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', limiar), ('Strength', forca), ('Size', tam)):
        b.inputs[k].default_value = v
    g.links.new(r.outputs['Image'], b.inputs['Image'])
    g.links.new(b.outputs['Image'], s.inputs[0])
    bpy.context.scene.compositing_node_group = g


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

    def malha(linhas, ce, ch):
        cu = bpy.data.curves.new('solido', 'CURVE')
        cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution = '2D', 'BOTH', grossura / 2 - ch, ch, -ch, 3
        for v in linhas:
            s = cu.splines.new('POLY')
            s.points.add(len(v) - 1)
            xy = (v - ce) * (1, -1) * e * k
            s.points.foreach_set('co', np.column_stack([xy, np.zeros(len(xy)), np.ones(len(xy))]).ravel())
            s.use_cyclic_u = True
        o = novo('solido', cu)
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
            me, face = malha(linhas, ce, ch)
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
        ob = novo(me.name, me)
        ob.location = palco.ponto((ce[0] + 0.5) / W, (ce[1] + 0.5) / W, prof)
        pecas.append((ob, pv, li))
    return pecas


# ---------------- AUDIO_BANDS: canais, botoes e ligacoes ----------------
NOME = 'AUDIO_BANDS'


BOTOES = ('batida', 'caixa', 'agudos', 'baixo', 'voz', 'drop', 'camera', 'giro', 'velocidade')


MODOS = {'calmo': 50, 'padrao': 100, 'intenso': 200}


def ganhos(nivel):
    """O clarão do drop e a velocidade contínua andam menos que o resto: no zero ainda há drop e giro."""
    n = min(200.0, max(0.0, float(nivel))) / 100
    return {f: {'drop': 0.4 + 0.6 * n, 'velocidade': 0.3 + 0.7 * n}.get(f, n) for f in BOTOES}


def bands():
    e = bpy.data.objects.get(NOME)
    if not e:
        e = bpy.data.objects.new(NOME, None)
        bpy.context.scene.collection.objects.link(e)
        e.empty_display_size = 0.3
        for f in BOTOES:
            e['r_' + f] = 1.0
            e.id_properties_ui('r_' + f).update(min=0.0, max=2.0, soft_min=0.0, soft_max=2.0, description='Reatividade: ' + f)
    return e


def botoes(valores):
    e = bands()
    for f, v in valores.items():
        e['r_' + f] = float(v)
    e.update_tag()


def anima(dono, caminho, valores, quadros=None):
    """Uma curva por quadro. valores: lista de números, ou de vetores (um canal por componente)."""
    v = np.asarray(valores, dtype=np.float64)
    vetor = v.ndim > 1
    v = v if vetor else v[:, None]
    q = np.arange(1, len(v) + 1) if quadros is None else np.asarray(quadros)
    ad = dono.animation_data or dono.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(dono.name)
    for i in range(v.shape[1]):
        fc = ad.action.fcurve_ensure_for_datablock(dono, caminho, index=i if vetor else 0)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(q))
        fc.keyframe_points.foreach_set('co', np.column_stack([q, v[:, i]]).ravel())
        fc.keyframe_points.foreach_set('interpolation', np.full(len(q), 1, np.int32))
        fc.update()


def canais(valores):
    e = bands()
    if e.animation_data and e.animation_data.action:
        velha = e.animation_data.action
        e.animation_data.action = None
        bpy.data.actions.remove(velha)
    for nome, v in valores.items():
        if nome not in e:
            e[nome] = 0.0
        anima(e, '["%s"]' % nome, v)


def driver(alvo, caminho, expr, idx=-1):
    """alvo.caminho = expr, sobre os canais e os botões do AUDIO_BANDS."""
    e = bands()
    d = (alvo.driver_add(caminho, idx) if idx >= 0 else alvo.driver_add(caminho)).driver
    d.type = 'SCRIPTED'
    funcoes = {'min', 'max', 'exp', 'cos', 'sin', 'pow', 'sqrt', 'abs'}
    for n in sorted(set(re.findall(r'[A-Za-z_]\w*', expr)) - funcoes):
        if n not in e:
            e[n] = 0.0
        v = d.variables.new()
        v.name, v.type = n, 'SINGLE_PROP'
        v.targets[0].id = e
        v.targets[0].data_path = '["%s"]' % n
    if len(expr) > 255:
        raise ValueError('conta longa demais para um driver (%d): %s' % (len(expr), caminho))
    d.expression = expr
    return d


def ligacoes():
    for col in (bpy.data.objects, bpy.data.lights, bpy.data.cameras, bpy.data.node_groups, bpy.data.materials, bpy.data.worlds):
        for x in col:
            for y in (x, getattr(x, 'node_tree', None)):
                if y and y.animation_data:
                    for d in y.animation_data.drivers:
                        yield x.name, d


def confere():
    """Uma ligação criada antes do canal que ela lê fica marcada como inválida até a conta ser regravada. Regrava todas e confere."""
    for _, d in ligacoes():
        d.driver.expression = d.driver.expression
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    ruins = ['%s %s' % (n, d.data_path) for n, d in ligacoes() if not d.driver.is_valid]
    if ruins:
        raise RuntimeError('ligação quebrada: ' + '; '.join(ruins[:5]))
