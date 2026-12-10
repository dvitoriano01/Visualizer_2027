# Familia F6 - HELICE (holograma gigante flutuando sobre a plateia; tecnica das refs 11/12, so o mecanismo).
# Mecanismo (gatilho -> verbo -> elemento):
#   kick  -> pulso de TORCAO (shape key 'torce') + soco de escala no pivo
#   onda  -> brilho CORRE ao longo da helice (materiais em fatias = LED sequencial)
#   baixo -> fumaca baixa SOBE (caixa cresce) + nevoa geral adensa
#   hat   -> metade dos feixes volumetricos pisca; kick -> a outra metade
#   drop  -> helice ABRE / DESENROLA (shape key 'abre') + contas se soltam (caos controlado) + tudo acende
# Variantes: helice_dna (dupla helice de contas + degraus) e helice_fita (fita torcida em no de trevo, parametrica).
import math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C
import core_helice as H

GEO = {   # parametros por variante (tudo trocavel aqui)
    'dna': dict(N=58, comp=22.0, R=1.9, voltas=3.6, conta=0.31, degrau=0.055, espinha=0.07, fatias=16),
    'fita': dict(M=420, escala=3.0, larg=0.95, esp=0.13, faixa=0.13, torcao=3, fatias=28),
}
REACAO = {   # canal -> verbo (expressoes sobre AUDIO_BANDS); cada variante pode trocar
    'torce': 'kick*kick',
    'abre': 'drop',
    'escala': ('kick*kick + 0.3*drop', 0.05),
    'led_base': '0.28*base + 0.45*kick*kick + 0.9*drop',
    'feixe_a': 'hat*hat + 0.6*drop + 0.12*base',
    'feixe_b': 'kick*kick + 0.6*drop + 0.12*base',
    'fumaca_sobe': ('baixo*baixo + 0.5*drop', 1.8),
    'nevoa': 'baixo*baixo + 0.3*drop',
}


def _mat_cil(p0, p1, r):
    d = p1 - p0
    q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    return Matrix.Translation((p0 + p1) / 2) @ q @ Matrix.Diagonal((d.length / 2, r, r, 1.0))


# ---------------- DNA ----------------
def _dna(G, rnd):
    N, Lh, R, T = G['N'], G['comp'], G['R'], G['voltas']
    esf, cil = H.esfera_base(2), H.cilindro_base(10)
    solto = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) for _ in range(2 * N)]
    F = G['fatias']

    def pos(i, s, u, k):
        t = i / (N - 1)
        th = 2 * math.pi * T * t * (1 - 0.55 * u) + s * math.pi + k * 1.2 * (t - 0.5)
        r = R * (1 + u * (0.7 + 1.6 * abs(t - 0.5)))
        p = Vector((r * math.cos(th), r * math.sin(th), (t - 0.5) * Lh * (1 + 0.25 * u)))
        return p + solto[2 * i + s] * (0.9 * u * (0.3 + abs(t - 0.5)))

    def monta(u, k):
        M = H.Montador()
        for i in range(N):
            fat = min(F - 1, int(i / N * F))
            pa, pb = pos(i, 0, u, k), pos(i, 1, u, k)
            sz = G['conta'] * (1.0 if i % 2 == 0 else 0.78)
            M.peca(esf, Matrix.Translation(pa) @ Matrix.Diagonal((sz, sz, sz, 1)), fat)
            M.peca(esf, Matrix.Translation(pb) @ Matrix.Diagonal((sz, sz, sz, 1)), F + fat)
            meio = (pa + pb) / 2
            M.peca(cil, _mat_cil(pa, meio, G['degrau']), 2 * F)            # meio degrau metalico
            M.peca(cil, _mat_cil(meio, pb, G['degrau']), 2 * F)
            M.peca(esf, Matrix.Translation(meio) @ Matrix.Diagonal((0.035, 0.035, 0.035, 1)), 2 * F + 1)   # no central (pequeno: nao vira eixo)
            if i < N - 1:
                for s in (0, 1):
                    M.peca(cil, _mat_cil(pos(i, s, u, k), pos(i + 1, s, u, k), G['espinha']), 2 * F)
        return M
    return monta


# ---------------- FITA (no de trevo) ----------------
def _fita(G):
    M_, S, w, h, f, ntw = G['M'], G['escala'], G['larg'], G['esp'], G['faixa'], G['torcao']
    F = G['fatias']

    def curva(t, u):
        a = Vector((math.sin(t) + 2 * math.sin(2 * t), math.cos(t) - 2 * math.cos(2 * t), -math.sin(3 * t))) * S
        b = Vector((math.cos(t) * 2.3, math.sin(t) * 2.3, 0.9 * math.sin(3 * t))) * S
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
        W = 1 + 0.5 * u
        perfil = [(-w * W, -h), (-f, -h), (f, -h), (w * W, -h), (w * W, h), (f, h), (-f, h), (-w * W, h)]
        led_face = {1, 5}                                           # faixa central nas duas faces
        Mt = H.Montador()
        for j in range(M_):
            phi = ntw * ts[j] / 2 * (1 + u) - erro * j / M_ + k * 0.9 * math.sin(3 * ts[j])
            nj, bj = Nn[j], T[j].cross(Nn[j])
            e1 = nj * math.cos(phi) + bj * math.sin(phi)
            e2 = -nj * math.sin(phi) + bj * math.cos(phi)
            Mt.v += [P[j] + e1 * x + e2 * y for x, y in perfil]
        np_ = len(perfil)
        for j in range(M_):
            j1 = (j + 1) % M_
            fat = min(F - 1, int(j / M_ * F))
            for q in range(np_):
                q1 = (q + 1) % np_
                Mt.f.append((j * np_ + q, j1 * np_ + q, j1 * np_ + q1, j * np_ + q1))
                Mt.mi.append(fat if q in led_face else F)
        return Mt
    return monta


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    var = spec['id'].split('_')[-1]
    G = GEO[var]
    vert = formato == '9x16'

    K.mundo(pal['fundo'], 0.6)
    K.obj('chao', K.malha('chao', [(-70, -30, 0), (70, -30, 0), (70, 90, 0), (-70, 90, 0)], [(0, 1, 2, 3)],
                         K.piso_molhado('piso', (0.008, 0.008, 0.01), poca=0.45, escala=0.35)), 'cenario')

    # ---- heroi
    centro = (0.0, 22.0, (10.0 if vert else 8.6) + (1.6 if var == 'fita' else 0.0))
    if var == 'dna':
        rot = (math.radians(6), math.radians(4), 0) if vert else (0, math.radians(74), math.radians(-14))
        monta = _dna(G, rnd)
    else:
        rot = (math.radians(90 - 8), math.radians(10), 0)
        monta = _fita(G)
    F = G['fatias']
    led = []
    for s, cor in enumerate((pal['luz'], pal['alt']) if var == 'dna' else (pal['luz'],)):
        for g in range(F):
            led.append(H.conta('conta_%d_%02d' % (s, g), cor,
                               '%s + 1.5*%s' % (REACAO['led_base'], K.expr_onda(g, F, 2.4)), 9.0))
    metal = K.metal_escovado('metal_heroi', (0.16, 0.165, 0.18), 0.26)
    mats = led + [metal]
    if var == 'dna':
        mats.append(K.emissivo('no_central', pal['alt'], REACAO['led_base'], 14.0, 0.5))
    base = monta(0.0, 0.0)
    me = base.malha('helice', mats)
    pv = H.pivo('helice_pivo', centro, rot)
    sx = 0.85 if (vert and var == 'fita') else 1.0
    pv.scale = (sx, sx, sx)
    o = K.obj('helice', me, 'heroi')
    o.parent = pv
    if var == 'fita':
        for p in me.polygons:
            p.use_smooth = False
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width, bv.segments, bv.limit_method = 0.025, 2, 'ANGLE'
    H.shape_keys(o, {'abre': monta(1.0, 0.0).v, 'torce': monta(0.0, 1.0).v},
                 {'abre': REACAO['abre'], 'torce': REACAO['torce']})
    e, g = REACAO['escala']
    for i in range(3):
        K.driver(pv, 'scale', e, g * sx, sx, idx=i)

    # luz principal nasce do heroi: pontos ao longo do eixo, filhos do pivo
    for k in range(4):
        z = (k / 3 - 0.5) * (G['comp'] * 0.8 if var == 'dna' else 0.0)
        xy = (0, 0) if var == 'dna' else (math.cos(k * 1.57) * 4.5, math.sin(k * 1.57) * 4.5)
        lz = K.luz('luz_heroi_%d' % k, 'POINT', (xy[0], xy[1], z), None, pal['luz'] if k % 2 else pal['alt'],
                   K.grupo('heroi'), 1400.0, tam=(1.2, 1.2))
        lz.parent = pv

    # ---- plateia, feixes, atmosfera
    larg = 9.0 if vert else 17.0
    H.plateia(rnd, (-larg, larg), (1.5, 15.0), 140 if vert else 230, (0.75, 0.85, 1.0))
    xs = [-14, -9, -4.5, 4.5, 9, 14] if not vert else [-8, -4, 4, 8]
    for i, x in enumerate(xs):
        expr = REACAO['feixe_a'] if i % 2 else REACAO['feixe_b']
        H.spot('feixe_%d' % i, (x, 30.0, 0.4), (x * 0.4 + rnd.uniform(-3, 3), 18.0, 26.0),
               pal['alt'] if i % 2 else pal['luz'], expr, 9000.0, abertura=5.0)
    H.spot('feixe_cruz_e', (-18, 6, 0.4), (6, 24, 22), pal['luz'], REACAO['feixe_b'], 6000.0, abertura=4.0)
    H.spot('feixe_cruz_d', (18, 6, 0.4), (-6, 24, 22), pal['luz'], REACAO['feixe_a'], 6000.0, abertura=4.0)
    K.neblina('nevoa', (0, 14, 11), (70, 64, 22), pal['nevoa'], dens=0.0026, expr=REACAO['nevoa'], ganho=0.0045, aniso=0.55)
    e, g = REACAO['fumaca_sobe']
    H.fumaca('fumaca', (0, 10), (60, 44, 2.2), (0.6, 0.62, 0.7), 'baixo + 0.5*drop', 0.05, 0.10, e, g)

    if vert:
        cam = K.camera((0.0, -6.0, 1.75), (0.0, 22.0, 9.6), formato, lente=29.0)
    else:
        cam = K.camera((0.0, -7.0, 1.8), (0.0, 22.0, 7.4), formato, lente=30.0)
    return cam
