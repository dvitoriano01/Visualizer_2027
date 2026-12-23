# O que os templates de capa da Zentraw tem A MAIS que o motor. Luz, poeira, brilho, malha, material, canais e ligacao com a musica sao os de tpl_core.py:
# nada daqui repete o que existe la (Zentraw E125, dono, 23/12: "simplicar com o aprendizado do Visualizer"; conferido por teste_capa_motor.py).
#   Palco            liga as medidas da planta da capa ao mundo (1 unidade = raio da peca)
#   cameras          as 3 cameras do motor (cam, cam_baixa, cam_macro): poucas chaves por plano e um alvo, para o dono ler e editar
#   painel, grava    AUDIO_BANDS do motor com os canais do template e um botao por familia de reacao (r_...)
#   solido, volume, tinta, borra, pixels: titulo da capa em solido, silhueta inflada e medidas da foto
import math
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector
import tpl_core as K, tpl_params as C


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


def grava(valores):
    """Um valor por quadro em cada canal, por K.estado. Chamar por ultimo: os botoes ficam sem chave, para o dono mexer."""
    C.CANAIS = tuple(valores)
    for i in range(len(next(iter(valores.values())))):
        K.estado({c: v[i] for c, v in valores.items()}, i + 1)


# ---------------- as tres cameras do motor ----------------
CAMERAS = ('cam', 'cam_baixa', 'cam_macro')               # as de job_anim.animar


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
