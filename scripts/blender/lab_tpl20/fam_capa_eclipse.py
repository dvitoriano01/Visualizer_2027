# ECLIPSE: o eclipse ACONTECE, no tempo da musica. Na subida o astro cobre o sol e a cena escurece de verdade; a totalidade cai no drop: um traco de luz desenha
# o triangulo no ar e crava a ponta no chao; dali cada bumbo solta uma onda que acende a lava, e as letras do titulo sobem da brasa e esfriam em metal.
# EXPERIMENT no motor, 2026-12-24 (Zentraw E114/E124/E125).
# AQUI SO FICA O QUE E DO ECLIPSE: o astro, o sol, a lava, o triangulo, as pedras e onde cada camera olha. O resto e do motor (tpl_core, core_lua, capa_lib,
# capa_cortes) e das pecas comuns das capas (capa_pecas).
# ORIGEM: filme aprovado (labs/artstudio-spike/scripts/ponte/eclipse_filme.py, 20/12: "Eclipse OK"). Mesmas formas, cores e luzes, com as medidas divididas pela
#   escala da planta: 1 unidade = 1/4 do lado menor da capa quando a escala e 1. Mudou, por regra do dono de 23 e 24/12: cortes a cada 16 tempos, rosto de frente e
#   cada batida com a forca da musica.
import math, random
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector, noise
import capa_cortes as CC, capa_pecas as E, core_lua as L, tpl_core as K, tpl_params as C

# plantas de labs/artstudio-spike/src/capa/templates/eclipse.ts, em lados menores: centro do triangulo e escala. E A UNICA coisa que o formato muda (dono, 23/12, E122)
PLANTAS = {'9x16': dict(centro=(0.5, 0.72), esc=1.12, lente=1.0, tele=1.6), '16x9': dict(centro=(8 / 9, 0.45), esc=1.0, lente=0.7, tele=0.7)}
DIST = 6.25                                    # da camera principal ao plano do triangulo
Y_ART, Y_ASTRO = 0.31, 2.95                    # profundidade do artista e do astro
INC, DESCE = math.radians(14), 1.38            # o triangulo quase de frente; quanto a ponta desce do centro
TUBOS = ((1.62, 1.00, 0.018, 8.0), (1.50, 0.92, 0.005, 3.5), (1.75, 1.08, 0.005, 3.5))      # meia largura, tamanho, grossura, luz: o principal e as duas linhas finas
FICHA = 4                                      # tempos do drop ate a ficha acender
CANAIS = ('kick', 'caixa', 'baixo', 'drop', 'secao', 'aceso', 'drop_t', 'golpe_t', 'bate_t', 'onda_t', 'onda_f', 'vela', 'fora', 'solar', 'traco', 'titulo_b', 'ficha_t', 'corre', 'sobe', 'empurra', 'na_capa', 'pre')
# a tabela do designer: que sinal move o que, com dose e teto. Tres elementos reagem: a onda na lava (bumbo), o triangulo (caixa), a nevoa e a brasa do chao (baixo)
DOSE = {
    'onda': {'sinal': 'onda_f', 'familia': 'batida', 'dose': 19.0, 'teto': 26.0},
    'triangulo': {'sinal': 'caixa', 'familia': 'caixa', 'dose': 0.85, 'teto': 1.7},
    'nevoa': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.22, 'teto': 0.45},
    'brasa': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 1.4, 'teto': 2.8},
}
suave = E.suave
reage = lambda nome: E.reage(DOSE, nome)
viva = lambda c, b=0.0: E.mistura(tuple(x / max(c) for x in c), (1, 1, 1), b)
fase = lambda antes, depois, piso=0.0: '(1-aceso)*(%s)+aceso*(%s)-%r' % (antes, depois, piso)      # piso 0.08 nas luzes: tira o minimo que K.luz deixa aceso
CENA = fase('0.34+0.16*solar', '0.80+0.20*kick*r_batida+0.45*drop*r_drop', 0.08)
ASTRO = fase('0.22+0.55*solar', '0.68+0.5*drop*r_drop', 0.08)
FRIO = fase('0.30+0.35*solar', '0.62+0.3*drop*r_drop', 0.08)


# ================================================================ formas ================================================================
def rocha(semente, sub):
    """Pedra lascada: esfera cortada por planos, com ruido."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); s, r = Vector((semente * 7.3, semente * 2.1, 4)), random.Random(semente)
    planos = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(), r.uniform(0.45, 0.8)) for _ in range(10)]
    bm.verts.ensure_lookup_table(); v = []
    for x in bm.verts:
        p = x.co.copy()
        for e, d in planos:
            f = p.dot(e) - d
            if f > 0: p -= e * f * 0.92
        v.append(p * (1 + 0.12 * noise.noise(p * 2.2 + s) + 0.06 * noise.noise(p * 6 + s)))
    fs = [[x.index for x in f.verts] for f in bm.faces]; bm.free()
    return np.array(v), np.array(fs)


def astro(sub=7):
    """A lua escura: relevo de verdade, com crateras de fundo raso e borda erguida, para a silhueta contra o sol."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); S, F = np.array([x.co[:] for x in bm.verts]), [[x.index for x in f.verts] for f in bm.faces]; bm.free()
    rng = np.random.default_rng(3)
    alt = np.array([0.040 * noise.fractal(Vector(p) * 1.5, 0.75, 2.1, 9) + 0.012 * noise.noise(Vector(p) * 14) + 0.007 * noise.noise(Vector(p) * 34) for p in S.tolist()])
    for _ in range(260):
        c = rng.normal(size=3); c /= np.linalg.norm(c); r = 0.022 + 0.15 * rng.random() ** 4; d = np.linalg.norm(S - c, axis=1) / r
        alt += r * (np.where(d < 1, 0.20 * (d ** 2 - 1), 0) + 0.075 * np.exp(-((d - 1.0) / 0.17) ** 2))
    return S * (1 + alt)[:, None], F


def terreno(chao, tit, nx=600, ny=380):
    """O chao de lava, da frente da camera ate o horizonte; mais plano em volta de onde o titulo sai."""
    vs = []
    for j in range(ny):
        y = -6.2 + 28 * (j / (ny - 1)) ** 2.1; meia = 4.4 * (y + 6.9) / 6.25 + 1.4; liso = 1 - 0.75 * math.exp(-((y - tit) / 0.45) ** 2)
        for i in range(nx):
            x = -meia + 2 * meia * i / (nx - 1); p = Vector((x * 0.62, y * 0.62, 1.7))
            a = 0.15 * noise.fractal(p * 1.5, 0.85, 2.1, 9) + 0.10 * (1 - abs(noise.noise(p * 1.9)) * 2) ** 2
            vs.append((x, y, chao - 0.045 + a * (0.22 + 0.78 * min(1, math.hypot(x, y + 0.8) / 1.45)) * (1 + 0.11 * max(0, y)) * min(1, 0.45 + max(0, y + 2.9) * 0.22) * liso))
    j, i = np.mgrid[0:ny - 1, 0:nx - 1]; k = j * nx + i
    return vs, np.stack([k, k + 1, k + nx + 1, k + nx], -1).reshape(-1, 4)


def une(nome, letras, mat):
    """As letras viram uma malha so. Cada ponto guarda 'quando' (em tempos): as palavras sobem uma por batida, no maximo 4."""
    alto, fila = float(np.median([o.dimensions.z for o in letras])), []      # uma linha nova so quando o salto passa de meia letra: letra redonda e mais alta que letra reta
    for o in sorted(letras, key=lambda o: -o.location.z):
        if fila and fila[-1][0].location.z - o.location.z < 0.5 * alto: fila[-1].append(o)
        else: fila.append([o])
    linhas = [o for f in fila for o in sorted(f, key=lambda o: o.location.x)]; meia = lambda o: o.dimensions.x / 2
    vao = [b.location.x - a.location.x - meia(a) - meia(b) for a, b in zip(linhas, linhas[1:])]; comum = float(np.median([v for v in vao if v > 0] or [0]))
    palavra, q, bm, quando = 0, 0, bmesh.new(), []
    for i, o in enumerate(linhas):
        if i and (vao[i - 1] > 1.7 * comum or vao[i - 1] < -meia(o)): palavra, q = palavra + 1, 0
        o.data.transform(Matrix.Translation(o.location)); bm.from_mesh(o.data); quando += [min(palavra, 3) + 0.07 * (q % 6)] * len(o.data.vertices); q += 1
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(mat)
    for o in linhas: bpy.data.objects.remove(o)
    o = K.obj(nome, me, 'titulo'); E.atributo(o, 'quando', quando)
    return o


# ================================================================ a cena ================================================================
def monta(ctx):
    E.painel(CANAIS, ctx.nivel)
    PL, MAN = PLANTAS[ctx.formato], ctx.lanc['man']; W, H = MAN['largura'], MAN['altura']; L_, esc = W / min(W, H), PL['esc']; cx, cy = PL['centro']
    P = E.Palco(H / W, (cx / L_, (cy + 0.125 * esc) / L_), 0.25 * esc / L_, DIST)               # a origem e o horizonte, embaixo do centro do triangulo
    onde = lambda x, y, prof=0.0: P.ponto((cx + x * esc) / L_, (cy + y * esc) / L_, prof)        # x e y contados do centro do triangulo
    AC, FU, CO = (E.lin(MAN['luz'][k]) for k in ('acento', 'fundo', 'contra'))
    OURO, BRASA = E.mistura(viva(AC, 0.55), (1, 0.82, 0.55), 0.6), E.mistura(viva(AC, 0.12), (1, 0.62, 0.25), 0.5)
    peca = lambda nome, v, f, m, col='heroi', liso=True: K.obj(nome, K.malha(nome, np.asarray(v).tolist(), np.asarray(f).tolist(), m), col, suave=liso)
    valor = lambda nome, expr: lambda n, l, nt: E.canal(n, l, nt, nome, expr)

    # ---------------- o artista, na frente do astro: na capa ele fica identico a foto ----------------
    im = bpy.data.images.load(ctx.lanc['foto']); prop, b = im.size[0] / im.size[1], E.tinta(E.pixels(im)[..., 3], True); bpy.data.images.remove(im)
    hh = min(0.80 / (b['y1'] - b['y0']), 0.60 / (b['x1'] - b['x0']) / prop, 0.235 / b['cabeca'] / prop) * esc / L_
    corpo, chega = (b['y1'] - b['y0']) * hh, 0.33 * esc / L_; hh *= min(1.3, max(1.0, chega / corpo)); desce = max(0.0, chega - (b['y1'] - b['y0']) * hh)      # foto so da cabeca: cresce ate 30% e desce, para nascer do chao e nao flutuar
    ret = (cx / L_ - b['eixo'] * hh * prop, (cy - 0.185 * esc) / L_ + desce - b['y0'] * hh, hh * prop, hh)
    artista = E.busto(P, ctx.lanc['foto'], ret, b, 0.27, 0.0, Y_ART, (0.86, 0.99)); ganho = E.clareia(artista, ctx.lanc['foto'], b)
    nt = artista.data.materials[0].node_tree; bs = nt.nodes['Principled BSDF'].inputs
    K.driver(nt, 'nodes["Principled BSDF"].inputs[%d].default_value' % list(bs).index(bs['Emission Strength']), fase('0.012+0.02*solar', '0.10+0.05*drop*r_drop'))
    ROSTO = np.array(P.ponto(cx / L_, ret[1] + (b['y0'] + b['cabeca'] * prop * 0.62) * hh, Y_ART - 0.18))

    # ---------------- pedra com brasa nas rachaduras ----------------
    def pedra(nome, base, rug, escala, fenda=0.0, fino=0.03):
        """Rocha escura. Com fenda (escala das rachaduras) devolve tambem a saida que diz onde esta a brasa, para ligar a forca."""
        m, n, l, bs = E.material(nome, rug=rug); ob, c_ = E.no(n, 'TexCoord').outputs['Object'], lambda *a, **k: E.conta(n, l, *a, **k)
        r, cr, bp = E.mancha(n, l, ob, escala, 13, 0.62), E.no(n, 'ValToRGB'), E.no(n, 'Bump'); el = cr.color_ramp.elements
        el[0].position, el[1].position, el[0].color, el[1].color = 0.32, 0.70, (*[base * 0.35] * 3, 1), (*[base * 1.5] * 3, 1)
        bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1.0, 0.05
        for a, z in ((r, cr.inputs[0]), (cr.outputs[0], bs.inputs['Base Color']), (r, bp.inputs['Height']), (bp.outputs[0], bs.inputs['Normal'])): l.new(a, z)
        if not fenda: return m
        mis, nz, vo = E.no(n, 'Mix', data_type='RGBA', blend_type='LINEAR_LIGHT'), E.no(n, 'TexNoise'), E.no(n, 'TexVoronoi', feature='DISTANCE_TO_EDGE')
        nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, mis.inputs[0].default_value, vo.inputs['Scale'].default_value = fenda * 1.6, 8, 0.16, fenda
        for a, z in ((ob, nz.inputs['Vector']), (ob, mis.inputs[6]), (nz.outputs[1], mis.inputs[7]), (mis.outputs[2], vo.inputs['Vector'])): l.new(a, z)
        onde_ = c_('MULTIPLY', E.faixa(n, l, vo.outputs['Distance'], (0.0, fino), (1.0, 0.0), True), E.faixa(n, l, E.mancha(n, l, ob, fenda * 0.34, 4), (0.42, 0.64), (0.0, 1.0), True))
        cq = E.no(n, 'ValToRGB'); cq.color_ramp.elements[0].color, cq.color_ramp.elements[1].color = (*viva(AC), 1), (*viva(AC, 0.14), 1)      # o meio da fenda e mais claro que a borda
        l.new(c_('POWER', onde_, 2.0), cq.inputs[0]); l.new(cq.outputs[0], bs.inputs['Emission Color'])
        return m, n, l, bs, ob, onde_

    # ---------------- astro ----------------
    RA, CA = 1.06 * P.escala(Y_ASTRO), np.array(onde(0, -0.055, Y_ASTRO))
    m, n, l, bs, _, brasa = pedra('ASTRO', 0.20, 0.72, 3.4, 2.1, 0.030)
    l.new(E.conta(n, l, 'MULTIPLY', brasa, E.canal(n, l, m.node_tree, 'FORCA', fase('0.10+0.25*vela', '2.2+3.2*drop*r_drop'))), bs.inputs['Emission Strength'])
    v, f = astro(); lua = peca('ASTRO', v, f, m); lua.location, lua.scale, lua.rotation_euler = CA, (RA,) * 3, (0.3, 0.2, 0)
    K.driver(lua, 'rotation_euler', '0.05*corre', idx=2)

    # ---------------- chao: a onda de cada bumbo acende a lava a partir da ponta do triangulo ----------------
    TI = ctx.camada('titulo_material'); im = bpy.data.images.load(TI); al = E.pixels(im)[..., 3]; pe = (np.where((al > 0.5).any(1))[0][-1] + 1) / al.shape[1]; bpy.data.images.remove(im)
    CT = onde(0, 0); PONTA = CT - Vector((0, math.sin(INC), math.cos(INC))) * DESCE; CHAO = onde(0, 0.335).z
    Y_TIT = min(-1.0, DIST * ((CHAO + 0.05 - P.cam.z) / (P.ponto(0.5, pe).z - P.cam.z) - 1))      # a profundidade em que o pe do titulo, no lugar da capa, toca o chao
    m, n, l, bs, ob, brasa = pedra('CHAO', 0.045, 0.42, 2.9, 1.7, 0.055); nt, c_ = m.node_tree, lambda *a, **k: E.conta(n, l, *a, **k)
    sx = E.no(n, 'SeparateXYZ'); l.new(ob, sx.inputs[0]); quad = lambda x: c_('MULTIPLY', x, x)
    raio = c_('SQRT', c_('ADD', quad(c_('SUBTRACT', sx.outputs[0], PONTA.x)), quad(c_('SUBTRACT', sx.outputs[1], PONTA.y))))
    anel = c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', quad(c_('DIVIDE', c_('SUBTRACT', raio, E.canal(n, l, nt, 'ONDA', '7.6*onda_t')), 0.375)), -1.0)), E.canal(n, l, nt, 'FORCA', reage('onda') + '*exp(-onda_t/(0.20+0.22*onda_f))'))
    vela = c_('MULTIPLY', E.canal(n, l, nt, 'VELA', fase('0.10+0.35*vela', '2.2+%s+2.6*drop*r_drop' % reage('brasa'))), c_('ADD', c_('MULTIPLY', c_('EXPONENT', c_('DIVIDE', raio, -1.7)), 1.6), 0.25))
    apaga = E.faixa(n, l, sx.outputs[1], (Y_TIT + 0.3, Y_TIT + 1.9), (0.05, 1.0), True)          # perto da camera o chao apaga, para o titulo e a ficha se lerem
    l.new(c_('MULTIPLY', c_('MULTIPLY', brasa, c_('ADD', vela, anel)), apaga), bs.inputs['Emission Strength'])
    peca('CHAO', *terreno(CHAO, Y_TIT), m, 'chao')

    # ---------------- triangulo: um traco de luz que se desenha e crava no chao no drop ----------------
    eixo = Vector((0, math.sin(INC), math.cos(INC)))
    for k, (a, v, raio, forca) in enumerate(TUBOS):
        alto, ponta = CT + eixo * 1.2 * v, CT - eixo * DESCE * v; liga = '1' if not k else '0 if drop_t<%r else (1 if drop_t>%r else (sin(80*drop_t+%d)>-0.1))' % (0.1 * k, 0.1 * k + 0.3, k)
        m = E.acesa('TUBO_%d' % k, [(viva(AC, 0.08 if k else 0.24), valor('LUZ', '%r*(%s)*(1+aceso*(%s+1.4*drop*r_drop))' % (forca, liga, reage('triangulo'))))])
        for s, lado in ((-1, 'E'), (1, 'D')):
            cu = bpy.data.curves.new('TRIANGULO_%d_%s' % (k, lado), 'CURVE'); cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', raio, 6, True
            pts = [alto, alto + Vector((s * a, 0, 0)), ponta]; sp = cu.splines.new('POLY'); sp.points.add(2)
            for pt, x in zip(sp.points, pts): pt.co = (*x, 1)
            cu.materials.append(m); cu.bevel_factor_mapping_end = 'SPLINE'; K.obj(cu.name, cu, 'triangulo')
            K.driver(cu, 'bevel_factor_end', 'max(0.0001,%s)' % ('traco' if not k else '1.0*(drop_t>%r)' % (0.1 * k)))
            if k: continue
            # a cabeca do traco e uma luz de verdade: passa pelo rosto enquanto desce. Depois, o tubo ilumina o artista e o chao
            f = (pts[1] - pts[0]).length / ((pts[1] - pts[0]).length + (pts[2] - pts[1]).length); p1, p2 = 'min(1,traco/%.4f)' % f, 'max(0,(traco-%.4f)/%.4f)' % (f, 1 - f)
            o = K.luz('CABECA_' + lado, 'POINT', tuple(alto), None, viva(AC, 0.35), '(1-aceso)*(traco>0.001)-0.08', 56, (0.045, 0))
            for i, e in enumerate(('%.4f*(%s-%s)' % (s * a, p1, p2), '%.4f+%.4f*%s' % (alto.y, ponta.y - alto.y, p2), '%.4f+%.4f*%s' % (alto.z, ponta.z - alto.z, p2))): K.driver(o, 'location', e, idx=i)
            for i, (u, w) in enumerate(((0.28, 16), (0.72, 12))): K.luz('LUZ_TUBO_%s%d' % (lado, i), 'POINT', tuple(pts[1].lerp(ponta, u) + Vector((0, -0.05, 0))), None, viva(AC, 0.22), 'aceso*(0.95+0.5*%s+1.2*drop*r_drop)-0.08' % reage('triangulo'), w, (0.14, 0))
    K.luz('IMPACTO', 'POINT', tuple(PONTA + Vector((0, -0.11, 0.14))), None, viva(AC, 0.30), 'aceso*(0.05+drop*drop*r_drop+0.14*kick*r_batida)-0.08', 160, (0.09, 0))

    # ---------------- o sol e a coroa: sempre atras do astro para a camera que esta no ar, escorregando ate a totalidade ----------------
    def plano_do_ceu(n, l):
        ln, a = E.no(n, 'VectorMath', operation='LENGTH'), E.no(n, 'Attribute', attribute_name='plano').outputs['Vector']; l.new(a, ln.inputs[0])
        return a, ln.outputs['Value']

    def disco(n, l, nt):
        c_, (_, r) = lambda *a, **k: E.conta(n, l, *a, **k), plano_do_ceu(n, l)
        luz = c_('ADD', E.faixa(n, l, r, (0.95, 0.99), (1.0, 0.0), True), c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', c_('MAXIMUM', c_('SUBTRACT', r, 0.95), 0.0), -5.0)), 0.06))
        return c_('MULTIPLY', luz, E.canal(n, l, nt, 'SOL', '(1-aceso)*(9+30*max(0,4*traco-3))'))

    def fora(n, l): return E.conta(n, l, 'MAXIMUM', E.conta(n, l, 'SUBTRACT', plano_do_ceu(n, l)[1], 1.0), 0.0)

    def coroa(n, l, nt):
        c_, (a, r), sx, cb, ru = lambda *a, **k: E.conta(n, l, *a, **k), plano_do_ceu(n, l), E.no(n, 'SeparateXYZ'), E.no(n, 'CombineXYZ'), E.no(n, 'TexNoise', noise_dimensions='4D'); l.new(a, sx.inputs[0])
        an, f = c_('ARCTAN2', sx.outputs[1], sx.outputs[0]), fora(n, l)
        for i, x in enumerate((c_('MULTIPLY', c_('COSINE', an), 3.4), c_('MULTIPLY', c_('SINE', an), 3.4), c_('MULTIPLY', r, 0.35))): l.new(x, cb.inputs[i])
        ru.inputs['Scale'].default_value, ru.inputs['Detail'].default_value, ru.inputs['Roughness'].default_value = 1.6, 7, 0.62
        l.new(cb.outputs[0], ru.inputs['Vector']); l.new(E.canal(n, l, nt, 'RAIOS', '0.15*corre'), ru.inputs['W'])
        raios = c_('POWER', c_('MAXIMUM', c_('MULTIPLY', c_('SUBTRACT', ru.outputs[0], 0.28), 2.0), 0.0), 2.2)
        soma = c_('ADD', c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', f, -16.0)), 2.6), c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', f, -2.4)), raios))
        return c_('MULTIPLY', c_('MULTIPLY', soma, c_('SUBTRACT', 1.0, c_('DIVIDE', r, 3.9), prende=True)), E.canal(n, l, nt, 'COROA', fase('0.10+0.5*vela*(1-min(1,fora/0.76))', '0.95+0.35*secao+2.0*drop*r_drop')))

    def cor_coroa(n, l, nt):
        cc = E.no(n, 'ValToRGB'); el = cc.color_ramp.elements; el[0].color, el[1].color, el[1].position = (*BRASA, 1), (*viva(AC, 0.06), 1), 0.55
        l.new(E.conta(n, l, 'MULTIPLY', fora(n, l), 0.7), cc.inputs[0])
        return cc.outputs[0]
    sol = peca('SOL', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], E.acesa('SOL', [(BRASA, disco), (cor_coroa, coroa)], soma=True), liso=False)
    E.atributo(sol, 'plano', [(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)])
    sol.visible_shadow = sol.visible_diffuse = sol.visible_glossy = sol.visible_volume_scatter = False
    g = E.Geo('ATRAS_DO_ASTRO'); c_ = g.conta; info = g.n.new('GeometryNodeObjectInfo'); g.l.new(g.n.new('GeometryNodeInputActiveCamera').outputs[0], info.inputs['Object'])

    def vet(op, a, z, saida='Vector'):
        x = E.no(g.n, 'VectorMath', operation=op)
        for i, v in enumerate((a, z)):
            if isinstance(v, tuple): x.inputs[i].default_value = v
            elif v is not None: g.l.new(v, x.inputs[i])
        return x.outputs[saida]
    olho = info.outputs['Location']; d = vet('SUBTRACT', tuple(CA), olho); longe = vet('LENGTH', d, None, 'Value')
    tam = c_('MULTIPLY', c_('MULTIPLY', longe, c_('TANGENT', c_('ARCSINE', c_('MINIMUM', c_('DIVIDE', RA, longe), 0.95)))), 2.3)      # o mesmo tamanho do astro, visto da camera, 2,3 vezes mais longe
    dire = vet('NORMALIZE', vet('CROSS_PRODUCT', d, (0.0, 0.0, 1.0)), None); cima = vet('NORMALIZE', vet('CROSS_PRODUCT', dire, d), None)
    lugar, sai = E.no(g.n, 'SeparateXYZ'), g.valor('FORA', 'fora'); g.l.new(g.campo('plano', 'FLOAT_VECTOR'), lugar.inputs[0])
    px, py = (c_('MULTIPLY', c_('ADD', lugar.outputs[i], c_('MULTIPLY', sai, k)), tam) for i, k in ((0, 0.78), (1, 0.62)))
    g.move(sol, posicao=g.soma(g.soma(olho, g.vezes(d, c_('MULTIPLY', 2.3, 1.0))), g.soma(g.vezes(dire, px), g.vezes(cima, py))))

    # ---------------- pedras soltas: uma malha so. O drop empurra; elas giram sempre para o mesmo lado ----------------
    moldes, rnd, V, F, at = [rocha(i + 1, 4 if i < 2 else 3) for i in range(6)], random.Random(3), [], [], {k: [] for k in ('centro', 'longe', 'eixo', 'vel', 'fase')}
    while len(V) < 90:
        a, r, y = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.37, 0.66), rnd.uniform(1.15, 3.75); px, py = r * math.cos(a) * 1.05, r * math.sin(a) * 0.80 - 0.03; p = np.array(onde(px, py, y))
        if py > 0.25 or np.linalg.norm(p - (-1.43, 0.62, 1.88)) < 1.17: continue
        s = (0.012 + 0.085 * rnd.random() ** 3) * 1.25; v, f = moldes[len(V) % 6]; F.append(f + sum(len(x) for x in V)); V.append(p + v * s * (1, rnd.uniform(0.6, 1), rnd.uniform(0.5, 1)))
        e = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        for k, x in (('centro', p), ('longe', (p[0], 0, p[2] - CA[2])), ('eixo', e[:]), ('vel', rnd.uniform(0.15, 0.55)), ('fase', rnd.uniform(0, 6.28))): at[k] += [tuple(x) if k in ('centro', 'longe', 'eixo') else x] * len(v)
    pedras = K.obj('PEDRAS', K.malha('PEDRAS', np.concatenate(V).tolist(), [x for f in F for x in f.tolist()], pedra('PEDRA', 0.12, 0.78, 3.0)), 'heroi', suave=True)
    for k, x in at.items(): E.atributo(pedras, k, x)
    g = E.Geo('PEDRAS'); c_ = g.conta; ce, tempo = g.campo('centro', 'FLOAT_VECTOR'), g.valor('CORRE', 'corre')
    gira = E.no(g.n, 'VectorRotate'); g.l.new(g.n.new('GeometryNodeInputPosition').outputs[0], gira.inputs['Vector']); g.l.new(ce, gira.inputs['Center']); g.l.new(g.campo('eixo', 'FLOAT_VECTOR'), gira.inputs['Axis'])
    g.l.new(c_('MULTIPLY', tempo, g.campo('vel')), gira.inputs['Angle']); boia = c_('MULTIPLY', c_('SINE', c_('ADD', c_('MULTIPLY', tempo, 0.2), g.campo('fase'))), 0.035)
    g.move(pedras, posicao=g.soma(gira.outputs[0], g.soma(g.vezes(g.campo('longe', 'FLOAT_VECTOR'), g.valor('EMPURRA', 'empurra-1')), g.vezes((0.6, 0.0, 1.0), boia))))

    # ---------------- titulo: as letras sobem da brasa incandescentes e esfriam em metal ----------------
    m, n, l, bs = E.material('METAL', E.mistura(E.lin('#f6e6c4'), OURO, 0.25), 0.24); bs.inputs['Metallic'].default_value = 1.0; bp, nt = E.no(n, 'Bump'), m.node_tree
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.25, 0.004; l.new(E.mancha(n, l, E.no(n, 'TexCoord').outputs['Object'], 28, 6), bp.inputs['Height']); l.new(bp.outputs[0], bs.inputs['Normal'])
    bs.inputs['Emission Color'].default_value = (*E.mistura(viva(AC, 0.10), E.lin('#ffdca6'), 0.82), 1)
    idade = E.conta(n, l, 'MAXIMUM', E.conta(n, l, 'SUBTRACT', E.canal(n, l, nt, 'SUBIU', 'titulo_b'), E.no(n, 'Attribute', attribute_name='quando').outputs['Fac']), 0.0)
    l.new(E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'ADD', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'EXPONENT', E.conta(n, l, 'DIVIDE', idade, -0.87)), 7.0), 0.80), E.canal(n, l, nt, 'LUME', '1 if titulo_b>-0.3 else 0.03')), bs.inputs['Emission Strength'])
    tit = une('TITULO', [o for o, _, _ in E.solido(P, TI, 'X', Y_TIT, m, 0.076, 0.004)], m); alto = max(v.co.z for v in tit.data.vertices) - CHAO
    g = E.Geo('SOBE'); c_ = g.conta; idade = c_('SUBTRACT', g.valor('SUBIU', 'titulo_b'), g.campo('quando')); falta = c_('POWER', c_('SUBTRACT', 1.0, c_('DIVIDE', c_('ADD', idade, 0.2), 0.7, prende=True)), 3.0)
    d = c_('MAXIMUM', c_('SUBTRACT', idade, 0.41), 0.0); treme = c_('MULTIPLY', c_('MULTIPLY', c_('EXPONENT', c_('DIVIDE', d, -0.25)), c_('SINE', c_('MULTIPLY', d, 14.5))), 0.027)
    g.move(tit, desloca=g.vezes((0.0, 0.0, 1.0), c_('SUBTRACT', treme, c_('MULTIPLY', c_('MULTIPLY', falta, g.valor('PRE', '1-pre')), alto + 0.35))))

    # ---------------- ficha da capa: acende por partes ----------------
    kit = ctx.lanc; ids = [c['id'] for c in MAN['camadas']]
    for nome, quais, prof, forca, atraso in (('NOME', ['artista'], -1.16, 3.2, 0.0), ('SELO', ['selo'], -1.96, 3.4, 0.18), ('CODIGO', ['codigo', 'barras'], -1.96, 3.4, 0.26), ('FASES', ['fases', 'fases_fio'], -3.6, 3.0, 0.34), ('DADOS', [i for i in ids if i.startswith('dado_')], -3.85, 3.2, 0.75)):
        d = '(ficha_t-%r)' % atraso; pisca = '(0 if %s<0 else (0.8*(sin(75*%s)>-0.2) if %s<0.3 else 1))' % (d, d, d)
        o = E.vidro(P, nome, quais, kit, prof, forca, '0.25*kick*r_batida', 'na_capa*' + ('(%s>0)' % d if nome == 'FASES' else pisca))
        if nome == 'FASES' and o:                                  # as fases acendem da esquerda para a direita, como o eclipse que acabou de passar
            nt = o.data.materials[0].node_tree; n, l = nt.nodes, nt.links; sx = E.no(n, 'SeparateXYZ'); l.new(E.no(n, 'TexCoord').outputs['UV'], sx.inputs[0])
            ver = n['VER'].outputs[0]; conta = ver.links[0].to_node; l.new(E.conta(n, l, 'MULTIPLY', ver, E.conta(n, l, 'LESS_THAN', sx.outputs[0], E.canal(n, l, nt, 'ATE', '1.01*min(1,max(0,%s/0.8))' % d))), conta.inputs[1])

    # ---------------- luz, nevoa, brasa no ar e ceu ----------------
    a_ = lambda *x: np.array(x, float) / 1.12
    for nome, cor, w, pos, alvo, tam, f in (('CHAVE', viva(AC, 0.62), 64, a_(1.5, -4.2, 2.9), ROSTO, (1.2, 1.2), CENA), ('FRIA', viva(CO, 0.10), 88, a_(-3.2, 1.2, 1.1), ROSTO + (0, 0.2, 0), (0.55, 2.3), FRIO), ('QUENTE', viva(AC, 0.05), 104, a_(2.9, 1.3, 0.5), ROSTO + (0, 0.2, 0), (0.55, 2.1), CENA),
                                           ('ASTRO_LADO', viva(AC, 0.40), 335, CA + a_(4.6, -1.6, 3.4), CA, (1.4, 1.4), ASTRO), ('ASTRO_FRIO', viva(CO), 104, CA + a_(-4.6, -1.4, -0.4), CA, (0.9, 3.1), ASTRO), ('CHAO_FRIO', viva(CO, 0.15), 28, a_(4.6, 0.5, 1.4), (0, 0.7, CHAO), (0.9, 1.8), FRIO)):
        o = K.luz(nome, 'AREA', tuple(pos), tuple(alvo), cor, f, w, tam); o.visible_glossy = nome != 'CHAVE'
        if nome == 'QUENTE': o.light_linking.receiver_collection = K.colecao('heroi')      # no deitado ela manchava o chao de vermelho
    aceso = 'aceso*min(1,max(0,1.6*titulo_b+0.4))'
    o = K.luz('CHAVE_TITULO', 'AREA', (-0.55, Y_TIT - 2.1, 0.8), (0, Y_TIT, CHAO + 0.1), (1.0, 0.90, 0.74), aceso + '+0.10*pre-0.08', 260, (3.0, 0.45)); o.light_linking.receiver_collection = K.colecao('titulo')      # so as letras: nao clareia o chao
    K.luz('BRASA_TITULO', 'AREA', (0, Y_TIT - 0.4, CHAO + 0.03), (0, Y_TIT + 0.1, CHAO + 0.2), viva(AC, 0.10), aceso + '*(0.8+%s)+1.6*pre-0.08' % reage('nevoa'), 5, (2.9, 0.11))
    o = K.luz('LUZ_DO_SOL', 'SPOT', tuple(CA + a_(0, 5.2, 0.9)), (-0.4, -2.7, -0.7), OURO, fase('solar', '0.20+0.10*secao+0.5*drop*r_drop', 0.08), 2070); o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(74), 0.7, 0.2      # na totalidade, o que sobra e a coroa
    for i, k in ((0, 2.32), (2, 1.96)): K.driver(o, 'location', '%.4f*fora' % k, piso=o.location[i], idx=i)
    for x in K.colecao('luzes').objects: x.visible_camera = False; x.visible_volume_scatter = x == o      # so o sol acende a nevoa
    C.P['fog_ruido'] = False
    K.neblina('NEVOA', (0, 1.05, 2.7), (15, 15.7, 9), (1, 0.80, 0.72), 0.0055, '0*kick', 0.0, 0.5)
    for nome, cor, x, alt, pos, f in (('BRUMA_PE', viva(AC, 0.10), 4.1, 1.15, (0, -0.14, CHAO + 0.2), fase('0.01', '0.24+%s+0.6*drop*r_drop' % reage('nevoa'))), ('BRUMA_FUNDO', viva(AC, 0.06), 15, 2.3, (0, 5.0, CHAO + 0.55), fase('0.04+0.10*solar', '0.18+0.5*%s+0.35*drop*r_drop' % reage('nevoa'))),
                                     ('BRUMA_ESQ', E.mistura(viva(CO, 0.35), viva(AC, 0.2), 0.45), 4.5, 2.0, (-2.7, 1.8, CHAO + 0.8), fase('0.015+0.02*solar', '0.05+0.07*drop*r_drop')), ('BRUMA_DIR', viva(AC, 0.12), 4.5, 2.0, (2.8, 2.1, CHAO + 0.8), fase('0.015+0.03*solar', '0.07+0.07*drop*r_drop'))):
        E.nuvem(nome, cor, x, alt, pos, f, 'corre')
    # fagulhas que sobem do chao e recomecam embaixo: nenhuma passa entre a camera e o rosto
    rng = np.random.default_rng(4); N, ALT = 1900, 4.4; ce = np.column_stack([rng.uniform(-3.9, 3.9, N), rng.uniform(-5.0, 4.5, N), rng.uniform(0, ALT, N)]); frente = (np.abs(ce[:, 0]) < 0.85) & (ce[:, 1] < 0.55); ce[frente, 1] = 0.55 + (ce[frente, 1] + 5.0) / 5.55 * 3.9
    tet = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) * 0.6; r = (0.0014 + 0.0037 * rng.random(N) ** 4)[:, None, None]; quatro = lambda x: np.repeat(x, 4, 0)
    m = E.acesa('FAGULHAS', [(viva(AC, 0.18), lambda n, l, nt: E.conta(n, l, 'MULTIPLY', E.no(n, 'Attribute', attribute_name='brilho').outputs['Fac'], E.canal(n, l, nt, 'FORCA', fase('0.12', '0.95+0.9*drop*r_drop'))))])
    o = peca('FAGULHAS', (ce[:, None] + tet[None] * r).reshape(-1, 3), (np.arange(N)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)])[None]).reshape(-1, 3), m, 'poeira', False); o.location.z, o.visible_shadow = CHAO, False
    for k, x in (('alto', ce[:, 2]), ('vel', rng.choice((0.7, 1.0, 1.4), N)), ('fase', rng.uniform(0, 6.28, N)), ('brilho', rng.choice((9.0, 6.0, 2.0), N))): E.atributo(o, k, quatro(x))
    g = E.Geo('FAGULHAS'); c_ = g.conta; z = g.campo('alto'); novo = c_('WRAP', c_('ADD', z, c_('MULTIPLY', g.valor('SOBE', 'sobe'), g.campo('vel'))), ALT, 0.0)
    g.move(o, desloca=g.soma(g.vezes((0.0, 0.0, 1.0), c_('SUBTRACT', novo, z)), g.vezes((0.09, 0.0, 0.0), c_('SINE', c_('ADD', c_('MULTIPLY', novo, 2.0), g.campo('fase'))))))
    w = L.ceu_estrelado(dict(alt=viva(CO, 0.4), nevoa=[x * 0.16 for x in E.mistura(viva(AC), viva(CO), 0.25)], fundo=[x * 0.12 for x in FU]))      # o ceu do motor; as estrelas aparecem quando o sol some
    K.driver(w.node_tree, 'nodes["Background"].inputs[1].default_value', fase('0.10+0.5*vela*(1-solar)', '1.0'))

    # ---------------- a musica ----------------
    F_ = Filme(ctx, dict(cam=tuple(P.cam), d=P.d, lente=P.lente, kk=PL['lente'], tele=PL['tele'], rosto=ROSTO, ca=CA, ra=RA, chao=CHAO, ponta=np.array(PONTA), letras=np.array((max(v.co.x for v in tit.data.vertices), Y_TIT, CHAO + alto / 2))))
    F_.cameras()
    E.grava(F_.C)
    for o in (pedras, tit, sol): o.cycles.use_deform_motion = False      # o sol pula a cada corte: com borrao, saia esticado
    sc = bpy.context.scene; sc.view_settings.look, sc.view_settings.exposure = 'AgX - High Contrast', 0.30
    print('[eclipse] rosto da foto: ganho %.2f; altura do artista %.2f do necessario, desce %.3f; titulo a %.2f de profundidade' % (ganho, corpo / chega, desce, Y_TIT), flush=True)
    return F_


# ================================================================ a musica: a historia do eclipse e onde cada camera olha ================================================================
class Filme(E.Filme):
    CANAIS, DE_FRENTE = CANAIS, ('longe', 'chao', 'lua', 'capa', 'lava', 'rosto')

    def __init__(self, ctx, D):
        super().__init__(ctx, D)
        self.FACE, self.u, self.em = tuple(D['rosto']), CC.tempo(self.m), CC.contagem(self.m, self.td)
        self.ACORDA = next((x for x in self.m['tempos1'] if 0.25 <= x <= self.td - 6 * self.u), 0.25 * self.td)
        bate = lambda x: next((b for b in self.m['batidas'] if b >= x - 0.02), x)
        self.TITULO, self.FECHA = bate(self.td + 0.9 * self.u), bate(self.td + FICHA * self.u)      # o bumbo do drop e do triangulo; as palavras sobem nos seguintes
        self._planos(CC.plano(self.m, abre=(CC.MACRO, self.ACORDA)))
        self._historia()

    def _planos(self, cs):
        """A politica diz quando e qual camera; aqui se diz o que ela ve."""
        X, B = CC.MACRO, CC.BAIXA; pos = self.partes(cs); fora = self.antes_do_drop(cs, {CC.PRINCIPAL: 'longe', B: 'chao', X: 'lua'})
        fora += [({CC.PRINCIPAL: 'capa', B: 'lava', X: 'rosto'}[c], self.quadro(x), c) for x, c, _ in pos]
        self.fecha(fora)

    def _historia(self):
        t, on, td, u = self.t, self.depois, self.td, self.u; c = self.C = self.comuns(); solta = np.maximum(t - td, 0)
        # a onda na lava: sai da ponta do triangulo em toda batida, do drop em diante, com a forca que a musica deu
        c['onda_t'], c['onda_f'] = self.desde([td] + [b for b in self.m['batidas'] if b > td + 0.3 * u]), on * self.forca_agora() * c['secao']; c['onda_f'][(on > 0) & (t < td + 0.3 * u)] = 1.0
        c['vela'], c['fora'] = suave(t / td), np.where(on > 0, 0.0, 0.80 * np.clip(1 - t / td, 0, 1) ** 0.85)      # distancia entre o sol e o astro, em raios
        c['solar'] = np.clip((c['fora'] - 0.04) / 0.76, 0, 1) ** 0.6
        c['traco'] = np.clip((t - (td - u)) / u, 0, 1) ** 1.5; c['traco'][self.QD - 1:] = 1.0
        c['titulo_b'], c['ficha_t'] = np.clip((t - self.TITULO) / u, -9, 99), np.clip(t - self.FECHA, -9, 99)
        # relogios que so avancam: a batida da impulso, nunca puxa para tras (dono, 23/12)
        c['corre'], c['sobe'] = np.cumsum(1 + 1.4 * c['kick']) / self.fps, np.cumsum(0.10 + on * (0.20 + 1.1 * np.exp(-solta / 0.7) + 0.15 * c['kick'])) / self.fps
        c['empurra'] = 0.86 + 0.14 * np.where(on > 0, 1 - 0.8 * np.exp(-solta / 0.35), 0.2 * t / td) + 0.05 * (1 - np.exp(-solta / 20))      # o drop empurra as pedras
        # o titulo esta de pe, frio, no 1o plano; afunda na brasa quando a camera o deixa, e volta incandescente depois do drop
        tipo, a, z, _ = self.planos[0]; ini, fim = (z - 1.8 * u * self.fps, z) if tipo == 'titulo' else (a + 0.46 * (z - a), a + 0.72 * (z - a))
        c['pre'] = 1 - suave((np.arange(self.NF) + 1 - ini) / (fim - ini))
        c['na_capa'] = np.zeros(self.NF)
        for tipo, a, z, _ in self.planos:
            if tipo == 'capa': c['na_capa'][a - 1:z] = 1.0           # nos planos fechados a ficha sairia cortada

    def pose(self, tipo, a, z):
        D, kk, LC = self.D, self.D['kk'], self.D['lente']; p, casa, face, ca, reta, li = lambda *x: np.array(x, float), np.array(self.D['cam'], float), np.array(self.FACE, float), np.array(self.D['ca'], float), E.reta, self.linha
        reto = casa + (0, 9, 0)                                    # a principal olha reto, como na capa
        q = ca + D['ra'] * p(0.55, -0.35, 0.62); sol = reta(2.0, p(-1.56, 0.67, 1.83), p(-1.30, 0.52, 2.03), q + (-0.13, 0, 0.04), q + (0.09, 0, 0.13), q, q, 46 * kk, rola=(0.12, 0.03))
        w, y, h = D['letras']; tl = D['tele']; tit = reta(2.8, p(-0.72 * w, y - 1.15, h - 0.03), p(0.34 * w, y - 1.35, h + 0.05), p(-0.50 * w, y, h + 0.20), p(0.46 * w, y, h + 0.24), p(-0.50 * w, y, h), p(0.46 * w, y, h), 38 * tl, rola=(0.03, 0), ritmo='SINE')      # rente as letras, com o eclipse atras
        fim, tempos = reta(6.0, casa, casa, reto, reto, face, face, LC), (z - a) / self.fps / self.u
        if tipo == 'titulo': return tit
        if tipo == 'passa': return E.trajeto([(E.cedo(tit[0]), 0, 0.42), (fim[0], 0.96, 1)], tempos)
        if tipo == 'chega': return E.trajeto([(sol[0], 0, 0.26), (fim[0], 0.90, 1)], tempos)      # da beirada do sol ate o quadro da capa
        if tipo == 'longe': return reta(3.2, casa + (0.42, 0.5, 0.34), casa + (0.10, 0.1, 0.08), reto + (-0.3, 0, 0.5), reto + (-0.05, 0, 0.1), face, face, LC, rola=(-0.03, 0), ritmo='SINE')
        if tipo == 'chao': return reta(2.4, li(-4.7, 0.36, -0.34), li(-4.1, 0.16, -0.34), p(0.05, 0, 0.36), p(0, 0, 0.52), p(0.4, -2.7, D['chao']), face, 40 * kk, rola=(-0.05, 0))
        if tipo == 'lua': return reta(2.8, li(-5.6, 0.42, -0.30), li(-5.35, 0.22, -0.24), ca + (0.05, 0, 0.08), ca, ca, ca, 100 * kk, rola=(0.04, 0))
        if tipo == 'capa' and a <= self.QD: return reta(6.0, casa, casa + (0.04, 0.14, 0.01), reto, reto + (0, 0, 0.02), face, p(0, -1.7, 0), LC, ritmo='SINE')
        if tipo == 'capa': return reta(7.0, casa + (0.08, -0.12, 0.06), casa, reto + (0, 0, -0.05), reto, p(0, -1.7, 0), p(0, -1.7, 0), LC, rola=(0.02, 0), ritmo='SINE')
        if tipo == 'lava': return reta(2.6, li(-3.0, 0.24, -0.22), li(-2.55, -0.12, -0.19), p(0, 0.2, 0.05), p(0, 0.2, 0.22), D['ponta'], D['ponta'] + (0, 0.3, 0.3), 30 * kk, rola=(-0.05, 0.01), ritmo='SINE')      # rente a lava, com as ondas vindo
        lado = -1 if sum(t == 'rosto' for t, x, _, _ in self.planos if x < a) % 2 else 1
        return reta(2.0, li(-3.0, -0.27 * lado, -0.05), li(-2.8, -0.10 * lado, 0.03), face + (0.02 * lado, 0.2, -0.05), face + (0, 0.2, -0.03), face, face, 72 * kk, rola=(0.03 * lado, 0))      # 'rosto'

    def estados(self):
        """Seis quadros que contam o filme (preview_stills)."""
        meio = lambda tipos: next(((a + z) // 2 for t, a, z, _ in self.planos if t in tipos), None); no = lambda b: self.quadro(self.td + b * self.u)
        fim = next(z for t, a, z, _ in self.planos if t == 'capa')
        return {'1_calma': self.quadro(self.ACORDA + 0.2), '2_kick': meio(('chega', 'passa')) or self.quadro(self.td * 0.5), '3_caixa': no(-0.4), '4_hat': no(1.5), '5_baixo': min(fim, no(9)), '6_drop': meio(('lava', 'rosto')) or self.NF}

    def resumo(self):
        return 'totalidade em %.2f s; titulo sobe em %.2f s; ficha em %.2f s; planos %s; rosto a no maximo %.1f graus' % (
            self.td, self.TITULO, self.FECHA, ' '.join('%s@%.2f' % (p[0], (p[1] - 1) / self.fps) for p in self.planos), self.graus)
