# T4 "CUBOS" na galeria 3D (T3): miolo solido fragmentado + casca de vidro + gaiolas de fio de luz.
# Calmaria (montado, giro lento, cameras lentas) x DROP (explode em turbilhao, quadros picotados, cortes na batida, glitch).
# Uso: blender -b lab/c5/t3_capa_real.blend --python build_t4.py -- salvar=<blend> glitch=<json> [t0=5 seg=14]
# EXPERIMENT (usuario, 2026-12-08). Fragmentacao/turbilhao/cortes serao reaproveitados na cabeca.
import bpy, sys, os, math, json, random, importlib.util
from mathutils import Vector, Matrix, Euler

AQUI = os.path.dirname(os.path.abspath(__file__)); VB = os.path.dirname(AQUI)
for p in (VB + '/lab_t3_galeria', VB + '/lab_c5_cubo_capa'):
    sys.path.insert(0, p)
import t3_params as C3, t3_lib, t3_legendas, c5_texto, c5_params as P5, c5_audio

T4 = dict(centro=(0.0, 12.0, 4.95), lado=2.1, n=4, folga=0.065,
          ciano=(0.02, 0.55, 1.0), magenta=(1.0, 0.02, 0.35), ambar=(1.0, 0.55, 0.05), violeta=(0.35, 0.05, 1.0),
          segura=3,            # quadros que cada pose do caos fica parada (picotado)
          explode=1.15,         # quanto os blocos se afastam no drop
          raios=46,            # riscos de luz do turbilhao
          lente=50.0, dist=15.0, semente=7)
rnd = random.Random(T4['semente'])
kv = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x)

P5.AUDIO.update(t0=float(kv.get('t0', 5.0)), seg=float(kv.get('seg', 14.0)))
ch = c5_audio.canais(P5); nf = ch['nf']
sc = bpy.context.scene; fps = P5.AUDIO['fps']; sc.render.fps = fps; sc.frame_start, sc.frame_end = 1, nf
CENTRO = Vector(T4['centro']); L = T4['lado']
drop_q = next((i + 1 for i in range(nf) if ch['in_drop'][i] > 0.5), int(nf * 0.6))
print('T4 audio: %d quadros, drop no quadro %d' % (nf, drop_q), flush=True)

for o in list(bpy.data.collections['simbolo'].objects):      # sai a placa da capa
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new('t4'); sc.collection.children.link(col)


def novo(nome, dado, pai=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(nome, dado); col.objects.link(o); o.parent = pai; o.location = loc; return o


def mat(nome, cor, metal=0.0, rug=0.4, emite=0.0, vidro=0.0):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rug
    if emite:
        b.inputs['Emission Color'].default_value = (*cor, 1); b.inputs['Emission Strength'].default_value = emite
    if vidro:
        b.inputs['Transmission Weight'].default_value = vidro; b.inputs['IOR'].default_value = 1.18
        m.use_raytrace_refraction = True
    return m


def caixa(nome, dx, dy, dz, material, chanfro=0.0):
    v = [(sx * dx / 2, sy * dy / 2, sz * dz / 2) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(nome); me.from_pydata(v, [], f); me.materials.append(material)
    return me


M_metal = mat('T4_Metal', (0.16, 0.18, 0.23), metal=1.0, rug=0.32)
M_aco = mat('T4_Aco', (0.62, 0.66, 0.72), metal=1.0, rug=0.24)
M_ciano = mat('T4_Ciano', T4['ciano'], emite=5.0)
M_mag = mat('T4_Magenta', T4['magenta'], emite=5.0)
M_vidro = mat('T4_Vidro', (0.45, 0.80, 1.0), rug=0.06, vidro=1.0, emite=0.05)

heroi = novo('T4_Heroi', None, loc=CENTRO)

# ---- 1) miolo solido em blocos: poucas pecas-base, instanciadas
n = T4['n']; passo = L / n; bl = passo - T4['folga']
base = caixa('T4_Bloco', bl, bl, bl, M_metal)
placas = [caixa('T4_Placa_%d' % i, bl * a, bl * b, 0.045, m) for i, (a, b, m) in enumerate(
    ((0.72, 0.72, M_aco), (0.78, 0.3, M_aco), (0.55, 0.07, M_ciano), (0.07, 0.55, M_mag), (0.34, 0.34, M_metal)))]
FACES = (((1, 0, 0), (0, math.pi / 2, 0)), ((-1, 0, 0), (0, -math.pi / 2, 0)), ((0, 1, 0), (-math.pi / 2, 0, 0)),
         ((0, -1, 0), (math.pi / 2, 0, 0)), ((0, 0, 1), (0, 0, 0)), ((0, 0, -1), (math.pi, 0, 0)))
blocos = []
for i in range(n):
    for j in range(n):
        for k in range(n):
            ijk = (i, j, k)
            if all(0 < c < n - 1 for c in ijk):
                continue
            p = Vector([(c - (n - 1) / 2) * passo for c in ijk])
            o = novo('T4_B_%d%d%d' % ijk, base, heroi, p)
            bv = o.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = bl * 0.06, 1
            for eixo, (nv, rot) in enumerate(FACES):
                c = ijk[eixo // 2]
                if (eixo % 2 == 0 and c == n - 1) or (eixo % 2 == 1 and c == 0):
                    q = rnd.choice((0, 0, 1, 1, 2, 3, 4))
                    pl = novo('T4_P_%d%d%d_%d' % (*ijk, eixo), placas[q], o, Vector(nv) * (bl / 2 + 0.018)); pl.rotation_euler = rot
            blocos.append((o, p.copy(), Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))), rnd.uniform(0.6, 1.5)))
import bmesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=L * 0.34)
me = bpy.data.meshes.new('T4_Miolo'); bm.to_mesh(me); bm.free(); me.materials.append(mat('T4_Nucleo', T4['violeta'], emite=9.0))
miolo = novo('T4_Miolo', me, heroi)
wf = miolo.modifiers.new('fio', 'WIREFRAME'); wf.thickness, wf.use_replace = 0.035, True
me2 = me.copy(); me2.name = 'T4_Semente'; me2.materials.clear(); me2.materials.append(mat('T4_Semente', (0.9, 0.85, 1.0), emite=4.0))
semente = novo('T4_Semente', me2, miolo); semente.scale = (0.38,) * 3

# ---- 2) casca de vidro: seis laminas
vidros = []
G = L * 1.28
for i, (nv, rot) in enumerate(FACES):
    o = novo('T4_Vidro_%d' % i, caixa('T4_Vidro_%d' % i, G * 0.92, G * 0.92, 0.035, M_vidro), heroi, Vector(nv) * G / 2); o.rotation_euler = rot
    vidros.append((o, Vector(nv) * G / 2, Vector(rot)))

# ---- 3) gaiolas de fio de luz (tres caixas de proporcoes diferentes que se atravessam)
def gaiola(nome, dx, dy, dz, material, fio):
    cu = bpy.data.curves.new(nome, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = fio; cu.bevel_resolution = 2
    v = [Vector((sx * dx / 2, sy * dy / 2, sz * dz / 2)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    for a in range(8):
        for b in range(a + 1, 8):
            if sum(abs(v[a][e] - v[b][e]) > 1e-6 for e in range(3)) == 1:
                s = cu.splines.new('POLY'); s.points.add(1); s.points[0].co = (*v[a], 1); s.points[1].co = (*v[b], 1)
    cu.materials.append(material)
    return novo(nome, cu, heroi)


W = L * 1.62
M_fios = [mat('T4_Fio_%d' % i, c, emite=6.0) for i, c in enumerate((T4['ciano'], T4['magenta'], T4['violeta']))]
gaiolas = [gaiola('T4_Gaiola_%d' % i, *d, M_fios[i], 0.012) for i, d in enumerate(((W, W * 0.62, W * 0.62), (W * 0.62, W, W * 0.62), (W * 0.62, W * 0.62, W)))]

# ---- 4) turbilhao de riscos de luz (so no drop)
M_raio = [mat('T4_Raio_%d' % i, c, emite=9.0) for i, c in enumerate((T4['ciano'], T4['magenta'], T4['ambar'], T4['violeta']))]
raios = []
for i in range(T4['raios']):
    r, z, a0, arco = rnd.uniform(0.9, 2.5), rnd.uniform(-2.0, 2.0), rnd.uniform(0, 6.28), rnd.uniform(0.35, 1.5)
    cu = bpy.data.curves.new('T4_Risco_%d' % i, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rnd.uniform(0.008, 0.026)
    s = cu.splines.new('POLY'); s.points.add(15)
    for k, p in enumerate(s.points):
        a = a0 + arco * k / 15
        p.co = (r * math.cos(a), r * math.sin(a), z + 0.25 * k / 15, 1); p.radius = math.sin(math.pi * (k + 0.5) / 16)
    cu.materials.append(M_raio[i % 4])
    raios.append((novo('T4_Risco_%d' % i, cu, heroi), rnd.uniform(2.0, 6.5) * (1 if i % 3 else -1)))

ld = bpy.data.lights.new('T4_Nucleo_Luz', 'POINT'); ld.shadow_soft_size = 0.4
luz = novo('T4_Nucleo_Luz', ld, heroi, (0, 0, 0))

for nome, cor_, pos in (('T4_Chave_Ciano', T4['ciano'], (-4.5, -3.0, 2.5)), ('T4_Chave_Magenta', T4['magenta'], (4.5, -2.0, -1.0)), ('T4_Chave_Branca', (0.85, 0.9, 1.0), (1.0, -5.0, 3.5))):
    a_ = bpy.data.lights.new(nome, 'AREA'); a_.size, a_.energy, a_.color = 2.5, 420.0, cor_
    o_ = novo(nome, a_, loc=CENTRO + Vector(pos)); o_.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); o_.visible_camera = False

# ---- batidas
ataques = [i + 1 for i in range(1, nf) if ch['beat'][i] - ch['beat'][i - 1] > 0.25]
no_drop = [f for f in ataques if f >= drop_q]


def pose_caos(o, f):
    t = (f - drop_q) / fps
    return t


def chave(o, f, *canais):
    for c in canais:
        o.keyframe_insert(c, frame=f)


e = t3_lib.bands(); e.animation_data_clear()
giro = 0.0
for i in range(nf):
    f = i + 1
    k, h, b, caixa_s = float(ch['kick'][i]), float(ch['hat'][i]), float(ch['bass'][i]), float(ch['snare'][i])
    v = dict(kick=k, caixa=caixa_s, hat=h, baixo=b, drop=float(ch['drop'][i]), base=2.2 - 1.2 * float(ch['in_drop'][i]))
    for c in C3.CANAIS:
        e[c] = float(v[c]); e.keyframe_insert('["%s"]' % c, frame=f)
    caos = f >= drop_q
    fq = drop_q + ((f - drop_q) // T4['segura']) * T4['segura'] if caos else f      # picotado no caos
    t = (fq - drop_q) / fps
    abre = 0.0
    if caos:
        abre = min(1.0, (t + 0.1) / 0.35) * (1.0 - 0.35 * math.exp(-((t - 3.0) / 0.55) ** 2))   # um respiro no meio
        abre *= 1.0 + 0.18 * float(ch['kick'][min(fq - 1, nf - 1)])
    giro += (2 * math.pi / nf) * (1.0 + (2.5 if caos else 0.0))                        # ~360 na calma, dispara no drop
    heroi.rotation_euler = (math.radians(20) + math.radians(8) * math.sin(f / fps * 0.7), math.radians(-22), giro)
    chave(heroi, f, 'rotation_euler')
    for o, p0, eixo, vel in blocos:
        d = p0.normalized()
        p = p0 * (1.0 + 0.09 * k * (not caos)) + d * T4['explode'] * abre * vel * 0.7
        p = Matrix.Rotation(abre * vel * t * 1.8, 3, 'Z') @ p
        o.location = p; o.rotation_euler = Euler(eixo * (abre * t * vel * 2.4)); chave(o, f, 'location', 'rotation_euler')
    for o, p0, r0 in vidros:
        o.location = p0 * (1.0 + 0.07 * caixa_s * (not caos) + 0.8 * abre)
        o.rotation_euler = Euler(r0 + Vector((abre * t * 1.3, abre * t * 0.9, 0))); chave(o, f, 'location', 'rotation_euler')
    for n_, g in enumerate(gaiolas):
        g.scale = (1.0 + 0.06 * k + 0.55 * abre,) * 3
        g.rotation_euler = (t * 1.7 * abre * (n_ - 1) + 0.18 * math.sin(f / fps + n_), t * 1.1 * abre, 0.0)
        chave(g, f, 'scale', 'rotation_euler')
    for n_, m in enumerate(M_fios):
        s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        s.default_value = 3.5 + 7.0 * h * ((f // 2 + n_) % 3 == 0) + 5.0 * k; s.keyframe_insert('default_value', frame=f)
    for o, vel in raios:
        o.hide_render = o.hide_viewport = not caos; chave(o, f, 'hide_render', 'hide_viewport')
        o.rotation_euler = (0.25 * math.sin(vel), 0.0, vel * t); o.scale = (0.4 + 0.75 * abre,) * 3; chave(o, f, 'rotation_euler', 'scale')
    miolo.scale = (1.0 + 0.22 * k + 0.45 * abre,) * 3; miolo.rotation_euler = (giro * 1.7, giro * 2.3, 0); chave(miolo, f, 'scale', 'rotation_euler')
    cor = T4['violeta']
    if caos:
        cor = (T4['ciano'], T4['magenta'], T4['ambar'], T4['violeta'])[sum(1 for q in no_drop if q <= f) % 4]
    ld.color = cor; ld.energy = 120 + 500 * k + 1400 * float(ch['drop'][i]) + 500 * abre
    chave(ld, f, 'color', 'energy')

# ---- cameras: duas lentas na calma; no drop um angulo por batida
POSES_CAOS = ((-30, 18, 12.0, 12), (26, -11, 9.5, -18), (0, 4, 8.0, 0), (20, 22, 16.0, 6), (-18, -12, 10.5, 24),
              (6, 24, 13.0, -9), (-28, 2, 9.0, -28), (30, 8, 14.0, 15))        # (azimute, elevacao, distancia m, rolagem)
planos = [(1, drop_q // 2, (-27, 14, T4['dist'] + 1.0, 0), (-4, 6, T4['dist'] - 0.5, 0)),
          (drop_q // 2 + 1, drop_q - 1, (24, -10, T4['dist'], 0), (2, -5, T4['dist'] - 3.0, 0))]
cortes = [drop_q] + [q for q in no_drop if q > drop_q + 6] + [nf + 1]
for n_, (a, b) in enumerate(zip(cortes[:-1], cortes[1:])):
    az, el, d, roll = POSES_CAOS[n_ % len(POSES_CAOS)]
    planos.append((a, b - 1, (az, el, d, roll), (az * 0.7, el * 0.8, d * 0.88, roll * 1.3)))
sc.timeline_markers.clear()
cams = []
for n_, (a, b, p0, p1) in enumerate(planos):
    if b < a:
        continue
    cd = bpy.data.cameras.new('T4_Cam_%02d' % n_); cd.lens, cd.sensor_width = T4['lente'], 36.0
    cam = novo(cd.name, cd)
    cd.dof.use_dof = False
    for f in (a, b):
        u = 0.0 if f == a else 1.0
        az, el, d, roll = (p0[j] + (p1[j] - p0[j]) * u for j in range(4))
        az, el = math.radians(az), math.radians(el)
        cam.location = CENTRO + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        q = (CENTRO - cam.location).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')
        cam.rotation_euler = q.to_euler(); cd.dof.focus_distance = d
        chave(cam, f, 'location', 'rotation_euler'); cd.dof.keyframe_insert('focus_distance', frame=f)
    m = sc.timeline_markers.new('%02d_%s' % (n_ + 1, 'principal' if a < drop_q else 'caos'), frame=a); m.camera = cam
    cams.append((a, b, cam))
sc.camera = cams[0][2]

# ---- legendas (no suporte que segue a camera do plano)
hud = bpy.data.objects.new('T4_HUD', None); col.objects.link(hud); hud.rotation_mode = 'QUATERNION'
P5.RENDER['res'] = (sc.render.resolution_x, sc.render.resolution_y)
c5_texto.constroi(sc, P5, hud); c5_texto.anima_hud(sc, P5, hud, T4['magenta']); c5_texto.formato(sc, P5, hud)
for o in hud.children_recursive:
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
for m in bpy.data.materials:
    if m.name.startswith('C5_M_') and ('Base' in m.name or 'Sombra' in m.name):
        m.surface_render_method = 'BLENDED'
for a, b, cam in cams:
    for f in range(a, b + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        d = 0.6
        k_ = 32.0 / cam.data.lens
        M = cam.matrix_world @ Matrix.Diagonal((k_ * d, k_ * d, d, 1.0))
        hud.location, hud.rotation_quaternion, hud.scale = M.decompose()
        chave(hud, f, 'location', 'rotation_quaternion', 'scale')
import c5_cameras
c5_cameras._constante(hud, {a - 1 for a, _, _ in cams})

# ---- forca do glitch por quadro (pos-processo em render_reel)
g = [0.0] * nf
for i in range(drop_q - 1, nf):
    ataque = any(0 <= i + 1 - q < 4 for q in no_drop)
    g[i] = max(1.0 if i + 1 - drop_q < 9 else 0.0, 0.75 if ataque else 0.0, 0.5 * float(ch['snare'][i]))
for i in range(max(drop_q - 9, 0), drop_q - 1):          # aviso antes do drop
    g[i] = 0.35 if (i // 2) % 2 else 0.0
if kv.get('glitch'):
    json.dump(g, open(kv['glitch'], 'w'))
sc.frame_set(1)
for m in sc.timeline_markers:
    pass
c5_texto.para_abrir(sc, P5)
if kv.get('salvar'):
    bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True)
    print('T4 SALVO', kv['salvar'], '| cameras', len(cams), flush=True)
