# AMBAR: uma esfera de resina guarda uma brasa e se deforma com o impacto do som. Dono, 24/12: "uma 'esfera de resina ou gelatina' que vai se deformando com o impacto do som [...] a forma se deforma aleatoriamente, mas sem exageros".
# Cada golpe da musica empurra a pele em lugares novos, sorteados com semente: ondas e, nos fortes, poucas pontas curtas de pescoco fino, que balancam e voltam. A brasa respira com a voz e vira estrela no drop.
# EXPERIMENT no motor, 2026-12-24 (Zentraw E128, template novo, referencia 033). Sem pessoa: o heroi e a materia.
# AQUI SO FICA O QUE E DO AMBAR: a resina, a brasa, o anel de letras, as gotas, o papel impresso e onde cada camera olha. O resto e do motor (tpl_core, capa_lib,
# capa_cortes) e das pecas comuns das capas (capa_pecas).
# GEOMETRIA: forma.json, no kit. E o mesmo arquivo que a arte usa (Zentraw: labs/artstudio-spike/scripts/ambar.json). Mudou o contorno la: refazer o kit; aqui nada muda.
# 1 unidade = 1/4 do lado menor da capa vezes a escala da planta; o centro da massa e a origem.
import json, math, os, random
import bmesh, bpy
from mathutils import noise
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import capa_cortes as CC, capa_lib as CL, capa_pecas as E, tpl_core as K

PLANTAS = {'9x16': dict(planta='reels', lente=1.0), '16x9': dict(planta='banner', lente=0.72)}      # so o enquadramento
ONDAS, PONTAS = 5, 13                                # quantas ondas e quantas pontas podem existir ao mesmo tempo
LUGAR = tuple('%s%s%d' % (q, x, i) for q, n in (('o', ONDAS), ('p', PONTAS)) for x in 'xyz' for i in range(n))      # onde cada golpe bateu: um vetor por onda e por ponta
CANAIS = ('kick', 'caixa', 'voz', 'drop', 'secao', 'aceso', 'drop_t', 'golpe_t', 'bate_t', 'gira', 'escorre', 'seg', 'brasa', 'treme', 'pele', 'grave', 'soco') + LUGAR + tuple('%s%d' % (x, i) for x in ('oa', 'of') for i in range(ONDAS)) + tuple('%s%d' % (x, i) for x in ('pa', 'pv', 'pt') for i in range(PONTAS))
# a tabela do designer. Tres elementos reagem: a massa inteira (grave = onda larga; bumbo e caixa = golpe, com a forca de cada um; agudos = pele), o anel (bumbo, no relogio 'gira', que so avanca) e a brasa (voz)
# IMPACTO por modo, em raios da esfera: altura da onda do golpe, onda larga do grave, tremor da pele, altura da ponta e a forca (0 a 1) a partir da qual um golpe levanta 1, 2, 3... pontas
PONTA, SOBE = 0.56, (0.36, 0.60, 0.84)                 # a altura das pontas do video que o dono viu e a forca que levanta 1, 2, 3 delas; era (0.42, 0.68, 0.92): "30% mais pontas" (dono, 24/12), com qualquer musica
# onde ha texto em volta da massa, no plano dela (x0, x1, z0, z1): roda, tom, andamento e o bloco de genero, duracao e data, com lugar para nomes mais compridos. Medido no kit do Reels, o mais apertado; vale para os dois formatos
TEXTOS, GROSSA = ((-1.64, -1.07, 0.61, 1.18), (-1.64, -1.00, 0.33, 0.51), (1.08, 1.64, 0.69, 1.04), (-1.64, -0.95, -1.69, -1.15)), 0.22
GRAFICOS, FINA = ((1.01, 1.63, -1.73, -1.16), (-4.05, 4.05, -1.98, -1.72), (-4.05, 4.05, 1.42, 2.35)), 0.13  # o quadro de pontos (Reels), a faixa do pe e o titulo (YouTube), na mesma medida
CORPO = dict(onda=0.130, grave=0.85, pele=0.046)       # a vibracao do corpo no Padrao, aumentada a pedido dele
# Os tres modos (dono, 24/12): "Tem que manter a mesma geometria, porem reagindo menos": os mesmos golpes levantam as mesmas pontas, nos mesmos lugares; muda so a altura (e a grossura, que cresce junto)
NIVEL = {50: 50, 100: 100, 200: 150}                   # o painel do motor (brasa, luz): igual ao dos videos vistos
FORCA_ = {50: 0.75, 100: 1.5, 150: 2.0}                # pontas e corpo, sobre o video visto. Dono, 24/12: "Pontas mais altas e aumente a intensidade de todos em 50% inclusive do normal"; "Intenso em 200% deve ficar bom"
IMPACTO = {n: dict({k: v * p for k, v in CORPO.items()}, ponta=PONTA * p) for n, p in FORCA_.items()}
DOSE = {
    'brasa': {'sinal': 'voz', 'familia': 'voz', 'dose': 0.55, 'teto': 1.1},
    'clarao': {'sinal': 'drop', 'familia': 'drop', 'dose': 0.9, 'teto': 1.6},
}
GIRO, IMPULSO, VIDA = 0.011, 0.060, 2.6               # voltas por segundo do anel, quanto cada bumbo empurra, segundos que uma gota leva para sumir
reage = lambda nome: E.reage(DOSE, nome)
FORCA = 'brasa*(1+%s)+aceso*%s' % (reage('brasa'), reage('clarao'))


# ================================================================ formas ================================================================
def forma(F, q):
    """Raio da massa em repouso na direcao q (1 = a esfera): volumes desiguais, um lado mais cheio. A mesma conta da arte (ambar.py)."""
    x = 1 + F['esfera']['torta'] * noise.noise(Vector(q) * 1.1 + Vector((3.1, 7.7, 1.3))) * (1 - 0.6 * q[1] ** 2)
    for *d, alto, larg in F['esfera']['cheio']: x += alto * math.exp((Vector(q).dot(Vector(d).normalized()) - 1) / larg)
    return x


def massa(F):
    """A massa em repouso: uma esfera irregular."""
    R, me, bm = F['esfera']['raio'], bpy.data.meshes.new('MASSA'), bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=8, radius=1)
    for v in bm.verts: q = v.co.copy(); v.co = q * R * forma(F, q.normalized())
    bm.to_mesh(me); bm.free()
    return me


def impacto(g, F, nivel):
    """Quanto cada ponto da massa anda. So o lugar decide: serve a pele e, com menos forca para dentro, as bolhas."""
    n, l, c, R, ABRE, SOBE, AFASTA = g.n, g.l, g.conta, F['esfera']['raio'], *(F['ponta'][k] for k in ('abre', 'sobe', 'afasta')); dose = '*r_batida*%r' % (100 / nivel); pos = n.new('GeometryNodeInputPosition').outputs[0]
    def v_(op, a, b, saida=0):
        x = E.no(n, 'VectorMath', operation=op)
        for i, z in enumerate((a, b)):
            if z is None: continue
            if isinstance(z, tuple): x.inputs[i].default_value = z
            else: l.new(z, x.inputs[i])
        return x.outputs[saida]
    def lugar(q, i):
        j = E.no(n, 'CombineXYZ')
        for k, x in enumerate('xyz'): l.new(g.valor('%s%s%d' % (q, x, i), '%s%s%d' % (q, x, i)), j.inputs[k])
        return j.outputs[0]
    def curva(pontos, x):
        f = E.no(n, 'FloatCurve'); cv = f.mapping.curves[0]
        while len(cv.points) < len(pontos): cv.points.new(0.5, 0.5)
        for a, b in zip(cv.points, pontos): a.location = b
        f.mapping.update(); l.new(x, f.inputs['Value']); return f.outputs[0]
    fundo = g.campo('fundo'); local = c('DIVIDE', c('DIVIDE', v_('LENGTH', pos, None, 1), R), fundo); q = v_('NORMALIZE', pos, None); radial = None
    # ondas: um anel que nasce no lugar do golpe e corre pela pele
    for i in range(ONDAS):
        ang = c('ARCCOSINE', c('MULTIPLY', v_('DOT_PRODUCT', q, lugar('o', i), 1), 0.99999)); liso = c('SQRT', c('MULTIPLY_ADD', ang, ang, 0.03))
        x = c('MULTIPLY', c('COSINE', c('SUBTRACT', c('MULTIPLY', liso, 4.4), g.valor('of%d' % i, 'of%d' % i))), c('MULTIPLY', c('EXPONENT', c('MULTIPLY', c('MULTIPLY', ang, ang), -0.55)), g.valor('oa%d' % i, 'oa%d' % i + dose)))
        radial = x if radial is None else c('ADD', radial, x)
    # o grave: ondas largas em lugares que mudam devagar. A deriva mantem a massa viva sem som
    for nome, escala, anda, quanto in (('GRAVE', 1.0, '0.45*escorre', 'grave*r_baixo*%r' % (100 / nivel)), ('DERIVA', 0.9, '0.16*escorre', '0.24'), ('PELE', 7.5, 'treme', 'pele')):
        f = E.no(n, 'TexNoise', noise_dimensions='4D'); f.inputs['Scale'].default_value, f.inputs['Detail'].default_value = escala, 0.0; l.new(q, f.inputs['Vector']); l.new(g.valor(nome + '_ANDA', anda), f.inputs['W'])
        x = c('MULTIPLY', c('SUBTRACT', f.outputs[0], 0.5), g.valor(nome, quanto))
        radial = c('ADD', radial, x)
    y = E.no(n, 'SeparateXYZ'); l.new(q, y.inputs[0]); radial = c('MULTIPLY', radial, c('SUBTRACT', 1.0, c('MULTIPLY', 0.65, c('MULTIPLY', y.outputs[1], y.outputs[1]))))      # vibra no contorno; de frente e de costas o anel passa perto
    if FORCA_[nivel] > 1.5: radial = c('SMOOTH_MIN', radial, 0.30, 0.10)      # no Intenso a onda do grave chegaria ao anel de letras: o corpo cresce ate 30% do raio, com chegada macia
    tudo = g.vezes(q, c('MULTIPLY', radial, c('POWER', fundo, 2.0)))
    # pontas: a pele em volta do lugar e puxada para fora pelo perfil SOBE e AFASTA; negativa, vira uma cova rasa
    for i in range(PONTAS):
        d = lugar('p', i); cs = v_('DOT_PRODUCT', q, d, 1); ang = c('ARCCOSINE', c('MULTIPLY', cs, 0.99999)); abre = g.valor('pt%d' % i, '%r*pt%d' % (ABRE, i)); u = c('DIVIDE', ang, abre, prende=True); sen = c('MULTIPLY', c('SINE', ang), local)
        eixo = v_('NORMALIZE', v_('SUBTRACT', q, g.vezes(d, cs)), None); a, cova = g.valor('pa%d' % i, 'max(pa%d,0)' % i + dose), g.valor('pc%d' % i, 'min(pa%d,0)*0.22' % i + dose); sobe = curva(SOBE, u); b = c('SUBTRACT', 1.0, c('MULTIPLY', u, u))
        cresce = c('MINIMUM', c('POWER', c('DIVIDE', a, 0.34), 1.2), 1.0); alto = c('ADD', c('MULTIPLY', a, sobe), c('MULTIPLY', cova, c('MULTIPLY', b, b)))
        lado = c('MULTIPLY', cresce, c('SUBTRACT', c('MULTIPLY', c('MULTIPLY', c('SINE', abre), local), curva(AFASTA, u)), sen)); lado = c('MULTIPLY', lado, c('LESS_THAN', ang, abre))
        x = g.soma(g.soma(g.vezes(d, alto), g.vezes(eixo, lado)), g.vezes(v_('NORMALIZE', v_('CROSS_PRODUCT', d, (0.0, 1.0, 0.0)), None), c('MULTIPLY', c('MULTIPLY', a, g.valor('pv%d' % i, 'pv%d' % i)), c('POWER', sobe, 1.6))))
        tudo = g.soma(tudo, g.vezes(x, c('POWER', fundo, 8.0)))
    x = E.no(n, 'VectorMath', operation='SCALE'); x.inputs['Scale'].default_value = R; l.new(tudo, x.inputs[0])
    return x.outputs[0]


def esferas(centros, raios, sub=3):
    """Muitas bolinhas numa malha so. Devolve pontos, faces e de que bola e cada ponto."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); S, T = np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    n = len(centros); V = (np.asarray(centros)[:, None] + S[None] * np.asarray(raios)[:, None, None]).reshape(-1, 3)
    return V, (np.arange(n)[:, None, None] * len(S) + T[None]).reshape(-1, 3), np.repeat(np.arange(n), len(S))


def fita(P, arquivo, alto, mat):
    """As palavras do anel (titulo na metade de cima da camada, artista na de baixo) viram uma fila de letras solidas, numa malha so. Devolve a malha, o comprimento da volta e o meio do titulo."""
    pecas = [o for o, _, _ in E.solido(P, arquivo, 'X', 0.0, mat, 0.075, 0.006)]; im = bpy.data.images.load(arquivo); prop = im.size[1] / im.size[0]; bpy.data.images.remove(im)
    bm, x0, titulo = bmesh.new(), 0.0, None; meio = P.ponto(0.5, prop / 2).z
    for cima, y in ((True, 0.25), (False, 0.75)):
        fila = sorted([o for o in pecas if (o.location.z > meio) == cima], key=lambda o: o.location.x); eixo = P.ponto(0.5, prop * y).z
        k = alto / float(np.median([o.dimensions.z for o in fila])); ini = min(o.location.x - o.dimensions.x / 2 for o in fila); fim = max(o.location.x + o.dimensions.x / 2 for o in fila)
        for o in fila: o.data.transform(Matrix.Translation((x0, 0, 0)) @ Matrix.Diagonal((k, 1, k, 1)) @ Matrix.Translation((o.location.x - ini, 0, o.location.z - eixo))); bm.from_mesh(o.data)
        titulo = titulo or (fim - ini) * k / 2; x0 += (fim - ini) * k + alto * 0.62
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=alto * 0.13, matrix=Matrix.Translation((x0, 0, 0))); x0 += alto * 0.62
    for x in np.arange(0.05, x0, 0.05): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))      # corta fino, para a letra se curvar no anel
    for o in pecas: bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('ANEL'); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    return me, x0, titulo


# ================================================================ a cena ================================================================
def monta(ctx):
    nivel = NIVEL[ctx.nivel]; E.painel(CANAIS, nivel)
    SOMBRA = False                                            # dono, 24/12: "Sem sombra"
    MAN, PL = ctx.lanc['man'], PLANTAS[ctx.formato]; F = json.load(open(os.path.join(ctx.lanc['kit'], 'forma.json'), encoding='utf-8'))
    menor = F.get('filme', {}).get('esfera', 1.0); F['esfera']['raio'] *= menor      # no filme a esfera e um pouco menor que na arte, para as pontas do Intenso terem para onde crescer (dono, 24/12)
    W, H = MAN['largura'], MAN['altura']; L_ = W / min(W, H); cx, cy, esc = F['plantas'][PL['planta']]; Y_PAPEL = F['papel'] / esc
    P = E.Palco(H / W, (cx / L_, cy / L_), 0.25 * esc / L_, F['distancia'] / esc)
    PAPEL, LUZ = (E.lin(MAN['luz'][k]) for k in ('fundo', 'contra')); tom = np.clip([int(MAN['luz']['acento'][i:i + 2], 16) / 255 for i in (1, 3, 5)], 0.02, 0.995)
    peca = lambda nome, v, f, m, col='heroi': K.obj(nome, K.malha(nome, np.asarray(v).tolist(), np.asarray(f).tolist(), m), col, suave=True)

    # ---------------- a resina: vidro de verdade com a cor por dentro (lei de Beer); a sombra dela no papel sai colorida ----------------
    dens = np.clip(-np.log(tom) / 2.7, 0.012, 1.15) * 1.55; topo = float(max(dens)); dens = (dens / topo) ** 2.1 * topo * 2.9 * F['massa'].get('denso', 1.0); topo = float(max(dens)); QUENTE = tuple(np.exp(-dens * 0.9 / F['massa'].get('denso', 1.0)))      # a conta da arte (ambar.ts), mais densa: o AgX do motor lava a cor. QUENTE = a luz depois de atravessar a massa
    def resina(nome, ior, casca):
        m, n, l, bs = E.material(nome); n.remove(bs); sai = n['Material Output']; g, tr, mx, lp = E.no(n, 'BsdfGlass'), E.no(n, 'BsdfTransparent'), E.no(n, 'MixShader'), E.no(n, 'LightPath')
        g.inputs['IOR'].default_value, g.inputs['Roughness'].default_value = ior, 0.02
        if casca:                                              # a pele: onda larga de coisa derretida e um pouco de poeira
            ob, bp = E.no(n, 'TexCoord').outputs['Object'], E.no(n, 'Bump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.30, 0.07
            l.new(E.conta(n, l, 'MULTIPLY_ADD', E.mancha(n, l, ob, 34, 4), 0.03, E.mancha(n, l, ob, 1.8, 2)), bp.inputs['Height']); l.new(bp.outputs[0], g.inputs['Normal'])
            l.new(E.faixa(n, l, E.mancha(n, l, ob, 5.0, 6), (0.45, 0.75), (0.015, 0.11), True), g.inputs['Roughness'])
            lo = E.no(n, 'VectorMath', operation='LENGTH'); l.new(ob, lo.inputs[0]); fina = E.no(n, 'Mix', data_type='RGBA'); R = F['esfera']['raio']; l.new(E.faixa(n, l, lo.outputs['Value'], (R * 1.05, R * 1.28), (0.0, 1.0), True), fina.inputs[0]); fina.inputs[6].default_value = (1, 1, 1, 1); beira, lw = E.no(n, 'Mix', data_type='RGBA'), E.no(n, 'LayerWeight'); beira.inputs[6].default_value, beira.inputs[7].default_value = (*(x ** 0.6 for x in QUENTE), 1), (*(x ** 2.6 for x in QUENTE), 1); l.new(lw.outputs['Facing'], beira.inputs[0]); l.new(beira.outputs[2], fina.inputs[7]); l.new(fina.outputs[2], g.inputs['Color'])      # a ponta e fina e perderia a cor: ela leva a da resina
            l.new(E.conta(n, l, 'ADD', g.inputs['Roughness'].links[0].from_socket, E.faixa(n, l, lo.outputs['Value'], (R * 1.04, R * 1.22), (0.0, 0.22), True)), g.inputs['Roughness'])      # a ponta e um cone: polida, repete o reflexo por dentro e parece uma escada (provado em 24/12: sem refracao as riscas somem)
            v = E.no(n, 'VolumeAbsorption'); v.inputs['Color'].default_value, v.inputs['Density'].default_value = (*(1 - dens / topo), 1), topo / menor; l.new(v.outputs[0], sai.inputs['Volume'])      # esfera menor, resina mais densa: a mesma cor
        for a, z in ((lp.outputs['Is Shadow Ray'], mx.inputs[0]), (g.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], sai.inputs[0])): l.new(a, z)
        return m
    me = massa(F); me.materials.append(resina('RESINA', 1.46, True)); corpo = K.obj('MASSA', me, 'heroi', suave=True)
    arv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); rnd, ce, ra = random.Random(ctx.semente), [], []
    for _ in range(9000):                                      # bolhas de ar perto da casca, como na arte
        if len(ce) == 90: break
        p = Vector((rnd.uniform(-0.95, 0.95), rnd.uniform(-0.95, 0.3), rnd.uniform(-0.95, 0.95))); r = 0.006 + 0.028 * rnd.random() ** 4; q, nq, _, d = arv.find_nearest(p)
        if q is not None and (p - q).dot(nq) < 0 and r * 1.6 < d < 0.34: ce.append(p[:]); ra.append(r)
    if not SOMBRA: corpo.visible_shadow = corpo.visible_diffuse = False
    v, f, _ = esferas(ce, ra); bolhas = peca('BOLHAS', v, f, resina('AR', 1 / 1.46, False))
    E.atributo(corpo, 'fundo', np.ones(len(me.vertices))); E.atributo(bolhas, 'fundo', np.array([x.co.length / (F['esfera']['raio'] * forma(F, x.co.normalized())) for x in bolhas.data.vertices]))      # 1 na pele, menos para dentro
    for o in (corpo, bolhas): g = E.Geo('IMPACTO'); g.move(o, desloca=impacto(g, F, nivel))      # a mesma conta move a pele e as bolhas

    # ---------------- a brasa: luz com fios, presa na massa. Quem ilumina o papel e uma luz de verdade no mesmo lugar ----------------
    NU = Vector(F['nucleo']); m, n, l, bs = E.material('BRASA'); n.remove(bs); ob = E.no(n, 'TexCoord').outputs['Object']; em = E.no(n, 'Emission'); l.new(em.outputs[0], n['Material Output'].inputs['Volume'])
    x = E.no(n, 'TexNoise', noise_dimensions='4D'); x.inputs['Scale'].default_value, x.inputs['Detail'].default_value = 2.1, 5; l.new(ob, x.inputs['Vector']); l.new(E.canal(n, l, m.node_tree, 'ANDA', '0.22*escorre'), x.inputs['W'])
    a, b, c = E.no(n, 'VectorMath', operation='SUBTRACT'), E.no(n, 'VectorMath', operation='MULTIPLY_ADD'), E.no(n, 'VectorMath', operation='LENGTH'); a.inputs[1].default_value, b.inputs[1].default_value = (0.5,) * 3, (0.95,) * 3
    rasga = E.no(n, 'VectorMath', operation='SCALE'); l.new(E.canal(n, l, m.node_tree, 'RASGA', '1+0.9*soco+2.0*abs(grave)'), rasga.inputs['Scale'])      # o golpe rasga a brasa
    for i, j in ((x.outputs['Color'], a.inputs[0]), (a.outputs[0], rasga.inputs[0]), (rasga.outputs[0], b.inputs[0]), (ob, b.inputs[2]), (b.outputs[0], c.inputs[0])): l.new(i, j)
    rp = E.no(n, 'ValToRGB'); e = rp.color_ramp.elements; e[0].color, e[1].position, e[1].color = (1, 1, 1, 1), 0.58, (0, 0, 0, 1)
    for p, k in ((0.10, 0.45), (0.24, 0.10), (0.42, 0.016)): e.new(p).color = (k, k, k, 1)
    l.new(c.outputs['Value'], rp.inputs[0]); fi = E.no(n, 'TexNoise', noise_dimensions='4D'); fi.inputs['Scale'].default_value, fi.inputs['Detail'].default_value, fi.inputs['Distortion'].default_value = 2.6, 6, 1.2; l.new(ob, fi.inputs['Vector']); l.new(E.canal(n, l, m.node_tree, 'FIO', '0.16*escorre'), fi.inputs['W'])
    fio = E.conta(n, l, 'ADD', E.conta(n, l, 'EXPONENT', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'POWER', E.conta(n, l, 'ABSOLUTE', E.conta(n, l, 'DIVIDE', E.conta(n, l, 'SUBTRACT', fi.outputs[0], 0.5), 0.022)), 2.0), -1.0)), 0.05)      # fios de luz rasgados pela massa
    l.new(E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'MULTIPLY', rp.outputs[0], fio), E.canal(n, l, m.node_tree, 'FORCA', '%r*(%s)' % (105 / menor, FORCA))), em.inputs['Strength']); tc = E.no(n, 'ValToRGB'); q = tc.color_ramp.elements; q[0].color, q[1].position, q[1].color = (*LUZ, 1), 0.30, (*E.mistura(LUZ, QUENTE, 0.8), 1); l.new(c.outputs['Value'], tc.inputs[0]); l.new(tc.outputs[0], em.inputs['Color'])
    v, f, _ = esferas([(0, 0, 0)], [0.60], 4); o = peca('BRASA', v, f, m); o.location, o.scale, o.visible_shadow = NU, (menor,) * 3, False      # a brasa acompanha o tamanho da esfera
    o = K.luz('LUZ_BRASA', 'POINT', tuple(NU), None, LUZ, FORCA, 165 * menor ** 2, (0.16, 0.16)); o.visible_camera = o.visible_transmission = o.visible_glossy = False      # ilumina, mas nao aparece como lampada

    # ---------------- o anel de letras, em solido esmaltado ----------------
    A = F['anel']; m, n, l, bs = E.material('ESMALTE', (0.012, 0.011, 0.010), 0.3); ob = E.no(n, 'TexCoord').outputs['Object']
    l.new(E.faixa(n, l, E.mancha(n, l, ob, 7, 5), (0.3, 0.7), (0.18, 0.46)), bs.inputs['Roughness']); bs.inputs['Coat Weight'].default_value, bs.inputs['Coat Roughness'].default_value = 0.5, 0.12
    me, volta, centro = fita(P, ctx.camada('anel_texto'), A['largura'] * 0.70, m); g_ = np.linspace(0, 2 * math.pi, 2001); passo = np.hypot(np.diff(A['rx'] * np.sin(g_)), np.diff(A['ry'] * np.cos(g_))); TOTAL = float(passo.sum()); vezes = max(1, round(TOTAL / volta))
    v0, f0 = np.array([x.co[:] for x in me.vertices]), [p.vertices[:] for p in me.polygons]
    bm = bmesh.new()
    for i in range(vezes): c = me.copy(); c.transform(Matrix.Translation((i * volta, 0, 0))); bm.from_mesh(c); bpy.data.meshes.remove(c)
    bm.to_mesh(me); bm.free(); anel = K.obj('ANEL', me, 'anel'); v = np.array([x.co[:] for x in me.vertices])
    u = v[:, 0] / (volta * vezes)
    for nome, x in (('u', u), ('dentro', v[:, 1]), ('alto', v[:, 2])): E.atributo(anel, nome, x)
    g = E.Geo('GIRA'); c_ = g.conta; ang = c_('MULTIPLY', c_('ADD', g.campo('u'), g.valor('VOLTA', 'gira')), 2 * math.pi); s, c = c_('SINE', ang), c_('COSINE', ang); j = E.no(g.n, 'CombineXYZ')
    for i, z in enumerate((c_('MULTIPLY', s, c_('SUBTRACT', A['rx'], g.campo('dentro'))), c_('MULTIPLY', c, c_('SUBTRACT', g.campo('dentro'), A['ry'])), c_('ADD', g.campo('alto'), 0.0))): g.l.new(z, j.inputs[i])
    g.move(anel, posicao=j.outputs[0]); anel.matrix_world = Matrix.Translation((0, 0, A['desce'])) @ Matrix.Rotation(-math.radians(A['gira']), 4, 'Y') @ Matrix.Rotation(math.radians(A['inclina']), 4, 'X')
    for x in (anel, bolhas): x.visible_shadow = x.visible_diffuse = SOMBRA

    # ---------------- papel impresso: a tinta entra no papel, com relevo ----------------
    cs = [c for c in MAN['camadas'] if c['id'] in ('impressao', 'titulo_material') or c['papel'] == 'texto_miudo']; imp = E.vira_imagem('IMPRESSO', E.imprime((E.camada(ctx.lanc['kit'], c), c['opacidade']) for c in cs))
    m, n, l, bs = E.material('PAPEL', PAPEL, 0.85); uv = E.no(n, 'TexCoord'); t = E.no(n, 'TexImage', image=imp, interpolation='Cubic', extension='CLIP'); mx = E.no(n, 'Mix', data_type='RGBA'); l.new(uv.outputs['UV'], t.inputs[0]); ob = uv.outputs['Object']
    fib = E.faixa(n, l, E.mancha(n, l, ob, 3.0, 8, 0.65), (0.3, 0.7), (0.975, 1.012)); cor = E.no(n, 'VectorMath', operation='SCALE'); cor.inputs[0].default_value = tuple(x * 0.90 for x in PAPEL); l.new(fib, cor.inputs['Scale'])
    gasta = E.conta(n, l, 'MULTIPLY', t.outputs['Alpha'], E.faixa(n, l, E.mancha(n, l, ob, 46, 6, 0.7), (0.24, 0.36), (0.72, 1.0)))      # a tinta falha um pouco na fibra
    for a, z in ((gasta, mx.inputs[0]), (cor.outputs[0], mx.inputs[6]), (t.outputs['Color'], mx.inputs[7]), (mx.outputs[2], bs.inputs['Base Color']), (E.faixa(n, l, t.outputs['Alpha'], (0, 1), (0.88, 0.62)), bs.inputs['Roughness'])): l.new(a, z)
    bp = E.no(n, 'Bump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.55, 0.010
    l.new(E.conta(n, l, 'MULTIPLY_ADD', t.outputs['Alpha'], -0.55, E.conta(n, l, 'MULTIPLY_ADD', E.mancha(n, l, ob, 95, 7, 0.7), 0.5, E.conta(n, l, 'MULTIPLY', E.mancha(n, l, ob, 7, 3), 0.25))), bp.inputs['Height']); l.new(bp.outputs[0], bs.inputs['Normal'])
    q = [(-1.2, 2.2), (2.2, 2.2), (2.2, -1.2), (-1.2, -1.2)]; o = peca('PAPEL', [P.ponto(x, y * H / W, Y_PAPEL)[:] for x, y in q], [(0, 1, 2, 3)], m, 'papel'); uv = o.data.uv_layers.new(name='uv')
    for i, (x, y) in enumerate(q): uv.data[i].uv = (x, 1 - y)

    # ---------------- as gotas: uma por caixa, soltas da massa; sobem, encolhem e somem ----------------
    F_ = Filme(ctx, dict(tamanho=menor, cam=tuple(P.cam), lente=P.lente, kk=PL['lente'], nivel=nivel, t0=ctx.t0, semente=ctx.semente, anel=np.array(Matrix.Rotation(-math.radians(F['anel']['gira']), 3, 'Y') @ Matrix.Rotation(math.radians(F['anel']['inclina']), 3, 'X') @ Vector((0, 0, 1))), nucleo=np.array(NU), papel=Y_PAPEL, titulo=caixa_do_titulo(P, ctx.camada('titulo_material'), Y_PAPEL)))
    N = max(1, len(F_.caixas)); rng = np.random.default_rng(ctx.semente); alto = [v for v in arv_pontos(me_pontos(corpo), rng, N)]
    v, f, de = esferas(np.array(alto), rng.uniform(0.035, 0.085, N), 3); o = peca('GOTAS', v, f, bpy.data.materials['RESINA'])
    for nome, x in (('nasce', np.array(F_.caixas or [1e6])[de]), ('ce', np.array(alto)[de]), ('lado', rng.uniform(-1, 1, N)[de]), ('vel', rng.uniform(0.75, 1.25, N)[de])): E.atributo(o, nome, x)
    g = E.Geo('SOBE'); c_ = g.conta; idade = c_('SUBTRACT', g.valor('SEG', 'seg'), g.campo('nasce')); vida = c_('DIVIDE', idade, VIDA, prende=True)
    tam = c_('MULTIPLY', c_('MULTIPLY', c_('LESS_THAN', 0.0, idade), c_('LESS_THAN', idade, VIDA)), c_('MULTIPLY', c_('SUBTRACT', 1.0, c_('EXPONENT', c_('MULTIPLY', c_('MAXIMUM', idade, 0.0), -9.0))), c_('SUBTRACT', 1.0, c_('POWER', vida, 3.0))))
    pos, solta = g.n.new('GeometryNodeInputPosition').outputs[0], E.no(g.n, 'VectorMath', operation='SUBTRACT'); g.l.new(pos, solta.inputs[0]); g.l.new(g.campo('ce', 'FLOAT_VECTOR'), solta.inputs[1])
    j = E.no(g.n, 'CombineXYZ'); anda = c_('MULTIPLY', c_('MAXIMUM', idade, 0.0), g.campo('vel')); g.l.new(c_('MULTIPLY', c_('MULTIPLY', anda, 0.12), g.campo('lado')), j.inputs[0]); g.l.new(c_('MULTIPLY', anda, -0.05), j.inputs[1]); g.l.new(c_('MULTIPLY', anda, 0.52), j.inputs[2])
    g.move(o, posicao=g.soma(g.campo('ce', 'FLOAT_VECTOR'), g.soma(g.vezes(solta.outputs[0], tam), j.outputs[0])))

    # ---------------- a luz do estudio: baixa na subida, cheia no drop; a janela e a faixa desenham a borda da resina ----------------
    SALA = '0.13+0.87*aceso+0.25*drop*r_drop'
    for nome, pos, tam, w, cor, f in (('PRINCIPAL', (-3.4, -7.2, 4.6), (0.7, 0.7), 1500, (1, 0.95, 0.88), SALA), ('JANELA', (-5.0, -2.9, 3.1), (1.5, 4.2), 105, (0.93, 0.96, 1), SALA), ('FAIXA', (4.7, -1.1, 1.3), (0.5, 5.0), 100, (1, 0.93, 0.84), SALA), ('BAIXO', (0.6, -2.2, -5.0), (4.0, 0.5), 34, (1, 0.93, 0.84), SALA)):
        o = K.luz(nome, 'AREA', pos, (0, 0, 0), cor, f, w, tam); o.visible_camera = False
    K.driver(K.mundo((1.0, 0.97, 0.93), 0.16).node_tree, 'nodes["Background"].inputs[1].default_value', '0.045+0.125*aceso')

    # ---------------- a musica ----------------
    F_.C['gira'] -= centro / (volta * vezes) + F_.C['gira'][F_.QD - 1];      # no drop, o titulo esta de frente
    F_.cameras(); E.grava(F_.C)
    sc = bpy.context.scene
    sc.view_settings.look, sc.view_settings.exposure = 'AgX - High Contrast', 0.12
    return F_


def caixa_do_titulo(P, arquivo, prof):
    """Onde o titulo esta impresso: canto de cima a esquerda e canto de baixo a direita, no mundo."""
    im = bpy.data.images.load(arquivo); al = E.pixels(im)[..., 3]; bpy.data.images.remove(im); ys, xs = np.where((al > 0.5).any(1))[0], np.where((al > 0.5).any(0))[0]; w = al.shape[1]
    return np.array(P.ponto(xs[0] / w, ys[0] / w, prof)), np.array(P.ponto(xs[-1] / w, ys[-1] / w, prof))


def me_pontos(o): return np.array([v.co[:] for v in o.data.vertices])


def arv_pontos(v, rng, n):
    """De onde as gotas saem: a metade de cima da pele, virada para a camera ou de lado."""
    v = v[(v[:, 2] > 0.35) & (v[:, 1] < 0.15)]
    return v[rng.integers(0, len(v), n)] * 0.97


# ================================================================ a musica: a historia do ambar e onde cada camera olha ================================================================
class Filme(E.Filme):
    CANAIS, FACE, DE_FRENTE, CHEGAM = CANAIS, (0, 0, 0), (), ()      # nao ha rosto nesta cena: a regra do rosto de frente nao tem o que conferir

    def __init__(self, ctx, D):
        super().__init__(ctx, D)
        self.u = CC.tempo(self.m); x = self.ch['caixa']
        self.caixas = [i / self.fps for i in range(1, self.NF) if x[i] > 0.25 and x[i] > x[i - 1] + 0.15 and i / self.fps > self.td - 0.1]
        self.caixas = [t for i, t in enumerate(self.caixas) if not i or t - self.caixas[i - 1] > 0.12]
        cs = CC.plano(self.m, abre=(CC.MACRO, 0.0)); fora = self.antes_do_drop(cs, {CC.PRINCIPAL: 'longe', CC.BAIXA: 'letras', CC.MACRO: 'bolhas'})
        self.fecha(fora + [({CC.PRINCIPAL: 'capa', CC.BAIXA: 'letras', CC.MACRO: 'bolhas'}[c], self.quadro(x), c) for x, c, _ in self.partes(cs)])
        self._historia()

    def _historia(self):
        t, on, td = self.t, self.depois, self.td; c = self.C = self.comuns(); solta = np.maximum(t - td, 0); c['seg'] = t
        # relogios que so avancam: a batida empurra, nunca puxa para tras (dono, 23/12)
        c['gira'] = -np.cumsum(GIRO * (0.6 + 0.6 * on) + IMPULSO * c['kick'] * (0.35 + 0.65 * on)) / self.fps
        c['escorre'] = np.cumsum(0.55 + 0.9 * on * c['secao']) / self.fps
        self._gelatina(c)
        c['brasa'] = np.where(on > 0, 0.72 + 0.28 * c['secao'] + 0.6 * np.exp(-solta / 0.9), 0.30 + 0.16 * E.suave(t / td))

    def _gelatina(self, c):
        """Cada golpe (bumbo e caixa, com a forca que a musica deu) bate em lugares novos. O sorteio sai do instante na musica: render em partes ou refeito da o mesmo filme."""
        t, dt, I = self.t, 1 / self.fps, IMPACTO[self.D['nivel']]; vivo = 0.55 + 0.45 * self.depois * c['secao'] + 0.25 * np.exp(-np.maximum(t - self.td, 0) / 0.8) * self.depois
        for k in LUGAR: c[k] = np.full(self.NF, 1.0 if k[1] == 'z' else 0.0)
        for i in range(ONDAS): c['oa%d' % i], c['of%d' % i] = np.zeros(self.NF), np.zeros(self.NF)
        for i in range(PONTAS): c['pa%d' % i], c['pv%d' % i], c['pt%d' % i] = np.zeros(self.NF), np.zeros(self.NF), np.ones(self.NF)
        x = self.ch['caixa']; cx = [(i * dt, 0.85 * x[i]) for i in range(1, self.NF - 1) if x[i] > 0.25 and x[i] > x[i - 1] + 0.1 and x[i] >= x[i + 1]]; k = [(b, f) for b, f in self.golpes if 0 <= b < t[-1]]; ref = np.percentile([f for _, f in k + cx] or [1.0], 92) or 1.0; self.impactos = []
        for b, f in sorted(k + cx):
            f = float(f / ref)
            if self.impactos and b - self.impactos[-1][0] < 0.09: self.impactos[-1][1] = max(self.impactos[-1][1], f) + 0.12
            else: self.impactos.append([b, f])
        livre_o, livre_p, vivas, altas, ultimas, ALTO = [-1.0] * ONDAS, [-1.0] * PONTAS, [], [], [], 0.30      # ALTO: dali para cima e o terco de cima da massa; la, uma ponta por vez (dono, 24/12: duas "ficam parecendo dois chifres")
        espelho = lambda d, e: abs(d[0] + e[0]) < 0.35 and abs(d[2] - e[2]) < 0.20      # duas pontas espelhadas, uma de cada lado, parecem orelhas ou pernas
        def cobre(d, sobe, caixas=TEXTOS, grossa=GROSSA):      # a ponta de pe, com a altura cheia, chega a uma destas caixas? (conferido na camera, no trecho inteiro, por prova.py com COBRE=1)
            return any(math.hypot(max(x0 - x, 0, x - x1), max(z0 - z, 0, z - z1)) < grossa for r in np.linspace(1.0, 0.97 + sobe, 5) for x, z in [(d[0] * r, d[2] * r)] for x0, x1, z0, z1 in caixas)

        folga = lambda d, alta: abs(d @ self.D['anel']) > (0.42 if abs(d[0]) > 0.75 else 0.50) + (0.30 * max(0, alta - PONTA) if d[2] < ALTO else 0)      # a ponta passa longe do anel?
        def cabe(d, h, r, k):      # h = a altura desta ponta no video visto; r = quantas vezes ela; k = o tamanho da esfera: numa menor, a mesma ponta chega menos longe
            alta = k * (1 + h * r) - 1
            return folga(d, alta) and abs(d @ self.D['anel']) > 0.42 + 0.24 * max(0.0, r * k - 1.5) and not cobre(d, alta, grossa=GROSSA * k * max(r, 1) ** 0.6) and not cobre(d, alta, GRAFICOS, FINA * k * max(r, 1) ** 0.6)
        def cresce(d, h, teto, k): return next((r for r in np.arange(teto, 0.5, -0.05) if cabe(d, h, r, k)), 0.5)      # quantas vezes h cabe neste lugar sem chegar a texto, grafico, titulo ou anel

        def sorteia(rng, longe, h=0.0):
            """O melhor lugar entre muitos sorteados: onde cabe a ponta do Intenso inteira e longe das ultimas, para nao repetir o mesmo canto. Os tres modos usam o mesmo lugar."""
            melhor, nota = None, -9.0
            for vez in range(1 if longe is None else 700):
                d = rng.normal(size=3); d[1] = d[1] * 0.42 - (0.06 if longe is None else 0.30); d[2] -= 0.30; d /= np.linalg.norm(d); acaso = 0.25 * rng.random()      # mais no contorno que de frente; nunca por cima do anel de letras nem reta para cima ou para baixo; nem onde cobriria um texto
                if longe is None: return d
                if not (abs(d[0]) > (0.40 if d[2] > 0 else 0.24) and -0.45 < d[1] < -0.02) or (d[2] > ALTO and any(z > b and e > ALTO for z, e in altas)) or any(d @ e > 0.76 or espelho(d, e) for e in longe): continue      # 0,76: vizinhas de pe mais perto que isso se atravessam
                r = cresce(d, h, max(FORCA_.values()), 1.0)      # com a esfera inteira: mudar o tamanho dela nao muda os lugares
                if r < 1.0: continue
                x = 1.6 * min(r, 1.5) + 0.6 * r + acaso - sum(p * max(0.0, d @ e - 0.55) for p, e in zip((6.0, 5.0, 4.0, 3.0, 2.0), ultimas[::-1]))
                if x > nota: melhor, nota = d, x
            return melhor
        self.limitadas = []
        for b, f in self.impactos:
            i0 = self.quadro(b) - 1; f = min(1.0, f * vivo[i0]); rng = np.random.default_rng([self.D['semente'], int(round((self.D['t0'] + b) * 100))]); s = int(np.argmin(livre_o)); id_ = np.maximum(t - b, 0); de = slice(i0, None); d = sorteia(rng, None)
            for j, e in enumerate('xyz'): c['o%s%d' % (e, s)][de] = d[j]
            c['oa%d' % s][de], c['of%d' % s][de] = (I['onda'] * f * (1 - np.exp(-id_ / 0.035)) * np.exp(-id_ / 0.36))[de], (11.0 * id_)[de]; livre_o[s] = b
            vivas = [(z, d) for z, d in vivas if z > b]
            for ordem in range(sum(f > x for x in SOBE)):
                s = int(np.argmin(livre_p)); hz, tam, tarde, alt = rng.uniform(1.15, 1.6), rng.uniform(*((0.95, 1.12), (0.72, 0.90), (0.58, 0.72), (0.52, 0.64))[ordem]), rng.uniform(0, 0.03) + 0.035 * ordem, rng.uniform(*((0.85, 1.0), (0.48, 0.66), (0.30, 0.42), (0.22, 0.32))[ordem]); d = sorteia(rng, [e for _, e in vivas], PONTA * alt * tam ** 0.5 * (0.45 + 0.55 * f))
                if livre_p[s] > b or d is None: self.limitadas.append((round(float(b), 2), 'sem lugar', ordem + 1)); continue
                ultimas.append(d); teto = I['ponta'] / PONTA
                vezes = cresce(d, PONTA * alt * tam ** 0.5 * (0.45 + 0.55 * f), teto, self.D.get('tamanho', 1.0)); longa = max(vezes, 1.0); gorda = longa ** 0.6      # ponta mais alta engrossa junto, senao vira espinho
                if vezes < teto - 0.01: self.limitadas.append((round(float(b), 2), (round(float(d[0]), 2), round(float(d[2]), 2)), round(float(vezes), 2)))
                w = 2 * math.pi * hz; z = 0.20; x = np.maximum(id_ - tarde, 0); mola = np.exp(-z * w * x) * np.sin(w * x) / math.exp(-z * math.pi / 2); fim = 1 - E.suave((x - 0.9) / 0.5)
                for j, e in enumerate('xyz'): c['p%s%d' % (e, s)][de] = d[j]
                c['pa%d' % s][de] = (PONTA * vezes * alt * tam ** 0.5 * (0.45 + 0.55 * f) * mola * fim)[de]; c['pt%d' % s][de] = tam * gorda; c['pv%d' % s][de] = (rng.uniform(0.25, 0.5) / longa ** 2 * rng.choice((-1, 1)) * np.sin(2 * math.pi * 2.4 * x) * np.exp(-1.8 * x))[de]
                livre_p[s] = b + tarde + 1.42; vivas.append((b + 0.60, d)); altas.append((livre_p[s], d[2]))
        solto = lambda x, s: x - np.convolve(np.pad(x, (int(s * self.fps), 0), mode='edge'), np.ones(int(s * self.fps) + 1) / (int(s * self.fps) + 1), 'valid')      # so o que muda: som parado nao infla a massa
        x = CL.TS.spring(solto(self.ch['baixo'], 0.9), dt, 1.5, 0.22); pico = np.percentile(np.abs(x), 98) or 1.0; c['grave'] = I['grave'] * np.tanh(x / max(pico, 1e-6)) * vivo
        ag = np.clip(self.ch['agudo'], 0, 1); c['pele'], c['treme'], c['soco'] = I['pele'] * ag * vivo, np.cumsum(0.8 + 7.0 * ag) * dt, self.pulso * vivo

    def pose(self, tipo, a, z):
        D, kk, LC = self.D, self.D['kk'], self.D['lente']; p, casa, reta = lambda *x: np.array(x, float), np.array(self.D['cam'], float), E.reta; reto = casa + (0, 9, 0); nu = D['nucleo']; frente = p(0, -0.75, 0)
        t0, t1 = D['titulo']; yy = D['papel']; alto = t0[2] - t1[2]; zz = (t0[2] + t1[2]) / 2; perto = 1.7
        tit = reta(0.5, p(t0[0] - 0.35, yy - perto, zz + 0.42), p(t1[0] - 1.20, yy - perto * 1.1, zz + 0.25), p(t0[0] + 0.45, yy, zz - 0.05), p(t1[0] - 0.65, yy, zz - 0.05), p(t0[0] + 0.45, yy, zz - 0.05), p(t1[0] - 0.65, yy, zz - 0.05), 40 * kk, rola=(0.05, 0.0), ritmo='SINE')
        fim, tempos = reta(1.2, casa, casa, reto, reto, frente, frente, LC), (z - a) / self.fps / self.u
        if tipo == 'titulo': return tit
        if tipo == 'passa': return E.trajeto([(E.cedo(tit[0]), 0, 0.40), (fim[0], 0.84, 1)], tempos)
        if tipo == 'chega': return E.trajeto([(self._bolhas(kk)[0], 0, 0.26), (fim[0], 0.90, 1)], tempos)
        if tipo == 'longe': return reta(1.2, casa + (0.5, 0.8, 0.4), casa + (0.1, 0.2, 0.1), reto + (-0.3, 0, 0), reto, frente, frente, LC, ritmo='SINE')
        if tipo == 'capa' and a <= self.QD: return reta(1.2, casa, casa + (0, 0.5, 0), reto, reto, frente, frente, LC, ritmo='SINE')
        if tipo == 'capa': return reta(1.2, casa + (0.1, 0.5, 0.05), casa, reto, reto, frente, frente, LC, ritmo='SINE')
        if tipo == 'letras': return reta(0.55, p(-1.25, -2.9, -0.85), p(-0.45, -2.7, -0.72), p(0.05, 0, 0.10), p(0.10, 0, 0.18), p(-0.2, -1.12, -0.4), p(0.1, -1.12, -0.35), 38 * kk, rola=(-0.05, 0.0), ritmo='SINE')      # rente as letras, com a brasa atras delas
        return self._bolhas(kk)

    def _bolhas(self, kk):
        nu = self.D['nucleo']; p = lambda *x: np.array(x, float)
        return E.reta(0.45, nu + p(0.85, -2.35, 0.75), nu + p(0.25, -2.15, 0.45), nu + p(0.10, 0, 0.18), nu + p(0, 0, 0.06), nu + p(0.10, -0.50, 0.18), nu + p(0, -0.52, 0.06), 62 * kk, rola=(0.04, 0.0), ritmo='SINE')

    def estados(self):
        """Seis quadros que contam o filme (preview_stills)."""
        meio = lambda *tipos: next(((a + z) // 2 for t, a, z, _ in self.planos if t in tipos and a > self.QD), None); no = lambda b: self.quadro(self.td + b * self.u)
        a, z = self.planos[0][1:3]
        return {'1_calma': int(a + 0.16 * (z - a)), '2_kick': next((x + 8 for t, x, _, _ in self.planos if t == 'chega'), int(a + 0.62 * (z - a))), '3_caixa': no(-1.5), '4_hat': no(0.25), '5_baixo': meio('letras') or no(8), '6_drop': meio('bolhas') or self.NF - 60}

    def resumo(self):
        return 'drop em %.2f s; %d gotas; planos %s' % (self.td, len(self.caixas), ' '.join('%s@%.2f' % (p[0], (p[1] - 1) / self.fps) for p in self.planos))
