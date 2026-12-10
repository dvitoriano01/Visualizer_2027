# TPL20 - helpers da familia HELICE (EXPERIMENT 2026-12-10). Tecnica das refs 11/12 (so mecanismo, nada de visual):
# elemento GIGANTE flutuando no escuro sobre uma plateia em silhueta, feixes volumetricos subindo, fumaca baixa.
# Geometria do heroi = UMA malha com shape keys ('abre', 'torce') ligadas por driver ao AUDIO_BANDS: o mesmo .blend
# reage a qualquer audio (regra 7). Materiais em fatias ao longo do comprimento -> LED sequencial pela 'onda'.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C


# ---------- materiais ----------
def conta(nome, cor, expr, ganho=8.0, tinta=0.06):
    """Conta brilhante: vidro denso com emissao INTERNA (a emissao e mais forte de frente, borda escura),
    rugosidade variavel por ruido, verniz e microrelevo. Nada de plastico liso."""
    m = K.pbr(nome, tuple(c * tinta for c in cor), 0.0, 0.2)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    for k, v in (('Transmission Weight', 0.2), ('Coat Weight', 1.0), ('Coat Roughness', 0.04), ('IOR', 1.52)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    tc = K._no(m, 'ShaderNodeTexCoord')
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 7.0; ns.inputs['Detail'].default_value = 9.0
    rp = K._no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value = 0.06; rp.inputs['To Max'].default_value = 0.38
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.01
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], rp.inputs['Value']); nt.links.new(rp.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # emissao interna: Layer Weight (Facing) -> nucleo claro, borda apagada (le como luz DENTRO da conta)
    lw = K._no(m, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
    inv = K._no(m, 'ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = K._no(m, 'ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    nt.links.new(inv.outputs[0], pw.inputs[0])
    mul = K._no(m, 'ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(pw.outputs[0], mul.inputs[0])
    K.driver(mul.inputs[1], 'default_value', expr, ganho, 0.0)
    b.inputs['Emission Color'].default_value = (*cor, 1)
    nt.links.new(mul.outputs[0], b.inputs['Emission Strength'])
    return m


def silhueta(nome='silhueta'):
    m = K.pbr(nome, (0.006, 0.006, 0.007), 0.0, 0.62)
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
    v, f = [], []
    for k in (-1.0, 1.0):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append(Vector((k, math.cos(a), math.sin(a))))
    f = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    return v, f


class Montador:
    """Junta pecas (vertices ja transformados) numa malha; depois grava estados extras como shape keys."""
    def __init__(self):
        self.v, self.f, self.mi = [], [], []

    def peca(self, base, M, mat):
        v0, f0 = base
        o = len(self.v)
        self.v += [M @ p for p in v0]
        self.f += [tuple(i + o for i in q) for q in f0]
        self.mi += [mat] * len(f0)

    def malha(self, nome, mats):
        me = K.malha(nome, [tuple(p) for p in self.v], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        for p in me.polygons:
            p.use_smooth = True
        return me


def shape_keys(o, estados, drivers):
    """estados: {nome: lista de Vector}; drivers: {nome: expr sobre canais}. Valor da key = min(1, expr)."""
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


def pulso_escala(o, expr, ganho):
    for i in range(3):
        K.driver(o, 'scale', expr, ganho, 1.0, idx=i)


# ---------- plateia, feixes, fumaca ----------
def plateia(rnd, faixa_x, faixa_y, n, cor_cel, col='plateia', palco=(0.0, 20.0)):
    """Silhuetas (corpo + cabeca + bracos) instanciadas de 3 malhas; ~30% com celular aceso no alto."""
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
