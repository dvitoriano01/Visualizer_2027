# TPL20 - helpers da familia LUA (lua gigante + grade de neon + notas 3D + agua/nuvens). Importa tpl_core; nao o altera.
# Tecnica (ref 7-9): corpo celeste enorme que e a luz principal, grade que pulsa por onda circular, terreno que sobe com o baixo,
# notas 3D acendendo por banda, reflexo na agua, nuvens volumetricas contra-luz. Tudo procedural (sem arquivos de terceiros).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import tpl_core as K
import tpl_params as C


# ---------- mini-construtor de nos ----------
def _is_out(v):
    return isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], bpy.types.Node)


def _set(nodo, idx, v):
    if v is None:
        return
    if _is_out(v):
        nodo.id_data.links.new(v[0].outputs[v[1]], nodo.inputs[idx])
    else:
        nodo.inputs[idx].default_value = v


def nd(m, tipo, ins=None, **props):
    n = m.node_tree.nodes.new(tipo)
    for k, v in props.items():
        setattr(n, k, v)
    for k, v in (ins or {}).items():
        _set(n, k, v)
    return n


def mt(m, op, a, b=None, c=None, clamp=False):
    n = nd(m, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    _set(n, 0, a); _set(n, 1, 0.0 if b is None else b)
    if c is not None:
        _set(n, 2, c)
    return (n, 0)


def vnode(m, expr, ganho=1.0, piso=0.0):
    """No Value cujo valor e dirigido pelos canais de audio."""
    n = nd(m, 'ShaderNodeValue')
    K.driver(n.outputs[0], 'default_value', expr, ganho, piso)
    return (n, 0)


def ramp(m, fac, pontos, interp='LINEAR'):
    n = nd(m, 'ShaderNodeValToRGB')
    n.color_ramp.interpolation = interp
    el = n.color_ramp.elements
    while len(el) > len(pontos):
        el.remove(el[-1])
    while len(el) < len(pontos):
        el.new(0.5)
    for e, (p, c) in zip(el, pontos):
        e.position = p
        e.color = c if isinstance(c, (tuple, list)) and len(c) == 4 else (c, c, c, 1.0)
    _set(n, 0, fac)
    return n


def mp_range(m, v, a0, a1, b0, b1, clamp=True):
    n = nd(m, 'ShaderNodeMapRange', clamp=clamp)
    _set(n, 0, v)
    _set(n, 1, a0); _set(n, 2, a1); _set(n, 3, b0); _set(n, 4, b1)
    return (n, 0)


def mult3(m, a, cor):
    n = nd(m, 'ShaderNodeVectorMath', operation='SCALE')
    _set(n, 0, a)
    return n


# ---------- ceu ----------
def ceu_estrelado(pal, forca=1.0, densidade=130.0, ganho_hat=0.8):
    """Mundo: gradiente de horizonte + estrelas (voronoi) que piscam levemente com o hat."""
    w = bpy.data.worlds.new('ceu'); w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = densidade
    vo.inputs['Randomness'].default_value = 1.0
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.0, 0.10
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (1, 1, 1, 1), (0, 0, 0, 1)
    # so ~12% das celulas tem estrela
    vo2 = nt.nodes.new('ShaderNodeTexVoronoi'); vo2.feature = 'F1'; vo2.inputs['Scale'].default_value = densidade
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'GREATER_THAN'; mk.inputs[1].default_value = 0.86
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], vo2.inputs['Vector'])
    nt.links.new(vo2.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs[0], mk.inputs[0])
    nt.links.new(vo.outputs['Distance'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], mul.inputs[0]); nt.links.new(mk.outputs[0], mul.inputs[1])
    # cor das estrelas (frias) * (1 + hat)
    est = nt.nodes.new('ShaderNodeMix'); est.data_type = 'RGBA'
    est.inputs['Factor'].default_value = 0.5
    est.inputs['A'].default_value = (0.8, 0.9, 1.0, 1)
    est.inputs['B'].default_value = (*pal['alt'], 1)
    vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'
    nt.links.new(est.outputs['Result'], vm.inputs[0]); nt.links.new(mul.outputs[0], vm.inputs['Scale'])
    # horizonte: gradiente vertical de nevoa colorida
    gr = nt.nodes.new('ShaderNodeValToRGB')
    sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sx.inputs[0])
    cn = pal['nevoa']; fd = pal['fundo']
    gr.color_ramp.elements[0].position, gr.color_ramp.elements[1].position = 0.0, 0.30
    gr.color_ramp.elements[0].color = (cn[0] * 0.22, cn[1] * 0.22, cn[2] * 0.22, 1)
    gr.color_ramp.elements[1].color = (fd[0], fd[1], fd[2], 1)
    nt.links.new(sx.outputs['Z'], gr.inputs['Fac'])
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
    nt.links.new(vm.outputs[0], add.inputs[0]); nt.links.new(gr.outputs['Color'], add.inputs[1])
    nt.links.new(add.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = forca
    nt.links.new(bg.outputs[0], out.inputs[0])
    bpy.context.scene.world = w
    return w


# ---------- lua ----------
def material_lua(nome, pal, semente=1):
    """Lua: albedo com mares, crateras em 3 escalas (Voronoi -> perfil de bacia com borda -> Bump), rugosidade variavel,
    emissao azulada por veios + halo de Fresnel; a intensidade segue o grupo 'heroi' (a lua e a luz principal)."""
    m = K.pbr(nome, (0.2, 0.2, 0.25), 0.0, 0.8)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nd(m, 'ShaderNodeTexCoord')
    mp = nd(m, 'ShaderNodeMapping')
    mp.inputs['Location'].default_value = (semente * 3.7, semente * 1.3, semente * 0.7)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    vec = (mp, 0)

    def crateras(escala, rnd_seed):
        vo = nd(m, 'ShaderNodeTexVoronoi', {'Scale': escala, 'Randomness': 1.0}, feature='F1')
        _set(vo, 0, vec)
        sep = nd(m, 'ShaderNodeSeparateColor'); nt.links.new(vo.outputs['Color'], sep.inputs['Color'])
        msk = mt(m, 'GREATER_THAN', (sep, 0), 0.42)
        # perfil: piso plano afundado, borda elevada, rampa suave para fora
        pr = ramp(m, (vo, 'Distance'), [(0.0, 0.18), (0.20, 0.20), (0.34, 0.42), (0.43, 1.0), (0.58, 0.40), (0.85, 0.30)], 'LINEAR')
        h = mt(m, 'MULTIPLY', (pr, 0), msk)
        h2 = mt(m, 'ADD', h, mt(m, 'MULTIPLY', msk, -0.30))     # onde nao ha cratera, altura 0.3 do fundo fica neutra
        return h2, msk

    h1, m1 = crateras(2.0, 0.0)
    h2, m2 = crateras(5.0, 5.0)
    h3, m3 = crateras(14.0, 11.0)
    fino = nd(m, 'ShaderNodeTexNoise', {'Scale': 60.0, 'Detail': 8.0, 'Roughness': 0.6}); _set(fino, 0, vec)
    grande = nd(m, 'ShaderNodeTexNoise', {'Scale': 2.2, 'Detail': 7.0, 'Roughness': 0.55}); _set(grande, 0, vec)
    alt = mt(m, 'MULTIPLY', h1, 1.0)
    alt = mt(m, 'ADD', alt, mt(m, 'MULTIPLY', h2, 0.55))
    alt = mt(m, 'ADD', alt, mt(m, 'MULTIPLY', h3, 0.28))
    alt = mt(m, 'ADD', alt, mt(m, 'MULTIPLY', (fino, 'Fac'), 0.12))
    alt = mt(m, 'ADD', alt, mt(m, 'MULTIPLY', (grande, 'Fac'), 0.5))
    bp = nd(m, 'ShaderNodeBump', {'Strength': 1.0, 'Distance': 0.5}); _set(bp, 'Height', alt)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

    # mares (manchas escuras) e albedo
    mar = mp_range(m, (grande, 'Fac'), 0.44, 0.56, 0.0, 1.0)
    luz = pal['luz']
    claro = (0.16 + luz[0] * 0.2, 0.17 + luz[1] * 0.2, 0.2 + luz[2] * 0.28, 1)
    escuro = (0.012 + luz[0] * 0.02, 0.012 + luz[1] * 0.02, 0.02 + luz[2] * 0.05, 1)
    alb = nd(m, 'ShaderNodeMix', data_type='RGBA'); _set(alb, 'Factor', mar)
    alb.inputs['A'].default_value, alb.inputs['B'].default_value = escuro, claro
    nt.links.new(alb.outputs['Result'], b.inputs['Base Color'])
    # rugosidade variavel (mares lisos, planaltos aspero)
    rg = mp_range(m, (grande, 'Fac'), 0.3, 0.7, 0.95, 0.55)
    nt.links.new(rg[0].outputs[0], b.inputs['Roughness'])

    # emissao: veios (ruido ridged) tintados pela paleta + halo de Fresnel
    vei = nd(m, 'ShaderNodeTexNoise', {'Scale': 4.5, 'Detail': 9.0, 'Roughness': 0.65, 'Distortion': 0.6}); _set(vei, 0, vec)
    vm = mp_range(m, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', (vei, 'Fac'), 0.5)), 0.0, 0.10, 1.0, 0.0)
    cr_vei = mt(m, 'MULTIPLY', vm, mar)
    lw = nd(m, 'ShaderNodeLayerWeight', {'Blend': 0.22})
    rim = mt(m, 'POWER', (lw, 'Facing'), 1.0)
    rim = mt(m, 'SUBTRACT', 1.0, (lw, 'Facing'))
    rim = mt(m, 'POWER', rim, 3.0)
    heroi = vnode(m, K.grupo('heroi'), 1.0, 0.0)
    mix = mt(m, 'ADD', mt(m, 'MULTIPLY', cr_vei, 0.9), mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', mar, -0.5), 0.0))
    mix = mt(m, 'ADD', mix, mt(m, 'MULTIPLY', rim, 1.6))
    mix = mt(m, 'ADD', mix, 0.0)
    modc = mp_range(m, alt, -0.1, 1.3, 0.05, 1.5)
    modm = mt(m, 'ADD', 0.18, mt(m, 'MULTIPLY', mar, 0.82))
    mix = mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', mix, modc), modm)
    forca = mt(m, 'MULTIPLY', mix, mt(m, 'ADD', 0.30, mt(m, 'MULTIPLY', heroi, 0.85)))
    b.inputs['Emission Color'].default_value = (luz[0] * 0.65 + 0.3, luz[1] * 0.65 + 0.3, luz[2] * 0.65 + 0.3, 1)
    nt.links.new(forca[0].outputs[0], b.inputs['Emission Strength'])
    return m


def halo_material(nome, pal, raio_rel=0.19, expr_g=None):
    """Plano billboard: gradiente radial emissivo (Transparent <-> Emission) - atmosfera/halo da lua."""
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nd(m, 'ShaderNodeTexCoord')
    vs = nd(m, 'ShaderNodeVectorMath', {1: (0.5, 0.5, 0.0)}, operation='SUBTRACT')
    nt.links.new(tc.outputs['Generated'], vs.inputs[0])
    ln = nd(m, 'ShaderNodeVectorMath', operation='LENGTH'); nt.links.new(vs.outputs[0], ln.inputs[0])
    r = (ln, 'Value')
    t = mp_range(m, r, raio_rel * 0.97, 0.5, 1.0, 0.0)
    t = mt(m, 'POWER', t, 2.6)
    fx = mt(m, 'MULTIPLY', t, mt(m, 'ADD', 0.45, vnode(m, expr_g or K.grupo('heroi'), 0.9)))
    em = nd(m, 'ShaderNodeEmission', {'Color': (*pal['luz'], 1)})
    em2 = nd(m, 'ShaderNodeEmission', {'Color': (*pal['alt'], 1)})
    # intensidade da emissao = fx * ganho ; alfa = clamp(fx)
    g = mt(m, 'MULTIPLY', fx, 8.0)
    nt.links.new(g[0].outputs[0], em.inputs['Strength'])
    tr = nd(m, 'ShaderNodeBsdfTransparent')
    mx = nd(m, 'ShaderNodeMixShader'); nt.links.new(mt(m, 'MULTIPLY', fx, 4.0, clamp=True)[0].outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


# ---------- terreno + grade ----------
def _smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def terreno_malha(nome, mat, semente, larg=80.0, y0=-10.0, comp=230.0, largura_plana=13.0, lago=False, nx=161, ny=250,
                  amp=1.0, expoente=1.5):
    """Plano-terreno: centro plano (pista da grade), montanhas laterais em ridge-noise, cordilheira ao longe.
    Retorna (obj, altura_fn). Shape key 'baixo' = relevo que sobe com o baixo."""
    def alt_fn(x, y):
        ax = abs(x)
        mask = _smooth(largura_plana, largura_plana + 20.0, ax)
        p = Vector((x * 0.022 + semente * 7.1, y * 0.022 + semente * 3.3, semente * 0.9))
        ridge = 1.0 - abs(noise.fractal(p, 1.0, 2.0, 6))
        ridge = max(0.0, ridge) ** 1.6
        h = mask * (ridge * 6.5 + 0.8) * amp
        # cordilheira distante (fecha o horizonte)
        far = _smooth(150.0, 215.0, y)
        p2 = Vector((x * 0.022 + semente, y * 0.022, semente * 0.4))
        h += far * max(0.0, 1.0 - abs(noise.fractal(p2, 1.0, 2.0, 5))) ** 2.0 * 16.0 * amp
        # microondulacao do chao plano
        h += 0.10 * noise.fractal(Vector((x * 0.2, y * 0.2, semente)), 1.0, 2.0, 3) * (1 - mask)
        if lago:
            lk = (1.0 - _smooth(8.0, 20.0, ax)) * _smooth(-12.0, -3.0, y) * (1.0 - _smooth(165.0, 200.0, y))
            h -= lk * 1.3
        return h

    def alt_baixo(x, y):
        ax = abs(x)
        mask = _smooth(largura_plana * 0.4, largura_plana + 14.0, ax)
        base = alt_fn(x, y)
        wave = 0.65 * math.sin(y * 0.22 + x * 0.05) * (1.0 - 0.0 * mask) * (1 - _smooth(120.0, 200.0, y))
        wave += 0.35 * math.sin(x * 0.35 + y * 0.12)
        centro = (1.0 - _smooth(0.0, largura_plana + 6.0, ax))
        return base * (1.0 + 0.35 * mask) + wave * (0.35 + 0.65 * centro) * (1.0 if not lago else 0.0)

    xs = [-larg + 2 * larg * i / (nx - 1) for i in range(nx)]
    ys = [y0 + comp * (j / (ny - 1)) ** expoente for j in range(ny)]
    v = [(x, y, alt_fn(x, y)) for y in ys for x in xs]
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = K.malha(nome, v, f, mat)
    for p in me.polygons:
        p.use_smooth = True
    o = K.obj(nome, me, 'cenario')
    sk0 = o.shape_key_add(name='Basis')
    sk = o.shape_key_add(name='baixo')
    for k, (x, y, z) in enumerate(v):
        sk.data[k].co = (x, y, alt_baixo(x, y))
    K.driver(sk, 'value', 'min(1.0, baixo*baixo + 0.25*drop)', 1.0, 0.0)
    return o, alt_fn


def material_terreno(nome, pal, semente=1, cel_menor=2.0, cel_maior=10.0, centro_y=62.0, raio_max=70.0, lago=False):
    """Terreno escuro rochoso + grade de neon no EMISSIVO: linhas finas + maiores; onda circular (kick/onda) varre a grade;
    a grade escurece com a distancia (largura cresce com y: sem moire)."""
    m = K.pbr(nome, (0.012, 0.014, 0.03), 0.0, 0.55)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nd(m, 'ShaderNodeTexCoord')
    sp = nd(m, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    X, Y = (sp, 'X'), (sp, 'Y')

    # rocha: ruido -> rugosidade + bump (nunca liso)
    ns = nd(m, 'ShaderNodeTexNoise', {'Scale': 0.35, 'Detail': 9.0, 'Roughness': 0.6}); nt.links.new(tc.outputs['Object'], ns.inputs[0])
    ns2 = nd(m, 'ShaderNodeTexNoise', {'Scale': 3.5, 'Detail': 7.0}); nt.links.new(tc.outputs['Object'], ns2.inputs[0])
    bp = nd(m, 'ShaderNodeBump', {'Strength': 0.5, 'Distance': 0.5}); _set(bp, 'Height', mt(m, 'ADD', mt(m, 'MULTIPLY', (ns, 'Fac'), 1.0), mt(m, 'MULTIPLY', (ns2, 'Fac'), 0.2)))
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    rg = mp_range(m, (ns, 'Fac'), 0.35, 0.65, 0.75, 1.0)
    nt.links.new(rg[0].outputs[0], b.inputs['Roughness'])
    cr = ramp(m, (ns, 'Fac'), [(0.35, (0.006, 0.008, 0.02, 1)), (0.65, (0.03, 0.035, 0.07, 1))])
    nt.links.new(cr.outputs[0], b.inputs['Base Color'])

    # largura da linha cresce com a distancia (anti-moire)
    ay = mt(m, 'ABSOLUTE', Y)
    cresc = mt(m, 'ADD', 1.0, mt(m, 'MULTIPLY', ay, 0.025))

    def linhas(coord, cel, larg):
        u = mt(m, 'DIVIDE', coord, cel)
        f = mt(m, 'FRACT', u)
        d = mt(m, 'SUBTRACT', 0.5, mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', f, 0.5)))      # distancia em celulas ao inteiro mais proximo
        w = mt(m, 'MULTIPLY', cresc, larg / cel)
        t = mt(m, 'SUBTRACT', 1.0, mt(m, 'DIVIDE', d, w), clamp=True)
        return mt(m, 'POWER', t, 1.5)

    menor = mt(m, 'MAXIMUM', linhas(X, cel_menor, 0.022), linhas(Y, cel_menor, 0.022))
    maior = mt(m, 'MAXIMUM', linhas(X, cel_maior, 0.05), linhas(Y, cel_maior, 0.05))

    # onda circular a partir do centro: raio = onda*raio_max (fase da batida); intensidade = kick
    dx = X
    dy = mt(m, 'SUBTRACT', Y, centro_y)
    r = mt(m, 'SQRT', mt(m, 'ADD', mt(m, 'MULTIPLY', dx, dx), mt(m, 'MULTIPLY', dy, dy)))
    rr = vnode(m, 'onda', raio_max, 0.0)
    d_ring = mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', r, rr))
    ring = mt(m, 'POWER', mt(m, 'SUBTRACT', 1.0, mt(m, 'DIVIDE', d_ring, 7.0), clamp=True), 2.0)
    # segundo anel (eco) atras
    d_ring2 = mt(m, 'ABSOLUTE', mt(m, 'SUBTRACT', r, mt(m, 'MULTIPLY', rr, 0.6)))
    ring2 = mt(m, 'POWER', mt(m, 'SUBTRACT', 1.0, mt(m, 'DIVIDE', d_ring2, 5.0), clamp=True), 2.0)
    kick = vnode(m, K.grupo('kick'), 1.0, 0.0)
    baixo = vnode(m, K.grupo('baixo'), 1.0, 0.0)
    base = vnode(m, K.grupo('ambiente'), 1.0, 0.0)

    luz_c = nd(m, 'ShaderNodeRGB'); luz_c.outputs[0].default_value = (*pal['luz'], 1)
    alt_c = nd(m, 'ShaderNodeRGB'); alt_c.outputs[0].default_value = (*pal['alt'], 1)
    # intensidade: menor (ambiente) + maior (forte) ; o anel multiplica; baixo aquece o chao
    amb = mt(m, 'ADD', mt(m, 'MULTIPLY', base, 0.35), mt(m, 'MULTIPLY', baixo, 0.5))
    anel = mt(m, 'ADD', mt(m, 'MULTIPLY', ring, mt(m, 'ADD', 0.10, mt(m, 'MULTIPLY', kick, 8.0))),
              mt(m, 'MULTIPLY', ring2, mt(m, 'MULTIPLY', kick, 2.0)))
    f_menor = mt(m, 'MULTIPLY', menor, mt(m, 'ADD', mt(m, 'ADD', amb, 0.15), mt(m, 'MULTIPLY', anel, 1.0)))
    f_maior = mt(m, 'MULTIPLY', maior, mt(m, 'ADD', mt(m, 'ADD', mt(m, 'MULTIPLY', amb, 2.2), 0.6), mt(m, 'MULTIPLY', anel, 2.2)))
    # mancha larga luminosa pelo anel (a grade 'acende' em volta)
    halo = mt(m, 'MULTIPLY', mt(m, 'POWER', mt(m, 'SUBTRACT', 1.0, mt(m, 'DIVIDE', d_ring, 18.0), clamp=True), 3.0), mt(m, 'MULTIPLY', kick, 1.1))
    total = mt(m, 'ADD', mt(m, 'ADD', f_menor, f_maior), halo)
    # fade para as laterais altas (montanhas ficam so com grade menor e mais fraca)
    mix = nd(m, 'ShaderNodeMix', data_type='RGBA')
    nt.links.new(luz_c.outputs[0], mix.inputs['A']); nt.links.new(alt_c.outputs[0], mix.inputs['B'])
    _set(mix, 'Factor', maior)
    nt.links.new(mix.outputs['Result'], b.inputs['Emission Color'])
    nt.links.new(mt(m, 'MULTIPLY', total, 5.5)[0].outputs[0], b.inputs['Emission Strength'])
    return m


def agua_lua(nome, pal, centro_y, onda_expr='kick*kick + 0.3*drop'):
    """Espelho de agua: IOR 1,33, rugosidade ~0.02, ondas finas + aneis radiais (Wave rings) que a batida empurra."""
    m = K.pbr(nome, (0.004, 0.012, 0.025), 0.0, 0.03)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['IOR'].default_value = 1.33
    tc = nd(m, 'ShaderNodeTexCoord')
    mp = nd(m, 'ShaderNodeMapping'); mp.inputs['Location'].default_value = (0, -centro_y, 0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nd(m, 'ShaderNodeTexWave', {'Scale': 0.28, 'Distortion': 1.5, 'Detail': 3.0, 'Detail Scale': 2.0, 'Detail Roughness': 0.6},
            wave_type='RINGS', rings_direction='SPHERICAL', wave_profile='SIN')
    nt.links.new(mp.outputs[0], wv.inputs[0])
    K.driver(wv.inputs['Phase Offset'], 'default_value', 'onda', 6.28, 0.0)
    ns = nd(m, 'ShaderNodeTexNoise', {'Scale': 1.3, 'Detail': 6.0}); nt.links.new(tc.outputs['Object'], ns.inputs[0])
    ns2 = nd(m, 'ShaderNodeTexNoise', {'Scale': 14.0, 'Detail': 4.0}); nt.links.new(tc.outputs['Object'], ns2.inputs[0])
    alt = mt(m, 'ADD', mt(m, 'MULTIPLY', (wv, 'Fac'), vnode(m, onda_expr, 0.35, 0.05)), mt(m, 'ADD', mt(m, 'MULTIPLY', (ns, 'Fac'), 0.25), mt(m, 'MULTIPLY', (ns2, 'Fac'), 0.04)))
    bp = nd(m, 'ShaderNodeBump', {'Strength': 1.0, 'Distance': 0.03}); _set(bp, 'Height', alt)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# ---------- notas musicais 3D ----------
def _elipse(bm, c, rx, rz, ry, rot, seg=20):
    r = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=12, radius=1.0)
    M = Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Y') @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=r['verts'])


def _barra(bm, a, b2, esp, prof):
    """Paralelepipedo entre a e b2 no plano XZ (espessura esp em X, profundidade prof em Y)."""
    d = Vector(b2) - Vector(a)
    r = bmesh.ops.create_cube(bm, size=1.0)
    ang = math.atan2(d.x, d.z)
    M = Matrix.Translation((Vector(a) + Vector(b2)) / 2) @ Matrix.Rotation(-ang, 4, 'Y') @ Matrix.Diagonal((esp, prof, d.length, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=r['verts'])


def malha_nota(nome, tipo, mat):
    """tipo: 'seminima' (cabeca+haste), 'colcheia' (+ bandeirola curva), 'dupla' (duas cabecas ligadas por viga). Nota de ~2 m de altura."""
    bm = bmesh.new()
    rot = math.radians(-22)
    if tipo in ('seminima', 'colcheia'):
        _elipse(bm, (0, 0, 0), 0.62, 0.42, 0.16, rot)
        _barra(bm, (0.56, 0, 0.12), (0.56, 0, 2.2), 0.13, 0.13)
        if tipo == 'colcheia':
            pts = [(0.56, 2.2), (0.95, 1.85), (1.25, 1.35), (1.0, 0.85)]
            for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
                _barra(bm, (x0, 0, z0), (x1, 0, z1), 0.13, 0.13)
    else:
        _elipse(bm, (0, 0, 0), 0.62, 0.42, 0.16, rot)
        _elipse(bm, (1.9, 0, -0.35), 0.62, 0.42, 0.16, rot)
        _barra(bm, (0.56, 0, 0.12), (0.56, 0, 2.3), 0.13, 0.13)
        _barra(bm, (2.46, 0, -0.23), (2.46, 0, 1.95), 0.13, 0.13)
        _barra(bm, (0.5, 0, 2.3), (2.52, 0, 1.95), 0.30, 0.15)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return me


def material_nota(nome, cor, expr, ganho=6.0, piso=0.25):
    """Nota luminosa: nucleo emissivo (Principled), brilho por canal e limiar aleatorio por objeto (nem todas acendem juntas)."""
    m = K.pbr(nome, (0.02, 0.02, 0.03), 0.0, 0.25)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    oi = nd(m, 'ShaderNodeObjectInfo')
    v = vnode(m, expr, 1.0, 0.0)
    ativ = mp_range(m, mt(m, 'SUBTRACT', mt(m, 'MULTIPLY', v, 1.4), mt(m, 'MULTIPLY', (oi, 'Random'), 0.6)), 0.0, 0.5, 0.0, 1.0)
    lw = nd(m, 'ShaderNodeLayerWeight', {'Blend': 0.5})
    forca = mt(m, 'MULTIPLY', mt(m, 'ADD', piso, mt(m, 'MULTIPLY', ativ, 1.0)), ganho)
    b.inputs['Emission Color'].default_value = (*cor, 1)
    nt.links.new(forca[0].outputs[0], b.inputs['Emission Strength'])
    return m


def tubo(nome, pts, raio, mat, seg_r=6):
    """Tubo ao longo de uma polilinha 3D (varredura simples)."""
    v, f = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        t = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); w = t.cross(u).normalized()
        for j in range(seg_r):
            ang = 2 * math.pi * j / seg_r
            v.append(tuple(Vector(p) + (u * math.cos(ang) + w * math.sin(ang)) * raio))
    for i in range(n - 1):
        for j in range(seg_r):
            j1 = (j + 1) % seg_r
            f.append((i * seg_r + j, i * seg_r + j1, (i + 1) * seg_r + j1, (i + 1) * seg_r + j))
    me = K.malha(nome, v, f, mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


# ---------- nuvens ----------
def material_nuvem(nome, pal, semente=1, dens=0.35, expr='base*0.0+baixo*baixo*0.5'):
    """Volume de nuvem: ruido fractal (Noise + Distortion) com rampa de contraste; espalhamento anisotropico (forward) para a
    luz da lua atras criar borda prateada; cor pela paleta; a densidade ondula devagar com o baixo."""
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    tc = nd(m, 'ShaderNodeTexCoord')
    mp = nd(m, 'ShaderNodeMapping'); mp.inputs['Location'].default_value = (semente * 5.3, 0.0, semente * 2.1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ns = nd(m, 'ShaderNodeTexNoise', {'Scale': 0.11, 'Detail': 9.0, 'Roughness': 0.62, 'Distortion': 0.55, 'Lacunarity': 2.2})
    nt.links.new(mp.outputs[0], ns.inputs[0])
    co = ramp(m, (ns, 'Fac'), [(0.46, 0.0), (0.66, 1.0)])
    # envelope vertical: densidade cai nas bordas da caixa (sem paredes retas)
    sp = nd(m, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    ez = mt(m, 'MULTIPLY', mp_range(m, (sp, 'Z'), 0.0, 0.35, 0.0, 1.0), mp_range(m, (sp, 'Z'), 1.0, 0.55, 0.0, 1.0))
    ex = mt(m, 'MULTIPLY', mp_range(m, (sp, 'X'), 0.0, 0.18, 0.0, 1.0), mp_range(m, (sp, 'X'), 1.0, 0.82, 0.0, 1.0))
    ey = mt(m, 'MULTIPLY', mp_range(m, (sp, 'Y'), 0.0, 0.18, 0.0, 1.0), mp_range(m, (sp, 'Y'), 1.0, 0.82, 0.0, 1.0))
    env = mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', ex, ey), ez)
    d = mt(m, 'MULTIPLY', mt(m, 'MULTIPLY', (co, 0), env), dens)
    pv.inputs['Color'].default_value = (0.55 + pal['nevoa'][0] * 0.4, 0.55 + pal['nevoa'][1] * 0.4, 0.6 + pal['nevoa'][2] * 0.4, 1)
    pv.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(d[0].outputs[0], pv.inputs['Density'])
    K.driver(mp.inputs['Location'], 'default_value', 'baixo*baixo', 0.4, semente * 5.3, idx=0) if False else None
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    return m
