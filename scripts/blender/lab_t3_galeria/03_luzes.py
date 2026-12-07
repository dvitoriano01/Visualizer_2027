# 03 - Grupos de luz independentes, separados por profundidade. Geometria dos emissores e fixa; so a intensidade muda.
import bpy, math
import t3_params as C
from t3_lib import *


def nevoa(nome, y0, y1, cor, grupo, dens, piso, alt):
    G = C.G
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*cor, 1)
    vol.inputs['Anisotropy'].default_value = 0.25
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.35
    noise.inputs['Detail'].default_value = 3.0
    nt.links.new(geo.outputs['Position'], noise.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.35, 0.70
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 0.15, 1.8
    nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(mr.outputs['Result'], mul.inputs[0])
    driver(mul.inputs[1], 'default_value', grupo, dens, piso)
    nt.links.new(mul.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs['Volume'], nt.nodes['Material Output'].inputs['Volume'])
    obj(nome, caixa(nome, (2 * G['parede_x'], y1 - y0, alt), m), 'nevoa', (0, (y0 + y1) / 2, alt / 2 + 0.02))


def contorno(w, h1, h2, t):
    return [(w, 0.05), (w, h1), (t, h2), (-t, h2), (-w, h1), (-w, 0.05)]


def build():
    G, K, T = C.G, C.GANHO, C.TEMAS[C.P['tema']]
    W, H1, H2, TM = G['vao'], G['ombro'], G['cume'], G['topo_meia']
    P, FY = G['porticos'], G['fundo_y']
    metal = pbr('lamela_metal', **C.MAT['metal'])
    meio_y = [(a + b) / 2 for a, b in zip(P[:-1], P[1:])]

    # LATERAIS (kick): conjuntos de lamelas horizontais virados para a camera, entre os porticos proximos
    for i, (y, forca) in enumerate(((meio_y[0] - 0.3, 1.0), (meio_y[1], 0.8), (meio_y[2], 0.6))):
        mat = emissor('lamela_luz_%d' % i, T['branco'], 'laterais', K['lamela_em'] * forca)
        luz = caixa('lamela_luz_%d' % i, (1.05, 0.06, 0.085), mat)
        aba = prisma('lamela_aba_%d' % i, [(-0.62, -0.045), (0.5, -0.045), (0.62, 0.045), (-0.62, 0.045)], 0.34, metal)
        for s in (-1, 1):
            ang = s * math.radians(22)
            x = s * (W - 0.55)
            for k in range(14):
                z = 0.65 + k * 0.40
                fx = 0.45 + 0.55 * abs(k - 6.5) / 6.5           # curtas no meio, longas nas pontas
                ol = obj('lam_l_%d_%d_%d' % (i, s, k), luz, 'g_laterais', (x + s * (1 - fx) * 0.52 * math.cos(ang), y - (1 - fx) * 0.52 * math.sin(abs(ang)), z), (0, 0, -ang))
                ol.scale.x = fx
                o = obj('lam_a_%d_%d_%d' % (i, s, k), aba, 'g_laterais', (x, y - 0.13, z + 0.17), (0, 0, -ang), bevel=0.008)
                o.scale.x = -s
            for dx in (-0.66, 0.66):
                obj('montante', caixa('montante', (0.09, 0.4, 6.2), metal), 'g_laterais',
                    (x + dx * math.cos(ang), y - 0.1 - dx * math.sin(ang), 3.1), (0, 0, -ang), bevel=0.012)
            area('luz_lat_%d_%d' % (i, s), 'g_laterais', (x - s * 0.1, y - 0.4, 3.3), (0, y - 2.6, 1.4), (0.9, 5.2),
                 T['branco'], 'laterais', K['lamela_w'] * forca, i == 0)

    # MEIO (caixa): contorno interno dos porticos centrais na cor de destaque
    for i, forca in ((2, 0.8), (3, 1.0), (4, 0.85)):
        mat = emissor('meio_luz_%d' % i, T['destaque'], 'meio', K['meio_em'] * forca)
        pts = contorno(W - 0.04, H1 - 0.03, H2 - 0.05, TM - 0.02)
        y = P[i] + G['portico_prof'] / 2 - 0.1
        for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
            barra('meio_%d_%d' % (i, k), (a[0], y, a[1]), (b[0], y, b[1]), 0.1, 'g_meio', mat)
        for s in (-1, 1):
            area('luz_meio_%d_%d' % (i, s), 'g_meio', (s * (W - 0.3), y + 1.0, 3.0), (0, y + 1.8, 2.2), (1.2, 5.0),
                 T['destaque'], 'meio', K['meio_w'] * forca)

    # FILETES (hat): travessas finas no teto de cada vao + marcas curtas rente ao piso
    mat = emissor('filete_luz', T['filete'], 'filetes', K['filete_em'])
    for i, y in enumerate([P[0] - 2.2] + meio_y):
        for dy in (-0.7, 0.7):
            for s in (-1, 1):
                barra('filete_%d' % i, (s * (W - 0.05), y + dy, H1 + 0.35), (s * (TM + 0.1), y + dy, H2 + 0.05), 0.035, 'g_filetes', mat)
            barra('filete_topo_%d' % i, (-TM + 0.15, y + dy, H2 + 0.08), (TM - 0.15, y + dy, H2 + 0.08), 0.035, 'g_filetes', mat)
        for s in (-1, 1):
            obj('marca_%d_%d' % (i, s), caixa('marca', (0.05, 0.55, 0.025), mat), 'g_filetes', (s * 2.3, y, 0.018))
        if i % 2 == 1:
            area('luz_filete_%d' % i, 'g_filetes', (0, y, H2 - 0.2), (0, y, 0), (2.0, 1.6), T['filete'], 'filetes', K['filete_w'])

    # FUNDO (baixo): fio de luz entre as molduras da abside + plano ao fundo
    mat = emissor('fundo_luz', T['fundo'], 'fundo', K['fundo_em'])
    for k in range(11):                           # pilha de barras horizontais que se estreita (nao e um plano chapado)
        larg = 3.0 - 0.17 * k
        obj('fundo_barra_%d' % k, caixa('fundo_barra', (larg, 0.05, 0.34), mat), 'g_fundo', (0, FY + 1.8, 0.35 + k * 0.56))
    for k in range(3):
        f = 1.0 - 0.22 * k
        pts = contorno(W * f * 0.82 + 0.02, H1 * f * 0.92 - 0.02, H2 * f * 0.88 - 0.03, TM * f)
        y = FY - 3.0 + k * 1.35 + 0.28
        for a, b in zip(pts[:-1], pts[1:]):
            barra('abside_luz_%d' % k, (a[0], y, a[1]), (b[0], y, b[1]), 0.1, 'g_fundo', mat)
    area('luz_fundo', 'g_fundo', (0, FY - 3.6, 5.0), (0, 20, 1.0), (4.0, 6.0), T['fundo'], 'fundo', K['fundo_w'])
    area('luz_fundo_alta', 'g_fundo', (0, 36.0, H2 - 0.5), (0, 33, 0), (3.0, 3.0), T['fundo'], 'fundo', K['fundo_w'] * 0.35)

    # LINHAS (drop): fios longitudinais rente ao piso e nas quinas do teto
    mat = emissor('linha_luz', T['destaque'], 'linhas', K['linha_em'])
    for s in (-1, 1):
        barra('linha_piso_%d' % s, (s * 1.82, 2.0, 0.05), (s * 1.82, FY - 3, 0.05), 0.022, 'g_linhas', mat)
        barra('linha_teto_%d' % s, (s * (TM + 0.1), 6.0, H2 - 0.02), (s * (TM + 0.1), FY - 3, H2 - 0.02), 0.03, 'g_linhas', mat)
        barra('linha_ombro_%d' % s, (s * (W - 0.2), 6.0, H1 + 0.02), (s * (W - 0.2), FY - 3, H1 + 0.02), 0.025, 'g_linhas', mat)

    # AMBIENTE (base): preenchimento neutro muito fraco, so para ler a arquitetura
    for i, y in enumerate((4.0, 16.0, 28.0)):
        area('luz_amb_%d' % i, 'g_ambiente', (0, y, H2 - 0.4), (0, y + 3, 0), (3.0, 3.0), T['branco'], 'ambiente', K['ambiente_w'])

    # NEVOA por zona
    nevoa('nevoa_frente', 5.0, 21.0, (0.8, 0.85, 0.9), 'ambiente', 0.0, K['nevoa_base'], 7.0)
    nevoa('nevoa_meio', 19.0, 32.0, (0.9, 0.9, 0.92), 'meio', K['meio_nevoa'], K['nevoa_base'], 6.0)
    nevoa('nevoa_fundo', 32.0, FY - 3.2, (0.9, 0.92, 0.95), 'fundo', K['fundo_nevoa'], K['nevoa_base'], 7.5)
