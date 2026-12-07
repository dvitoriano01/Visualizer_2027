# C4 — o nosso ICO (padrao do Space & Time) em passes de luz separados, para compor dentro da foto.
# ORIGEM da geometria: C:/Projetos/SpaceAndTime/scripts/blender/artifact/02_artifact.py (KIND=ico), SEM o anel.
# Passes (somaveis em linear): esq, dir (metal iluminado de cada lado), fios, nucleo e, com capa, capa.
# Uso: blender -b --factory-startup --python c4_ico.py -- <pasta> <poses> <cx> <cy> <meia_largura> [capa=<img>]
#   cx, cy, meia_largura em fracao da tela (os mesmos do simbolo em c4_params). poses cobrem 72 graus (simetria do ico).
import os, sys, math, bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from c4_params import P, ICO

a = sys.argv[sys.argv.index('--') + 1:]
saida, poses, cx, cy, meia = a[0], int(a[1]), float(a[2]), float(a[3]), float(a[4])
capa = next((v.split('=', 1)[1] for v in a[5:] if v.startswith('capa=')), None)
for v in a[5:]:                                           # sobrepoe parametros do ICO: chave=valor
    k, _, x = v.partition('=')
    if k in ICO:
        ICO[k] = float(x)
W, H = P['largura'], P['altura']
os.makedirs(saida, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def mat(nome, base=(0, 0, 0), metal=0.0, rough=0.5):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    b.inputs['Emission Strength'].default_value = 0.0
    return m


def forca(m, v):
    if m.name == 'M_CoreLight':
        nt, soq = m.node_tree, m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        if v:
            nt.links.new(nt.nodes['Map Range'].outputs['Result'], soq)
        else:
            for lk in list(soq.links):
                nt.links.remove(lk)
            soq.default_value = 0.0
        return
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v


def obj(nome, me, pai):
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.parent = pai
    return o


def ico(raio, esp, nome, material, pai):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=raio)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = obj(nome, me, pai)
    w = o.modifiers.new('Wire', 'WIREFRAME')
    w.thickness = esp
    w.use_replace = True
    w.use_even_offset = True
    return o


# camera igual a do relighting: na origem, olhando -Z, focal = lente * largura
cam = bpy.data.cameras.new('cam')
cam.sensor_fit = 'HORIZONTAL'
cam.sensor_width = 36.0
cam.lens = 36.0 * P['lente']
co = obj('cam', cam, None)
sc.camera = co
dist = ICO['distancia']
f_px = P['lente'] * W
R = meia * W * dist / f_px                              # raio no mundo que ocupa 'meia' da tela
centro = ((cx * W - W / 2) / f_px * dist, (H / 2 - cy * H) / f_px * dist, -dist)

raiz = obj('ICO', None, None)
raiz.location = centro
raiz.scale = (R / 1.7,) * 3
raiz.rotation_euler = (math.radians(ICO['inclinacao']), 0, 0)
eixo = obj('ICO_eixo', None, raiz)
eixo.rotation_euler = (math.radians(-90), 0, 0)         # eixo de simetria do ico (Z local) na vertical da tela

m_frame = mat('M_IcoFrame', (0.12, 0.13, 0.14), 1.0, 0.22)
m_fios = mat('M_IcoGlow', rough=0.5)
m_inner = mat('M_IcoInner', (0.05, 0.06, 0.065), 1.0, 0.3)
m_core = mat('M_CoreLight', rough=0.5)
nt = m_core.node_tree                                  # centro quente, borda saturada (como o coracao do T1)
lw = nt.nodes.new('ShaderNodeLayerWeight')
lw.inputs['Blend'].default_value = 0.4
mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Min'].default_value = 1.6
mr.inputs['To Max'].default_value = 0.12
nt.links.new(lw.outputs['Facing'], mr.inputs['Value'])
frame = ico(1.7, 0.13, 'Ico_Frame', m_frame, eixo)
glow = ico(1.7, ICO['fio_esp'], 'Ico_Glow', m_fios, eixo)
glow.scale = (ICO['fio_escala'],) * 3
inner = ico(1.0, 0.05, 'Ico_Inner', m_inner, eixo)

m_capa = None
if capa:
    # capa/logo/foto do usuario: placa hexagonal no lugar do nucleo, sempre de frente para a camera
    inner.hide_render = True
    m_capa = mat('M_Capa', rough=1.0)
    nt = m_capa.node_tree
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(capa)
    nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Emission Color'])
    lado = min(tx.image.size)
    su, sv = lado / tx.image.size[0], lado / tx.image.size[1]
    r = ICO['capa_raio']
    pts = [(r * math.cos(math.radians(60 * i + 30)), r * math.sin(math.radians(60 * i + 30)), 0.0) for i in range(6)]
    me = bpy.data.meshes.new('Capa')
    me.from_pydata(pts, [], [list(range(6))])
    uv = me.uv_layers.new()
    for i, lp in enumerate(me.loops):
        x, y, _ = pts[lp.vertex_index]
        uv.data[i].uv = (0.5 + x / (2 * r) * su, 0.5 + y / (2 * r) * sv)
    me.materials.append(m_capa)
    nucleo = obj('Capa', me, raiz)
    nucleo.location = (0, 0, ICO['capa_avanco'])          # 0 = dentro; ~1.9 = a frente da gaiola
else:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.62)
    me = bpy.data.meshes.new('Core_Light')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m_core)
    nucleo = obj('Core_Light', me, raiz)


def area(nome, pos, energia, tam):
    ld = bpy.data.lights.new(nome, 'AREA')
    ld.energy = energia
    ld.size = tam
    o = obj(nome, ld, None)
    o.location = pos
    d = [c - p for c, p in zip(centro, pos)]
    import mathutils
    o.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Y').to_euler()
    return o


E = ICO['luz_lateral'] * R * R
esq = area('L_esq', (centro[0] - 3 * R, centro[1] + 1.2 * R, centro[2] + 1.6 * R), E, 2.0 * R)
dirr = area('L_dir', (centro[0] + 3 * R, centro[1] - 0.6 * R, centro[2] + 1.2 * R), E, 2.0 * R)
ld = bpy.data.lights.new('L_nucleo', 'POINT')
ld.energy = ICO['luz_nucleo'] * R * R
ld.shadow_soft_size = 0.35 * R
nl = obj('L_nucleo', ld, None)
nl.location = centro
nucleo.visible_shadow = False

sc.render.engine = 'CYCLES'
sc.cycles.samples = ICO['amostras']
sc.cycles.use_denoising = True
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp
        pr.get_devices()
        for x in pr.devices:
            x.use = x.type == tp
        if any(x.type == tp for x in pr.devices):
            sc.cycles.device = 'GPU'
            break
    except Exception:
        pass
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = True
m = meia * W * 1.35
sc.render.use_border = True
sc.render.use_crop_to_border = False
sc.render.border_min_x = max(0.0, (cx * W - m) / W)
sc.render.border_max_x = min(1.0, (cx * W + m) / W)
sc.render.border_min_y = max(0.0, 1 - (cy * H + m) / H)
sc.render.border_max_y = min(1.0, 1 - (cy * H - m) / H)
sc.render.image_settings.file_format = 'OPEN_EXR'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '16'
sc.render.use_persistent_data = True

passes = ['esq', 'dir', 'fios', 'nucleo'] + (['capa'] if capa else [])
for i in range(poses):
    ang = math.radians(72.0 * i / poses)
    frame.rotation_euler = glow.rotation_euler = (0, 0, ang + math.radians(ICO['fase']))
    inner.rotation_euler = (0, 0, -ang)
    for p in passes:
        esq.hide_render = p != 'esq'
        dirr.hide_render = p != 'dir'
        nl.hide_render = p != 'nucleo'
        forca(m_fios, 1.0 if p == 'fios' else 0.0)
        forca(m_core, 1.0 if p == 'nucleo' else 0.0)
        if m_capa:
            forca(m_capa, 1.0 if p == 'capa' else 0.0)
        sc.render.filepath = os.path.join(saida, 'pose%03d_%s.exr' % (i, p))
        bpy.ops.render.render(write_still=True)
    print('ICO pose', i + 1, '/', poses, flush=True)
print('ICO pronto', saida)
