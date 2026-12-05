# T1 / 05 — RUNAS e SIMBOLOS proprios gerados por geometria (nada de alfabetos/fontes de terceiros)
# Gerador: grade 3x4 de nos; tracos = haste + ramos entre nos vizinhos (inclusive diagonais) + gancho/losango opcionais,
# por semente. Cada glifo = 1 curva (splines POLY com bevel quadrado = traco hard-surface).
# - Runas de parede (hat): nas faces internas dos aneis A, ordem de cintilacao = do inicio do tunel ate o nucleo.
# - Halo de 12 simbolos (leads): em volta do nucleo, um por classe de altura (C no topo, sentido horario).
# Propriedades de objeto: 'glow' (intensidade) e 'pc' (0..1, cor no halo).
import bpy, math, random
from mathutils import Vector, Matrix
import t1_lib as L

NODES = [(c, r) for c in range(3) for r in range(4)]


def glyph_strokes(rnd):
    """Lista de polilinhas em coordenadas de grade (c 0..2, r 0..3)."""
    S = []
    if rnd.random() < 0.7:
        S.append([(1, 0), (1, 3)])                                   # haste central
    else:
        S.append([(0, 0), (0, 3)]); S.append([(2, 0), (2, 3)] if rnd.random() < 0.5 else [(2, 1), (2, 3)])
    used = set()
    for _ in range(rnd.randint(2, 4)):
        a = rnd.choice(NODES)
        nb = [(a[0] + dc, a[1] + dr) for dc in (-1, 0, 1) for dr in (-1, 0, 1) if (dc or dr) and 0 <= a[0] + dc <= 2 and 0 <= a[1] + dr <= 3]
        b = rnd.choice(nb); k = tuple(sorted((a, b)))
        if k in used: continue
        used.add(k)
        if rnd.random() < 0.35:                                      # gancho: estende mais um passo
            c = (min(2, max(0, b[0] + (b[0] - a[0]))), min(3, max(0, b[1] + rnd.choice((-1, 0, 1)))))
            S.append([a, b, c] if c != b else [a, b])
        else:
            S.append([a, b])
    if rnd.random() < 0.35:                                          # losango (olho)
        c, r = rnd.choice([(1, 1), (1, 2)]); d = 0.42
        S.append([(c, r - d), (c + d, r), (c, r + d), (c - d, r), (c, r - d)])
    if rnd.random() < 0.3:
        r = rnd.choice((0, 3)); S.append([(0, r), (2, r)])          # barra
    return S


def glyph_curve(name, strokes, h, stroke):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = stroke; cu.bevel_resolution = 0; cu.fill_mode = 'FULL'
    w = h * 0.55
    for pl in strokes:
        sp = cu.splines.new('POLY'); sp.points.add(len(pl) - 1)
        for i, (c, r) in enumerate(pl):
            sp.points[i].co = ((c - 1) * w / 2, (r - 1.5) * h / 3, 0.0, 1.0)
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
            cu = glyph_curve('T1_Runa_%02d' % len(walls), glyph_strokes(rnd), P['rune_h'], P['rune_stroke'])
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
        cu = glyph_curve('T1_Simbolo_%02d' % pc, glyph_strokes(rnd), P['halo_h'], P['rune_stroke'] * 1.2)
        cu.materials.append(m_halo)
        o = L.add_obj('T1_Simbolo_%02d' % pc, cu, col)
        o.location = (P['halo_r'] * math.cos(th), 0, P['halo_r'] * math.sin(th))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.parent = halo_e
        o['glow'] = P['halo_base']; o['pc'] = pc / 11.0
        halo.append(o)
    ctx['runes'] = walls; ctx['halo'] = halo; ctx['halo_empty'] = halo_e
    return '%d runas de parede + 12 simbolos de halo' % len(walls)
