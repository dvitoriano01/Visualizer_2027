# Familia F6 - HELICE (holograma gigante flutuando sobre a plateia; tecnica das refs 11/12, so o mecanismo).
# Mecanismo (gatilho -> verbo -> elemento):
#   kick  -> pulso de TORCAO (shape key 'torce') + soco de escala no pivo
#   onda  -> brilho CORRE ao longo da helice (pulso calculado em nos pela posicao 'tpos' do vertice)
#   caixa -> os bastoes/tracos entre pares de bases (DNA) ou as bordas (fita) estouram
#   baixo -> fumaca baixa SOBE (caixa cresce) + nevoa geral adensa
#   hat   -> metade dos feixes volumetricos pisca; kick -> a outra metade
#   drop  -> helice ABRE / DESENROLA (shape key 'abre') + contas se soltam (caos controlado) + tudo acende
# Variantes: helice_dna (dupla helice DENSA de contas de vidro/perola + bastoes) e helice_fita (fita LARGA espelhada, no de trevo).
# Refino 12-10: contas sem transmissao (acabou o crescente escuro), mundo-estudio p/ reflexo, chao molhado visivel, 9:16 conferido.
import math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C
import core_helice as H

GEO = {   # parametros por variante (tudo trocavel aqui)
    'dna': dict(N=72, comp=24.0, R=2.3, voltas=5.5, conta=0.50, bastao=0.07, traco=0.013, espinha=0.055),
    'fita': dict(M=520, escala=3.5, larg=1.15, esp=0.16, borda=0.17, torcao=3, bisel=0.035),
}
REACAO = {   # canal -> verbo (expressoes sobre AUDIO_BANDS); cada variante pode trocar
    'torce': 'kick*kick',
    'abre': 'drop',
    'escala': ('kick*kick + 0.3*drop', 0.05),
    'led_base': '0.5*base + 0.45*kick*kick + 0.9*drop',
    'bastao': '0.18*base + 1.3*caixa*caixa + 0.7*drop',           # pontes entre pares: estouram na caixa
    'feixe_a': 'hat*hat + 0.6*drop + 0.25*base',
    'feixe_b': 'kick*kick + 0.6*drop + 0.25*base',
    'fumaca_sobe': ('baixo*baixo + 0.5*drop', 1.8),
    'nevoa': 'baixo*baixo + 0.12*drop',
}
CAM = dict(h=1.25, vert_h=1.5)


def _mat_cil(p0, p1, r):
    d = p1 - p0
    q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    return Matrix.Translation((p0 + p1) / 2) @ q @ Matrix.Diagonal((d.length / 2, r, r, 1.0))


# ---------------- DNA ----------------
def _dna(G, rnd, pal):
    N, Lh, R, T = G['N'], G['comp'], G['R'], G['voltas']
    esf, cil, fio = H.esfera_base(3), H.cilindro_base(10), H.cilindro_base(6)
    solto = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) for _ in range(2 * N)]
    tam = [(0.82 + 0.34 * rnd.random()) * (1.3 if rnd.random() < 0.12 else 1.0) for _ in range(2 * N)]
    var = [rnd.random() for _ in range(2 * N)]

    def pos(i, s, u, k):
        t = i / (N - 1)
        th = 2 * math.pi * T * t * (1 - 0.5 * u) + s * math.pi + k * 1.6 * (t - 0.5)
        r = R * (1 + u * (0.30 + 0.7 * abs(t - 0.5)))
        p = Vector((r * math.cos(th), r * math.sin(th), (t - 0.5) * Lh * (1 + 0.12 * u)))
        return p + solto[2 * i + s] * (0.9 * u * (0.3 + abs(t - 0.5)))

    def monta(u, k):
        # material: 0 perola, 1 bastao (LED), 2 cromo (espinha), 3 traco
        M = H.Montador()
        for i in range(N):
            t = i / (N - 1)
            pa, pb = pos(i, 0, u, k), pos(i, 1, u, k)
            meio = (pa + pb) / 2
            for s, p in ((0, pa), (1, pb)):
                sz = G['conta'] * tam[2 * i + s]
                M.peca(esf, Matrix.Translation(p) @ Matrix.Diagonal((sz, sz, sz, 1)), 0, t, s, var[2 * i + s])
            M.peca(cil, _mat_cil(pa, meio, G['bastao']), 1, t, 0)         # meio bastao do fio A
            M.peca(cil, _mat_cil(meio, pb, G['bastao']), 1, t, 1)         # meio bastao do fio B
            M.peca(esf, Matrix.Translation(meio) @ Matrix.Diagonal((0.17, 0.17, 0.17, 1)), 0, t, 0.5, 0.15)   # no central perola
            if i < N - 1:
                for s in (0, 1):
                    M.peca(cil, _mat_cil(pos(i, s, u, k), pos(i + 1, s, u, k), G['espinha']), 2, t, s)
            if i < N - 2 and i % 2 == 0:                                  # tracos finos cruzando entre pares de bases
                for a, b in ((0, 1), (1, 0)):
                    M.peca(fio, _mat_cil(pos(i, a, u, k), pos(i + 2, b, u, k), G['traco']), 3, t, a)
        return M
    return monta, ['perola', 'bastao', 'espelho', 'traco']


# ---------------- FITA (no de trevo, larga, com espessura) ----------------
def _fita(G):
    M_, S, w, h, e, ntw = G['M'], G['escala'], G['larg'], G['esp'], G['borda'], G['torcao']

    def curva(t, u):
        a = Vector((math.sin(t) + 2 * math.sin(2 * t), math.cos(t) - 2 * math.cos(2 * t), -math.sin(3 * t))) * S
        b = Vector((math.cos(t) * 2.5, math.sin(t) * 2.5, 0.9 * math.sin(3 * t))) * S
        return a.lerp(b, u)

    def monta(u, k):
        ts = [2 * math.pi * j / M_ for j in range(M_)]
        P = [curva(t, u) for t in ts]
        T = [(P[(j + 1) % M_] - P[j - 1]).normalized() for j in range(M_)]
        # transporte paralelo + correcao da holonomia (fecha a fita sem costura)
        n = T[0].orthogonal().normalized(); Nn = [n]
        for j in range(1, M_ + 1):
            tj = T[j % M_]
            n = (n - tj * n.dot(tj)).normalized(); Nn.append(n)
        b0 = T[0].cross(Nn[0])
        erro = math.atan2(Nn[M_].dot(b0), Nn[M_].dot(Nn[0]))
        W = 1 + 0.45 * u
        # perfil (8 pontos): paredes e beiradas das faces emissivas (LED), miolo das faces espelhado
        perfil = [(-w * W, -h), (-w * W, h), (-w * W + e, h), (w * W - e, h), (w * W, h), (w * W, -h), (w * W - e, -h), (-w * W + e, -h)]
        lado_p = [0, 0, 0, 1, 1, 1, 1, 0]
        mat_seg = [0, 0, 1, 0, 0, 0, 1, 0]                                # 0 LED, 1 espelho (segmento q: P_q -> P_q+1)
        Mt = H.Montador()
        for j in range(M_):
            phi = ntw * ts[j] / 2 * (1 + u) - erro * j / M_ + k * 0.9 * math.sin(3 * ts[j])
            nj, bj = Nn[j], T[j].cross(Nn[j])
            e1 = nj * math.cos(phi) + bj * math.sin(phi)
            e2 = -nj * math.sin(phi) + bj * math.cos(phi)
            Mt.v += [P[j] + e1 * x + e2 * y for x, y in perfil]
            Mt.tpos += [j / M_] * len(perfil); Mt.lado += lado_p; Mt.var += [0.0] * len(perfil)
        np_ = len(perfil)
        for j in range(M_):
            j1 = (j + 1) % M_
            for q in range(np_):
                q1 = (q + 1) % np_
                Mt.f.append((j * np_ + q, j1 * np_ + q, j1 * np_ + q1, j * np_ + q1))
                Mt.mi.append(mat_seg[q])
            for q in (0, 1, 4, 5):                                        # quinas de 90 graus: arestas vivas (bevel pega)
                Mt.sharp.add(tuple(sorted((j * np_ + q, j1 * np_ + q))))
        return Mt
    return monta, ['led', 'espelho']


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    var = spec['id'].split('_')[-1]
    G = GEO[var]
    vert = formato == '9x16'

    K.mundo(pal['fundo'], 0.6)
    H.mundo_estudio(pal, forca=2.2 if var == 'dna' else 0.9)
    K.obj('chao', K.malha('chao', [(-70, -30, 0), (70, -30, 0), (70, 90, 0), (-70, 90, 0)], [(0, 1, 2, 3)],
                         K.piso_molhado('piso', (0.008, 0.008, 0.01), poca=0.55, escala=0.35)), 'cenario')

    # ---- heroi
    centro = (-0.8, 22.0, (10.0 if vert else 8.8) + (1.8 if var == 'fita' else 0.0))
    if var == 'dna':
        rot = (math.radians(6), math.radians(4), 0) if vert else (0, math.radians(82), math.radians(-6))
        monta, nomes = _dna(G, rnd, pal)
    else:
        rot = (math.radians(90 - 8), math.radians(10), 0)
        monta, nomes = _fita(G)
    luz, alt = pal['luz'], pal['alt']
    if var == 'dna':
        mats = [H.perola('perola', luz, alt, REACAO['led_base'], 2.6),
                H.led_attr('bastao', luz, alt, REACAO['bastao'], 1.8, onda_ganho=0.8),
                H.espelho('espinha', (0.8, 0.85, 0.95), 0.07),
                H.led_attr('traco', luz, alt, '0.10*base + 0.5*caixa*caixa + 0.4*drop', 1.6, onda_ganho=2.2, larg=0.06)]
    else:
        mats = [H.led_attr('borda', luz, alt, REACAO['led_base'] + ' + 1.0*caixa*caixa + 0.5*baixo*baixo', 11.0, onda_ganho=2.0, larg=0.10, ncyc=2.0),
                H.espelho('cromo', (0.93, 0.94, 1.0), 0.045)]
    base = monta(0.0, 0.0)
    me = base.malha('helice', mats)
    pv = H.pivo('helice_pivo', centro, rot)
    sx = 0.65 if (vert and var == 'fita') else (0.62 if vert else (0.95 if var == 'dna' else 0.8))
    pv.scale = (sx, sx, sx)
    o = K.obj('helice', me, 'heroi')
    o.parent = pv
    if var == 'fita':
        bv = o.modifiers.new('bevel', 'BEVEL')
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = G['bisel'], 3, 'ANGLE', math.radians(35)
    H.shape_keys(o, {'abre': monta(1.0, 0.0).v, 'torce': monta(0.0, 1.0).v},
                 {'abre': REACAO['abre'], 'torce': REACAO['torce']})
    e, g = REACAO['escala']
    for i in range(3):
        K.driver(pv, 'scale', e, g * sx, sx, idx=i)

    # luz principal nasce do heroi: pontos ao longo do eixo, filhos do pivo
    for k in range(5 if var == 'dna' else 4):
        z = ((k / 4 - 0.5) * G['comp'] * 0.8) if var == 'dna' else 0.0
        xy = (0, 0) if var == 'dna' else (math.cos(k * 1.57 + 0.4) * 5.5, math.sin(k * 1.57 + 0.4) * 5.5)
        lz = K.luz('luz_heroi_%d' % k, 'POINT', (xy[0], xy[1], z), None, luz if k % 2 else alt,
                   K.grupo('heroi'), 500.0 if var == 'dna' else 1800.0, tam=(1.2, 1.2))
        lz.parent = pv

    # ---- plateia, feixes, atmosfera
    # mesma plateia e mesmos feixes nos dois formatos: so o enquadramento muda (dono da Zentraw, 23/12)
    H.plateia(rnd, (-17.0, 17.0), (3.5, 15.0), 260, (0.75, 0.85, 1.0))
    xs = [-14, -9, -4.5, 4.5, 9, 14]
    for i, x in enumerate(xs):
        expr = REACAO['feixe_a'] if i % 2 else REACAO['feixe_b']
        H.spot('feixe_%d' % i, (x, 30.0, 0.4), (x * 0.4 + rnd.uniform(-3, 3), 18.0, 26.0),
               pal['alt'] if i % 2 else pal['luz'], expr, 220000.0, abertura=5.0)
    H.spot('feixe_cruz_e', (-18, 6, 0.4), (6, 24, 22), pal['luz'], REACAO['feixe_b'], 150000.0, abertura=4.0)
    H.spot('feixe_cruz_d', (18, 6, 0.4), (-6, 24, 22), pal['luz'], REACAO['feixe_a'], 150000.0, abertura=4.0)
    K.neblina('nevoa', (0, 14, 11), (70, 64, 22), pal['nevoa'], dens=(0.012 if var == 'dna' else 0.006), expr=REACAO['nevoa'], ganho=0.01, aniso=0.55)
    K.luz('luz_fundo', 'AREA', (0.0, 52.0, 9.0), (0.0, -7.0, 5.0), pal['nevoa'], '0.5*base + 0.3*drop', 7000.0, tam=(46.0, 14.0), col='luzes', sombra=False)
    e, g = REACAO['fumaca_sobe']
    H.fumaca('fumaca', (0, 10), (60, 44, 2.2), (0.6, 0.62, 0.7), 'baixo + 0.5*drop', 0.05, 0.10, e, g)

    if vert:
        cam = K.camera((0.0, -6.0, CAM['vert_h']), (0.0, 22.0, 9.2), formato, lente=29.0)
    else:
        cam = K.camera((0.0, -7.0, CAM['h']), (0.0, 22.0, 7.0), formato, lente=30.0)
    _bloom(1.1, 0.5)
    return cam


def _bloom(forca, limiar):
    """Ajusta o Glare criado por K.render_setup (so nesta familia): brilho de vidro/neon mais generoso."""
    import bpy
    ng = bpy.context.scene.compositing_node_group
    for n in (ng.nodes if ng else []):
        if n.bl_idname == 'CompositorNodeGlare':
            n.inputs['Strength'].default_value = forca
            n.inputs['Threshold'].default_value = limiar
