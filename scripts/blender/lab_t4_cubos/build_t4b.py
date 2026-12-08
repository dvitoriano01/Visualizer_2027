# T4b "CUBO DE VIDRO" na galeria 3D: um heroi legivel (usuario, 2026-12-08: o T4 ficou "muito confuso").
# Calma: cubo fechado, luz dentro respirando com o som, 8 mini cubos em orbita. DROP: o cubo SE ABRE (nao explode)
# e reage na batida. Cada banda move uma coisa: kick = luz e abertura; caixa = satelites; hat = arestas; baixo = respiro.
# Uso: blender -b lab/c5/t3_capa_real.blend --python build_t4b.py -- salvar=<blend> [t0=5 seg=14]
import bpy, sys, os, math, random
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__)); VB = os.path.dirname(AQUI)
for p in (VB + '/lab_t3_galeria', VB + '/lab_c5_cubo_capa'):
    sys.path.insert(0, p)
import t3_params as C3, t3_lib, c5_texto, c5_params as P5, c5_audio, c5_cameras

T = dict(centro=(0.0, 12.0, 4.7), lado=2.1, folga=0.014, abre=0.62,        # abre = quanto as 8 pecas se afastam
         vidro=(0.42, 0.62, 1.0), aresta=(0.30, 0.45, 1.0), quente=(1.0, 0.42, 0.08), fria=(0.55, 0.20, 1.0),
         galeria=0.22,                                                      # quanto a galeria reage (o cubo manda)
         sat=6, lente=50.0, semente=5, spp=48)
rnd = random.Random(T['semente'])
kv = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x)
P5.AUDIO.update(t0=float(kv.get('t0', 5.0)), seg=float(kv.get('seg', 14.0)))
ch = c5_audio.canais(P5); nf = ch['nf']
sc = bpy.context.scene; fps = P5.AUDIO['fps']; sc.render.fps = fps; sc.frame_start, sc.frame_end = 1, nf
CENTRO = Vector(T['centro']); L = T['lado']
drop_q = next((i + 1 for i in range(nf) if ch['in_drop'][i] > 0.5), int(nf * 0.6))

for o in list(bpy.data.collections['simbolo'].objects):
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new('t4b'); sc.collection.children.link(col)


def novo(nome, dado, pai=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(nome, dado); col.objects.link(o); o.parent = pai; o.location = loc; return o


def mat(nome, cor, rug=0.4, metal=0.0, emite=0.0, vidro=0.0):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    if emite:
        b.inputs['Emission Color'].default_value = (*cor, 1); b.inputs['Emission Strength'].default_value = emite
    if vidro:
        b.inputs['Transmission Weight'].default_value = vidro; b.inputs['IOR'].default_value = 1.3
    return m


def cubo(nome, lado, material):
    h = lado / 2
    v = [(sx * h, sy * h, sz * h) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(nome); me.from_pydata(v, [], f); me.materials.append(material)
    return me


def forca(m, valor, f):
    s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; s.default_value = valor; s.keyframe_insert('default_value', frame=f)


M_vidro = mat('T4b_Vidro', T['vidro'], rug=0.04, vidro=1.0)
M_aresta = mat('T4b_Aresta', T['aresta'], emite=1.6)
M_nucleo = mat('T4b_Nucleo', T['quente'], emite=8.0)
M_sat = [mat('T4b_SatLuz_%d' % i, T['quente'] if i % 2 else T['fria'], emite=3.0) for i in range(T['sat'])]

heroi = novo('T4b_Heroi', None, loc=CENTRO)

# calma: UM cubo de vidro inteiro. Drop: ele da lugar a 8 pecas iguais que so se abrem (usuario: legivel).
def vidro_com_aresta(nome, lado, pai, loc):
    o = novo(nome, cubo(nome, lado, M_vidro), pai, loc)
    bv = o.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = lado * 0.022, 2
    a = novo(nome + '_aresta', cubo(nome + '_aresta', lado, M_aresta), o)
    wf = a.modifiers.new('fio', 'WIREFRAME'); wf.thickness, wf.use_replace = 0.016, True
    a.visible_shadow = False
    return o, a


inteiro = vidro_com_aresta('T4b_Inteiro', L, heroi, (0, 0, 0))
pecas = []
for i in (-1, 1):
    for j in (-1, 1):
        for k in (-1, 1):
            p0 = Vector((i, j, k)) * (L / 4)
            o, a = vidro_com_aresta('T4b_P_%d%d%d' % (i + 1, j + 1, k + 1), L / 2 - T['folga'], heroi, p0)
            pecas.append((o, a, p0.copy(), rnd.uniform(0.85, 1.12), Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))))

# luz de dentro
nucleo = novo('T4b_Nucleo', cubo('T4b_Nucleo', L * 0.22, M_nucleo), heroi)
bv = nucleo.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = L * 0.012, 2
ld = bpy.data.lights.new('T4b_Luz', 'POINT'); ld.shadow_soft_size, ld.color = 0.22, T['quente']
novo('T4b_Luz', ld, heroi)

# mini cubos satelites em duas orbitas inclinadas
sats = []
for i in range(T['sat']):
    lado_s = rnd.uniform(0.26, 0.44)
    s = novo('T4b_Sat_%d' % i, cubo('T4b_Sat_%d' % i, lado_s, M_vidro))
    novo('T4b_Sat_%d_aresta' % i, cubo('T4b_SatB_%d' % i, lado_s, M_aresta), s).modifiers.new('fio', 'WIREFRAME').thickness = 0.008
    novo('T4b_Sat_%d_luz' % i, cubo('T4b_SatN_%d' % i, lado_s * 0.34, M_sat[i]), s)
    anel = i % 2
    sats.append((s, 2.05 + 0.25 * anel + rnd.uniform(-0.1, 0.1), i * 2 * math.pi / T['sat'] + rnd.uniform(-0.2, 0.2),
                 Matrix.Rotation(math.radians(14 if anel else -10), 3, 'Y') @ Matrix.Rotation(math.radians(8 if anel else 16), 3, 'X'),
                 0.34 if anel else -0.27, (1.45 if anel else -1.40) + rnd.uniform(-0.2, 0.2)))   # acima e abaixo

# grade fina no chao (como na referencia), discreta
M_grade = mat('T4b_Grade', T['fria'], emite=0.9)
cu = bpy.data.curves.new('T4b_Grade', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.006
for k in range(-6, 7):
    for a, b in (((k * 0.75, -4.5), (k * 0.75, 4.5)), ((-4.5, k * 0.75), (4.5, k * 0.75))):
        s = cu.splines.new('POLY'); s.points.add(1); s.points[0].co = (*a, 0, 1); s.points[1].co = (*b, 0, 1)
cu.materials.append(M_grade)
novo('T4b_Grade', cu, loc=(CENTRO.x, CENTRO.y, 0.06))

# recorte frio para o vidro ler contra o fundo escuro
for nome, cor, pos, w in (('T4b_Rim_E', (0.25, 0.45, 1.0), (-3.6, 1.2, 2.0), 160.0), ('T4b_Rim_D', (0.7, 0.2, 1.0), (3.6, 0.6, -0.6), 130.0),
                          ('T4b_Topo', (0.8, 0.88, 1.0), (0.0, -2.5, 3.2), 70.0)):
    a = bpy.data.lights.new(nome, 'AREA'); a.size, a.energy, a.color = 2.2, w, cor
    o = novo(nome, a, loc=CENTRO + Vector(pos)); o.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False

# ---- animacao
e = t3_lib.bands(); e.animation_data_clear()
suave = 0.0; giro_sat = 0.0
for i in range(nf):
    f = i + 1
    k, h, b, c = float(ch['kick'][i]), float(ch['hat'][i]), float(ch['bass'][i]), float(ch['snare'][i])
    caos = f >= drop_q; imp = float(ch['drop'][i])
    g = T['galeria']
    v = dict(kick=k * g, caixa=c * g, hat=h * g, baixo=b * g, drop=0.0, base=0.55)
    for nome in C3.CANAIS:
        e[nome] = float(v[nome]); e.keyframe_insert('["%s"]' % nome, frame=f)
    alvo = (0.72 + 0.28 * k) if caos else 0.0
    suave += (alvo - suave) * (0.42 if alvo > suave else 0.16)          # abre rapido, fecha macio
    heroi.rotation_euler = (math.radians(9), math.radians(-9), math.radians(30) + f / nf * math.radians(150))
    heroi.keyframe_insert('rotation_euler', frame=f)
    heroi.scale = (1.0 + (0.0 if caos else 0.035 * k),) * 3; heroi.keyframe_insert('scale', frame=f)
    for o, ar, p0, peso, eixo in pecas:
        o.location = p0 * (1.0 + suave * T['abre'] * peso * 1.6)
        o.rotation_euler = eixo * (math.radians(9) * suave); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    if f in (1, drop_q):                                                  # troca do cubo inteiro pelas pecas
        for grupo, some in ((inteiro, caos), *(((o, ar), not caos) for o, ar, *_ in pecas)):
            for x in grupo:
                x.hide_render = x.hide_viewport = some
                x.keyframe_insert('hide_render', frame=f); x.keyframe_insert('hide_viewport', frame=f)
    pulso = 0.25 + 0.75 * k + 0.35 * b + 1.4 * imp
    ld.energy = 25 + 190 * pulso + 110 * suave; ld.keyframe_insert('energy', frame=f)
    forca(M_nucleo, 3.0 + 9.0 * pulso, f)
    nucleo.scale = (1.0 + 0.32 * k + 0.5 * suave,) * 3; nucleo.rotation_euler = (f * 0.011, f * 0.017, f * 0.008)
    nucleo.keyframe_insert('scale', frame=f); nucleo.keyframe_insert('rotation_euler', frame=f)
    forca(M_aresta, 0.9 + 2.2 * h + 1.5 * suave, f)
    forca(M_grade, 0.45 + 0.9 * k, f)
    giro_sat += (1.9 if caos else 1.0) / fps
    for n, (s, r, a0, plano, vel, alt) in enumerate(sats):
        a = a0 + vel * giro_sat
        raio = r * (1.0 + 0.28 * suave)
        s.location = CENTRO + plano @ Vector((raio * math.cos(a), raio * math.sin(a), alt))
        s.rotation_euler = (a * 1.3 + n, a * 0.7, n * 0.9); s.scale = (1.0 + 0.45 * c * (n % 2 == 0) + 0.4 * k * (n % 2),) * 3
        for canal in ('location', 'rotation_euler', 'scale'):
            s.keyframe_insert(canal, frame=f)
        forca(M_sat[n], 1.5 + 7.0 * (c if n % 2 == 0 else k), f)

# ---- duas cameras lentas: uma na calma, uma no drop
sc.timeline_markers.clear(); cams = []
for n, (a, b, p0, p1, tipo) in enumerate(((1, drop_q - 1, (-12, 13, 16.5), (12, 9, 14.0), 'principal'),
                                          (drop_q, nf, (8, 17, 14.5), (-20, 11, 13.0), 'drop'))):
    cd = bpy.data.cameras.new('T4b_Cam_%d' % n); cd.lens, cd.sensor_width = T['lente'], 36.0
    cam = novo(cd.name, cd)
    for f in range(a, b + 1, 6):
        u = (f - a) / max(b - a, 1); u = 0.4 * u + 0.6 * u * u * (3 - 2 * u)
        az, el, d = (p0[j] + (p1[j] - p0[j]) * u for j in range(3))
        az, el = math.radians(az), math.radians(el)
        cam.location = CENTRO + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        cam.rotation_euler = (CENTRO - Vector((0, 0, 0.25)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    m = sc.timeline_markers.new('%02d_%s' % (n + 1, tipo), frame=a); m.camera = cam
    cams.append((a, b, cam))
sc.camera = cams[0][2]

# aviso: o que da galeria passa na frente do cubo em cada camera
for a_, b_, cam in cams:
    achou = set()
    for f in range(a_, b_ + 1, 20):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); o_ = cam.matrix_world.translation
        for dz in (-1.0, 0.0, 1.0):
            d_ = CENTRO + Vector((0, 0, dz)) - o_
            ok, _, _, _, ob, _ = sc.ray_cast(dg, o_, d_.normalized(), distance=d_.length - 2.5)
            if ok and not ob.name.startswith('T4b'): achou.add(ob.name)
    print('NA FRENTE', cam.name, sorted(achou), flush=True)

# ---- legendas
hud = bpy.data.objects.new('T4b_HUD', None); col.objects.link(hud); hud.rotation_mode = 'QUATERNION'
P5.RENDER['res'] = (sc.render.resolution_x, sc.render.resolution_y)
c5_texto.constroi(sc, P5, hud); c5_texto.anima_hud(sc, P5, hud, T['quente']); c5_texto.formato(sc, P5, hud)
for o in hud.children_recursive:
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
for a, b, cam in cams:
    for f in range(a, b + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        M = cam.matrix_world @ Matrix.Diagonal((0.6 * 32.0 / cam.data.lens, 0.6 * 32.0 / cam.data.lens, 0.6, 1.0))
        hud.location, hud.rotation_quaternion, hud.scale = M.decompose()
        for canal in ('location', 'rotation_quaternion', 'scale'):
            hud.keyframe_insert(canal, frame=f)
c5_cameras._constante(hud, {a - 1 for a, _, _ in cams})

sc.render.engine = 'CYCLES'; sc.cycles.samples = T['spp']; sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 24; sc.cycles.transmission_bounces = 16
sc.frame_set(1)
c5_texto.para_abrir(sc, P5)
bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True)
print('T4b SALVO', kv['salvar'], '| %d quadros, drop no %d' % (nf, drop_q), flush=True)
