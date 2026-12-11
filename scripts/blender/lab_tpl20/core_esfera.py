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
    # laterais finas dos modulos LED = filetes 'costura' (material 1): cintilam com o hat (modulos finos)
    for f, ck, d, h in mapa:
        if mod_led[ck]:
            for e in f.edges:
                for fl in e.link_faces:
                    if fl is not f and fl.material_index == 0 and abs(fl.normal.dot(fl.calc_center_median().normalized())) < 0.5:
                        fl.material_index = 1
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




# ---------- mundo de estudio: o que as superficies brilhantes REFLETEM ----------
# Para a camera o fundo continua escuro (Is Camera Ray); para reflexo/refracao existem softboxes, tiras e uma janela.
def _vmath(m, op, a=None, b=None, c=None):
    n = nd(m, 'ShaderNodeVectorMath', operation=op)
    if a is not None:
        _set(n, 0, a)
    if b is not None:
        _set(n, 1, b)
    if c is not None:
        _set(n, 2, c)
    return n


def mundo_estudio(pal, caixas, ambiente=0.0, forca=0.35):
    """caixas: lista de dict(n=(x,y,z) direcao, hw, hh (meia largura/altura em tangente), cor, inten, expr=None, janela=False, up=(0,0,1))."""
    w = bpy.data.worlds.new('estudio'); w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    tc = nd(w, 'ShaderNodeTexCoord'); D = (tc, 'Generated')
    soma = None
    for cx in caixas:
        n = Vector(cx['n']).normalized()
        up = Vector(cx.get('up', (0, 0, 1)))
        if abs(n.dot(up.normalized())) > 0.95:
            up = Vector((0, 1, 0))
        t1 = n.cross(up).normalized(); t2 = n.cross(t1).normalized()
        dn = _vmath(w, 'DOT_PRODUCT', D, tuple(n)); du = _vmath(w, 'DOT_PRODUCT', D, tuple(t1)); dv = _vmath(w, 'DOT_PRODUCT', D, tuple(t2))
        u = mt(w, 'DIVIDE', (du, 1), (dn, 1)); v = mt(w, 'DIVIDE', (dv, 1), (dn, 1))
        au, av = mt(w, 'ABSOLUTE', u), mt(w, 'ABSOLUTE', v)
        sf = cx.get('soft', 0.05)
        mu = mp_range(w, au, cx['hw'], cx['hw'] + sf, 1.0, 0.0)
        mv = mp_range(w, av, cx['hh'], cx['hh'] + sf, 1.0, 0.0)
        msk = mt(w, 'MULTIPLY', mu, mv)
        msk = mt(w, 'MULTIPLY', msk, mp_range(w, (dn, 1), 0.15, 0.3, 0.0, 1.0))
        if cx.get('janela'):                                     # 2x2 vidracas com caixilho
            msk = mt(w, 'MULTIPLY', msk, mp_range(w, au, 0.010, 0.026, 0.0, 1.0))
            msk = mt(w, 'MULTIPLY', msk, mp_range(w, av, 0.010, 0.026, 0.0, 1.0))
        inten = vnode(w, cx['expr'], cx['inten'], cx.get('piso', cx['inten'] * 0.25)) if cx.get('expr') else cx['inten']
        cor = nd(w, 'ShaderNodeRGB'); cor.outputs[0].default_value = (*cx['cor'], 1)
        s = _vmath(w, 'SCALE', (cor, 0)); _set(s, 'Scale', mt(w, 'MULTIPLY', msk, inten))
        soma = s if soma is None else _vmath(w, 'ADD', (soma, 0), (s, 0))
    fd = pal['fundo']
    amb = nd(w, 'ShaderNodeRGB'); amb.outputs[0].default_value = (fd[0] * (1 + ambiente), fd[1] * (1 + ambiente), fd[2] * (1 + ambiente), 1)
    lpg = nd(w, 'ShaderNodeLightPath')
    gl_or_tr = mt(w, 'MAXIMUM', (lpg, 'Is Glossy Ray'), (lpg, 'Is Transmission Ray'))
    soma = _vmath(w, 'SCALE', (soma, 0)); _set(soma, 'Scale', gl_or_tr)
    tot = _vmath(w, 'ADD', (soma, 0), (amb, 0))
    lp = nd(w, 'ShaderNodeLightPath')
    mx = nd(w, 'ShaderNodeMix', data_type='RGBA'); _set(mx, 'Factor', (lp, 'Is Camera Ray'))
    nt.links.new(tot.outputs[0], mx.inputs['A'])
    mx.inputs['B'].default_value = (fd[0], fd[1], fd[2], 1)
    nt.links.new(mx.outputs['Result'], bg.inputs['Color']); bg.inputs['Strength'].default_value = forca
    nt.links.new(bg.outputs[0], out.inputs[0])
    bpy.context.scene.world = w
    return w


# ---------- olho ----------
def material_olho(nome, pal, th, ti):
    """Globo interno realista: esclera branca-rosada com vasos ramificados, umidade (coat + rugosidade variavel), SSS leve;
    iris com fibras radiais (sem emenda), criptas, colarete, limbo escuro e pupila que dilata no kick/drop.
    th = angulo (rad) da abertura da casca; ti = angulo do raio da iris. Fora da abertura = nucleo que vaza pelas frestas."""
    m = K.pbr(nome, (0.7, 0.62, 0.56), 0.0, 0.25)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nd(m, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    sp = nd(m, 'ShaderNodeSeparateXYZ'); nt.links.new(P, sp.inputs[0])
    X, Y, Z = (sp, 'X'), (sp, 'Y'), (sp, 'Z')
    ln = nd(m, 'ShaderNodeVectorMath', operation='LENGTH'); nt.links.new(P, ln.inputs[0])
    cosr = mt(m, 'DIVIDE', mt(m, 'MULTIPLY', Y, -1.0), (ln, 'Value'))
    theta = mt(m, 'ARCCOSINE', mt(m, 'MAXIMUM', mt(m, 'MINIMUM', cosr, 1.0), -1.0))
    ri = mt(m, 'DIVIDE', theta, ti)                                           # 0 no centro, 1 no limbo
    rho = mt(m, 'MAXIMUM', mt(m, 'SQRT', mt(m, 'ADD', mt(m, 'MULTIPLY', X, X), mt(m, 'MULTIPLY', Z, Z))), 1e-4)
    cs, sn = mt(m, 'DIVIDE', Z, rho), mt(m, 'DIVIDE', X, rho)                 # direcao angular sem emenda
    # pupila: dilata no kick (0.26 -> 0.46 do raio da iris)
    pr = vnode(m, 'min(1.0, kick*kick + 0.5*drop)', 0.20, 0.26)
    t = mp_range(m, ri, pr, 1.0, 0.0, 1.0)                                    # 0 na borda da pupila -> 1 no limbo
    # fibras radiais: ruido esticado na direcao do raio (angulo rapido, raio lento) + fibras finas
    def vec3(a, b, c):
        v = nd(m, 'ShaderNodeCombineXYZ'); _set(v, 0, a); _set(v, 1, b); _set(v, 2, c); return v
    f1 = nd(m, 'ShaderNodeTexNoise', {'Scale': 1.0, 'Detail': 7.0, 'Roughness': 0.62})
    nt.links.new(vec3(mt(m, 'MULTIPLY', cs, 11.0), mt(m, 'MULTIPLY', sn, 11.0), mt(m, 'MULTIPLY', ri, 1.6)).outputs[0], f1.inputs[0])
    f2 = nd(m, 'ShaderNodeTexNoise', {'Scale': 1.0, 'Detail': 3.0, 'Roughness': 0.5})
    nt.links.new(vec3(mt(m, 'MULTIPLY', cs, 26.0), mt(m, 'MULTIPLY', sn, 26.0), mt(m, 'ADD', mt(m, 'MULTIPLY', ri, 2.2), 9.0)).outputs[0], f2.inputs[0])
    fibras = mt(m, 'ADD', mt(m, 'MULTIPLY', (f1, 'Fac'), 0.7), mt(m, 'MULTIPLY', (f2, 'Fac'), 0.5))           # ~0.1..1.2
    # criptas: manchas escuras mais perto da pupila (voronoi)
    vo = nd(m, 'ShaderNodeTexVoronoi', {'Scale': 1.0, 'Randomness': 1.0})
    nt.links.new(vec3(mt(m, 'MULTIPLY', cs, mt(m, 'ADD', mt(m, 'MULTIPLY', ri, 5.0), 1.0)), mt(m, 'MULTIPLY', sn, mt(m, 'ADD', mt(m, 'MULTIPLY', ri, 5.0), 1.0)), mt(m, 'MULTIPLY', ri, 3.0)).outputs[0], vo.inputs[0])
    vo.inputs['Scale'].default_value = 3.0
    cripta = mp_range(m, (vo, 'Distance'), 0.0, 0.35, 1.0, 0.0)
    cripta = mt(m, 'MULTIPLY', cripta, mp_range(m, t, 0.08, 0.5, 1.0, 0.0))
    # colarete (anel claro e irregular a ~30% da iris)
    dist = nd(m, 'ShaderNodeTexNoise', {'Scale': 1.0, 'Detail': 2.0})
    nt.links.new(vec3(mt(m, 'MULTIPLY', cs, 4.0), mt(m, 'MULTIPLY', sn, 4.0), 3.3).outputs[0], dist.inputs[0])
    t_dist = mt(m, 'ADD', t, mt(m, 'MULTIPLY', mt(m, 'SUBTRACT', (dist, 'Fac'), 0.5), 0.16))
    colar = mp_range(m, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', t_dist, 0.30)), 0.0, 0.10, 1.0, 0.0)
    L, A = pal['luz'], pal['alt']
    cor_i = ramp(m, t, [(0.0, (A[0] * 0.80, A[1] * 0.62, A[2] * 0.25, 1)),
                        (0.22, (L[0] * 0.55 + A[0] * 0.25, L[1] * 0.65 + A[1] * 0.20, L[2] * 0.5 + A[2] * 0.1, 1)),
                        (0.55, (L[0] * 0.42, L[1] * 0.5, L[2] * 0.5, 1)),
                        (0.86, (L[0] * 0.17, L[1] * 0.15, L[2] * 0.14, 1)),
                        (1.0, (0.008, 0.005, 0.004, 1))])
    ganho_f = mt(m, 'ADD', 0.30, mt(m, 'MULTIPLY', fibras, 1.05))                                           # 0.3..1.6
    iris_rgb = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(iris_rgb, 'Factor', 1.0)
    iris_rgb.blend_type = 'MULTIPLY'
    nt.links.new(cor_i.outputs[0], iris_rgb.inputs['A'])
    gf = nd(m, 'ShaderNodeCombineXYZ'); gfc = ganho_f
    _set(gf, 0, gfc); _set(gf, 1, gfc); _set(gf, 2, gfc)
    gcol = nd(m, 'ShaderNodeCombineColor'); _set(gcol, 0, gfc); _set(gcol, 1, gfc); _set(gcol, 2, gfc)
    nt.links.new(gcol.outputs[0], iris_rgb.inputs['B'])
    # criptas escurecem, colarete clareia
    iris2 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(iris2, 'Factor', mt(m, 'MULTIPLY', cripta, 0.75))
    nt.links.new(iris_rgb.outputs['Result'], iris2.inputs['A']); iris2.inputs['B'].default_value = (0.01, 0.005, 0.003, 1)
    iris3 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(iris3, 'Factor', mt(m, 'MULTIPLY', colar, 0.35))
    nt.links.new(iris2.outputs['Result'], iris3.inputs['A']); iris3.inputs['B'].default_value = (A[0], A[1] * 0.9, A[2] * 0.5, 1)
    limbo = mp_range(m, ri, 0.80, 1.0, 1.0, 0.04)                                                        # limbo escuro (profundidade)
    iris4 = nd(m, 'ShaderNodeMix', data_type='RGBA'); iris4.blend_type = 'MULTIPLY'; _set(iris4, 'Factor', 1.0)
    nt.links.new(iris3.outputs['Result'], iris4.inputs['A'])
    gl = nd(m, 'ShaderNodeCombineColor'); _set(gl, 0, limbo); _set(gl, 1, limbo); _set(gl, 2, limbo)
    nt.links.new(gl.outputs[0], iris4.inputs['B'])
    # ---- esclera: branco-rosado + vasos finos ramificados (ruido distorcido, linhas |x-0.5| em 2 escalas) ----
    rosa = nd(m, 'ShaderNodeTexNoise', {'Scale': 1.6, 'Detail': 3.0, 'Roughness': 0.5}); nt.links.new(P, rosa.inputs[0])
    esc_c = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(esc_c, 'Factor', mp_range(m, (rosa, 'Fac'), 0.35, 0.7, 0.0, 0.8))
    esc_c.inputs['A'].default_value = (0.74, 0.69, 0.62, 1)
    esc_c.inputs['B'].default_value = (0.78, 0.47, 0.42, 1)
    v1 = nd(m, 'ShaderNodeTexNoise', {'Scale': 3.2, 'Detail': 8.0, 'Roughness': 0.62, 'Distortion': 1.6}); nt.links.new(P, v1.inputs[0])
    v2 = nd(m, 'ShaderNodeTexNoise', {'Scale': 8.0, 'Detail': 6.0, 'Roughness': 0.6, 'Distortion': 1.1}); nt.links.new(P, v2.inputs[0])
    l1 = mp_range(m, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', (v1, 'Fac'), 0.5)), 0.0, 0.055, 1.0, 0.0)
    l2 = mp_range(m, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', (v2, 'Fac'), 0.5)), 0.0, 0.038, 1.0, 0.0)
    dens = nd(m, 'ShaderNodeTexNoise', {'Scale': 2.2, 'Detail': 2.0}); nt.links.new(P, dens.inputs[0])
    borda = mp_range(m, theta, ti * 1.05, th * 1.15, 0.25, 1.0)                                          # mais vasos na periferia
    veias = mt(m, 'MULTIPLY', mt(m, 'MAXIMUM', mt(m, 'MULTIPLY', l1, 0.9), mt(m, 'MULTIPLY', l2, 0.65)),
               mt(m, 'MULTIPLY', borda, mp_range(m, (dens, 'Fac'), 0.30, 0.65, 0.35, 1.0)))
    esc_v = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(esc_v, 'Factor', mt(m, 'MULTIPLY', veias, 0.95))
    nt.links.new(esc_c.outputs['Result'], esc_v.inputs['A']); esc_v.inputs['B'].default_value = (0.30, 0.025, 0.02, 1)
    # sombra do limbo na esclera
    sh = mp_range(m, theta, ti, ti * 1.14, 0.55, 1.0)
    esc_s = nd(m, 'ShaderNodeMix', data_type='RGBA'); esc_s.blend_type = 'MULTIPLY'; _set(esc_s, 'Factor', 1.0)
    nt.links.new(esc_v.outputs['Result'], esc_s.inputs['A'])
    gs = nd(m, 'ShaderNodeCombineColor'); _set(gs, 0, sh); _set(gs, 1, sh); _set(gs, 2, sh)
    nt.links.new(gs.outputs[0], esc_s.inputs['B'])
    # ---- mistura iris/esclera/pupila/nucleo ----
    iris_msk = mp_range(m, ri, 0.985, 1.015, 1.0, 0.0)
    m1 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m1, 'Factor', iris_msk)
    nt.links.new(esc_s.outputs['Result'], m1.inputs['A']); nt.links.new(iris4.outputs['Result'], m1.inputs['B'])
    pup = mp_range(m, ri, mt(m, 'SUBTRACT', pr, 0.012), mt(m, 'ADD', pr, 0.012), 0.0, 1.0)                 # 0 dentro da pupila
    m2 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m2, 'Factor', pup)
    m2.inputs['A'].default_value = (0.0, 0.0, 0.0, 1)
    nt.links.new(m1.outputs['Result'], m2.inputs['B'])
    fora = mp_range(m, theta, th * 0.98, th * 1.06, 0.0, 1.0)
    core_c = nd(m, 'ShaderNodeRGB'); core_c.outputs[0].default_value = (*L, 1)
    m3 = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(m3, 'Factor', mt(m, 'MULTIPLY', fora, 0.9))
    nt.links.new(m2.outputs['Result'], m3.inputs['A']); m3.inputs['B'].default_value = (L[0] * 0.5, L[1] * 0.3, L[2] * 0.2, 1)
    nt.links.new(m3.outputs['Result'], b.inputs['Base Color'])
    # ---- umidade: rugosidade variavel + coat; SSS leve so na esclera ----
    ru = nd(m, 'ShaderNodeTexNoise', {'Scale': 6.0, 'Detail': 4.0, 'Roughness': 0.55}); nt.links.new(P, ru.inputs[0])
    rug_e = mp_range(m, (ru, 'Fac'), 0.3, 0.7, 0.10, 0.34)
    rug = mt(m, 'ADD', mt(m, 'MULTIPLY', rug_e, iris_msk), mt(m, 'MULTIPLY', mt(m, 'ADD', 0.30, 0.0), mt(m, 'SUBTRACT', 1.0, iris_msk)))
    # (iris: 0.30; esclera: 0.10..0.34 -> o coat cuida do brilho de umidade)
    rug2 = mt(m, 'ADD', mt(m, 'MULTIPLY', rug_e, mt(m, 'SUBTRACT', 1.0, iris_msk)), mt(m, 'MULTIPLY', 0.32, iris_msk))
    nt.links.new(rug2[0].outputs[0], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 1.0
    b.inputs['Coat Roughness'].default_value = 0.02
    b.inputs['Coat IOR'].default_value = 1.38
    sss = mt(m, 'MULTIPLY', mt(m, 'SUBTRACT', 1.0, iris_msk), 0.16)
    nt.links.new(sss[0].outputs[0], b.inputs['Subsurface Weight'])
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.3, 0.18)
    b.inputs['Subsurface Scale'].default_value = 0.02
    # emissao: so o nucleo fora da abertura (+ brilho discreto da iris no kick)
    heroi = vnode(m, K.grupo('heroi'), 1.0, 0.0)
    em = mt(m, 'ADD', mt(m, 'MULTIPLY', fora, mt(m, 'ADD', 0.35, mt(m, 'MULTIPLY', heroi, 1.2))),
            mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', iris_msk, pup), vnode(m, 'kick*kick + 0.4*drop', 0.10, 0.0)))
    nt.links.new(m3.outputs['Result'], b.inputs['Emission Color'])
    nt.links.new(em[0].outputs[0], b.inputs['Emission Strength'])
    # relevo: fibras e criptas fundas na iris, vasos levemente salientes na esclera
    alt = mt(m, 'ADD', mt(m, 'MULTIPLY', mt(m, 'SUBTRACT', fibras, 0.6), iris_msk),
             mt(m, 'ADD', mt(m, 'MULTIPLY', cripta, mt(m, 'MULTIPLY', iris_msk, -0.9)), mt(m, 'MULTIPLY', veias, mt(m, 'MULTIPLY', mt(m, 'SUBTRACT', 1.0, iris_msk), 0.5))))
    bp = nd(m, 'ShaderNodeBump', {'Strength': 0.7, 'Distance': 0.012}); _set(bp, 'Height', alt)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def globo_olho(nome, r, ti, th, recuo=0.045):
    """Esfera UV com o polo em -Y (resolucao radial na iris) e a iris recuada atras da cornea (profundidade real)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=96, radius=1.0)
    bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    for v in bm.verts:
        d = v.co.normalized()
        th_ = math.acos(max(-1.0, min(1.0, -d.y)))
        k = max(0.0, min(1.0, (ti * 1.0 - th_) / (ti * 0.10)))                 # parede do limbo
        k = k * k * (3 - 2 * k)
        bulge = 0.020 * max(0.0, 1.0 - (th_ / (ti * 1.15)) ** 2)               # cornea levemente abaulada em volta do limbo
        v.co = d * (1.0 - recuo * k + bulge * (1.0 - k))
    gme = bpy.data.meshes.new(nome); bm.to_mesh(gme); bm.free()
    for p in gme.polygons:
        p.use_smooth = True
    return gme


def material_nucleo(nome, pal, expr_g=None):
    """Nucleo facetado (gema): sombreado por faceta (normal chapada), emissao que reage; vaza pelas costuras."""
    m = K.pbr(nome, (0.02, 0.02, 0.03), 0.0, 0.12)
    b = m.node_tree.nodes['Principled BSDF']
    nt = m.node_tree
    g = nd(m, 'ShaderNodeNewGeometry')
    dl = _vmath(m, 'DOT_PRODUCT', (g, 'Normal'), (0.35, -0.8, 0.5))
    dl2 = _vmath(m, 'DOT_PRODUCT', (g, 'Normal'), (-0.7, -0.4, -0.3))
    fac = mt(m, 'ADD', mt(m, 'ADD', 0.25, mt(m, 'MULTIPLY', mt(m, 'ABSOLUTE', (dl, 1)), 1.1)), mt(m, 'MULTIPLY', mt(m, 'MAXIMUM', (dl2, 1), 0.0), 0.7))
    heroi = vnode(m, expr_g or (K.grupo('heroi') + ' + 0.8*caixa*caixa'), 1.0, 0.0)
    f = mt(m, 'MULTIPLY', fac, mt(m, 'ADD', 0.5, mt(m, 'MULTIPLY', heroi, 3.2)))
    mix = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(mix, 'Factor', mt(m, 'MULTIPLY', fac, 0.5))
    mix.inputs['A'].default_value = (*pal['luz'], 1); mix.inputs['B'].default_value = (*[min(1.0, c * 0.5 + 0.5) for c in pal['alt']], 1)
    nt.links.new(mix.outputs['Result'], b.inputs['Emission Color'])
    nt.links.new(f[0].outputs[0], b.inputs['Emission Strength'])
    return m


def malha_gema(nome, r, rnd, mat):
    """Gema facetada: icosfera de poucas faces com vertices perturbados e normais chapadas."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-0.16, 0.12)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return me


# ---------- cristal / joia ----------
def cristal_vidro(nome, pal, ior=1.9):
    """Vidro de joia: transmissao, IOR por cristal (1.5-2.4 via Random), tinta pastel por cristal, dispersao falsa (arco-iris por
    Layer Weight na emissao), brilho interno que reage (caixa/heroi) com limiar por cristal (nem todos acendem juntos)."""
    m = K.pbr(nome, (1, 1, 1), 0.0, 0.015)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    oi = nd(m, 'ShaderNodeObjectInfo')
    L, A = pal['luz'], pal['alt']
    tint = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(tint, 'Factor', (oi, 'Random'))
    tint.inputs['A'].default_value = (0.30 + 0.6 * L[0], 0.30 + 0.6 * L[1], 0.30 + 0.6 * L[2], 1)
    tint.inputs['B'].default_value = (0.30 + 0.6 * A[0], 0.30 + 0.6 * A[1], 0.30 + 0.6 * A[2], 1)
    nt.links.new(tint.outputs['Result'], b.inputs['Base Color'])
    _set(b, 'IOR', mt(m, 'ADD', ior - 0.35, mt(m, 'MULTIPLY', (oi, 'Random'), 0.9)))
    b.inputs['Transmission Weight'].default_value = 1.0
    lw = nd(m, 'ShaderNodeLayerWeight', {'Blend': 0.55})
    idx = mt(m, 'ADD', mt(m, 'MULTIPLY', (lw, 'Facing'), 0.8), mt(m, 'MULTIPLY', (oi, 'Random'), 0.45))
    arco = ramp(m, idx, [(0.0, (1.0, 0.08, 0.25, 1)), (0.22, (1.0, 0.55, 0.05, 1)), (0.42, (0.2, 1.0, 0.25, 1)),
                         (0.62, (0.05, 0.6, 1.0, 1)), (0.82, (0.45, 0.1, 1.0, 1)), (1.0, (1.0, 0.1, 0.6, 1))])
    nt.links.new(arco.outputs[0], b.inputs['Emission Color'])
    flash = mp_range(m, mt(m, 'SUBTRACT', vnode(m, 'caixa*caixa + 0.5*drop', 1.0, 0.0), mt(m, 'MULTIPLY', (oi, 'Random'), 0.75)), 0.0, 0.22, 0.0, 1.0)
    heroi = vnode(m, '0.30*base + 0.55*kick + 0.40*drop', 1.0, 0.0)
    forca = mt(m, 'ADD', mt(m, 'MULTIPLY', mt(m, 'ADD', 0.03, mt(m, 'MULTIPLY', heroi, 0.10)), mt(m, 'SUBTRACT', 1.0, (lw, 'Facing'))),
               mt(m, 'MULTIPLY', flash, 0.55))
    nt.links.new(forca[0].outputs[0], b.inputs['Emission Strength'])
    return m


def malha_cristal(nome, mat, rnd, comp=1.0, larg=0.28, lados=6):
    """Cristal prismatico: base achatada, corpo hexagonal irregular que alarga, ombro e ponta em 'pavilhao' (facetas de comprimentos
    alternados), ponta deslocada. Normais chapadas (facetas definidas); o bevel e aplicado no objeto."""
    bm = bmesh.new()
    ang0 = rnd.uniform(0, 2 * math.pi)
    j = lambda s: 1.0 + rnd.uniform(-s, s)
    angs = [ang0 + 2 * math.pi * (i + rnd.uniform(-0.12, 0.12)) / lados for i in range(lados)]
    rb = [larg * 0.80 * j(0.10) for _ in angs]
    rm = [larg * 1.0 * j(0.08) for _ in angs]
    rs = [r * 0.97 for r in rm]
    z_m, z_s = comp * rnd.uniform(0.28, 0.40), comp * rnd.uniform(0.66, 0.74)
    v_base = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0.0)) for a, r in zip(angs, rb)]
    v_mid = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, z_m)) for a, r in zip(angs, rm)]
    v_sh = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, z_s)) for a, r in zip(angs, rs)]
    # pavilhao: anel menor com facetas alternadas (longas/curtas)
    v_top = [bm.verts.new((math.cos(a) * r * (0.50 if i % 2 else 0.30), math.sin(a) * r * (0.50 if i % 2 else 0.30),
                           z_s + comp * (0.14 if i % 2 else 0.22))) for i, (a, r) in enumerate(zip(angs, rs))]
    ap = bm.verts.new((rnd.uniform(-0.05, 0.05) * larg, rnd.uniform(-0.05, 0.05) * larg, comp))
    bm.faces.new(v_base[::-1])
    for i in range(lados):
        k = (i + 1) % lados
        bm.faces.new((v_base[i], v_base[k], v_mid[k], v_mid[i]))
        bm.faces.new((v_mid[i], v_mid[k], v_sh[k], v_sh[i]))
        bm.faces.new((v_sh[i], v_sh[k], v_top[k], v_top[i]))
        bm.faces.new((v_top[i], v_top[k], ap))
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
    elif variante == 3:                                         # cabelo comprido caindo nas costas
        r4 = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.035, -0.06)) @ Matrix.Diagonal((0.105, 0.115, 0.20, 1.0)), verts=r4['verts'])
    elif variante == 4:                                         # capuz / ombros largos
        r4 = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.02, -0.17)) @ Matrix.Diagonal((0.25, 0.13, 0.12, 1.0)), verts=r4['verts'])
        r5 = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0.03, 0.0)) @ Matrix.Diagonal((0.10, 0.12, 0.125, 1.0)), verts=r5['verts'])
    elif variante == 5:                                         # cabeca grande + cabelo cacheado (volume)
        for dx, dz in ((-0.06, 0.07), (0.06, 0.07), (0.0, 0.10), (-0.08, 0.0), (0.08, 0.0)):
            r4 = bmesh.ops.create_uvsphere(bm, u_segments=7, v_segments=5, radius=1.0)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((dx, 0.04, dz)) @ Matrix.Diagonal((0.065, 0.065, 0.065, 1.0)), verts=r4['verts'])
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
    lig = mp_range(m, mt(m, 'SUBTRACT', mt(m, 'ADD', 0.30, mt(m, 'MULTIPLY', hat, 0.65)), (oi, 'Random')), 0.0, 0.08, 0.0, 1.0)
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


# ---------- plateia: variacao ----------
def material_plateia(nome, pal):
    """Silhueta escura com tom por pessoa (Object Info Random): azul-noite, marrom, grafite, vinho; rugosidade variavel."""
    m = K.pbr(nome, (0.004, 0.004, 0.005), 0.0, 0.7)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    oi = nd(m, 'ShaderNodeObjectInfo')
    cr = ramp(m, (oi, 'Random'), [(0.0, (0.003, 0.004, 0.009, 1)), (0.3, (0.007, 0.005, 0.004, 1)), (0.6, (0.005, 0.005, 0.006, 1)),
                                  (0.85, (0.010, 0.004, 0.005, 1)), (1.0, (0.004, 0.006, 0.006, 1))])
    nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    _set(b, 'Roughness', mp_range(m, (oi, 'Random'), 0.0, 1.0, 0.45, 0.85))
    return m


def malha_mao_erguida(nome, mat_pele, ang_deg, lado=1, dedos=True):
    """Braco esticado para cima com a mao aberta (sem celular): antebraco + palma + 4 dedos abertos em leque."""
    bm = bmesh.new()
    a = math.radians(ang_deg)
    ombro = Vector((0.24 * lado, 0.0, -0.22))
    comp = 0.92
    topo = ombro + Vector((math.sin(a) * lado * comp * 0.5, 0.05, math.cos(a) * comp))
    d = topo - ombro
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.065, radius2=0.045, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation((ombro + topo) / 2) @ q.to_matrix().to_4x4(), verts=r['verts'])
    r2 = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(topo + d.normalized() * 0.04) @ Matrix.Diagonal((0.055, 0.025, 0.065, 1.0)), verts=r2['verts'])
    if dedos:
        for i, fa in enumerate((-0.42, -0.14, 0.14, 0.42)):
            lg = 0.085 + 0.02 * (1 - abs(fa))
            dd = (q.to_matrix() @ Vector((math.sin(fa) * 0.7, 0.0, math.cos(fa)))).normalized()
            c = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.014, radius2=0.011, depth=lg)
            qq = Vector((0, 0, 1)).rotation_difference(dd)
            bmesh.ops.transform(bm, matrix=Matrix.Translation(topo + d.normalized() * 0.09 + dd * lg / 2) @ qq.to_matrix().to_4x4(), verts=c['verts'])
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat_pele)
    return me
