# TPL20 - helpers da familia ESFERA (esfera-heroi hard-surface, olho/cristal, plateia de silhuetas, fumaca). Importa tpl_core.
# Tecnica (ref 10, so mecanismo): um unico heroi gigante flutuando sobre uma plateia escura; a casca e feita de paineis em relevo com
# regioes emissivas em sequencia; um nucleo (olho ou cristal) reage ao kick; no drop a casca ABRE (paineis deslizam) sem explodir.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import tpl_core as K
import tpl_params as C
from core_lua import nd, mt, vnode, ramp, mp_range, _set


# ---------- casca de paineis ----------
def _cubo_esfera(bm, n):
    r = bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n - 1, use_grid_fill=True)
    return bm


def casca(nome, R, mats, n_led, semente=1, buraco=0.0, eixo=(0, -1, 0), n=22, gap=0.14, mod=3):
    """Cubo-esfera n x n por face; modulos de mod x mod quadros compartilham altura e material. Retorna (mesh, mapa_modulos).
    mats = [metal, costura, led_0..led_{n_led-1}]. Buraco: angulo (rad) em torno de 'eixo' sem paineis (abertura do olho/cristal)."""
    rnd = random.Random(semente)
    bm = bmesh.new()
    _cubo_esfera(bm, n)
    ax = Vector(eixo).normalized()
    # chave do modulo por face (antes de normalizar)
    def chave(c):
        ac = [abs(c.x), abs(c.y), abs(c.z)]
        k = ac.index(max(ac))
        uv = [i for i in range(3) if i != k]
        u = int((c[uv[0]] + 1) / 2 * n * 0.9999) // mod
        v = int((c[uv[1]] + 1) / 2 * n * 0.9999) // mod
        return (k, 1 if c[k] > 0 else -1, u, v)
    chaves = {}
    for f in bm.faces:
        chaves[f.index] = chave(f.calc_center_median())
    for v in bm.verts:
        v.co = v.co.normalized() * R
    bm.faces.ensure_lookup_table()
    # remove abertura
    if buraco > 0:
        rem = [f for f in bm.faces if f.calc_center_median().normalized().angle(ax) < buraco]
        bmesh.ops.delete(bm, geom=rem, context='FACES')
        bm.faces.ensure_lookup_table()
        # indices mudam: refaz mapa por centro
    # recalcula chaves pela direcao (cubo-esfera: ainda recuperavel pela componente dominante)
    def chave_dir(d):
        ac = [abs(d.x), abs(d.y), abs(d.z)]
        k = ac.index(max(ac))
        uv = [i for i in range(3) if i != k]
        a, b = d[uv[0]] / ac[k], d[uv[1]] / ac[k]
        return (k, 1 if d[k] > 0 else -1, int((a + 1) / 2 * n * 0.9999) // mod, int((b + 1) / 2 * n * 0.9999) // mod)
    mod_h, mod_led = {}, {}
    faces = list(bm.faces)
    info = []
    for f in faces:
        d = f.calc_center_median().normalized()
        ck = chave_dir(d)
        if ck not in mod_h:
            p = Vector((d.x * 2.1 + semente, d.y * 2.1, d.z * 2.1))
            zona = noise.fractal(p, 1.0, 2.0, 3) * 0.5 + 0.5
            mod_h[ck] = (0.015 + 0.075 * zona ** 1.2 + rnd.choice((0.0, 0.0, 0.02, 0.05))) * R
            mod_led[ck] = rnd.random() < 0.38
        info.append((f, ck, d))
    res = bmesh.ops.inset_individual(bm, faces=faces, thickness=gap * (2 * R / n / 2.2), use_even_offset=True)
    # as faces originais viram os topos (menores); anel entre paineis = costura
    tops = [f for f, ck, d in info]
    ts = set(tops)
    seam_faces = [f for f in bm.faces if f not in ts]
    bmesh.ops.delete(bm, geom=seam_faces, context='FACES_ONLY')      # sem anel: a costura mostra o globo interno (profundidade real)
    ext = bmesh.ops.extrude_discrete_faces(bm, faces=tops)
    mapa = []
    for (f0, ck, d), f in zip(info, ext['faces']):
        h = mod_h[ck] + rnd.uniform(0, 0.012) * R
        for v in f.verts:
            v.co += f.normal * h
        led = mod_led[ck]
        # grupo de LED por longitude (a sequencia 'onda' corre ao redor)
        lon = (math.atan2(d.x, d.z) / (2 * math.pi) + 0.5 + 0.08 * noise.noise(Vector((d.x * 3, d.y * 3, d.z * 3)))) % 1.0
        f.material_index = (2 + int(lon * n_led) % n_led) if led else 0
        mapa.append((f, ck, d, h))
    # laterais das extrusoes ja herdam material do topo -> metal
    for f in bm.faces:
        if f.material_index >= 2 and abs(f.normal.dot(f.calc_center_median().normalized())) < 0.5:
            f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    for m in mats:
        me.materials.append(m)
    # direcoes por modulo para shape key (abertura)
    dirs = {}
    for f, ck, d, h in mapa:
        dirs.setdefault(ck, d)
    # associa cada vertice (pos. pos-extrusao) ao modulo mais proximo por direcao
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    return me, dirs, chave_dir


def shape_abertura(obj, R, n, mod, chave_dir, dirs, semente=1, desloc=0.30, nome='abre', expr='min(1.0, drop)'):
    """Shape key 'abre': cada modulo desliza para fora (e gira um pouco). Valor dirigido pelo drop. Sem explodir: pecas voltam."""
    rnd = random.Random(semente + 99)
    off = {ck: (0.35 + 0.65 * rnd.random()) * desloc * R for ck in dirs}
    me = obj.data
    obj.shape_key_add(name='Basis')
    sk = obj.shape_key_add(name=nome)
    for i, v in enumerate(me.vertices):
        d = v.co.normalized()
        ck = chave_dir(d)
        o = off.get(ck, 0.0)
        # descoloca tambem proporcional a altura (relevo cresce) - e leve torcao tangencial
        sk.data[i].co = v.co + d * o
    K.driver(sk, 'value', expr, 1.0, 0.0)
    return sk


# ---------- olho ----------
def material_olho(nome, pal, theta_buraco, R_sub=1.0):
    """Globo interno: dentro do cone do buraco = olho (esclera emissiva com veias, iris radial por fibras, pupila que dilata no kick);
    fora = nucleo (brilho que vaza pelas costuras)."""
    m = K.pbr(nome, (0.03, 0.03, 0.035), 0.0, 0.18)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nd(m, 'ShaderNodeTexCoord')
    sp = nd(m, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    X, Y, Z = (sp, 'X'), (sp, 'Y'), (sp, 'Z')
    ln = nd(m, 'ShaderNodeVectorMath', operation='LENGTH'); nt.links.new(tc.outputs['Object'], ln.inputs[0])
    # theta = angulo ate o eixo -Y
    cosr = mt(m, 'DIVIDE', mt(m, 'MULTIPLY', Y, -1.0), (ln, 'Value'))
    theta = mt(m, 'ARCCOSINE', mt(m, 'MAXIMUM', mt(m, 'MINIMUM', cosr, 1.0), -1.0))
    r = mt(m, 'DIVIDE', theta, theta_buraco)               # 0 no centro, 1 na borda do buraco
    phi = mt(m, 'ARCTAN2', X, Z)
    # --- iris ---
    ri = 0.76                                                # fracao do raio ocupada pela iris
    fib_vec = nd(m, 'ShaderNodeCombineXYZ')
    _set(fib_vec, 0, mt(m, 'MULTIPLY', phi, 6.0)); _set(fib_vec, 1, mt(m, 'MULTIPLY', r, 5.0)); fib_vec.inputs[2].default_value = 1.7
    fib = nd(m, 'ShaderNodeTexNoise', {'Scale': 3.0, 'Detail': 7.0, 'Roughness': 0.7}); nt.links.new(fib_vec.outputs[0], fib.inputs[0])
    fib2_vec = nd(m, 'ShaderNodeCombineXYZ')
    _set(fib2_vec, 0, mt(m, 'MULTIPLY', phi, 14.0)); _set(fib2_vec, 1, mt(m, 'MULTIPLY', r, 9.0)); fib2_vec.inputs[2].default_value = 8.1
    fib2 = nd(m, 'ShaderNodeTexNoise', {'Scale': 4.0, 'Detail': 4.0}); nt.links.new(fib2_vec.outputs[0], fib2.inputs[0])
    fibras = mt(m, 'ADD', mt(m, 'MULTIPLY', (fib, 'Fac'), 1.0), mt(m, 'MULTIPLY', (fib2, 'Fac'), 0.6))
    # pupila: raio dirigido pelo kick (dilata)
    pr = vnode(m, 'min(1.0, kick*kick + 0.45*drop)', 0.20, 0.17)          # fracao de ri
    pr_abs = mt(m, 'MULTIPLY', pr, ri)
    r_iris = mt(m, 'DIVIDE', r, ri)
    cor_i = ramp(m, mt(m, 'DIVIDE', mt(m, 'SUBTRACT', r, pr_abs), mt(m, 'SUBTRACT', ri, pr_abs), clamp=True),
                 [(0.0, (pal['alt'][0] * 1.0, pal['alt'][1] * 0.85, pal['alt'][2] * 0.7, 1)),
                  (0.25, (pal['luz'][0], pal['luz'][1] * 0.8, pal['luz'][2] * 0.6, 1)),
                  (0.8, (pal['luz'][0] * 0.28, pal['luz'][1] * 0.2, pal['luz'][2] * 0.18, 1)),
                  (1.0, (0.01, 0.006, 0.004, 1))])
    cor_f = nd(m, 'ShaderNodeMix', data_type='RGBA')
    _set(cor_f, 'Factor', mp_range(m, fibras, 0.6, 1.5, 0.15, 1.0))
    cor_f.inputs['A'].default_value = (0.01, 0.006, 0.004, 1)
    nt.links.new(cor_i.outputs[0], cor_f.inputs['B'])
    # pupila escura (borda suave)
    pup = mp_range(m, r, mt(m, 'SUBTRACT', pr_abs, 0.012), mt(m, 'ADD', pr_abs, 0.012), 0.0, 1.0)
    # iris vs esclera
    iris_msk = mp_range(m, r, ri, ri + 0.04, 1.0, 0.0)
    veias_v = nd(m, 'ShaderNodeTexNoise', {'Scale': 9.0, 'Detail': 8.0, 'Roughness': 0.65, 'Distortion': 1.2}); nt.links.new(tc.outputs['Object'], veias_v.inputs[0])
    veias = mp_range(m, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', (veias_v, 'Fac'), 0.5)), 0.0, 0.07, 1.0, 0.0)
    esc_c = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(esc_c, 'Factor', mt(m, 'MULTIPLY', veias, 0.55))
    esc_c.inputs['A'].default_value = (0.42, 0.27, 0.2, 1)
    esc_c.inputs['B'].default_value = (pal['luz'][0], pal['luz'][1] * 0.25, pal['luz'][2] * 0.1, 1)
    # mistura iris/esclera/pupila
    m1 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m1, 'Factor', iris_msk)
    nt.links.new(esc_c.outputs['Result'], m1.inputs['A']); nt.links.new(cor_f.outputs['Result'], m1.inputs['B'])
    m2 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m2, 'Factor', pup)
    m2.inputs['A'].default_value = (0.0, 0.0, 0.0, 1)
    nt.links.new(m1.outputs['Result'], m2.inputs['B'])
    # nucleo (fora do buraco): brilho quente
    fora = mp_range(m, r, 0.98, 1.06, 0.0, 1.0)
    core_c = nd(m, 'ShaderNodeRGB'); core_c.outputs[0].default_value = (*pal['luz'], 1)
    m3 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m3, 'Factor', fora)
    nt.links.new(m2.outputs['Result'], m3.inputs['A']); nt.links.new(core_c.outputs[0], m3.inputs['B'])
    heroi = vnode(m, K.grupo('heroi'), 1.0, 0.0)
    k = mt(m, 'MULTIPLY', mt(m, 'ADD', 0.14, mt(m, 'MULTIPLY', heroi, 0.40)), mt(m, 'ADD', mt(m, 'MULTIPLY', fora, 0.55), mt(m, 'MULTIPLY', mt(m, 'SUBTRACT', 1.0, fora), 1.0)))
    nt.links.new(m3.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(m3.outputs['Result'], b.inputs['Emission Color'])
    # a pupila nao emite
    emis = mt(m, 'MULTIPLY', k, pup)
    nt.links.new(emis[0].outputs[0], b.inputs['Emission Strength'])
    b.inputs['Coat Weight'].default_value = 1.0
    b.inputs['Coat Roughness'].default_value = 0.03
    # relevo das fibras
    bp = nd(m, 'ShaderNodeBump', {'Strength': 0.5, 'Distance': 0.01}); _set(bp, 'Height', mt(m, 'MULTIPLY', fibras, iris_msk))
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def material_nucleo(nome, pal, expr_g=None):
    """Nucleo de cristal/energia: emissao radial pulsante (esfera interna, vaza pelas costuras da casca)."""
    m = K.pbr(nome, (0.02, 0.02, 0.03), 0.0, 0.3)
    b = m.node_tree.nodes['Principled BSDF']
    nt = m.node_tree
    lw = nd(m, 'ShaderNodeLayerWeight', {'Blend': 0.5})
    ns = nd(m, 'ShaderNodeTexNoise', {'Scale': 3.0, 'Detail': 6.0})
    tc = nd(m, 'ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], ns.inputs[0])
    heroi = vnode(m, expr_g or K.grupo('heroi'), 1.0, 0.0)
    f = mt(m, 'MULTIPLY', mt(m, 'ADD', 0.1, (ns, 'Fac')), mt(m, 'ADD', 0.06, mt(m, 'MULTIPLY', heroi, 0.35)))
    b.inputs['Emission Color'].default_value = (*pal['luz'], 1)
    nt.links.new(f[0].outputs[0], b.inputs['Emission Strength'])
    return m


# ---------- cristal ----------
def cristal_vidro(nome, cor, ior=1.5):
    m = K.pbr(nome, cor, 0.0, 0.03)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Emission Color'].default_value = (*cor, 1)
    b.inputs['Emission Strength'].default_value = 0.0
    K.driver(b.inputs['Emission Strength'], 'default_value', K.grupo('heroi') + ' + 0.8*caixa*caixa', 0.35, 0.04)
    return m


def malha_cristal(nome, mat, rnd, comp=1.0, larg=0.28, lados=6):
    """Prisma facetado com ponta: bipiramide alongada (hard-surface)."""
    bm = bmesh.new()
    top = [(math.cos(a) * larg, math.sin(a) * larg) for a in [2 * math.pi * i / lados for i in range(lados)]]
    v_base = [bm.verts.new((x, y, 0.0)) for x, y in top]
    v_mid = [bm.verts.new((x * 1.0, y * 1.0, comp * 0.75)) for x, y in top]
    ap = bm.verts.new((0, 0, comp))
    bm.verts.ensure_lookup_table()
    bm.faces.new(v_base[::-1])
    for i in range(lados):
        j = (i + 1) % lados
        bm.faces.new((v_base[i], v_base[j], v_mid[j], v_mid[i]))
        bm.faces.new((v_mid[i], v_mid[j], ap))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return me


# ---------- plateia ----------
def malha_pessoa(nome, mat, rnd, variante=0):
    bm = bmesh.new()
    r = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, 0.0)) @ Matrix.Diagonal((0.088, 0.105, 0.115, 1.0)), verts=r['verts'])
    r2 = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.01, -0.21)) @ Matrix.Diagonal((0.20, 0.11, 0.14, 1.0)), verts=r2['verts'])
    r3 = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.045, radius2=0.05, depth=0.14)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.01, -0.10)), verts=r3['verts'])
    if variante == 1:                                           # coque
        r4 = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.07, 0.16)) @ Matrix.Diagonal((0.055, 0.055, 0.055, 1.0)), verts=r4['verts'])
    elif variante == 2:                                         # bone
        r4 = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.12, radius2=0.1, depth=0.07)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.0, 0.12)), verts=r4['verts'])
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return me


def malha_braco_celular(nome, mat_pele, mat_corpo, mat_tela, ang_deg, lado=1):
    """Pessoa com braco levantado segurando celular: antebraco inclinado + mao + celular (corpo + tela emissiva voltada p/ palco = +Y)."""
    bm = bmesh.new()
    a = math.radians(ang_deg)
    ombro = Vector((0.24 * lado, 0.0, -0.22))
    comp = 0.78
    topo = ombro + Vector((math.sin(a) * lado * comp * 0.55, 0.08, math.cos(a) * comp))
    d = topo - ombro
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.065, radius2=0.048, depth=d.length)
    z = Vector((0, 0, 1)); q = z.rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation((ombro + topo) / 2) @ q.to_matrix().to_4x4(), verts=r['verts'])
    for f in bm.faces:
        f.material_index = 0
    n0 = len(bm.faces)
    # mao
    r2 = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(topo) @ Matrix.Diagonal((0.05, 0.05, 0.05, 1.0)), verts=r2['verts'])
    # celular: caixa 0.07 x 0.012 x 0.15 sobre a mao, tela na face +Y... (lado do palco)
    cb = bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix.Translation(topo + Vector((0, 0.0, 0.13))) @ Matrix.Rotation(math.radians(-12 if lado > 0 else 12), 4, 'X') @ Matrix.Diagonal((0.075, 0.014, 0.15, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=cb['verts'])
    bm.faces.ensure_lookup_table()
    # tela = face +Y do celular (a que mais aponta para +Y entre as faces do cubo)
    fcb = [f for f in bm.faces if set(f.verts) <= set(cb['verts'])]
    tela = max(fcb, key=lambda f: f.normal.y * (1 if lado > 0 else -1))
    for f in fcb:
        f.material_index = 2 if f is tela else 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for mm in (mat_pele, mat_corpo, mat_tela):
        me.materials.append(mm)
    for p in me.polygons:
        p.use_smooth = (p.material_index != 2 and p.material_index != 1)
    return me


def material_tela_celular(nome, pal):
    """Tela de celular: emissao com cintilacao por objeto (Random) e por quadro; hat acende mais telas."""
    m = K.pbr(nome, (0.02, 0.02, 0.025), 0.0, 0.2)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    oi = nd(m, 'ShaderNodeObjectInfo')
    fr = vnode(m, 'frame', 1.0, 0.0)
    pisca = mt(m, 'ADD', 0.75, mt(m, 'MULTIPLY', mt(m, 'SINE', mt(m, 'ADD', mt(m, 'MULTIPLY', fr, 0.35), mt(m, 'MULTIPLY', (oi, 'Random'), 40.0))), 0.25))
    hat = vnode(m, K.grupo('hat'), 1.0, 0.0)
    lig = mp_range(m, mt(m, 'SUBTRACT', mt(m, 'ADD', 0.40, mt(m, 'MULTIPLY', hat, 0.5)), (oi, 'Random')), 0.0, 0.08, 0.0, 1.0)
    cm = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(cm, 'Factor', (oi, 'Random'))
    cm.inputs['A'].default_value = (1.0, 0.93, 0.8, 1); cm.inputs['B'].default_value = (pal['alt'][0] * 0.7 + 0.3, pal['alt'][1] * 0.7 + 0.3, pal['alt'][2] * 0.7 + 0.3, 1)
    nt.links.new(cm.outputs['Result'], b.inputs['Emission Color'])
    f = mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', pisca, lig), mt(m, 'ADD', 0.5, mt(m, 'MULTIPLY', hat, 1.0)))
    nt.links.new(f[0].outputs[0], b.inputs['Emission Strength'])
    return m


# ---------- fumaca ----------
def material_fumaca(nome, pal, dens=0.05, expr='baixo*baixo + 0.3*drop', ganho=0.04):
    """Fumaca de palco: densidade por ruido fractal (grumos), mais densa perto do chao, espalhamento forward (feixes)."""
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    tc = nd(m, 'ShaderNodeTexCoord')
    mp = nd(m, 'ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    K.driver(mp.inputs['Location'], 'default_value', 'baixo', 2.0, 0.0, idx=1) if False else None
    ns = nd(m, 'ShaderNodeTexNoise', {'Scale': 0.09, 'Detail': 8.0, 'Roughness': 0.65, 'Distortion': 0.5}); nt.links.new(mp.outputs[0], ns.inputs[0])
    co = ramp(m, (ns, 'Fac'), [(0.40, 0.0), (0.72, 1.0)])
    sp = nd(m, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    alt = mp_range(m, (sp, 'Z'), 0.0, 0.7, 1.0, 0.1)
    dbase = vnode(m, expr, ganho, dens)
    d = mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', (co, 0), alt), dbase)
    pv.inputs['Color'].default_value = (*[min(1.0, c * 1.4 + 0.08) for c in pal['nevoa']], 1)
    pv.inputs['Anisotropy'].default_value = 0.45
    nt.links.new(d[0].outputs[0], pv.inputs['Density'])
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    return m
