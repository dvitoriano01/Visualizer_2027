# T4c "ARTEFATO" na galeria 3D. Correcao do usuario (2026-12-08): nao e uma caixa de vidro; e um cubo SOLIDO, de pedra
# vitrea quase opaca, com chanfros RETOS, formado por varios cubinhos de TAMANHOS DIFERENTES, como um artefato alien.
# Calma: fechado, luz de dentro pulsando pelas frestas e veios. DROP: SE ABRE (nao explode) e reage. Satelites = mini artefatos.
# Uso: blender -b lab/c5/t3_capa_real.blend --python build_t4c.py -- salvar=<blend> [t0=5 seg=14]
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__)); VB = os.path.dirname(AQUI)
for p in (VB + '/lab_t3_galeria', VB + '/lab_c5_cubo_capa'):
    sys.path.insert(0, p)
import t3_params as C3, t3_lib, c5_texto, c5_params as P5, c5_audio, c5_cameras

T = dict(centro=(0.0, 12.0, 4.7), lado=2.2,
         grade=8, grandes=5, medios=0.42,            # celulas por aresta; cubos 3x3x3; fracao de tentativas 2x2x2
         fresta=0.040, chanfro=0.17,                       # chanfro SO nas 12 arestas do cubao (m, medido na face)
        frag=44, solto=(0.35, 1.70), padrao_s=1.3,      # fragmentos aleatorios; distancia; segundos no padrao de 8 blocos
         saliencia=0.11, abre=0.22,           # abre = deslocamento de cada um dos 8 blocos (x lado)
        
         pedra=((0.035, 0.07, 0.30), (0.14, 0.05, 0.34), (0.05, 0.16, 0.36), (0.22, 0.06, 0.26)),
         metal=0.55, rug=0.2, vidro=0.14,            # pedra vitrea: densa, quase opaca
         quente=(1.0, 0.40, 0.07), fria=(0.45, 0.18, 1.0),
         galeria=0.22, sat=6, lente=50.0, semente=11, spp=48)
rnd = random.Random(T['semente'])
kv = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x)
P5.AUDIO.update(t0=float(kv.get('t0', 5.0)), seg=float(kv.get('seg', 14.0)))
ch = c5_audio.canais(P5); nf = ch['nf']
sc = bpy.context.scene; fps = P5.AUDIO['fps']; sc.render.fps = fps; sc.frame_start, sc.frame_end = 1, nf
CENTRO = Vector(T['centro']); L = T['lado']
drop_q = next((i + 1 for i in range(nf) if ch['in_drop'][i] > 0.5), int(nf * 0.6))

for o in list(bpy.data.collections['simbolo'].objects):
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new('t4c'); sc.collection.children.link(col)


def novo(nome, dado, pai=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(nome, dado); col.objects.link(o); o.parent = pai; o.location = loc; return o


def mat(nome, cor, emite=0.0):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1)
    if emite:
        b.inputs['Emission Color'].default_value = (*cor, 1); b.inputs['Emission Strength'].default_value = emite
    return m


def pedra(nome, cor):
    """Pedra vitrea: cor com manchas, brilho iridescente e veios quentes que acendem com o som (no 'nivel')."""
    m = mat(nome, cor); nt = m.node_tree; n, lk = nt.nodes, nt.links.new; b = n['Principled BSDF']
    b.inputs['Metallic'].default_value = T['metal']; b.inputs['Transmission Weight'].default_value = T['vidro']
    b.inputs['IOR'].default_value = 1.45; b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.06
    if 'Thin Film Thickness' in b.inputs:
        b.inputs['Thin Film Thickness'].default_value = 430.0
    tc = n.new('ShaderNodeTexCoord')
    ru = n.new('ShaderNodeTexNoise'); ru.inputs['Scale'].default_value = 1.3; ru.inputs['Detail'].default_value = 5.0
    lk(tc.outputs['Object'], ru.inputs['Vector'])

    def rampa(a, c, ca, cc):
        r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color = a, (*ca, 1); e[1].position, e[1].color = c, (*cc, 1); lk(ru.outputs['Fac'], r.inputs['Fac'])
        return r.outputs['Color']
    lk(rampa(0.35, 0.68, tuple(x * 0.75 for x in cor), tuple(min(1.0, x * 1.7) for x in cor)), b.inputs['Base Color'])
    lk(rampa(0.42, 0.62, (T['rug'] * 0.4,) * 3, (T['rug'] * 1.9,) * 3), b.inputs['Roughness'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.distance = 'CHEBYCHEV'; vo.inputs['Scale'].default_value = 9.0   # janelinhas retas
    lk(tc.outputs['Object'], vo.inputs['Vector'])
    sep = n.new('ShaderNodeSeparateColor'); lk(vo.outputs['Color'], sep.inputs['Color'])
    veio = n.new('ShaderNodeMath'); veio.operation = 'GREATER_THAN'; veio.inputs[1].default_value = 0.975
    lk(sep.outputs[0], veio.inputs[0])
    nivel = n.new('ShaderNodeValue'); nivel.name = 'nivel'
    mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; lk(veio.outputs[0], mu.inputs[0]); lk(nivel.outputs[0], mu.inputs[1])
    b.inputs['Emission Color'].default_value = (*T['quente'], 1); lk(mu.outputs[0], b.inputs['Emission Strength'])
    return m


def malha(nome, lado, material, dz=None):
    hx = hy = lado / 2; hz = (dz or lado) / 2
    v = [(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(nome); me.from_pydata(v, [], f); me.materials.append(material)
    return me


def chanfra(o, largura):
    bv = o.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = largura, 1   # 1 segmento = chanfro reto


M_pedra = [pedra('T4c_Pedra_%d' % i, c) for i, c in enumerate(T['pedra'])]
M_nucleo = mat('T4c_Nucleo', T['quente'], emite=6.0)


def chanfra_cubao(me, desloc, meia, w):
    """Corta a peca pelos 12 planos de chanfro do cubo GRANDE (as pecas em si ficam de canto vivo)."""
    bm = bmesh.new(); bm.from_mesh(me)
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for sa in (-1, 1):
            for sb in (-1, 1):
                no = Vector((0, 0, 0)); no[a], no[b] = sa, sb
                if not any(no.dot(v.co + desloc) > 2 * meia - w + 1e-5 for v in bm.verts):
                    continue
                co = Vector((0, 0, 0)); co[a], co[b] = sa * (meia - w), sb * meia
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co - desloc,
                                       plane_no=no.normalized(), clear_outer=True)
                bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()


def divide(n, grandes, corte=0):
    """Enche um cubo n x n x n com cubos de 3, 2 e 1 celulas; devolve os que aparecem por fora ou numa face de corte. Com corte, nenhum cubinho atravessa o plano."""
    livre = {(x, y, z) for x in range(n) for y in range(n) for z in range(n)}; saida = []

    def poe(c, s):
        cels = [(c[0] + i, c[1] + j, c[2] + k) for i in range(s) for j in range(s) for k in range(s)]
        if corte and any(c[i] < corte < c[i] + s for i in range(3)):
            return False
        if all(x in livre for x in cels):
            livre.difference_update(cels); saida.append((c, s))
            return True
        return False
    cantos = [(x, y, z) for x in (0, n - 3) for y in (0, n - 3) for z in (0, n - 3)] if n >= 6 else []
    for c in rnd.sample(cantos, min(grandes, len(cantos))):
        poe(c, 3)
    ordem = sorted(livre); rnd.shuffle(ordem)
    for c in ordem:
        if rnd.random() < T['medios']:
            poe(c, 2)
    for c in sorted(livre):
        poe(c, 1)
    faces = (0, n) + ((corte,) if corte else ())
    return [(c, s) for c, s in saida if any(v in faces or v + s in faces for v in c)]


def artefato(nome, lado, n, grandes, pai, placas=True, corte=0):
    cel = lado / n; meshes = {}; pecas = []
    for idx, (c, s) in enumerate(divide(n, grandes, corte)):
        por_fora = any(v == 0 or v + s == n for v in c)
        p0 = Vector(tuple((c[i] + s / 2) * cel - lado / 2 for i in range(3)))
        d = max(range(3), key=lambda i: abs(p0[i]) + rnd.random() * 0.05)
        fora = Vector((0, 0, 0)); fora[d] = 1.0 if p0[d] >= 0 else -1.0          # direcao da face onde a peca esta
        aresta = sum(v == 0 or v + s == n for v in c) >= 2                     # peca numa aresta do cubo: rente
        sal = rnd.uniform(-0.5, 1.0) * T['saliencia'] * lado / 2.4 * por_fora * (not (corte and aresta))
        m = rnd.randrange(len(M_pedra))
        if (s, m) not in meshes:
            meshes[(s, m)] = malha('%s_m%d_%d' % (nome, s, m), s * cel - T['fresta'] * lado / 2.4, M_pedra[m])
        o = novo('%s_%03d' % (nome, idx), meshes[(s, m)], pai, p0 + fora * sal)
        if corte:
            me = o.data.copy(); chanfra_cubao(me, p0 + fora * sal, lado / 2 - T['fresta'] * lado / 4.8, T['chanfro']); o.data = me
        if placas and por_fora and not aresta and rnd.random() < 0.35:                                       # placa menor sobre a face
            lp = s * cel * rnd.uniform(0.36, 0.62); esp = cel * 0.14
            pl = novo(o.name + '_placa', malha(o.name + '_placa', lp, M_pedra[(m + 1) % len(M_pedra)], esp), o,
                      fora * (s * cel / 2 + esp * 0.3))
            pl.rotation_euler = fora.to_track_quat('Z', 'Y').to_euler()
        pecas.append((o, p0.copy(), fora * sal, fora.copy(), rnd.uniform(0.6, 1.25),
                      Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))), rnd.randrange(3) if por_fora and not aresta else -1))
    return pecas


heroi = novo('T4c_Heroi', None, loc=CENTRO)
pecas = artefato('T4c_P', L, T['grade'], T['grandes'], heroi, corte=T['grade'] // 2)
# fragmentos: grupos aleatorios de pecas vizinhas (mais algumas sozinhas), cada um com rumo e giro proprios
sementes = rnd.sample(range(len(pecas)), T['frag'])
grupos = {i: [] for i in sementes}
for i, pc in enumerate(pecas):
    if i not in grupos and rnd.random() < 0.10:
        grupos[i] = [i]
        continue
    perto = i if i in sementes else min(sementes, key=lambda j: (pecas[j][1] - pc[1]).length * (1.0 + 0.5 * (j % 3)))
    grupos[perto].append(i)
frags = []
for n_, membros in enumerate(g_ for g_ in grupos.values() if g_):
    meio = sum((pecas[i][1] for i in membros), Vector()) / len(membros)
    fr = novo('T4c_Frag_%02d' % n_, None, heroi, meio)
    for i in membros:
        pecas[i][0].parent = fr
    acaso = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    rumo = (meio.normalized() + acaso * 0.7).normalized()
    pecas_no = [(pecas[i], meio) for i in membros]
    frags.append((fr, meio.copy(), rumo, rnd.uniform(*T['solto']),
                  Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))), rnd.uniform(0.0, 6.3), pecas_no))

nucleo = novo('T4c_Nucleo', malha('T4c_Nucleo', L * 0.84, M_nucleo), heroi); chanfra(nucleo, L * 0.05)
ld = bpy.data.lights.new('T4c_Luz', 'POINT'); ld.shadow_soft_size, ld.color = 0.5, T['quente']
novo('T4c_Luz', ld, heroi)

# satelites: mini artefatos do mesmo material, acima e abaixo do principal
sats = []
for i in range(T['sat']):
    s = novo('T4c_Sat_%d' % i, None)
    lado_s = rnd.uniform(0.34, 0.62)
    artefato('T4c_S%d' % i, lado_s, 3, 0, s, placas=False)
    novo(s.name + '_nucleo', malha(s.name + '_nucleo', lado_s * 0.52, M_nucleo), s)
    anel = i % 2
    sats.append((s, 2.2 + 0.2 * anel + rnd.uniform(-0.1, 0.1), i * 2 * math.pi / T['sat'] + rnd.uniform(-0.2, 0.2),
                 Matrix.Rotation(math.radians(12 if anel else -9), 3, 'Y') @ Matrix.Rotation(math.radians(7 if anel else 13), 3, 'X'),
                 0.30 if anel else -0.24, (1.45 if anel else -1.40) + rnd.uniform(-0.25, 0.25)))

# grade fina no chao e luz quente descendo do artefato
M_grade = mat('T4c_Grade', T['fria'], emite=0.9)
cu = bpy.data.curves.new('T4c_Grade', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.006
for k in range(-6, 7):
    for a, b in (((k * 0.75, -4.5), (k * 0.75, 4.5)), ((-4.5, k * 0.75), (4.5, k * 0.75))):
        s = cu.splines.new('POLY'); s.points.add(1); s.points[0].co = (*a, 0, 1); s.points[1].co = (*b, 0, 1)
cu.materials.append(M_grade)
novo('T4c_Grade', cu, loc=(CENTRO.x, CENTRO.y, 0.06))


def area(nome, cor, pos, w, tam, alvo=None):
    a = bpy.data.lights.new(nome, 'AREA'); a.size, a.energy, a.color = tam, w, cor
    o = novo(nome, a, loc=CENTRO + Vector(pos)); o.visible_camera = False
    o.rotation_euler = ((alvo if alvo is not None else Vector((0, 0, 0))) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return a


area('T4c_Rim_E', (0.25, 0.45, 1.0), (-3.6, 1.2, 1.6), 240.0, 1.6)
area('T4c_Rim_D', (0.75, 0.2, 1.0), (3.6, 0.2, -0.2), 220.0, 1.6)
area('T4c_Chave', (0.72, 0.82, 1.0), (-1.8, -3.6, 3.0), 330.0, 1.4)
chao = area('T4c_Chao', T['quente'], (0.0, 0.0, -2.2), 120.0, 1.2, Vector((0, 0, -6)))
bpy.data.objects['T4c_Chao'].visible_glossy = False

# ---- animacao
e = t3_lib.bands(); e.animation_data_clear()
suave = 0.0; giro_sat = 0.0; livre = 0.0; giro_frag = 0.0
for i in range(nf):
    f = i + 1
    k, h, b, c = float(ch['kick'][i]), float(ch['hat'][i]), float(ch['bass'][i]), float(ch['snare'][i])
    caos = f >= drop_q; imp = float(ch['drop'][i])
    g = T['galeria']
    v = dict(kick=k * g, caixa=c * g, hat=h * g, baixo=b * g, drop=0.0, base=0.55)
    for nome in C3.CANAIS:
        e[nome] = float(v[nome]); e.keyframe_insert('["%s"]' % nome, frame=f)
    alvo = (0.74 + 0.26 * k) if caos else 0.0
    suave += (alvo - suave) * (0.40 if alvo > suave else 0.14)          # abre rapido, fecha macio
    heroi.rotation_euler = (math.radians(4), math.radians(-5), math.radians(28) + f / nf * math.radians(140))
    heroi.keyframe_insert('rotation_euler', frame=f)
    solta = 1.0 if f >= drop_q + int(T['padrao_s'] * fps) else 0.0          # 1o o padrao de 8 blocos, depois soltos
    livre += (solta - livre) * 0.07
    giro_frag += livre / fps
    for fr, meio, rumo, dist, eixo, fase, membros in frags:
        bloco = Vector(tuple(1.0 if x >= 0 else -1.0 for x in meio))
        deriva = Vector((math.sin(f * 0.045 + fase), math.sin(f * 0.037 + fase * 2), math.sin(f * 0.052 + fase * 3))) * 0.09
        fr.location = (meio + bloco * (suave * T['abre'] * L * (1.0 - 0.7 * livre))
                       + (rumo * dist * (1.0 + 0.10 * k) + deriva) * livre)
        fr.rotation_euler = eixo * (giro_frag * 0.9)
        fr.keyframe_insert('location', frame=f); fr.keyframe_insert('rotation_euler', frame=f)
        for (o, p0, sal, fora, peso, _, banda), centro_f in membros:
            bate = (k, c, h)[banda] if banda >= 0 else 0.0               # cada grupo de pecas responde a uma banda
            o.location = p0 + sal - centro_f + fora * (bate * 0.045)
            o.keyframe_insert('location', frame=f)
    nucleo.scale = (1.0 - 0.46 * suave - 0.18 * livre,) * 3; nucleo.keyframe_insert('scale', frame=f)   # fechado: logo atras das frestas
    pulso = 0.2 + 0.8 * k + 0.35 * b + 1.2 * imp
    ld.energy = 20 + 140 * pulso + 120 * suave; ld.keyframe_insert('energy', frame=f)
    chao.energy = 40 + 150 * pulso; chao.keyframe_insert('energy', frame=f)
    s_ = M_nucleo.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    s_.default_value = 1.0 + 5.0 * pulso + 1.5 * suave; s_.keyframe_insert('default_value', frame=f)
    for n, m in enumerate(M_pedra):
        val = m.node_tree.nodes['nivel'].outputs[0]
        val.default_value = 0.25 + 3.2 * (k if n % 2 else b) + 2.0 * (h if n == 2 else 0.0) + 1.5 * imp
        val.keyframe_insert('default_value', frame=f)
    gr = M_grade.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    gr.default_value = 0.45 + 0.9 * k; gr.keyframe_insert('default_value', frame=f)
    giro_sat += (1.8 if caos else 1.0) / fps
    for n, (s, r, a0, plano, vel, alt) in enumerate(sats):
        a = a0 + vel * giro_sat
        s.location = CENTRO + plano @ Vector((r * (1.0 + 0.22 * suave) * math.cos(a), r * (1.0 + 0.22 * suave) * math.sin(a), alt))
        s.rotation_euler = (math.radians(12) * math.sin(a + n), math.radians(10) * math.cos(a * 0.7), a * 1.1 + n)
        s.scale = (1.0 + 0.30 * (c if n % 2 == 0 else k),) * 3
        for canal in ('location', 'rotation_euler', 'scale'):
            s.keyframe_insert(canal, frame=f)

# ---- duas cameras lentas, um pouco de cima (o topo do artefato aparece)
sc.timeline_markers.clear(); cams = []
for n, (a, b, p0, p1, tipo) in enumerate(((1, drop_q - 1, (-12, 21, 16.5), (12, 15, 14.0), 'principal'),
                                          (drop_q, nf, (8, 23, 16.0), (-18, 13, 16.2), 'drop'))):
    cd = bpy.data.cameras.new('T4c_Cam_%d' % n); cd.lens, cd.sensor_width = T['lente'], 36.0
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

# ---- legendas
hud = bpy.data.objects.new('T4c_HUD', None); col.objects.link(hud); hud.rotation_mode = 'QUATERNION'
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
sc.cycles.transparent_max_bounces = 24; sc.cycles.transmission_bounces = 12
sc.frame_set(1)
c5_texto.para_abrir(sc, P5)
bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True)
print('T4c SALVO', kv['salvar'], '| %d pecas, %d quadros, drop no %d' % (len(pecas), nf, drop_q), flush=True)
