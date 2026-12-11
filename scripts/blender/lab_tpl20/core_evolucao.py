# TPL20 - helpers da familia EVOLUCAO (EXPERIMENT 2026-12-10): carregam os scripts ANTIGOS (lab_t1/t3, sem editar)
# e acrescentam ambiente e reacoes novas: agua/piso molhado com reflexo, feixes volumetricos, LED sequencial pela 'onda',
# caos controlado no drop (faiscas + glitch). Funcoes do T4c COPIADAS de lab_t4_cubos/build_t4c.py (o original e um
# script de execucao direta, nao importavel) - origem marcada em cada uma.
import bpy, bmesh, sys, os, math, random, importlib.util
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C

VB = C.ROOT + '/scripts/blender'


def carrega(pasta, nome):
    """Executa um modulo antigo (ex.: lab_t3_galeria/01_arquitetura.py) sem copiar nem editar."""
    d = VB + '/' + pasta
    if d not in sys.path:
        sys.path.insert(0, d)
    sp = importlib.util.spec_from_file_location('%s_%s' % (pasta, nome), d + '/' + nome + '.py')
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


# ---------- ambiente novo ----------
def agua(nome, x0, x1, y0, y1, z, expr_ondula, ganho=0.25, cor=(0.004, 0.01, 0.014)):
    """Lamina d'agua: reflexo forte, ondulacao (bump) que cresce com o canal dado; + light probe plano (EEVEE)."""
    m = K.agua(nome, cor, 0.02)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    geo = K._no(m, 'ShaderNodeNewGeometry')
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.6; ns.inputs['Detail'].default_value = 6.0
    wv = K._no(m, 'ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 0.9
    wv.inputs['Distortion'].default_value = 2.0
    nt.links.new(geo.outputs['Position'], ns.inputs['Vector']); nt.links.new(geo.outputs['Position'], wv.inputs['Vector'])
    ad = K._no(m, 'ShaderNodeMath'); ad.operation = 'ADD'
    nt.links.new(ns.outputs['Fac'], ad.inputs[0]); nt.links.new(wv.outputs['Fac'], ad.inputs[1])
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.01
    K.driver(bp.inputs['Strength'], 'default_value', expr_ondula, ganho, 0.03)
    nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    for k in ('Transmission Weight',):
        if k in b.inputs:
            b.inputs[k].default_value = 0.0                     # lamina fina sobre o piso: so reflexo
    me = K.malha(nome, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m)
    o = K.obj(nome, me, 'agua')
    pr = bpy.data.lightprobes.new(nome + '_probe', 'PLANE')
    po = bpy.data.objects.new(nome + '_probe', pr); bpy.context.scene.collection.objects.link(po)
    po.location, po.scale = ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.002), ((x1 - x0) / 2, (y1 - y0) / 2, 1)
    return o


def piso(nome, meia, z=0.0, cor=(0.010, 0.011, 0.014), poca=0.55, escala=1.4, col='cenario'):
    """Piso molhado (pocas espelhadas + seco fosco) + light probe plano para o reflexo do heroi (refino 2026-12-10)."""
    m = K.piso_molhado(nome, cor, poca, escala)
    o = K.obj(nome, K.malha(nome, [(-meia, -meia, z), (meia, -meia, z), (meia, meia, z), (-meia, meia, z)], [(0, 1, 2, 3)], m), col)
    pr = bpy.data.lightprobes.new(nome + '_probe', 'PLANE')
    po = bpy.data.objects.new(nome + '_probe', pr); bpy.context.scene.collection.objects.link(po)
    po.location, po.scale = (0, 0, z + 0.002), (meia, meia, 1)
    return o


def grade_led(nome, centro, n, passo, cor, ganho=3.0, base_expr='0.03*base + 0.45*drop', esp=0.014, z=0.004):
    """Aneis QUADRADOS concentricos de LED embutidos no piso: a 'onda' corre do centro para fora (anel k acende em k/n)."""
    cx, cy = centro
    for k in range(1, n + 1):
        m = K.led_seq('%s_%d' % (nome, k), cor, k - 1, n, ganho, 1.4, base_expr)
        d = k * passo
        for (ax, ay), (bx, by) in (((-d, -d), (d, -d)), ((d, -d), (d, d)), ((d, d), (-d, d)), ((-d, d), (-d, -d))):
            a3, b3 = Vector((cx + ax, cy + ay, z)), Vector((cx + bx, cy + by, z))
            dd = b3 - a3
            o = K.obj(nome, K.caixa(nome, (esp, esp, dd.length), m), 'leds', loc=(a3 + b3) / 2)
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = dd.to_track_quat('Z', 'Y')


def feixe(nome, loc, alvo, cor, expr, watts, abertura=7.0):
    l = bpy.data.lights.new(nome, 'SPOT')
    l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = cor, math.radians(abertura), 0.3, 0.04
    o = bpy.data.objects.new(nome, l); K.colecao('feixes').objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    K.driver(l, 'energy', expr, watts, watts * 0.03)
    return o


def fita_led(nome, a, b, n, cor, esp=0.03, ganho=8.0, base_expr='0.2*base + 0.6*drop'):
    """Linha a->b cortada em n segmentos; cada um acende quando a 'onda' passa (LED SO embutido, rente a superficie)."""
    a, b = Vector(a), Vector(b)
    d = (b - a) / n
    q = d.to_track_quat('Z', 'Y')
    for i in range(n):
        m = K.led_seq('%s_%02d' % (nome, i), cor, i, n, ganho=ganho, larg=2.0, base_expr=base_expr)
        o = K.obj('%s_%02d' % (nome, i), K.caixa(nome, (esp, esp, d.length * 0.86), m), 'leds', loc=a + d * (i + 0.5))
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q


def faiscas(nome, centro, raio, n, cor, rnd, expr='drop', ganho=1.0):
    """Faiscas/estilhacos de luz: escala 0 fora do drop (nao existem na calma), esticadas para fora do centro."""
    m = K.emissivo(nome, cor, '0.5 + kick*kick', 22.0, 6.0)
    me = K.caixa(nome, (0.025, 0.025, 1.0), m)
    for i in range(n):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        r = raio * rnd.uniform(0.6, 1.6)
        o = K.obj('%s_%03d' % (nome, i), me, 'faiscas', loc=Vector(centro) + v * r)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = v.to_track_quat('Z', 'Y')
        L = rnd.uniform(0.15, 0.7)
        for k, g in ((0, 1.0), (1, 1.0), (2, L)):
            K.driver(o, 'scale', expr, g * ganho, 0.0, idx=k)
        o.visible_shadow = False


def glitch(expr='drop', forca=0.035):
    """Caos controlado no compositor: dispersao cromatica (Lens Distortion) so no drop. Encaixa na arvore do render_setup."""
    sc = bpy.context.scene
    nt = sc.compositing_node_group
    if not nt:
        return False
    gl = next((n for n in nt.nodes if n.bl_idname == 'CompositorNodeGlare'), None)
    out = next((n for n in nt.nodes if n.bl_idname == 'NodeGroupOutput'), None)
    ld = nt.nodes.new('CompositorNodeLensdist')
    try:
        K.driver(ld.inputs['Dispersion'], 'default_value', expr, forca, 0.0)
    except Exception as e:                                    # driver em no do compositor pode falhar: sem glitch
        print('TPL glitch sem driver:', e)
        nt.nodes.remove(ld)
        return False
    nt.links.new(gl.outputs['Image'], ld.inputs['Image'])
    nt.links.new(ld.outputs['Image'], out.inputs['Image'])
    return True


# ---------- T4c (COPIA de lab_t4_cubos/build_t4c.py, 2026-12-08; parametros em T4C) ----------
T4C = dict(lado=2.2, grade=8, grandes=5, medios=0.42, fresta=0.040, chanfro=0.17, frag=44, solto=(0.35, 1.70),
           saliencia=0.11, abre=0.22, pedra=((0.035, 0.07, 0.30), (0.14, 0.05, 0.34), (0.05, 0.16, 0.36), (0.22, 0.06, 0.26)),
           metal=0.55, rug=0.2, vidro=0.14, quente=(1.0, 0.40, 0.07), semente=11)


def pedra(nome, cor, expr_nivel, quente):
    """Origem: build_t4c.pedra. Mudanca: 'nivel' (veios) ligado por driver ao AUDIO_BANDS em vez de keyframes."""
    T = T4C
    m = K.pbr(nome, cor, T['metal'], T['rug']); nt = m.node_tree; n, lk = nt.nodes, nt.links.new; b = n['Principled BSDF']
    b.inputs['Transmission Weight'].default_value = T['vidro']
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
    vo = n.new('ShaderNodeTexVoronoi'); vo.distance = 'CHEBYCHEV'; vo.inputs['Scale'].default_value = 9.0
    lk(tc.outputs['Object'], vo.inputs['Vector'])
    sep = n.new('ShaderNodeSeparateColor'); lk(vo.outputs['Color'], sep.inputs['Color'])
    veio = n.new('ShaderNodeMath'); veio.operation = 'GREATER_THAN'; veio.inputs[1].default_value = 0.975
    lk(sep.outputs[0], veio.inputs[0])
    mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; lk(veio.outputs[0], mu.inputs[0])
    K.driver(mu.inputs[1], 'default_value', expr_nivel, 1.0, 0.0)
    b.inputs['Emission Color'].default_value = (*quente, 1); lk(mu.outputs[0], b.inputs['Emission Strength'])
    return m


def cubo(nome, lado, material, dz=None):
    """Origem: build_t4c.malha."""
    hx = hy = lado / 2; hz = (dz or lado) / 2
    v = [(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(nome); me.from_pydata(v, [], f); me.materials.append(material)
    return me


def chanfra_cubao(me, desloc, meia, w):
    """Origem: build_t4c.chanfra_cubao (identica)."""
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


def divide(n, grandes, rnd, corte=0):
    """Origem: build_t4c.divide (identica; rnd passado por argumento)."""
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
        if rnd.random() < T4C['medios']:
            poe(c, 2)
    for c in sorted(livre):
        poe(c, 1)
    faces = (0, n) + ((corte,) if corte else ())
    return [(c, s) for c, s in saida if any(v in faces or v + s in faces for v in c)]


def artefato(nome, lado, n, grandes, pai, mats, rnd, col='heroi', corte=0):
    """Origem: build_t4c.artefato (sem as placas; devolve (obj, p0, fora) por peca)."""
    T = T4C
    cel = lado / n; meshes = {}; pecas = []
    for idx, (c, s) in enumerate(divide(n, grandes, rnd, corte)):
        por_fora = any(v == 0 or v + s == n for v in c)
        p0 = Vector(tuple((c[i] + s / 2) * cel - lado / 2 for i in range(3)))
        d = max(range(3), key=lambda i: abs(p0[i]) + rnd.random() * 0.05)
        fora = Vector((0, 0, 0)); fora[d] = 1.0 if p0[d] >= 0 else -1.0
        aresta = sum(v == 0 or v + s == n for v in c) >= 2
        sal = rnd.uniform(-0.5, 1.0) * T['saliencia'] * lado / 2.4 * por_fora * (not (corte and aresta))
        m = rnd.randrange(len(mats))
        if (s, m) not in meshes:
            meshes[(s, m)] = cubo('%s_m%d_%d' % (nome, s, m), s * cel - T['fresta'] * lado / 2.4, mats[m])
        o = bpy.data.objects.new('%s_%03d' % (nome, idx), meshes[(s, m)]); K.colecao(col).objects.link(o)
        o.parent = pai; o.location = p0 + fora * sal
        if corte:
            me = o.data.copy(); chanfra_cubao(me, p0 + fora * sal, lado / 2 - T['fresta'] * lado / 4.8, T['chanfro']); o.data = me
        pecas.append((o, p0.copy(), fora.copy()))
    return pecas
