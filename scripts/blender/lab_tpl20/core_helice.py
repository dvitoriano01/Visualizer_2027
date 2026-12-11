# TPL20 - helpers da familia HELICE (EXPERIMENT 2026-12-10, refino 12-10). Tecnica das refs 11/12 (so mecanismo, nada de visual):
# elemento GIGANTE flutuando no escuro sobre uma plateia em silhueta, feixes volumetricos subindo, fumaca baixa.
# Geometria do heroi = UMA malha com shape keys ('abre', 'torce') ligadas por driver ao AUDIO_BANDS: o mesmo .blend
# reage a qualquer audio (regra 7). O brilho que CORRE nao usa materiais em fatias: cada vertice carrega 'tpos' (0..1 ao
# longo da helice), 'lado' (fita/fio A ou B) e 'var' (variacao por peca); o pulso e calculado em nos pela fase 'onda'.
# => poucos materiais (compilacao rapida) e pulso continuo, sem degraus.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C


# ---------- nos auxiliares ----------
def _attr(m, nome):
    n = K._no(m, 'ShaderNodeAttribute'); n.attribute_name = nome; n.attribute_type = 'GEOMETRY'
    return n


def _mat(m, op, a=None, b=None, c=None, clamp=False):
    n = K._no(m, 'ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            m.node_tree.links.new(v, n.inputs[i])
    return n.outputs[0]


def _onda_nos(m, ncyc=2.0, larg=0.085, expr='onda'):
    """Saida 0..1: pulso que corre ao longo de 'tpos'; ncyc pulsos por helice; andam com a fase 'onda' (driver)."""
    tp = _attr(m, 'tpos').outputs['Fac']
    desloc = K._no(m, 'ShaderNodeMath'); desloc.operation = 'ADD'
    m.node_tree.links.new(tp, desloc.inputs[0])
    K.driver(desloc.inputs[1], 'default_value', '-(%s)' % expr, 1.0, 0.0)
    fr = _mat(m, 'FRACT', _mat(m, 'MULTIPLY', desloc.outputs[0], ncyc))
    d = _mat(m, 'MINIMUM', fr, _mat(m, 'SUBTRACT', 1.0, fr))                 # distancia ao pico (0..0.5)
    w = _mat(m, 'SUBTRACT', 1.0, _mat(m, 'MULTIPLY', d, 1.0 / (ncyc * larg)), clamp=True)
    return _mat(m, 'POWER', w, 1.7)


def _cor_lado(m, cor_a, cor_b):
    mx = K._no(m, 'ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (*cor_a, 1)
    mx.inputs['B'].default_value = (*cor_b, 1)
    m.node_tree.links.new(_attr(m, 'lado').outputs['Fac'], mx.inputs['Factor'])
    return mx.outputs['Result']


def _valor(m, expr):
    v = K._no(m, 'ShaderNodeValue')
    K.driver(v.outputs[0], 'default_value', expr, 1.0, 0.0)
    return v.outputs[0]


# ---------- materiais ----------
def perola(nome, cor_a, cor_b, expr_base, ganho=7.0, expr_onda='onda', ncyc=2.0):
    """Conta de vidro leitoso/perola SEM transmissao (a refracao do EEVEE fazia o crescente escuro): base tingida,
    subsurface leve, verniz, rugosidade variavel por conta ('var') + ruido; emissao INTERNA (nucleo, halo de borda)
    = emissao de base + pulso que corre."""
    m = K.pbr(nome, (0.03, 0.03, 0.035), 0.0, 0.2)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for k, v in (('Coat Weight', 1.0), ('Coat Roughness', 0.03), ('IOR', 1.45), ('Subsurface Weight', 0.25),
                 ('Subsurface Scale', 0.3), ('Specular IOR Level', 0.7)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    tint = K._no(m, 'ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1.0
    tint.inputs['A'].default_value = (0.09, 0.09, 0.10, 1)
    nt.links.new(_cor_lado(m, cor_a, cor_b), tint.inputs['B'])
    nt.links.new(tint.outputs['Result'], b.inputs['Base Color'])
    v = _attr(m, 'var').outputs['Fac']
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 14.0; ns.inputs['Detail'].default_value = 6.0
    nt.links.new(K._no(m, 'ShaderNodeTexCoord').outputs['Object'], ns.inputs['Vector'])
    rug = _mat(m, 'ADD', _mat(m, 'MULTIPLY_ADD', v, 0.24, 0.06), _mat(m, 'MULTIPLY', ns.outputs['Fac'], 0.10))
    nt.links.new(rug, b.inputs['Roughness'])
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.008
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # emissao interna: nucleo (1-fresnel)^1.5 + halo 0.35*fresnel
    ge = K._no(m, 'ShaderNodeNewGeometry')
    dp = K._no(m, 'ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
    nt.links.new(ge.outputs['Normal'], dp.inputs[0]); nt.links.new(ge.outputs['Incoming'], dp.inputs[1])
    ndv = _mat(m, 'ABSOLUTE', dp.outputs['Value'])                          # 1 no centro da conta, 0 na borda
    forma = _mat(m, 'ADD', _mat(m, 'MULTIPLY', _mat(m, 'POWER', ndv, 1.8), 1.0),
                 _mat(m, 'MULTIPLY', _mat(m, 'POWER', _mat(m, 'SUBTRACT', 1.0, ndv), 3.0), 0.5))     # nucleo + halo de borda
    pulso = _mat(m, 'MULTIPLY_ADD', _onda_nos(m, ncyc, 0.085, expr_onda), 1.6, _valor(m, expr_base))
    fraca = _mat(m, 'MULTIPLY_ADD', v, -0.35, 1.15)                       # contas com var alto: ate 30% mais fracas
    forca = _mat(m, 'MULTIPLY', _mat(m, 'MULTIPLY', _mat(m, 'MULTIPLY', pulso, fraca), ganho), forma)
    mc = K._no(m, 'ShaderNodeMix'); mc.data_type = 'RGBA'
    mc.inputs['Factor'].default_value = 0.10                              # nucleo puxa p/ branco
    nt.links.new(_cor_lado(m, cor_a, cor_b), mc.inputs['A']); mc.inputs['B'].default_value = (1, 1, 1, 1)
    nt.links.new(mc.outputs['Result'], b.inputs['Emission Color'])
    nt.links.new(forca, b.inputs['Emission Strength'])
    return m


def led_attr(nome, cor_a, cor_b, expr_base, ganho=8.0, expr_onda='onda', ncyc=2.0, larg=0.085, onda_ganho=1.6):
    """Emissivo simples (bastoes, tracos, bordas): cor por 'lado'; brilho = base + pulso que corre."""
    m = K.pbr(nome, (0.012, 0.012, 0.014), 0.0, 0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nt.links.new(_cor_lado(m, cor_a, cor_b), b.inputs['Emission Color'])
    e = _mat(m, 'MULTIPLY', _mat(m, 'MULTIPLY_ADD', _onda_nos(m, ncyc, larg, expr_onda), onda_ganho, _valor(m, expr_base)), ganho)
    nt.links.new(e, b.inputs['Emission Strength'])
    return m


def espelho(nome, cor=(0.92, 0.94, 1.0), rug=0.05):
    """Cromo: rugosidade variavel por ruido de baixa frequencia + microrelevo. Reflete o mundo-estudio e o proprio heroi."""
    m = K.pbr(nome, cor, 1.0, rug)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    tc = K._no(m, 'ShaderNodeTexCoord')
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 2.5; ns.inputs['Detail'].default_value = 7.0
    rp = K._no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value = rug * 0.5; rp.inputs['To Max'].default_value = rug * 2.6
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], rp.inputs['Value']); nt.links.new(rp.outputs['Result'], b.inputs['Roughness'])
    ns2 = K._no(m, 'ShaderNodeTexNoise'); ns2.inputs['Scale'].default_value = 60.0; ns2.inputs['Detail'].default_value = 3.0
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.025; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(tc.outputs['Object'], ns2.inputs['Vector'])
    nt.links.new(ns2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mundo_estudio(pal, forca=1.0, luzes=5.5, horizonte=0.55):
    """Mundo com 'luzes de palco' (manchas coloridas alongadas) + brilho de horizonte: e o que o cromo/verniz refletem.
    Substitui o mundo uniforme de K.mundo (so nesta familia)."""
    w = bpy.context.scene.world
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N = nt.nodes
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, 2.2, 5.0)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.7; ns.inputs['Detail'].default_value = 1.0
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.56, 0.66
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (0, 0, 0, 1), (1, 1, 1, 1)
    nt.links.new(ns.outputs['Fac'], cr.inputs['Fac'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = (*pal['luz'], 1); mx.inputs['B'].default_value = (*pal['alt'], 1)
    nt.links.new(sp.outputs['X'], mx.inputs['Factor'])
    lz = N.new('ShaderNodeMix'); lz.data_type = 'RGBA'; lz.blend_type = 'MULTIPLY'; lz.inputs['Factor'].default_value = 1.0
    nt.links.new(cr.outputs['Color'], lz.inputs['A']); nt.links.new(mx.outputs['Result'], lz.inputs['B'])
    sv = N.new('ShaderNodeVectorMath'); sv.operation = 'SCALE'; sv.inputs['Scale'].default_value = luzes * forca
    nt.links.new(lz.outputs['Result'], sv.inputs[0])
    az = N.new('ShaderNodeMath'); az.operation = 'ABSOLUTE'; nt.links.new(sp.outputs['Z'], az.inputs[0])
    hz = N.new('ShaderNodeMapRange')
    hz.inputs['From Min'].default_value, hz.inputs['From Max'].default_value = 0.0, 0.45
    hz.inputs['To Min'].default_value, hz.inputs['To Max'].default_value = 1.0, 0.0
    nt.links.new(az.outputs[0], hz.inputs['Value'])
    hv = N.new('ShaderNodeVectorMath'); hv.operation = 'SCALE'
    hv.inputs[0].default_value = tuple(c * horizonte * forca for c in pal['nevoa'])
    nt.links.new(hz.outputs['Result'], hv.inputs['Scale'])
    ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'
    nt.links.new(sv.outputs[0], ad.inputs[0]); nt.links.new(hv.outputs[0], ad.inputs[1])
    ba = N.new('ShaderNodeVectorMath'); ba.operation = 'ADD'; ba.inputs[1].default_value = tuple(pal['fundo'])
    nt.links.new(ad.outputs[0], ba.inputs[0])
    # camera, luz difusa e volumes veem so o fundo escuro; apenas raios GLOSSY (reflexo) veem o estudio
    lp = N.new('ShaderNodeLightPath')
    mk = N.new('ShaderNodeMath'); mk.operation = 'SUBTRACT'; mk.use_clamp = True
    nt.links.new(lp.outputs['Is Glossy Ray'], mk.inputs[0]); nt.links.new(lp.outputs['Is Camera Ray'], mk.inputs[1])
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'
    cm.inputs['A'].default_value = (*pal['fundo'], 1)
    nt.links.new(mk.outputs[0], cm.inputs['Factor']); nt.links.new(ba.outputs[0], cm.inputs['B'])
    nt.links.new(cm.outputs['Result'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


def silhueta(nome='silhueta'):
    m = K.penumbra(K.pbr(nome, (0.006, 0.006, 0.007), 0.0, 0.62), 3.0, 18.0, 0.28)
    return m


# ---------- primitivas (listas de vertices/faces para montar UMA malha) ----------
def _bm_dados(bm):
    v = [x.co.copy() for x in bm.verts]
    f = [tuple(x.index for x in p.verts) for p in bm.faces]
    bm.free()
    return v, f


def esfera_base(sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    bm.verts.index_update()
    return _bm_dados(bm)


def cilindro_base(seg=10):
    """Cilindro de raio 1 ao longo de X, de -1 a 1 (sem tampas: sempre enterrado nas contas)."""
    v = []
    for k in (-1.0, 1.0):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append(Vector((k, math.cos(a), math.sin(a))))
    f = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    return v, f


class Montador:
    """Junta pecas (vertices ja transformados) numa malha; atributos por vertice tpos/lado/var; shape keys depois."""
    def __init__(self):
        self.v, self.f, self.mi = [], [], []
        self.tpos, self.lado, self.var = [], [], []
        self.sharp = set()

    def peca(self, base, M, mat, tpos=0.0, lado=0.0, var=0.0):
        v0, f0 = base
        o = len(self.v)
        self.v += [M @ p for p in v0]
        self.f += [tuple(i + o for i in q) for q in f0]
        self.mi += [mat] * len(f0)
        n = len(v0)
        self.tpos += [tpos] * n; self.lado += [lado] * n; self.var += [var] * n

    def malha(self, nome, mats, suave=True):
        me = K.malha(nome, [tuple(p) for p in self.v], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        for p in me.polygons:
            p.use_smooth = suave
        for nm, dados in (('tpos', self.tpos), ('lado', self.lado), ('var', self.var)):
            if len(dados) == len(me.vertices):
                at = me.attributes.new(nm, 'FLOAT', 'POINT')
                at.data.foreach_set('value', dados)
        if self.sharp:
            at = me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
            vals = [False] * len(me.edges)
            for i, e in enumerate(me.edges):
                if tuple(sorted(e.vertices)) in self.sharp:
                    vals[i] = True
            at.data.foreach_set('value', vals)
        return me


def shape_keys(o, estados, drivers):
    """estados: {nome: lista de Vector}; drivers: {nome: expr sobre canais}. Valor da key = expr (slider ate 2)."""
    o.shape_key_add(name='repouso', from_mix=False)
    for nome, vs in estados.items():
        sk = o.shape_key_add(name=nome, from_mix=False)
        sk.data.foreach_set('co', [c for p in vs for c in p])
        sk.slider_max = 2.0
        K.driver(sk, 'value', drivers[nome], 1.0, 0.0)


def pivo(nome, loc, rot, col='heroi'):
    e = bpy.data.objects.new(nome, None)
    K.colecao(col).objects.link(e)
    e.location, e.rotation_euler = loc, rot
    return e


# ---------- plateia, feixes, fumaca ----------
def plateia(rnd, faixa_x, faixa_y, n, cor_cel, col='plateia', palco=(0.0, 20.0)):
    """Silhuetas (corpo + cabeca + bracos) instanciadas de 3 malhas; ~32% com celular aceso no alto."""
    mat = silhueta()
    corpo = K.malha('corpo', [], [], mat)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.21, radius2=0.25, depth=1.05,
                          matrix=Matrix.Translation((0, 0, 0.55)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.26, radius2=0.12, depth=0.22,
                          matrix=Matrix.Translation((0, 0, 1.17)))           # ombros
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.115, matrix=Matrix.Translation((0, 0, 1.44)))
    bm.to_mesh(corpo); bm.free()
    for p in corpo.polygons:
        p.use_smooth = True
    braco = K.caixa('braco', (0.08, 0.08, 0.62), mat)
    cel_m = K.emissivo('celular', cor_cel, '0.6 + 0.4*base', 5.0)
    cel = K.caixa('cel', (0.075, 0.012, 0.14), cel_m)
    k = 0
    for _ in range(n):
        x, y = rnd.uniform(*faixa_x), rnd.uniform(*faixa_y)
        s = rnd.uniform(0.92, 1.1)
        o = K.obj('pessoa_%03d' % k, corpo, col, loc=(x, y, 0), rot=(0, 0, rnd.uniform(-0.4, 0.4)), esc=(s, s, s))
        o.visible_shadow = True
        if rnd.random() < 0.32:
            lado = rnd.choice((-1, 1))
            ang = rnd.uniform(-0.35, 0.35) * lado
            base = Vector((x + lado * 0.2 * s, y, 1.2 * s))
            topo = base + Vector((math.sin(ang) * 0.55, 0.0, math.cos(ang) * 0.55)) * s
            K.obj('braco_%03d' % k, braco, col, loc=(base + topo) / 2, rot=(0, ang, 0), esc=(s, s, s))
            # tela virada para o palco (a camera ve o verso escuro + o brilho na nevoa; alguns de lado)
            v = Vector((palco[0] - x, palco[1] - y, 0)).normalized()
            rz = math.atan2(v.x, v.y) + rnd.uniform(-0.9, 0.9)
            K.obj('cel_%03d' % k, cel, col, loc=topo + Vector((0, 0, 0.06)), rot=(0.25, 0, -rz))
        k += 1
    return k


def spot(nome, loc, alvo, cor, expr, watts, abertura=9.0, col='feixes', raio=0.05):
    l = bpy.data.lights.new(nome, 'SPOT')
    l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = cor, math.radians(abertura), 0.25, raio
    l.use_shadow = True
    if hasattr(l, 'volume_factor'):
        l.volume_factor = 1.0
    o = bpy.data.objects.new(nome, l)
    K.colecao(col).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    K.driver(l, 'energy', expr, watts, watts * 0.04)
    return o


def fumaca(nome, centro, dim, cor, expr_dens, dens, ganho, expr_sobe=None, sobe=0.0):
    """Fumaca baixa com ruido (nao homogenea). expr_sobe: a caixa cresce para cima (fumaca sobe com o baixo)."""
    me = K.caixa(nome, dim)
    me.transform(Matrix.Translation((0, 0, dim[2] / 2)))            # origem no chao: escala z = crescer para cima
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*cor, 1); pv.inputs['Anisotropy'].default_value = 0.45
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.22; ns.inputs['Detail'].default_value = 4.0
    nt.links.new(geo.outputs['Position'], ns.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.38, 0.72
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 0.0, 1.6
    nt.links.new(ns.outputs['Fac'], mr.inputs['Value'])
    # some para cima: gradiente pela altura local (Generated z)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sx.inputs['Vector'])
    gz = nt.nodes.new('ShaderNodeMath'); gz.operation = 'SUBTRACT'; gz.inputs[0].default_value = 1.0
    nt.links.new(sx.outputs['Z'], gz.inputs[1])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    nt.links.new(mr.outputs['Result'], m1.inputs[0]); nt.links.new(gz.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs[0], m2.inputs[0])
    K.driver(m2.inputs[1], 'default_value', expr_dens, ganho, dens)
    nt.links.new(m2.outputs[0], pv.inputs['Density'])
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    me.materials.append(m)
    o = K.obj(nome, me, 'atmosfera', loc=(centro[0], centro[1], 0.0))
    o.display_type = 'BOUNDS'; o.visible_shadow = False
    if expr_sobe:
        K.driver(o, 'scale', expr_sobe, sobe, 1.0, idx=2)
    return o
