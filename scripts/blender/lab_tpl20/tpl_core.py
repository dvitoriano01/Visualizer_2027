# TPL20 - nucleo comum: materiais PBR realistas, LEDs reativos e sequenciais, neblina, agua, luzes, camera, cena.
# REUSO: contrato de canais/grupos e bloom/camera do T3 (lab_t3_galeria t3_lib / 04_camera_render). Headless, sem addons.
import bpy, bmesh, math, random
from mathutils import Vector
import tpl_params as C


# ---------- organizacao ----------
def colecao(nome):
    c = bpy.data.collections.get(nome)
    if not c:
        c = bpy.data.collections.new(nome)
        bpy.context.scene.collection.children.link(c)
    return c


def obj(nome, mesh, col, loc=(0, 0, 0), rot=(0, 0, 0), esc=(1, 1, 1), bevel=0.0, suave=False):
    o = bpy.data.objects.new(nome, mesh)
    colecao(col).objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, rot, esc
    if bevel:
        m = o.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 2, 'ANGLE'
    if suave:
        for p in mesh.polygons:
            p.use_smooth = True
    return o


def malha(nome, verts, faces, mat=None):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    if mat:
        me.materials.append(mat)
    return me


def caixa(nome, dim, mat=None):
    x, y, z = (d / 2 for d in dim)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return malha(nome, v, f, mat)


def toro(nome, R, r, mat=None, seg=96, seg_r=10):
    """Toro no plano XZ (eixo = Y), centro na origem."""
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        cx, cz = math.cos(a) * R, math.sin(a) * R
        for j in range(seg_r):
            b = 2 * math.pi * j / seg_r
            rr = R + r * math.cos(b)
            v.append((math.cos(a) * rr, r * math.sin(b), math.sin(a) * rr))
    for i in range(seg):
        for j in range(seg_r):
            a0, a1 = i, (i + 1) % seg
            b0, b1 = j, (j + 1) % seg_r
            f.append((a0 * seg_r + b0, a1 * seg_r + b0, a1 * seg_r + b1, a0 * seg_r + b1))
    me = malha(nome, v, f, mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


def cilindro_interno(nome, R, comp, mat=None, seg=96, y0=0.0):
    """Casca cilindrica (eixo Y) com normais para DENTRO."""
    v = []
    for k in range(2):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((math.cos(a) * R, y0 + k * comp, math.sin(a) * R))
    f = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    me = malha(nome, v, f, mat)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# ---------- audio ----------
def bands():
    e = bpy.data.objects.get('AUDIO_BANDS')
    if not e:
        e = bpy.data.objects.new('AUDIO_BANDS', None)
        bpy.context.scene.collection.objects.link(e)
        for c in C.CANAIS:
            e[c] = 0.0
    return e


def driver(alvo, caminho, expr, ganho=1.0, piso=0.0, idx=-1):
    """alvo.caminho = piso + ganho * (expr), expr sobre os canais do AUDIO_BANDS (so min/max/abs/+-*/)."""
    d = (alvo.driver_add(caminho, idx) if idx >= 0 else alvo.driver_add(caminho)).driver
    for c in C.CANAIS:
        if c in expr:
            v = d.variables.new()
            v.name, v.type = c, 'SINGLE_PROP'
            v.targets[0].id = bands()
            v.targets[0].data_path = '["%s"]' % c
    d.expression = '%r + %r*(%s)' % (float(piso), float(ganho), expr)


def grupo(g):
    return C.GRUPOS[g]


def expr_onda(i, n, larg=2.5):
    """Pulso que corre i=0..n-1 conforme a fase 'onda' (0..1): LED sequencial."""
    d = 'abs(onda*%d-%d)' % (n, i)
    return 'max(0,1-min(%s,%d-%s)/%r)' % (d, n, d, float(larg))


# ---------- materiais ----------
def pbr(nome, cor, metal=0.0, rug=0.5, spec=0.5):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rug
    return m


def _no(m, tipo, **kw):
    n = m.node_tree.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def metal_escovado(nome, cor=(0.12, 0.125, 0.14), rug=0.32, escala=40.0):
    """Metal com anisotropia falsa: ruido esticado na rugosidade + bump fino (nunca liso/plastico)."""
    m = pbr(nome, cor, 0.92, rug)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord')
    mp = _no(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (escala, 1.0, escala * 0.05)
    ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 8.0; ns.inputs['Detail'].default_value = 8.0
    rp = _no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value = rug * 0.55; rp.inputs['To Max'].default_value = rug * 1.35
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], rp.inputs['Value'])
    nt.links.new(rp.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def painel_escuro(nome, cor=(0.018, 0.02, 0.026), escala=6.0):
    """Parede/casca: tijolo grande em relevo suave, rugosidade variavel (reflete a luz dos LEDs)."""
    m = pbr(nome, cor, 0.3, 0.5)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord')
    br = _no(m, 'ShaderNodeTexBrick'); br.inputs['Scale'].default_value = escala
    br.inputs['Mortar Size'].default_value = 0.015; br.inputs['Brick Width'].default_value = 1.4
    br.inputs['Row Height'].default_value = 0.5
    ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3.0; ns.inputs['Detail'].default_value = 10.0
    rp = _no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value = 0.25; rp.inputs['To Max'].default_value = 0.8
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], rp.inputs['Value']); nt.links.new(rp.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def piso_molhado(nome, cor=(0.012, 0.013, 0.017), poca=0.5, escala=2.2):
    """Piso escuro com POCAS: rugosidade 0.02 nas pocas e 0.4 no seco; microrelevo. Reflete tudo (raytracing)."""
    m = pbr(nome, cor, 0.1, 0.1)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord')
    ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = escala; ns.inputs['Detail'].default_value = 6.0
    cr = _no(m, 'ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 1 - poca - 0.06, 1 - poca + 0.06
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (0.40, 0.40, 0.40, 1), (0.02, 0.02, 0.02, 1)
    ns2 = _no(m, 'ShaderNodeTexNoise'); ns2.inputs['Scale'].default_value = 22.0; ns2.inputs['Detail'].default_value = 4.0
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.025; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector']); nt.links.new(tc.outputs['Object'], ns2.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Roughness'])
    nt.links.new(ns2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def agua(nome, cor=(0.01, 0.04, 0.06), rug=0.015):
    """Agua: vidro escuro com refracao leve e reflexo forte (IOR 1,33); ondulacao vem da geometria (Ocean)."""
    m = pbr(nome, cor, 0.0, rug)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['IOR'].default_value = 1.33
    for k in ('Transmission Weight',):
        if k in b.inputs:
            b.inputs[k].default_value = 0.85
    return m


def emissivo(nome, cor, expr, ganho=6.0, piso=0.0, base=(0.01, 0.01, 0.012)):
    m = pbr(nome, base, 0.0, 0.35)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*cor, 1)
    driver(b.inputs['Emission Strength'], 'default_value', expr, ganho, piso)
    return m


def led_seq(nome, cor, i, n, ganho=9.0, larg=2.5, base_expr='0.25*base + 0.5*kick*kick + 0.6*drop'):
    """LED que acende em sequencia (onda) + piso ambiente + reacao ao kick/drop."""
    return emissivo(nome, cor, '%s + 1.3*%s' % (base_expr, expr_onda(i, n, larg)), ganho)


# ---------- luz / atmosfera ----------
def luz(nome, tipo, loc, alvo, cor, expr, watts, tam=(2, 2), col='luzes', sombra=True):
    l = bpy.data.lights.new(nome, tipo)
    l.color = cor
    l.use_shadow = sombra
    if tipo == 'AREA':
        l.shape, l.size, l.size_y = 'RECTANGLE', tam[0], tam[1]
    elif tipo == 'POINT':
        l.shadow_soft_size = tam[0]
    o = bpy.data.objects.new(nome, l)
    colecao(col).objects.link(o)
    o.location = loc
    if alvo is not None:
        o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    driver(l, 'energy', expr, watts, watts * 0.08)
    return o


def neblina(nome, centro, dim, cor, dens=0.012, expr='baixo*baixo + 0.2*drop', ganho=0.02, aniso=0.35):
    """Caixa de volume (Principled Volume) com densidade reativa; luzes com volume scatter dao os feixes."""
    me = caixa(nome, dim)
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    pv = nt.nodes.new('ShaderNodeVolumePrincipled'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv.inputs['Color'].default_value = (*cor, 1)
    pv.inputs['Anisotropy'].default_value = aniso
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    driver(pv.inputs['Density'], 'default_value', expr, ganho, dens)
    me.materials.append(m)
    o = obj(nome, me, 'atmosfera', loc=centro)
    o.display_type = 'BOUNDS'
    o.visible_shadow = False
    return o


def mundo(cor=(0.002, 0.004, 0.01), forca=1.0):
    w = bpy.data.worlds.new('mundo'); w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*cor, 1); bg.inputs['Strength'].default_value = forca
    bpy.context.scene.world = w
    return w


# ---------- cena / camera ----------
def camera(loc, alvo, formato, lente=None, shift_y=0.0):
    F = C.FORMATOS[formato]
    cam = bpy.data.cameras.new('cam')
    cam.lens, cam.sensor_width, cam.shift_y = lente or F['lente'], 36.0, shift_y
    o = bpy.data.objects.new('cam', cam)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    return o


def render_setup(formato, motor='EEVEE'):
    sc = bpy.context.scene
    F = C.FORMATOS[formato]
    sc.render.resolution_x, sc.render.resolution_y = F['res']
    sc.render.fps = C.P['fps']
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = C.P['exposicao']
    if motor == 'CYCLES':
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = C.P['amostras']
        sc.cycles.use_denoising = True
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for tipo in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = tipo
            except TypeError:
                continue
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == tipo
            sc.cycles.device = 'GPU'
            break
    else:
        sc.render.engine = 'BLENDER_EEVEE'
        e = sc.eevee
        e.taa_render_samples = C.P['amostras']
        e.use_raytracing = True
        e.ray_tracing_options.resolution_scale = '1'
        e.volumetric_start, e.volumetric_end = 0.5, 90.0
        e.volumetric_tile_size = '2'
        e.volumetric_samples = 128
        e.use_volumetric_shadows = True
    B = C.P.get('bloom')
    if B:
        nt = bpy.data.node_groups.new('composicao', 'CompositorNodeTree')
        sc.compositing_node_group = nt
        nt.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = nt.nodes.new('CompositorNodeRLayers')
        gl = nt.nodes.new('CompositorNodeGlare')
        out = nt.nodes.new('NodeGroupOutput')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value = B['limiar']
        gl.inputs['Strength'].default_value = B['forca']
        gl.inputs['Size'].default_value = B['tamanho']
        nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
        nt.links.new(gl.outputs['Image'], out.inputs['Image'])


def estado(nome_ou_dict, frame=1):
    """Grava um estado de canais no AUDIO_BANDS (1 quadro) para quadros de prova."""
    e = bands()
    v = dict(C.ESTADOS)[nome_ou_dict] if isinstance(nome_ou_dict, str) else nome_ou_dict
    for c in C.CANAIS:
        e[c] = float(v[c])
        e.keyframe_insert('["%s"]' % c, frame=frame)
