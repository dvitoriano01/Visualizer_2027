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
    mult = float(C.P.get('fog_mult', 1.0))
    base = nt.nodes.new('ShaderNodeValue')                       # densidade reativa (driver) x ruido x altura
    driver(base.outputs[0], 'default_value', expr, ganho * mult, dens * mult)
    if C.P.get('fog_ruido', True):
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.6, 1.0)
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value, ns.inputs['Roughness'].default_value = 0.55, 5.0, 0.6
        rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs['From Min'].default_value, rg.inputs['From Max'].default_value = 0.30, 0.75
        rg.inputs['To Min'].default_value, rg.inputs['To Max'].default_value = 0.05, 2.4
        sz = nt.nodes.new('ShaderNodeSeparateXYZ')
        al = nt.nodes.new('ShaderNodeMapRange')                   # nevoa mais densa perto do chao, rala em cima
        al.inputs['From Min'].default_value, al.inputs['From Max'].default_value = 0.0, dim[2] * 0.9
        al.inputs['To Min'].default_value, al.inputs['To Max'].default_value = 1.8, 0.35
        m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
        nt.links.new(geo.outputs['Position'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], ns.inputs['Vector']); nt.links.new(ns.outputs['Fac'], rg.inputs['Value'])
        nt.links.new(geo.outputs['Position'], sz.inputs['Vector']); nt.links.new(sz.outputs['Z'], al.inputs['Value'])
        nt.links.new(base.outputs[0], m1.inputs[0]); nt.links.new(rg.outputs['Result'], m1.inputs[1])
        nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(al.outputs['Result'], m2.inputs[1])
        nt.links.new(m2.outputs[0], pv.inputs['Density'])
    else:
        nt.links.new(base.outputs[0], pv.inputs['Density'])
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
        sc.cycles.samples = min(C.CYCLES_MAX, C.P['amostras'])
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


# ---------- CAMADA CINEMA (12-10): DOF de objetivas reais, glow, dispersao, neblina global, poeira de bokeh, Cycles ----------
# Tecnica herdada do Artifact_Ico (aprovado pelo usuario em 12-01, S&T): foco no heroi, f/1.1-1.8, 7 laminas, glow + aberracao 0.025,
# neblina volumetrica global (aniso 0.35) e pontos de luz flutuando. Parametros em P['lente'].
def centro_heroi(col='heroi'):
    bpy.context.view_layer.update()
    c = bpy.data.collections.get(col)
    pts = [o.matrix_world.translation.copy() for o in (c.all_objects if c else []) if o.type == 'MESH']
    if not pts:
        return None
    s = Vector((0, 0, 0))
    for p in pts:
        s += p
    return s / len(pts)


def foco_empty(foco):
    e = bpy.data.objects.get('foco_heroi')
    if not e:
        e = bpy.data.objects.new('foco_heroi', None)
        colecao('camera').objects.link(e)
    e.location = foco
    return e


def configura_lente(cd, foco_obj, fstop, lente=None, blades=7):
    if lente:
        cd.lens = lente
    if fstop < 0.5 and cd.sensor_width < 50:                     # grande formato (mesmo enquadramento, bokeh 2x): so p/ plateias desfocadas
        cd.sensor_width *= 2.0; cd.lens *= 2.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = blades
    cd.dof.aperture_rotation = 0.3
    if foco_obj is not None:
        cd.dof.focus_object = foco_obj


def poeira(foco, n=240, raio=7.0, cor=(1.0, 0.93, 0.82), forca=5.0, semente=7):
    """Pontos de luz flutuando (bokeh): 3 camadas (uma malha cada) com deriva lenta propria (drivers por frame)."""
    from mathutils import Matrix
    rng = random.Random(semente)
    for camada in range(3):
        bm = bmesh.new()
        for _ in range(n // 3):
            p = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.35, 1))) * raio
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.008, 0.028) * (1 + 0.5 * camada),
                                       matrix=Matrix.Translation(p))
        me = bpy.data.meshes.new('poeira%d' % camada); bm.to_mesh(me); bm.free()
        m = bpy.data.materials.new('poeira%d' % camada); m.use_nodes = True
        nt = m.node_tree
        for nn in list(nt.nodes):
            nt.nodes.remove(nn)
        em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
        em.inputs['Color'].default_value = (*cor, 1); em.inputs['Strength'].default_value = forca * (0.6 + 0.4 * camada)
        nt.links.new(em.outputs[0], out.inputs['Surface'])
        me.materials.append(m)
        o = bpy.data.objects.new('poeira%d' % camada, me)
        colecao('poeira').objects.link(o)
        o.location = foco
        o.visible_shadow = False
        for ax, (a, per) in enumerate(((0.35, 311), (0.25, 457), (0.30, 389))):
            d = o.driver_add('location', ax).driver
            d.type = 'SCRIPTED'
            d.expression = '%.3f + %.2f*sin(frame/%.1f + %d)' % (foco[ax], a * (1 + camada), per / (1 + camada) / 10.0, camada * 2 + ax)


def cinema(cam, foco=None, fstop=None, dispersao=None, vinheta=None, grade=True, cam_extra=(), spec=None):
    """Camada de cinema sem mexer na cena: DOF no heroi, Cycles com indireta/volume, neblina global, poeira de bokeh, pos-processamento."""
    L = dict(fstop=1.8, dispersao=0.022, vinheta=0.45, fog_global=0.008, poeira=240, distorcao=0.012, cy=True, pos=True, dof=True)
    L.update(C.P.get('lente', {}))
    fam = (spec or {}).get('familia', '')
    if fam in ('helice', 'esfera'):
        L.setdefault('rampa', (0.72, 0.92)); pass
    if fam not in ('aneis', 'corredor'):                      # mundos abertos: neblina global de mundo apaga a cena (planeta, galeria); a local basta
        L['fog_global'] = 0
    if fstop is None:                                         # abertura por familia: heroi grande e perto = mais fechado
        fstop = {'esfera': 0.1, 'helice': 0.5, 'planeta': 5.6, 'lua': 5.6, 'evolucao': 4.0}.get(fam, L['fstop'])
    fstop = fstop if fstop is not None else L['fstop']
    dispersao = dispersao if dispersao is not None else L['dispersao']
    vinheta = vinheta if vinheta is not None else L['vinheta']
    sc = bpy.context.scene
    try:
        sc.view_settings.exposure += float((spec or {}).get('ev', 0.0))      # ajuste fino de exposicao por template
    except Exception:
        pass
    foco = foco if foco is not None else centro_heroi()
    if foco is None:
        bpy.context.view_layer.update()
        foco = cam.matrix_world.translation + (cam.matrix_world.to_quaternion() @ Vector((0, 0, -9.0)))
    try:                                                          # heroi grande: focar na SUPERFICIE voltada a camera, nao no centro
        hc = bpy.data.collections.get('heroi')
        if hc and len(hc.all_objects):
            gr = max((o for o in hc.all_objects if o.type == 'MESH'), key=lambda o: max(o.dimensions))
            r = 0.5 * max(gr.dimensions) * 0.85
            d = (cam.matrix_world.translation - Vector(foco))
            if r < d.length * 0.8 and r > 0.3:
                foco = Vector(foco) + d.normalized() * r
    except Exception:
        pass
    fe = foco_empty(foco)
    for c in ((cam,) + tuple(cam_extra) if L['dof'] else ()):
        configura_lente(c.data, fe, fstop)
    if L['fog_global'] > 0 and sc.world and sc.world.use_nodes:
        try:
            wn = sc.world.node_tree
            vs = wn.nodes.new('ShaderNodeVolumeScatter')
            vs.inputs['Density'].default_value, vs.inputs['Anisotropy'].default_value = L['fog_global'], 0.35
            vs.inputs['Color'].default_value = (0.62, 0.72, 0.78, 1)
            wn.links.new(vs.outputs[0], wn.nodes['World Output'].inputs['Volume'])
        except Exception as e:
            print('TPL cinema: neblina global:', str(e)[:80], flush=True)
    if L['poeira']:
        try:
            r = max(4.0, min((Vector(foco) - cam.location).length * 0.9, 16.0))
            poeira(Vector(foco), n=int(L['poeira']), raio=r)
        except Exception as e:
            print('TPL cinema: poeira:', str(e)[:80], flush=True)
    if sc.render.engine == 'CYCLES' and L['cy']:
        cy = sc.cycles
        cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.02
        cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.volume_bounces = 10, 4, 6, 6, 3
        cy.sample_clamp_indirect, cy.sample_clamp_direct = 6.0, 40.0
        cy.use_denoising = True
        try:
            cy.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
    try:
        if not L['pos']:
            return
        B = C.P.get('bloom') or dict(limiar=1.0, forca=0.5, tamanho=0.6)
        nt = bpy.data.node_groups.new('composicao_cinema', 'CompositorNodeTree')
        sc.compositing_node_group = nt
        nt.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl, out = nt.nodes.new('CompositorNodeRLayers'), nt.nodes.new('NodeGroupOutput')
        gl = nt.nodes.new('CompositorNodeGlare')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value, gl.inputs['Strength'].default_value, gl.inputs['Size'].default_value = B['limiar'], B['forca'], B['tamanho']
        base_img = rl.outputs['Image']
        pc = bpy.data.collections.get('plateia')
        if pc is not None and len(pc.all_objects) and L.get('blur_plateia', 0):
            try:                                                  # pessoas = blockout: desfoque por profundidade so no que esta perto (plateia)
                bpy.context.view_layer.use_pass_z = True
                dist = (Vector(foco) - cam.matrix_world.translation).length; print('TPL blur plateia dist', round(dist, 1), flush=True)
                bs = nt.nodes.new('CompositorNodeBlur')
                larg = sc.render.resolution_x * sc.render.resolution_percentage / 100.0
                tam = float(L.get('blur_plateia', 1)) * 0.011 * larg
                try:
                    bs.inputs['Size'].default_value = (tam, tam)
                except Exception:
                    bs.inputs['Size'].default_value = tam
                nt.links.new(rl.outputs['Image'], bs.inputs['Image'])
                mr = nt.nodes.new('ShaderNodeMapRange')
                mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = dist * L.get('rampa', (0.50, 0.66))[0], dist * L.get('rampa', (0.50, 0.66))[1]
                mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1.0, 0.0
                mr.clamp = True
                nt.links.new(rl.outputs['Depth'], mr.inputs['Value'])
                mp = nt.nodes.new('ShaderNodeMix'); mp.data_type = 'RGBA'
                bm_ = nt.nodes.new('CompositorNodeBlur')              # suaviza a borda da mascara: sem isso a silhueta continua nitida
                try:
                    bm_.inputs['Size'].default_value = (tam * 0.8, tam * 0.8)
                except Exception:
                    bm_.inputs['Size'].default_value = tam * 0.8
                nt.links.new(mr.outputs['Result'], bm_.inputs['Image'])
                nt.links.new(bm_.outputs['Image'], mp.inputs['Factor'])
                nt.links.new(rl.outputs['Image'], mp.inputs['A']); nt.links.new(bs.outputs['Image'], mp.inputs['B'])
                base_img = mp.outputs['Result']
            except Exception as e:
                print('TPL cinema: blur plateia:', str(e)[:100], flush=True)
        nt.links.new(base_img, gl.inputs['Image'])
        ult = gl.outputs['Image']
        ld = nt.nodes.new('CompositorNodeLensdist')
        ld.inputs['Dispersion'].default_value, ld.inputs['Distortion'].default_value = dispersao, L['distorcao']
        nt.links.new(ult, ld.inputs['Image']); ult = ld.outputs['Image']
        if grade:
            cb = nt.nodes.new('CompositorNodeColorBalance')
            try:
                cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
                cb.inputs['Lift'].default_value = (0.96, 0.98, 1.04, 1.0)
                cb.inputs['Gain'].default_value = (1.04, 1.02, 0.98, 1.0)
            except Exception:
                pass
            nt.links.new(ult, cb.inputs['Image']); ult = cb.outputs['Image']
        if vinheta:
            mk = nt.nodes.new('CompositorNodeEllipseMask')
            mk.inputs['Size'].default_value = (0.92, 0.92)
            bl = nt.nodes.new('CompositorNodeBlur')
            try:
                bl.inputs['Size'].default_value = (160.0, 160.0)
            except Exception:
                bl.inputs['Size'].default_value = 160.0
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = vinheta
            nt.links.new(mk.outputs['Mask'], bl.inputs['Image'])
            nt.links.new(ult, mx.inputs['A']); nt.links.new(bl.outputs['Image'], mx.inputs['B'])
            ult = mx.outputs['Result']
        nt.links.new(ult, out.inputs['Image'])
    except Exception as e:
        print('TPL cinema: pos-processamento parcial:', str(e)[:120], flush=True)


# ---------- penumbra de plateia (pessoas vistas como bloco: escurece as fileiras proximas e suaviza o brilho) ----------
def penumbra(m, y0=3.0, y1=22.0, minimo=0.30, spec_min=0.25):
    """Multiplica Base Color (e o reflexo) por uma rampa em Y de mundo: fileiras da frente quase sem luz, o fundo some na nevoa."""
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    ent = b.inputs['Base Color']
    ge = nt.nodes.new('ShaderNodeNewGeometry')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(ge.outputs['Position'], sp.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = y0, y1
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = minimo, 1.0
    nt.links.new(sp.outputs['Y'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0
    if ent.is_linked:
        src = ent.links[0].from_socket
        nt.links.new(src, mx.inputs[6])
    else:
        mx.inputs[6].default_value = ent.default_value
    cg = nt.nodes.new('ShaderNodeCombineColor')
    for k in ('Red', 'Green', 'Blue'):
        nt.links.new(mr.outputs['Result'], cg.inputs[k])
    nt.links.new(cg.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], ent)
    sm = nt.nodes.new('ShaderNodeMapRange')
    sm.inputs['From Min'].default_value, sm.inputs['From Max'].default_value = y0, y1
    sm.inputs['To Min'].default_value, sm.inputs['To Max'].default_value = spec_min * 0.5, 0.5
    nt.links.new(sp.outputs['Y'], sm.inputs['Value'])
    nt.links.new(sm.outputs['Result'], b.inputs['Specular IOR Level'])
    return m
