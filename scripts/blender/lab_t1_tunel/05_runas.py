# T1 / 05 — RUNAS e SIMBOLOS proprios gerados por geometria (nada de alfabetos/fontes de terceiros)
# Geradores proprios: SIGILO (halo: poligono aberto + raios + poligono interno) e ESTACA DUPLA (paredes: 2 hastes + galhos),
# por semente (nao se parecem com letras). Cada glifo = 1 curva (splines POLY com bevel quadrado = traco hard-surface).
# - Runas de parede (hat): nas faces internas dos aneis A, ordem de cintilacao = do inicio do tunel ate o nucleo.
# - Halo de 12 simbolos (leads): em volta do nucleo, um por classe de altura (C no topo, sentido horario).
# Propriedades de objeto: 'glow' (intensidade) e 'pc' (0..1, cor no halo).
import bpy, math, random
from mathutils import Vector, Matrix
import t1_lib as L

def sigil_strokes(rnd):
    """Sigilo (halo): poligono aberto (5/6/8 lados) + raios + poligono interno girado + traco cruzado. Coordenadas em [-1, 1]."""
    S = []; n = rnd.choice((5, 6, 8)); rot = rnd.uniform(0, math.pi)
    P = lambda k, r=1.0, n_=n, ro=rot: (r * math.cos(ro + 2 * math.pi * k / n_), r * math.sin(ro + 2 * math.pi * k / n_))
    k0 = rnd.randrange(n); span = rnd.randint(n - 3, n)                 # contorno aberto (falta 0..3 lados)
    S.append([P(k0 + i) for i in range(span + 1)])
    for k in rnd.sample(range(n), rnd.randint(1, 3)):                  # raios do centro a vertices
        S.append([(0.0, 0.0), P(k)])
    m = rnd.choice((3, 4)); ri = rnd.uniform(0.28, 0.45); ro2 = rnd.uniform(0, math.pi)
    inner = [P(i, ri, m, ro2) for i in range(m + 1)]
    if rnd.random() < 0.75: S.append(inner)
    if rnd.random() < 0.5:                                              # corda cruzada
        a, b = rnd.sample(range(n), 2); S.append([P(a), P(b)])
    if rnd.random() < 0.5:                                              # marca externa (tique)
        k = rnd.randrange(n); x, y = P(k); S.append([(x, y), (x * 1.25, y * 1.25)])
    return S


def stave_strokes(rnd):
    """Runa de parede: duas estacas paralelas de alturas diferentes + galhos diagonais + ponte + losango. Coordenadas em [-1, 1]."""
    S = []; xs = (-0.32, 0.32)
    tops = (1.0, rnd.choice((1.0, 0.55, 0.2))); bots = (-1.0, rnd.choice((-1.0, -0.5)))
    for x, t, b in zip(xs, tops, bots): S.append([(x, b), (x, t)])
    for _ in range(rnd.randint(2, 4)):
        side = rnd.randrange(2); x = xs[side]; y = rnd.choice((-0.6, -0.2, 0.2, 0.6))
        y = min(max(y, bots[side]), tops[side])
        out = (-1 if side == 0 else 1) * rnd.choice((1, -1)) * rnd.uniform(0.35, 0.6)
        S.append([(x, y), (x + out, y + rnd.choice((0.35, -0.35)))])
    if rnd.random() < 0.6:
        y = rnd.choice((-0.35, 0.0, 0.35)); S.append([(xs[0], y), (xs[1], y - rnd.choice((0.0, 0.3)))])
    if rnd.random() < 0.5:
        c = rnd.choice((1.25, -1.25)); d = 0.16; S.append([(0, c - d), (d, c), (0, c + d), (-d, c), (0, c - d)])
    return S


def glyph_curve(name, strokes, h, stroke):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = stroke; cu.bevel_resolution = 0; cu.fill_mode = 'FULL'
    for pl in strokes:
        sp = cu.splines.new('POLY'); sp.points.add(len(pl) - 1)
        for i, (x, y) in enumerate(pl):
            sp.points[i].co = (x * h / 2, y * h / 2, 0.0, 1.0)
    return cu


def mat_rune_wall(TH):
    m = L.new_mat('T1_Runa_Parede'); nb = L.NB(m)
    g = L.attr(nb, 'glow')
    hot = L.math(nb, 'MULTIPLY', g, 0.06, clamp=True)                # pico da cintilacao clareia a cor
    col = L.mix_rgb(nb, hot, L.rgba(TH['rune_wall']), L.rgba(TH['rune_flash']))
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Roughness=0.3, Metallic=0.6)
    bsdf.inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
    nb.link(col, bsdf.inputs['Emission Color']); nb.link(g, bsdf.inputs['Emission Strength'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def mat_rune_halo(TH):
    m = L.new_mat('T1_Simbolo_Halo'); nb = L.NB(m)
    g = L.attr(nb, 'glow'); pc = L.attr(nb, 'pc')
    ramp = nb.n('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    pal = TH['pc_palette']
    cr.elements[0].position = 0.0; cr.elements[0].color = L.rgba(pal[0])
    cr.elements[1].position = 1.0 / 12 * 1; cr.elements[1].color = L.rgba(pal[1])
    for k in range(2, 12):
        e = cr.elements.new(k / 12.0); e.color = L.rgba(pal[k])
    nb.link(L.math(nb, 'MULTIPLY', pc, 11.0 / 12.0 + 0.001), ramp.inputs['Fac'])
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Roughness=0.3, Metallic=0.6)
    bsdf.inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
    nb.link(ramp.outputs['Color'], bsdf.inputs['Emission Color']); nb.link(g, bsdf.inputs['Emission Strength'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    rnd = random.Random(P['rune_seed'])
    col = L.coll('T1_Runas')
    m_wall, m_halo = mat_rune_wall(TH), mat_rune_halo(TH)
    walls = []
    for ring in ctx['rings']:
        if ring['kind'] != 'A':
            continue
        R = ring['R']
        for th in P['wall_rune_angles']:
            t = math.radians(th)
            n_in = Vector((-math.cos(t), 0, -math.sin(t)))           # normal para o eixo (frente da runa)
            up = Vector((-math.sin(t), 0, math.cos(t)))              # "cima" do glifo = tangente do anel
            x = up.cross(n_in)
            M = Matrix((x, up, n_in)).transposed().to_4x4()
            cu = glyph_curve('T1_Runa_%02d' % len(walls), stave_strokes(rnd), P['rune_h'], P['rune_stroke'])
            cu.materials.append(m_wall)
            o = L.add_obj('T1_Runa_%02d' % len(walls), cu, col)
            o.parent = ring['empty']                                  # local ao anel (o anel nao tem rotacao/escala na construcao)
            o.matrix_basis = Matrix.Translation(-n_in * (R['apothem'] - 0.035)) @ M
            o['glow'] = P['rune_base']; o['pc'] = 0.0
            walls.append(o)
    halo_e = L.add_obj('T1_Halo', None, col)
    halo_e.location = (0, P['core_y'] + P['halo_dy'], P['core_z'])
    halo = []
    for pc in range(12):
        th = math.radians(90 - pc * 30)
        cu = glyph_curve('T1_Simbolo_%02d' % pc, sigil_strokes(rnd), P['halo_h'], P['rune_stroke'] * 1.2)
        cu.materials.append(m_halo)
        o = L.add_obj('T1_Simbolo_%02d' % pc, cu, col)
        o.location = (P['halo_r'] * math.cos(th), 0, P['halo_r'] * math.sin(th))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.parent = halo_e
        o['glow'] = P['halo_base']; o['pc'] = pc / 11.0
        halo.append(o)
    ctx['runes'] = walls; ctx['halo'] = halo; ctx['halo_empty'] = halo_e
    return '%d runas de parede + 12 simbolos de halo' % len(walls)
