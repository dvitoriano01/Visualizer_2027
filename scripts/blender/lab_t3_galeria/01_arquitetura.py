# 01 - Arquitetura fixa: piso molhado, porticos chanfrados, paredes, teto, abside. Nada aqui se move.
import math, random
import t3_params as C
from t3_lib import *


def perfil_vao(vao, ombro, cume, topo):
    return [(vao, 0.0), (vao, ombro), (topo, cume), (-topo, cume), (-vao, ombro), (-vao, 0.0)]


def mat_piso():
    M = C.MAT['piso']
    m = pbr('piso_molhado', M['cor'], 0.0, M['rug_seco'])
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 0.28
    n1.inputs['Detail'].default_value = 4.0
    nt.links.new(geo.outputs['Position'], n1.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 0.47, 0.60
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = M['rug_molhado'], M['rug_seco']
    nt.links.new(n1.outputs['Fac'], r.inputs['Value'])
    nt.links.new(r.outputs['Result'], b.inputs['Roughness'])
    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 3.0
    nt.links.new(geo.outputs['Position'], n2.inputs['Vector'])
    h = nt.nodes.new('ShaderNodeMath')
    h.operation = 'MULTIPLY'
    nt.links.new(n2.outputs['Fac'], h.inputs[0])
    nt.links.new(r.outputs['Result'], h.inputs[1])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = M['relevo']
    nt.links.new(h.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def build():
    G = C.G
    rnd = random.Random(C.P['semente'])
    estr = pbr('estrutura', **C.MAT['estrutura'])
    parede = pbr('parede', **C.MAT['parede'])
    metal = pbr('metal', **C.MAT['metal'])
    W, H1, H2, T = G['vao'], G['ombro'], G['cume'], G['topo_meia']
    X, FY = G['parede_x'], G['fundo_y']
    ex, ez = X + 0.3, H2 + 1.6

    piso = mat_piso()
    obj('piso', malha('piso', [(-12, -6, 0), (12, -6, 0), (12, FY + 8, 0), (-12, FY + 8, 0)], [(0, 1, 2, 3)], piso), 'arquitetura')

    def moldura(vao, ombro, cume, topo):
        return [(-ex, 0), (-ex, ez), (ex, ez), (ex, 0)] + perfil_vao(vao, ombro, cume, topo)

    # portico (um mesh, instanciado), degrau recuado, sapata e capitel
    pm = prisma('portico', moldura(W, H1, H2, T), G['portico_prof'], estr)
    pm2 = prisma('portico_degrau', moldura(W + 0.38, H1 + 0.12, H2 + 0.32, T + 0.1), 0.5, parede)
    sap = prisma('sapata', [(-0.32, 0), (0.32, 0), (0.32, 0.38), (0.18, 0.55), (-0.32, 0.55)], 1.18, metal)
    cap = prisma('capitel', [(-0.2, -0.14), (0.1, -0.14), (0.2, -0.04), (0.2, 0.14), (-0.2, 0.14)], 1.12, metal)
    for i, y in enumerate(G['porticos']):
        obj('portico_%02d' % i, pm, 'arquitetura', (0, y, 0), bevel=0.05)
        obj('degrau_%02d' % i, pm2, 'arquitetura', (0, y + G['portico_prof'] / 2 + 0.25, 0), bevel=0.03)
        for s in (-1, 1):
            o = obj('sapata_%02d_%d' % (i, s), sap, 'arquitetura', (s * (W + 0.2), y, 0), bevel=0.02)
            o.scale.x = -s
            o = obj('capitel_%02d_%d' % (i, s), cap, 'arquitetura', (s * (W - 0.06), y, H1), bevel=0.015)
            o.scale.x = -s

    # paredes com paineis rebaixados (instancias) e teto
    pn = caixa('painel_parede', (0.12, 1.28, 2.2), parede)
    for s in (-1, 1):
        obj('parede_%d' % s, caixa('parede_base_%d' % s, (0.3, FY + 6, ez), estr), 'arquitetura', (s * (X + 0.25), FY / 2, ez / 2))
        y = 5.0
        while y < FY - 1:
            for k in range(4):
                obj('painel', pn, 'arquitetura', (s * (X + 0.04 - 0.05 * rnd.random()), y, 1.25 + k * 2.3), bevel=0.02)
            y += 1.375
    obj('teto', caixa('teto', (2 * X + 1, FY + 6, 0.3), parede), 'arquitetura', (0, FY / 2, ez + 0.1))
    for s in (-1, 1):
        for x, z in ((T + 0.25, H2 + 0.15), (W - 0.02, H1 + 0.2)):
            obj('viga', caixa('viga', (0.22, FY - 6, 0.22), metal), 'arquitetura', (s * x, (FY + 6) / 2, z), bevel=0.02)

    # juntas e canaletas do piso
    junta = caixa('junta', (2 * W, 0.035, 0.012), metal)
    y = 3.0
    while y < FY - 2:
        obj('junta', junta, 'arquitetura', (0, y, 0.004))
        y += 2.75
    for s in (-1, 1):
        obj('canaleta', caixa('canaleta', (0.16, FY - 2, 0.03), metal), 'arquitetura', (s * 1.95, FY / 2, 0.012), bevel=0.008)

    # detalhe: placas e parafusos nas faces dos porticos (instancias)
    placa = prisma('placa_face', [(-0.36, -0.42), (0.26, -0.42), (0.36, -0.30), (0.36, 0.42), (-0.26, 0.42), (-0.36, 0.30)], 0.07, estr)
    friso = caixa('friso_face', (0.6, 0.05, 0.05), metal)
    paraf = prisma('parafuso', [(0.045 * math.cos(k * math.pi / 3), 0.045 * math.sin(k * math.pi / 3)) for k in range(6)], 0.05, metal)
    junt = prisma('esquadro', [(0, 0), (0, -0.75), (0.12, -0.75), (0.55, -0.12), (0.55, 0)], 0.14, metal)
    for i, y in enumerate(G['porticos']):
        yf = y - G['portico_prof'] / 2 - 0.035
        for s in (-1, 1):
            for k in range(7):
                z = 0.95 + k * 0.98
                obj('placa_face', placa, 'detalhe', (s * (W + 0.62), yf, z), bevel=0.012)
                obj('friso_face', friso, 'detalhe', (s * (W + 0.62), yf - 0.04, z - 0.22 + 0.44 * (k % 2)))
                for dx, dz in ((-0.26, 0.31), (0.26, -0.31)):
                    obj('parafuso', paraf, 'detalhe', (s * (W + 0.62 + dx), yf - 0.05, z + dz))
            o = obj('esquadro', junt, 'detalhe', (-s * 0 + s * (W - 0.0), y - G['portico_prof'] / 2 + 0.1, H1 - 0.14), bevel=0.012)
            o.scale.x = -s

    # meios-fios segmentados e grelhas laterais do piso; trelicas no chanfro do teto
    fio = prisma('meio_fio', [(-0.22, 0), (0.22, 0), (0.22, 0.26), (0.08, 0.36), (-0.22, 0.36)], 1.55, estr)
    ripa = caixa('grelha', (0.75, 0.07, 0.035), metal)
    y = 4.2
    while y < FY - 5:
        for s in (-1, 1):
            if min(abs(y - p) for p in G['porticos']) > 1.4:
                o = obj('meio_fio', fio, 'detalhe', (s * (W - 0.22), y, 0), bevel=0.02)
                o.scale.x = s
        y += 1.8
    y = 3.0
    while y < FY - 5:
        for s in (-1, 1):
            obj('grelha', ripa, 'detalhe', (s * 2.38, y, 0.018), bevel=0.006)
        y += 0.22
    ys = [G['porticos'][0] - 5.5] + list(G['porticos'])
    for a, b in zip(ys[:-1], ys[1:]):
        for s in (-1, 1):
            p0, p1 = (s * (W + 0.05), H1 + 0.5), (s * (T + 0.25), H2 + 0.28)
            barra('trelica', (p0[0], a + 0.7, p0[1]), (p1[0], b - 0.7, p1[1]), 0.07, 'detalhe', metal)
            barra('trelica', (p1[0], a + 0.7, p1[1]), (p0[0], b - 0.7, p0[1]), 0.07, 'detalhe', metal)

    # abside: tres molduras escalonadas fechando o fundo
    for k in range(3):
        f = 1.0 - 0.22 * k
        me = prisma('abside_%d' % k, moldura(W * f * 0.82, H1 * f * 0.92, H2 * f * 0.88, T * f), 0.35, estr)
        obj('abside_%d' % k, me, 'arquitetura', (0, FY - 3.0 + k * 1.35, 0), bevel=0.04)
    obj('fundo_cego', caixa('fundo_cego', (2 * ex, 0.3, ez), parede), 'arquitetura', (0, FY + 2.0, ez / 2))
