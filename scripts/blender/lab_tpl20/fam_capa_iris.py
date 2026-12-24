# IRIS: a camera ENTRA no olho. O olho esta vivo, a batida corre pelas fibras; num plano so, sem corte, a camera mergulha pela pupila, encontra o artista no drop
# e volta de re, com a escada saindo da pupila, ate tudo se alinhar e virar a capa. EXPERIMENT no motor, 2026-12-23 (Zentraw E114/E124/E125).
# AQUI SO FICA O QUE E DA IRIS: o olho, os nervos, a escada, o caminho do mergulho e onde cada camera olha. O resto e do motor
# (tpl_core, capa_lib, capa_cortes) e das pecas comuns das capas (capa_pecas).
# ORIGEM: filme aprovado (labs/artstudio-spike/scripts/ponte/iris_filme.py, 19/12: "Achei muito bom, parabens! Aprovado!"). Formas, cores, luzes e o caminho do
#   mergulho sao os mesmos. Mudou, por regra do dono de 23/12: a pupila abre a cada tempo 1 e nunca volta com o kick. E cada instrumento move uma coisa so.
import math, random
import bpy
import numpy as np
from mathutils import Vector, noise
import capa_cortes as CC, capa_pecas as E, tpl_core as K, tpl_params as C

# plantas de labs/artstudio-spike/src/capa/templates/iris.ts, em lados menores: centro da pupila. E A UNICA coisa que o formato muda (dono, 23/12, E122)
PLANTAS = {'9x16': dict(centro=(0.5, 0.8), lente=1.0), '16x9': dict(centro=(8 / 9, 0.43), lente=0.7)}
R = 0.215                                      # raio da pupila, igual nos dois formatos
PUPILA, FUNDO_Y = R * 4, 4.2                   # 4 unidades = o lado menor; o artista fica 4,2 para dentro
IRIS = PUPILA * 1.86
MEIA, ALTO, BAIXO = IRIS * 1.36, IRIS * 0.74, IRIS * 0.86      # a abertura das palpebras
DEG, DE, ATE = 17, 0.95, -4.15                 # degraus: quantos, de onde saem, ate onde vem
CLARO = 0.48                                   # claridade do meio do rosto que uma foto comum tem (0 a 1, em sRGB)
MERGULHO, ESCADA, FECHA = -3, 2.4, 4.7         # em tempos, contados do drop: a camera mergulha, a escada comeca a sair, o titulo fecha no 1o tempo depois disto
CANAIS = ('kick', 'caixa', 'baixo', 'drop', 'secao', 'aceso', 'drop_t', 'golpe_t', 'bate_t', 'onda_t', 'onda_f', 'pupila', 'palpebra', 'vela', 'entra', 'corre', 'escada_t', 'desce_t', 'ficha_t')
# a tabela do designer: que sinal move o que, com dose e teto. Tres elementos reagem: as fibras da iris (bumbo), a escada (caixa) e os nervos em volta do artista (baixo)
DOSE = {
    'onda': {'sinal': 'onda_f', 'familia': 'batida', 'dose': 5.0, 'teto': 11.0},
    'degraus': {'sinal': 'secao', 'familia': 'caixa', 'dose': 5.0, 'teto': 10.0},
    'nervos': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.28, 'teto': 0.6},
    'halo': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.30, 'teto': 0.6},
}
suave = E.suave
reage = lambda nome: E.reage(DOSE, nome)
viva = lambda c, b=0.0: E.mistura(tuple(x / max(c) for x in c), (1, 1, 1), b)
ANTES_OU_DEPOIS = '((%s)*(1-aceso)+aceso*(%s))-0.08'                                  # o -0.08 tira o piso de K.luz
FORA = ANTES_OU_DEPOIS % ('0.85+0.25*vela', '0.62+0.22*kick*r_batida+0.40*drop*r_drop')
DENTRO = ANTES_OU_DEPOIS % ('0.02+0.45*entra', '0.55+0.18*baixo*r_baixo+0.35*drop*r_drop')


# ================================================================ o olho ================================================================
def grade(nx, ny):
    """Faces de um tubo de ny aneis com nx pontos."""
    j, i = np.mgrid[0:ny - 1, 0:nx]; k = (i + 1) % nx
    return np.stack([j * nx + i, (j + 1) * nx + i, (j + 1) * nx + k, j * nx + k], -1).reshape(-1, 4).tolist()


def polar(r, y, na):
    a = 2 * np.pi * np.arange(na) / na
    return np.stack([np.outer(r, np.cos(a)), np.repeat(y[:, None], na, 1), np.outer(r, np.sin(a))], -1).reshape(-1, 3)


def forma(o, v, expr):
    """Segunda forma da malha, com a forca ligada a um canal da musica."""
    o.shape_key_add(name='base'); k = o.shape_key_add(name='fechada')
    k.slider_min, k.slider_max = -1, 1.5
    k.data.foreach_set('co', np.asarray(v, np.float32).ravel())
    K.driver(o.data.shape_keys, 'key_blocks["fechada"].value', expr)
    o.cycles.use_deform_motion = False


def fibras(nx=2300, ny=120):
    """A iris: fibras em relevo, com a pupila aberta e fechada. Devolve (aberta, fechada, tom e posicao de cada ponto)."""
    aberta, fechada, dados = [], [], []
    ang = [(math.cos(a), math.sin(a)) for a in 2 * np.pi * np.arange(nx) / nx]; n3 = lambda *p: noise.noise(Vector(p))
    for j in range(ny):
        s = j / (ny - 1); r, r2 = PUPILA + (IRIS - PUPILA) * s, PUPILA * 0.46 + (IRIS - PUPILA * 0.46) * s ** 0.9
        for c, d in ang:
            t = 0.06 * n3(c * 2.2, d * 2.2, s * 2.0); ca, da = c * math.cos(t) - d * math.sin(t), d * math.cos(t) + c * math.sin(t)
            fib = 0.55 * (n3(ca * 52, da * 52, s * 1.5) + n3(ca * 130, da * 130, s * 2.6 + 9))
            colar = math.exp(-((s - 0.30 - 0.05 * n3(ca * 9, da * 9, 4)) / 0.07) ** 2)
            cripta = max(0.0, n3(ca * 7.5, da * 7.5, s * 5.0 + 3) - 0.12)
            y = 0.42 - 0.30 * s - 0.060 * fib * (0.35 + 0.9 * s * (1.4 - s)) - 0.10 * colar + 0.26 * cripta + 0.16 * max(0.0, 0.06 - s) / 0.06
            aberta.append((r * c, y, r * d)); fechada.append((r2 * c, y, r2 * d))
            tom = (0.40 + 0.75 * fib + 0.28 * colar - 0.55 * cripta) * (1 - 0.86 * max(0.0, (s - 0.80) / 0.20) ** 1.3) * (0.35 + 0.65 * min(1, s / 0.08))
            dados.append((max(0.015, min(0.95, tom)), s))
    return aberta, fechada, np.array(dados, np.float32)


def contorno(v):
    """A beirada das palpebras. Devolve (x, z, lado): lado 1 em cima, -1 embaixo."""
    c, d = math.cos(2 * math.pi * v), math.sin(2 * math.pi * v)
    x = MEIA * math.copysign(abs(c) ** 0.92, c)
    return x, (ALTO if d > 0 else -BAIXO) * abs(d) ** 1.22 + 0.10 * (x / MEIA) ** 2 * (1 if x > 0 else -0.6), d


def fecha(d, lado):
    """Quanto o ponto da pele anda com o olho fechado: a palpebra de cima desce por cima da cornea; a de baixo sobe um pouco."""
    k = (lado ** 0.9 if lado > 0 else 0.16 * abs(lado)) * math.exp(-(d / 1.15) ** 2)
    return (-0.95 if lado > 0 else -0.5) * k, (-1.42 * ALTO if lado > 0 else BAIXO) * k


def pele(nx=640, ny=110):
    def perfil(d, cima):
        sino = lambda x, m, w: math.exp(-((x - m) / w) ** 2)
        if cima: return 0.02 + 0.34 * sino(d, 0, 0.045) - 0.30 * sino(d, 0.26, 0.26) + 0.34 * sino(d, 0.66, 0.075) - 0.46 * (1 - sino(max(0, d - 0.60), 0, 0.42))
        return 0.02 + 0.34 * sino(d, 0, 0.045) - 0.30 * sino(d, 0.26, 0.26) + 0.15 * sino(d, 0.60, 0.12) - 0.16 * (1 - sino(max(0, d - 0.60), 0, 0.42))
    vs, vf, uv = [], [], []
    for j in range(ny):
        d = (j / (ny - 1)) ** 1.7 * 5.2; de_cima, de_baixo, k = perfil(d, True), perfil(d, False), min(1, d / 3.5)
        for i in range(nx):
            x, z, lado = contorno(i / nx); r, a = math.hypot(x, z), 2 * math.pi * i / nx; v = (r + d) / r
            X, Z = x * v * (1 - k) + (r + d) * math.cos(a) * k, z * v * (1 - k) + (r + d) * math.sin(a) * k
            cima = max(-1, min(1, lado * 2.2)); y = de_cima * (cima + 1) / 2 + de_baixo * (1 - cima) / 2
            y += 0.10 * noise.noise(Vector((X * 0.9, Z * 0.9, 2))) * min(1, d * 2) + 0.030 * noise.noise(Vector((i / nx * 60, d * 7, 5))) * min(1, d * 5)
            dy, dz = fecha(d, lado)
            vs.append((X, y, Z)); vf.append((X, y + dy, Z + dz)); uv.append((i / nx * 4 if i <= nx / 2 else (1 - i / nx) * 4, d))
    return vs, vf, np.array(uv, np.float32), grade(nx, ny)


def cilios(n=210, lados=5, partes=12):
    rnd, vs, vf, fs = random.Random(5), [], [], []
    for i in range(n):
        x, z, lado = contorno(0.035 + 0.43 * (i + rnd.uniform(-1.1, 1.1)) / n); u = x / MEIA
        p = np.array([x, -0.06 + rnd.uniform(-0.05, 0.03), z + rnd.uniform(0, 0.03)])
        di, cu = np.array([u * 0.60 + rnd.uniform(-0.16, 0.16), -0.95, 0.04]), np.array([u * 0.25 + rnd.uniform(-0.14, 0.14), 0.10, rnd.uniform(0.6, 0.95)])
        comp = (0.60 + 0.34 * abs(u)) * rnd.uniform(0.55, 1.2); dy, dz = fecha(0, lado); b0 = len(vs)
        for k in range(partes + 1):
            w = k / partes; c, g = p + di * comp * w + cu * comp * w * w, 0.0135 * max(0.05, (1 - w) ** 0.75)
            for f in range(lados):
                a = 2 * math.pi * f / lados; o = c + g * np.array([math.cos(a), 0.2 * math.sin(a), math.sin(a)])
                vs.append(tuple(o)); vf.append(tuple(o + (0, dy, dz - 1.25 * max(0, lado) * comp * w * w)))       # fechando, desce com a borda e aponta para baixo
        fs += [(b0 + k * lados + f, b0 + k * lados + (f + 1) % lados, b0 + (k + 1) * lados + (f + 1) % lados, b0 + (k + 1) * lados + f) for k in range(partes) for f in range(lados)]
    return vs, vf, fs


def tubo(nx=360, ny=150):
    """Dentro do olho: as paredes de nervos."""
    vs = []
    for j in range(ny):
        s = j / (ny - 1); y = 0.56 + 11 * s ** 1.15; raio = 0.97 + 0.95 * float(suave((y - 0.56) / 3.4))
        for a in 2 * np.pi * np.arange(nx) / nx:
            c, d = math.cos(a), math.sin(a); fio = 1 - abs(noise.noise(Vector((c * 4.5, d * 4.5, y * 0.35))))
            r = raio - (0.20 * fio ** 9 + 0.10 * noise.noise(Vector((c * 2, d * 2, y * 0.8)))) * min(1, s * 12)
            vs.append((r * c, y, r * d))
    return vs, grade(nx, ny)


# ================================================================ a cena ================================================================
def monta(ctx):
    E.painel(CANAIS, ctx.nivel)
    PL, MAN = PLANTAS[ctx.formato], ctx.lanc['man']; W, H = MAN['largura'], MAN['altura']; L = W / min(W, H)
    cx, cy = PL['centro'][0] / L, PL['centro'][1] / L
    P = E.Palco(H / W, (cx, cy), 0.25 / L, 6.4)
    AC, FU, CO = (E.lin(MAN['luz'][k]) for k in ('acento', 'fundo', 'contra'))
    ROSA = E.mistura(viva(AC), viva(CO), 0.42)                     # entre as duas cores da capa
    peca = lambda nome, v, f, m, col='heroi', liso=True: K.obj(nome, K.malha(nome, np.asarray(v).tolist(), f, m), col, suave=liso)

    def canal(n, l, onde, nome, expr):
        """Um valor do material ligado aos canais."""
        a = E.no(n, 'Value', name=nome); K.driver(onde, 'nodes["%s"].outputs[0].default_value' % nome, expr)
        return a.outputs[0]

    def acesa(nome, cor, forca, alfa=None):
        """Material que so emite. forca(n, l, nt) e alfa(n, l, nt) devolvem a saida ligada."""
        m, n, l, bs = E.material(nome); n.remove(bs); em, sai = E.no(n, 'Emission'), n['Material Output'].inputs[0]
        em.inputs[0].default_value = (*cor, 1); l.new(forca(n, l, m.node_tree), em.inputs[1])
        if alfa:
            tr, mx = E.no(n, 'BsdfTransparent'), E.no(n, 'MixShader')
            for a, z in ((alfa(n, l, m.node_tree), mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], sai)): l.new(a, z)
        else: l.new(em.outputs[0], sai)
        return m

    def perto(n, l, raio, escala=(1, 1, 1)):
        """1 no centro da placa, 0 no raio."""
        tc, mp, ln = E.no(n, 'TexCoord'), E.no(n, 'Mapping'), E.no(n, 'VectorMath', operation='LENGTH')
        mp.inputs['Scale'].default_value = escala
        l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], ln.inputs[0])
        return E.conta(n, l, 'SUBTRACT', 1.0, E.conta(n, l, 'DIVIDE', ln.outputs['Value'], raio), prende=True)

    placa = lambda nome, x, z, m, onde: K.obj(nome, K.malha(nome, [(-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)], [(0, 1, 2, 3)], m), 'heroi', loc=onde)

    # ---------------- o artista, no fundo da pupila: na capa ele fica identico a foto ----------------
    im = bpy.data.images.load(ctx.lanc['foto']); px = E.pixels(im).copy(); prop, b = im.size[0] / im.size[1], E.tinta(px[..., 3], True); bpy.data.images.remove(im)
    r = R / L; hh = min(r * 2.3 / (b['y1'] - b['y0']), r * 2.2 / (b['x1'] - b['x0']) / prop, r * 0.92 / b['cabeca'] / prop)
    ret = (cx - b['eixo'] * hh * prop, cy - r * 0.86 - b['y0'] * hh, hh * prop, hh)
    artista = E.busto(P, ctx.lanc['foto'], ret, b, 0.24, 0.0, FUNDO_Y); nt = artista.data.materials[0].node_tree; bs = nt.nodes['Principled BSDF'].inputs
    # foto escura: a luz do rosto sobe ate a leitura de uma foto comum; foto clara fica como esta
    y0 = int(b['y0'] * len(px)); rosto = px[y0:y0 + int(b['cabeca'] * prop * 1.2 * len(px)), int((b['eixo'] - 0.3 * b['cabeca']) * px.shape[1]):int((b['eixo'] + 0.3 * b['cabeca']) * px.shape[1])]
    claro = float(np.median((rosto[..., :3] @ (0.21, 0.72, 0.07))[rosto[..., 3] > 0.5])); ganho = min(2.2, max(1.0, (CLARO / max(claro, 0.02)) ** 1.8))
    next(x for x in nt.nodes if x.type == 'HUE_SAT').inputs['Value'].default_value = ganho; print('[iris] rosto da foto: mediana %.2f, ganho %.2f' % (claro, ganho), flush=True)
    K.driver(nt, 'nodes["Principled BSDF"].inputs[%d].default_value' % list(bs).index(bs['Emission Strength']), '0.10*(%s+0.08)' % DENTRO)      # so aparece quando a camera entra
    ROSTO = np.array(P.ponto(cx, ret[1] + (b['y0'] + b['cabeca'] * prop * 0.62) * hh, FUNDO_Y - 0.2))

    # ---------------- iris: cada batida e uma onda de luz que corre pelas fibras ----------------
    va, vf, dados = fibras()
    m, n, l, bs = E.material('IRIS', rug=0.42); bs.inputs['Specular IOR Level'].default_value = 0.4
    tom, onde, cr = E.no(n, 'Attribute', attribute_name='tom').outputs['Fac'], E.no(n, 'Attribute', attribute_name='onde').outputs['Fac'], E.no(n, 'ValToRGB')
    l.new(tom, cr.inputs[0]); el = cr.color_ramp.elements
    el[0].color, el[1].color = (*[x * 0.012 for x in viva(CO)], 1), (*E.mistura(ROSA, (1, 1, 1), 0.30), 1)
    el.new(0.30).color, el.new(0.58).color = (*[x * 0.10 for x in viva(AC, 0.05)], 1), (*[x * 0.50 for x in E.mistura(viva(AC), ROSA, 0.65)], 1)
    for x in ('Base Color', 'Emission Color'): l.new(cr.outputs[0], bs.inputs[x])
    c_, nt = lambda *a, **k: E.conta(n, l, *a, **k), m.node_tree
    dist = c_('DIVIDE', c_('SUBTRACT', onde, canal(n, l, nt, 'ONDA', 'min(2,2.738*onda_t)')), 0.13)
    anel = c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', c_('MULTIPLY', dist, dist), -1.0)), canal(n, l, nt, 'FORCA', reage('onda') + '*exp(-onda_t/0.30)'))
    l.new(c_('MULTIPLY', c_('POWER', tom, 1.6), c_('ADD', anel, canal(n, l, nt, 'VELA', '0.42+0.10*vela+0.10*aceso+0.5*drop*r_drop'))), bs.inputs['Emission Strength'])
    iris = peca('IRIS', va, grade(2300, 120), m)
    E.atributo(iris, 'tom', dados[:, 0]); E.atributo(iris, 'onde', dados[:, 1])
    forma(iris, vf, 'pupila')

    # ---------------- globo e cornea ----------------
    m, n, l, bs = E.material('BRANCO', rug=0.16)
    cr = E.no(n, 'ValToRGB'); l.new(E.mancha(n, l, E.no(n, 'TexCoord').outputs['Object'], 3.2, 12), cr.inputs[0]); el = cr.color_ramp.elements
    el[0].color = el[1].color = (0.22, 0.20, 0.24, 1)
    for p_, c in ((0.470, (0.21, 0.19, 0.22)), (0.498, (0.13, 0.03, 0.04)), (0.526, (0.21, 0.19, 0.22))): el.new(p_).color = (*c, 1)      # as veias
    l.new(cr.outputs[0], bs.inputs['Base Color'])
    x = IRIS * 0.955 + (3.1 - IRIS * 0.955) * np.arange(60) / 59
    peca('GLOBO', polar(x, 3.24 - np.sqrt(3.4 ** 2 - x ** 2), 256), grade(256, 60), m)
    m, n, l, bs = E.material('CORNEA'); n.remove(bs)
    g, tr, mx, fr = E.no(n, 'BsdfGlossy'), E.no(n, 'BsdfTransparent'), E.no(n, 'MixShader'), E.no(n, 'Fresnel')
    g.inputs['Roughness'].default_value, fr.inputs[0].default_value = 0.03, 1.42
    for a, z in ((fr.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (g.outputs[0], mx.inputs[2]), (mx.outputs[0], n['Material Output'].inputs[0])): l.new(a, z)
    x = np.arange(40) / 39
    peca('CORNEA', polar(IRIS * 1.10 * x, -0.26 + 0.40 * x ** 2.2, 96), grade(96, 40), m).visible_shadow = False
    # o brilho molhado some antes de a camera entrar
    m = acesa('BRILHO_DO_OLHO', viva(AC, 0.75), lambda n, l, nt: canal(n, l, nt, 'FORCA', '6*max(0,1-2.2*entra)'), lambda n, l, nt: E.conta(n, l, 'POWER', perto(n, l, 0.17), 3.2))
    o = placa('BRILHO_DO_OLHO', 0.2, 0.2, m, (-0.62, -0.20, 0.66)); o.scale, o.visible_shadow, o.visible_diffuse = (0.95, 1, 0.5), False, False

    # ---------------- palpebras e cilios: abrem de verdade ----------------
    vs, vf, uv, fs = pele()
    m, n, l, bs = E.material('PELE', rug=0.46); tc, mp, vo, bp = E.no(n, 'TexCoord'), E.no(n, 'Mapping'), E.no(n, 'TexVoronoi'), E.no(n, 'Bump')
    mp.inputs['Scale'].default_value, vo.inputs['Scale'].default_value, bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = (9, 34, 1), 26, 0.62, 0.05
    l.new(tc.outputs['UV'], mp.inputs[0]); l.new(tc.outputs['Object'], vo.inputs['Vector'])
    c_ = lambda *a, **k: E.conta(n, l, *a, **k)
    l.new(c_('ADD', c_('ADD', E.mancha(n, l, mp.outputs[0], 1, 8), c_('MULTIPLY', vo.outputs['Distance'], 0.30)), c_('MULTIPLY', E.mancha(n, l, tc.outputs['Object'], 60, 4), 0.18)), bp.inputs['Height'])
    l.new(bp.outputs[0], bs.inputs['Normal'])
    di, esc = E.no(n, 'VectorMath', operation='LENGTH'), E.no(n, 'Mix', data_type='RGBA')      # como na capa, a pele cai para o escuro longe do olho
    l.new(tc.outputs['Object'], di.inputs[0]); cai = E.faixa(n, l, di.outputs['Value'], (1.7, 3.3), (0.0, 1.0), True); l.new(cai, esc.inputs[0])
    esc.inputs[6].default_value, esc.inputs[7].default_value = (0.13, 0.09, 0.10, 1), (0.010, 0.007, 0.010, 1)
    l.new(esc.outputs[2], bs.inputs['Base Color']); l.new(c_('SUBTRACT', 0.5, c_('MULTIPLY', cai, 0.42)), bs.inputs['Specular IOR Level'])
    o = peca('PALPEBRA', vs, fs, m); idx = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', idx)
    o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[idx].ravel()); forma(o, vf, 'palpebra')
    vs, vf, fs = cilios()
    o = peca('CILIOS', vs, fs, E.material('CILIO', (0.012, 0.010, 0.012), 0.38)[0]); o.visible_glossy = False; forma(o, vf, 'palpebra')

    # ---------------- dentro do olho: nervos com pulsos que vem ate quem olha ----------------
    m, n, l, bs = E.material('NERVOS', [x * 0.10 for x in E.mistura(viva(AC), ROSA, 0.4)], 0.30); nt = m.node_tree
    c_, sx = lambda *a, **k: E.conta(n, l, *a, **k), E.no(n, 'SeparateXYZ'); l.new(E.no(n, 'TexCoord').outputs['Object'], sx.inputs[0])
    an = c_('ARCTAN2', sx.outputs[2], sx.outputs[0]); cs, sn = c_('COSINE', an), c_('SINE', an)

    def fios(esc, comp, pot):
        cb, r_ = E.no(n, 'CombineXYZ'), E.no(n, 'TexNoise')
        for i, v in enumerate((c_('MULTIPLY', cs, esc), c_('MULTIPLY', sn, esc), c_('MULTIPLY', sx.outputs[1], comp))): l.new(v, cb.inputs[i])
        r_.inputs['Scale'].default_value, r_.inputs['Detail'].default_value, r_.inputs['Distortion'].default_value = 1, 3, 0.6
        l.new(cb.outputs[0], r_.inputs['Vector'])
        return c_('POWER', c_('SUBTRACT', 1.0, c_('MULTIPLY', c_('ABSOLUTE', c_('SUBTRACT', r_.outputs[0], 0.5)), 5.0), prende=True), pot)
    teia, fo = c_('MAXIMUM', fios(5, 0.55, 14), c_('MULTIPLY', fios(13, 1.1, 10), 0.45)), canal(n, l, nt, 'FORCA', '0.05+0.20*entra*(1-aceso)+aceso*(0.12+%s+0.30*drop*r_drop)' % reage('nervos'))
    volta = c_('ADD', c_('ADD', c_('MULTIPLY', sx.outputs[1], 1.9), canal(n, l, nt, 'FASE', 'corre')), c_('MULTIPLY', an, 2.0))
    pul = c_('POWER', c_('ADD', 0.5, c_('MULTIPLY', c_('SINE', volta), 0.5)), 5.0)
    lado = c_('POWER', c_('MAXIMUM', c_('MULTIPLY', cs, -1.0), 0.0), 2.0)                       # a cor contraria so de um lado, como a luz do rosto
    e1, e2, a1, a2 = E.no(n, 'Emission'), E.no(n, 'Emission'), E.no(n, 'AddShader'), E.no(n, 'AddShader')
    e1.inputs[0].default_value, e2.inputs[0].default_value = (*viva(AC, 0.22), 1), (*viva(CO, 0.10), 1)
    l.new(c_('MULTIPLY', c_('MULTIPLY', teia, c_('ADD', pul, 0.10)), c_('MULTIPLY', fo, 7.0)), e1.inputs[1]); l.new(c_('MULTIPLY', c_('MULTIPLY', teia, lado), c_('MULTIPLY', fo, 3.0)), e2.inputs[1])
    for a, z in ((e1.outputs[0], a1.inputs[0]), (e2.outputs[0], a1.inputs[1]), (bs.outputs[0], a2.inputs[0]), (a1.outputs[0], a2.inputs[1]), (a2.outputs[0], n['Material Output'].inputs[0])): l.new(a, z)
    vs, fs = tubo(); peca('NERVOS', vs, fs, m)

    def nuvem(n, l, esc, detalhe, torce):
        x = E.no(n, 'TexNoise', noise_dimensions='4D')
        x.inputs['Scale'].default_value, x.inputs['Detail'].default_value, x.inputs['Distortion'].default_value = esc, detalhe, torce
        l.new(E.no(n, 'TexCoord').outputs['Object'], x.inputs['Vector'])
        return x

    def clarao(n, l, nt):
        return E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'POWER', perto(n, l, 2.5), 1.7), E.conta(n, l, 'ADD', 0.25, nuvem(n, l, 0.9, 8, 1.2).outputs[0])),
                       canal(n, l, nt, 'FORCA', '0.06+0.45*entra*(1-aceso)+aceso*(0.40+%s+0.5*drop*r_drop)' % reage('halo')))
    placa('CLARAO', 3, 3, acesa('CLARAO', viva(AC, 0.12), clarao), (0, 11.2, -0.1))              # de onde a escada vem

    def nevoa(n, l, nt):
        x = nuvem(n, l, 1.6, 6, 0.8); l.new(canal(n, l, nt, 'ANDA', '0.05*corre'), x.inputs['W'])
        return E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'POWER', perto(n, l, 1.0, (0.62, 1, 1.25)), 1.5), E.conta(n, l, 'ADD', 0.35, x.outputs[0]), prende=True)
    m = acesa('NEVOA_PE', viva(AC, 0.25), lambda n, l, nt: canal(n, l, nt, 'FORCA', '0.9*(%s+0.08)' % DENTRO), nevoa)
    placa('NEVOA_PE', 1.7, 1.0, m, (0, FUNDO_Y - 0.75, -1.28)).visible_shadow = False            # nevoa acesa no pe do artista, onde a escada nasce

    # ---------------- escada: os degraus saem da pupila, um atras do outro, embaixo da camera que recua. Uma malha so ----------------
    V, F, mats, deg, centro = [], [], [], [], []
    for i in range(DEG):
        ya, yb = DE + (ATE - DE) * i / DEG, DE + (ATE - DE) * (i + 1) / DEG; z, w, o = -PUPILA * 0.74 - 0.052 * i, PUPILA * 0.56, len(V)
        V += [(x * w, y, z + zz) for y in (ya, yb) for x, zz in ((-1, 0), (1, 0), (1, -0.40), (-1, -0.40))] + [(x * w * 0.97, yb - 0.004, z + zz) for x, zz in ((-1, -0.018), (1, -0.018), (1, -0.028), (-1, -0.028))]
        F += [tuple(o + k for k in f) for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 3, 2, 1), (4, 5, 6, 7), (8, 9, 10, 11))]; mats += [0] * 6 + [1]
        deg += [i] * 12; centro += [(0, (ya + yb) / 2, z)] * 12
    escada = peca('ESCADA', V, F, None, liso=False); E.atributo(escada, 'degrau', deg); E.atributo(escada, 'centro', centro)
    m, n, l, bs = E.material('PEDRA', rug=0.42); bs.inputs['Specular IOR Level'].default_value = 0.4; ob, bp = E.no(n, 'TexCoord').outputs['Object'], E.no(n, 'Bump')
    man, furo, mx = E.mancha(n, l, ob, 4, 9, 0.65), E.faixa(n, l, E.mancha(n, l, ob, 28, 6, 0.65), (0.30, 0.38), (0.18, 1.0)), E.no(n, 'Mix', data_type='RGBA')
    mx.inputs[6].default_value, mx.inputs[7].default_value = (0.02, 0.02, 0.021, 1), (0.15, 0.148, 0.144, 1)
    l.new(E.conta(n, l, 'MULTIPLY', E.faixa(n, l, man, (0.36, 0.62), (0.4, 1.0)), furo), mx.inputs[0]); l.new(mx.outputs[2], bs.inputs['Base Color'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.55, 0.03
    l.new(E.conta(n, l, 'ADD', E.conta(n, l, 'MULTIPLY', man, 0.7), E.conta(n, l, 'MULTIPLY', furo, 0.35)), bp.inputs['Height']); l.new(bp.outputs[0], bs.inputs['Normal'])

    def fio(n, l, nt):                                             # acende quando o degrau chega; depois, cada caixa desce a escada
        c_, i = lambda *a, **k: E.conta(n, l, *a, **k), E.no(n, 'Attribute', attribute_name='degrau').outputs['Fac']
        idade = c_('MAXIMUM', c_('SUBTRACT', canal(n, l, nt, 'SAI', 'escada_t'), c_('MULTIPLY', i, 0.045)), 0.0)
        d = c_('DIVIDE', c_('SUBTRACT', canal(n, l, nt, 'DESCE', 'desce_t'), c_('MULTIPLY', i, 0.022)), 0.05)
        corre = c_('MULTIPLY', c_('EXPONENT', c_('MULTIPLY', c_('MULTIPLY', d, d), -1.0)), canal(n, l, nt, 'CAIXA', reage('degraus')))
        return c_('ADD', c_('ADD', c_('SUBTRACT', 1.5, c_('MULTIPLY', i, 0.9 / DEG)), corre), c_('MULTIPLY', c_('EXPONENT', c_('DIVIDE', idade, -0.25)), 7.0))
    escada.data.materials.append(m); escada.data.materials.append(acesa('FIO', viva(AC, 0.45), fio))
    escada.data.polygons.foreach_set('material_index', mats)
    q = escada.modifiers.new('QUINA', 'BEVEL'); q.width, q.segments = 0.008, 2

    def nasce(g, vivo, anda):
        """Cada parte cresce do proprio centro (vivo de 0 a 1) e soma o que anda."""
        ce, pos = g.campo('centro', 'FLOAT_VECTOR'), g.n.new('GeometryNodeInputPosition'); volta = E.no(g.n, 'VectorMath', operation='SUBTRACT')
        g.l.new(pos.outputs[0], volta.inputs[0]); g.l.new(ce, volta.inputs[1])
        return g.soma(g.soma(ce, g.vezes(volta.outputs[0], vivo)), anda)
    g = E.Geo('SAI'); c_ = g.conta; i = g.campo('degrau')
    idade = c_('SUBTRACT', g.valor('SAI', 'escada_t'), c_('MULTIPLY', i, 0.045))
    falta = c_('POWER', c_('SUBTRACT', 1.0, c_('DIVIDE', idade, 0.42), prende=True), 3.0)
    anda = g.soma(g.vezes((0, 1, 0), c_('MULTIPLY', falta, c_('ADD', 2.2, c_('MULTIPLY', i, 0.25)))), g.vezes((0, 0, -0.10), falta))
    g.move(escada, posicao=nasce(g, c_('DIVIDE', idade, 0.08, prende=True), anda))

    # ---------------- ficha da capa: acende por partes depois que o titulo fecha ----------------
    kit = ctx.lanc; ids = [c['id'] for c in MAN['camadas']]; com = lambda *pre: [i for i in ids if i.startswith(pre)]
    for nome, quais, prof, forca, atraso in (('BASE', ['base'], -3.05, 1.0, -0.10), ('LOMBADA', com('lombada_'), -1.45, 1.6, 0.10), ('NOME', ['artista'], -1.60, 2.4, 0.22),
                                            ('DADOS', [i for i in com('dado_') if i != 'dado_tipo'], -1.70, 1.8, 0.40), ('FAIXA', com('faixa_') + ['dado_tipo'], -4.0, 1.6, 0.34), ('QUADRO', ['quadro'], -4.40, 1.5, 0.48),
                                            ('QUADRO_FIO', ['quadro_fio'], -4.45, 2.0, 0.42), ('SELO', ['selo', 'codigo', 'fios'], -1.9, 2.0, 0.28), ('ESCALA', ['escala'], -0.62, 2.4, -0.45)):
        d = '(ficha_t-%r)' % atraso
        ver = 'min(1,max(0,%s/0.5))' % d if nome == 'BASE' else '0 if %s<0 else (0.8*(sin(75*%s)>-0.2) if %s<0.3 else 1)' % (d, d, d)
        o = E.vidro(P, nome, quais, kit, prof, forca, '0' if nome == 'BASE' else '0.30*kick*r_batida', ver, P.ponto(cx, cy, prof) if nome == 'ESCALA' else None)
        if nome == 'ESCALA' and o: K.driver(o, 'rotation_euler', '1.5*exp(-max(0,%s)/0.28)' % d, idx=1)       # o anel da lente gira e trava, como foco de camera

    # titulo chapado com grunge (dono, 18/12): entra em tiras, duas finas para cada grossa, e fecha na batida. Uma malha so
    tit = E.vidro(P, 'TITULO', ['titulo_material'], kit, -3.7, 1.5, '0.25*kick*r_batida+1.2*exp(-max(0,ficha_t)/0.18)*(ficha_t>=0)')
    rnd, cortes = random.Random(5), [0.0]; v = [np.array(x.co) for x in tit.data.vertices]
    for _ in range(4): cortes += list(cortes[-1] + np.cumsum(rnd.sample([rnd.uniform(0.35, 0.6), rnd.uniform(0.35, 0.6), rnd.uniform(1.5, 2.2)], 3)))
    cortes = np.array(cortes) / cortes[-1]; V, uv, at = [], [], {x: [] for x in ('centro', 'lado', 'ini', 'fase')}
    for i, (a, z) in enumerate(zip(cortes, cortes[1:])):
        q = [v[0] + (v[3] - v[0]) * a, v[1] + (v[2] - v[1]) * a, v[1] + (v[2] - v[1]) * z, v[0] + (v[3] - v[0]) * z]; dy = np.array((0, -0.004 * i, 0))
        V += [tuple(x + dy) for x in q]; uv += [(0, a), (1, a), (1, z), (0, z)]
        for x, y in (('centro', tuple(sum(q) / 4 + dy)), ('lado', rnd.choice((-1, 1)) if i % 3 else (-1, 1)[i // 3 % 2]), ('ini', 0.46 - 0.02 * (i % 5)), ('fase', i)): at[x] += [y] * 4
    me = K.malha('TITULO_TIRAS', V, [(k, k + 1, k + 2, k + 3) for k in range(0, len(V), 4)], tit.data.materials[0]); me.uv_layers.new(name='uv').data.foreach_set('uv', np.array(uv, np.float32).ravel()); tit.data = me
    for x, y in at.items(): E.atributo(tit, x, y)
    g = E.Geo('TIRAS'); c_ = g.conta; ft, ini = g.valor('FICHA', 'max(-9,ficha_t)'), g.campo('ini')
    k = c_('DIVIDE', c_('ADD', ft, ini), ini, prende=True)
    treme = c_('MULTIPLY', c_('SINE', c_('ADD', c_('MULTIPLY', ft, 55.0), g.campo('fase'))), g.valor('TREME', '0.03*exp(-max(0,ficha_t)/0.09)*(ficha_t>0)'))
    anda = c_('ADD', c_('MULTIPLY', c_('MULTIPLY', c_('SUBTRACT', 1.0, c_('POWER', k, 0.45)), g.campo('lado')), 3.2), treme)
    g.move(tit, posicao=nasce(g, c_('GREATER_THAN', k, 0.0), g.vezes((1, 0, 0), anda)))

    # ---------------- luz, nevoa e poeira ----------------
    for nome, cor, w, onde, alvo, tam, f in (('PRINCIPAL', viva(AC, 0.16), 560, (-3.4, -3.4, 3.9), (0, 0, 0.2), (1.0, 1.7), FORA), ('FRENTE', viva(AC, 0.35), 60, (1.2, -6.0, 1.2), (0, 0, 0), (3, 3), FORA),
                                            ('CONTRA', viva(CO, 0.06), 190, (5.2, -1.3, -0.4), (0.6, 0, 0), (0.6, 4.0), FORA), ('CONTRA_2', viva(CO), 100, (-4.6, -1.0, -2.6), (-0.6, 0, -0.9), (0.6, 3.0), FORA),
                                            ('ROSTO', viva(AC, 0.80), 62, (-0.55, 1.15, 0.85), (0, 4.2, 0.15), (0.5, 0.5), DENTRO), ('ROSTO_CONTRA', viva(CO, 0.12), 80, (-1.45, 4.5, 0.5), (0, 4.1, 0.2), (0.3, 1.6), DENTRO),
                                            ('ROSTO_LADO', viva(AC, 0.10), 130, (1.45, 4.6, 0.3), (0, 4.1, 0.2), (0.3, 1.6), DENTRO), ('SAIDA', viva(AC, 0.20), 70, (0, 0.6, 0.35), (0, -3, -1.6), (0.9, 0.4), DENTRO)):
        K.luz(nome, 'AREA', onde, alvo, cor, f, w, tam)
    o = K.luz('FACHO', 'SPOT', (0.1, 8.5, 0.5), (0, -6, 0.1), viva(AC, 0.15), DENTRO, 1500); o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(46), 0.8, 0.10
    for x in K.colecao('luzes').objects: x.visible_camera = x.visible_glossy = False; x.visible_volume_scatter = x == o       # so o facho acende a nevoa
    C.P['fog_ruido'] = False
    K.neblina('NEVOA', (0, 2.05, 0), (10, 17.9, 10), (0.85, 0.88, 1), 0.010, '0*kick', 0.0, 0.45)
    # poeira do motor: uma nuvem de cada lado do olho e outra atras do artista. O motor mede em metros; aqui 1 = raio da pupila
    pai = K.obj('POEIRA', None, 'poeira'); pai.scale = (0.1,) * 3
    for onde, raio, cor, s in (((-20.0, -25.0, 0.0), 10.0, viva(AC, 0.5), 6), ((20.0, -25.0, 0.0), 10.0, viva(CO, 0.35), 7), ((0.0, 70.0, 0.0), 14.0, (1, 1, 1), 8)): K.poeira(onde, 120, raio, cor, 0.8, s)
    for o in K.colecao('poeira').objects: o.parent = pai if o != pai else None
    K.mundo([x * 0.03 for x in viva(AC, 0.1)])

    # ---------------- a musica ----------------
    F_ = Filme(ctx, dict(cam=tuple(P.cam), d=P.d, lente=P.lente, kk=PL['lente'], rosto=ROSTO))
    F_.cameras()
    E.grava(F_.C)
    for o in (escada, tit): o.cycles.use_motion_blur, o.cycles.motion_steps = True, 3
    bpy.context.scene.view_settings.exposure = 0.0
    return F_


# ================================================================ a musica: a historia do olho e onde cada camera olha ================================================================
QUADRO = 11.61                                 # quadros por tempo no filme aprovado (24 fps, 124 BPM); o drop estava no quadro 120
aprovado = lambda q: (q - 120) / QUADRO


def trilho(chaves, sig=2.2):
    """Curva sem quina que passa perto das chaves {quadro do filme aprovado: valor}. Devolve uma funcao do tempo, em tempos da musica contados do drop."""
    x = np.arange(60, 281); v = np.interp(np.concatenate([np.arange(48, 60), x, np.arange(281, 293)]), list(chaves), list(chaves.values()))
    g = np.exp(-0.5 * (np.arange(-12, 13) / sig) ** 2); v = np.convolve(v, g / g.sum(), 'valid')
    return lambda b: float(np.interp(b, aprovado(x), v))


# o caminho aprovado: mergulha pela pupila, encontra o artista e volta de re. So os desvios para o lado encolheram, para o rosto ficar de frente (regra do dono)
CAM_X = trilho({86: 0.80, 97: 0.72, 104: 0.58, 112: 0.22, 118: 0.0, 125: 0.02, 135: 0.24, 145: -0.10, 154: 0.0, 240: 0.0})
CAM_Y = trilho({86: -6.6, 97: -6.3, 103: -6.05, 108: -5.3, 113: -3.9, 117: -2.0, 120: -0.5, 123: 0.25, 128: 0.68, 138: 0.85, 146: 0.45, 152: -0.5, 160: -2.2, 170: -4.2, 180: -5.5, 190: -6.02, 205: -6.33, 240: -6.4})
CAM_Z = trilho({86: 0.28, 97: 0.26, 106: 0.20, 114: 0.06, 119: 0.0, 130: 0.10, 142: 0.05, 154: 0.0, 240: 0.0})
OLHA_Z = trilho({97: 0.0, 112: 0.02, 122: 0.75, 148: 0.75, 164: 0.0, 240: 0.0}, 4)           # em fracoes da altura do rosto
FOCO_Y = trilho({97: 0.2, 110: 0.4, 117: FUNDO_Y - 0.3, 150: FUNDO_Y - 0.3, 172: 0.6, 240: 0.0}, 4)
ROLA = trilho({97: 0.14, 118: 0.0, 240: 0.0}, 4)
ABRE = trilho({97: 2.8, 165: 2.8, 200: 9, 240: 9}, 4)                                        # no fim a ficha inteira fica nitida
ALINHA = trilho({97: 0, 148: 0, 182: 1, 240: 1}, 5)                                          # 1 = no lugar exato da capa


class Filme(E.Filme):
    CANAIS, DE_FRENTE = CANAIS, ('mergulho', 'capa', 'degraus')

    def __init__(self, ctx, D):
        super().__init__(ctx, D)
        self.FACE, self.u, self.em = tuple(D['rosto']), CC.tempo(self.m), CC.contagem(self.m, self.td)
        self.MERGULHA = max(self.em(MERGULHO), 0.3 * self.td)
        self.ACORDA = next((x for x in self.m['tempos1'] if 0.25 <= x <= self.MERGULHA - self.u), 0.4 * self.MERGULHA)
        x = self.td + FECHA * self.u                               # o titulo fecha numa batida, com a escada ja no lugar
        self.TITULO = next((b for b in self.m['batidas'] if b >= x - 0.02), x)
        self._planos(CC.plano(self.m, abre=(CC.MACRO, self.ACORDA)))
        self._historia()

    def _planos(self, cs):
        """A politica diz quando e principal ou nao; aqui se diz o que a camera ve na Iris. O mergulho e a volta sao UM plano so, na principal, sem corte (aprovado)."""
        X, B = CC.MACRO, CC.BAIXA; ab, rap, pos = self.partes(cs); fora, lim = [], 0.51 / self.fps
        for x, c, mot in ab:
            fora.append(({CC.PRINCIPAL: 'vivo', B: 'cilios', X: 'fibra'}[c], self.quadro(x), c))
        rap = [c for c in rap if c[0] < self.MERGULHA - lim]
        fora += [(t, self.quadro(x), c) for (x, c, _), t in zip(rap, ('cornea', 'olho')[-len(rap):] if rap else ())]
        fora = [f for f in fora if f[1] < self.quadro(self.MERGULHA)]
        if fora[-1][2] == CC.PRINCIPAL:                            # sem cortes rapidos, quem vem antes do mergulho passa para outra camera: o corte nunca pula na mesma
            fora[-1] = ('olho', fora[-1][1], X if len(fora) > 1 and fora[-2][2] == B else B)
        fora += [('mergulho', self.quadro(self.MERGULHA), CC.PRINCIPAL), ('capa', self.QD, CC.PRINCIPAL)]
        fora += [({CC.PRINCIPAL: 'capa', B: 'degraus', X: 'onda'}[c], self.quadro(x), c) for x, c, _ in pos[1:]]
        self.fecha(fora)

    def _historia(self):
        t, on, td, u = self.t, self.depois, self.td, self.u; c = self.C = self.comuns(); tau = (t - td) / u
        solta = lambda x, s: np.where(t < x, 0, 1 - np.exp(-np.maximum(t - x, 0) / s))

        def desde(quando):
            """Segundos desde o ultimo instante da lista; 99 antes do primeiro."""
            b = np.array(sorted(quando) or [1e9]); k = np.searchsorted(b, t + 1e-6) - 1
            return np.where(k >= 0, t - b[np.maximum(k, 0)], 99.0)
        # a onda de luz: em toda batida, cada vez mais forte ate o drop
        c['onda_t'] = desde([b for b in self.m['batidas'] if b >= 0] + [td])
        f = self.forca_agora(); c['onda_f'] = np.where(on > 0, 1.05 * f, (0.38 + 0.72 * np.clip(t / td, 0, 1) ** 1.5) * (0.45 + 0.9 * f))
        # a pupila abre um passo em cada tempo 1 e nunca volta; no mergulho dilata para a camera passar
        passos = [x for x in self.m['tempos1'] if 0.2 < x < self.MERGULHA - 0.1]
        ab = sum((solta(x, 0.12) for x in passos), 0 * t) / max(1, len(passos))
        c['pupila'] = (0.90 - 0.45 * ab) * (1 - suave((tau + 2.41) / 1.72))
        # palpebras: pisca de vez em quando; fecha antes do olho em cena, abre num compasso e arregala
        fe, x = self.em(-5) if self.em(-5) > 0.5 else 0.3 * td, max(self.em(-4.5) if self.em(-4.5) > 0.6 else 0.36 * td, 0)
        abre = np.maximum(t - x - 0.34, 0)
        pisca = sum((0.85 * np.exp(-((t - y) / 0.075) ** 2) for y in passos[2::3] if y < fe - 1.2), 0 * t)
        antes = np.maximum(0.10 + 0.03 * np.sin(t * 1.7), pisca); antes = antes + (0.93 - antes) * suave((t - fe + 0.25) / 0.25)
        p = np.where(t < x, antes, 0.93 * (1 - suave((t - x) / 0.34)) + 0.10 * np.exp(-abre / 0.25) * (abre > 0) * np.sin((t - x) * 14))
        c['palpebra'] = np.where(on > 0, 0.015 * np.sin(t * 1.3), p)
        c['vela'], c['entra'] = suave(t / td), suave((tau + 2.75) / 2.75)
        # os pulsos dos nervos so avancam: a batida da impulso, nunca puxa para tras (dono, 23/12)
        c['corre'] = np.cumsum(3.0 + 5 * on * np.exp(-c['drop_t'] / 0.8) + 3 * c['kick']) / self.fps
        c['escada_t'], c['ficha_t'] = np.clip(t - td - ESCADA * u, -1, 99), np.clip(t - self.TITULO, -9, 99)
        x = self.ch['caixa']; bate = self.t[1:][(np.diff(x) > 0.25 * max(1e-6, x.max()))]        # onde a caixa entra
        c['desce_t'] = desde([y for i, y in enumerate(bate) if y > td + (ESCADA + 1.5) * u and (i == 0 or y - bate[i - 1] > 0.1)])

    def pose(self, tipo, a, z):
        D, kk = self.D, self.D['kk']; p, LC = lambda *x: np.array(x, float), D['lente']; casa, reta = np.array(D['cam'], float), E.reta
        lado = -1 if sum(t == 'onda' for t, x, _, _ in self.planos if x < a) % 2 else 1
        if tipo in ('mergulho', 'capa') and a <= self.QD:           # o plano unico: um caminho so, dividido no drop
            def caminho(k):
                b = ((a - self.QD) + (z - a) * k) / self.fps / self.u; al = ALINHA(b); vai = min(0.08, 0.012 * max(0.0, b - 9))      # depois, anda devagar (dono, 22/12)
                pos = p(CAM_X(b) + casa[0] * al - vai, CAM_Y(b), CAM_Z(b) + casa[2] * al)
                return pos, p(casa[0] * al, FUNDO_Y, OLHA_Z(b) * self.FACE[2] + casa[2] * al), p(0, FOCO_Y(b), 0), p(math.sin(ROLA(b)), 0, math.cos(ROLA(b))), LC, ABRE(b)
            return caminho, max(3, int(round((z - a) / self.fps / self.u * 2.5)) + 1), 'BEZIER'
        if tipo == 'capa': return reta(9.0, casa + (0.05, -0.16, 0), casa + (-0.05, 0, 0.01), p(casa[0], 0, casa[2]), p(casa[0], 0, casa[2] + 0.02), p(0, 0, 0), p(0, 0, 0), LC, ritmo='SINE')
        if tipo == 'fibra': return reta(1.6, p(2.15, -2.0, 0.62), p(1.75, -2.05, 0.42), p(0.92, 0.2, 0.22), p(0.55, 0.25, 0.06), p(1.15, 0.2, 0.3), p(0.62, 0.3, 0.1), 105 * kk, rola=(0.16, 0.05))
        if tipo == 'cornea': return reta(2.0, p(-2.6, -2.5, 0.95), p(-2.3, -2.7, 0.75), p(-0.35, 0.1, 0.25), p(-0.15, 0.1, 0.15), p(-0.5, -0.2, 0.3), p(-0.3, -0.2, 0.2), 80 * kk, rola=(-0.14, -0.06))
        if tipo == 'olho': return reta(1.8, p(-2.0, -5.5, 0.75), p(-1.25, -5.0, 0.40), p(0.05, 0, 0.05), p(0, 0, 0), p(0, -0.1, 0), p(0, 0.2, 0), 60 * kk, rola=(-0.07, 0))
        if tipo == 'vivo': return reta(2.0, p(0.9, -6.3, 0.35), p(0.35, -5.6, 0.15), p(0.05, 0, 0), p(0, 0, 0), p(0, 0.1, 0), p(0, 0.1, 0), LC, rola=(0.04, 0), ritmo='SINE')
        if tipo == 'cilios': return reta(1.8, p(1.7, -2.7, -1.55), p(1.1, -2.9, -1.30), p(0.10, 0, 0.45), p(-0.10, 0, 0.35), p(0.2, -0.1, 0.7), p(0, -0.1, 0.6), 48 * kk, rola=(-0.10, -0.03))
        if tipo == 'degraus': return reta(2.4, self.linha(-3.4, 0.26, -0.60), self.linha(-2.2, -0.12, -0.40), p(0.05, 0.6, -0.20), p(0, 0.6, -0.05), p(0, FUNDO_Y - 0.4, 0), p(0, FUNDO_Y - 0.4, 0), 36 * kk, ritmo='SINE')      # rente a escada, subindo para o artista
        return reta(1.6, p(-1.95, -1.75, 0.62 * lado), p(-1.55, -1.80, 0.40 * lado), p(-1.24, 0.2, 0.30 * lado), p(-1.10, 0.25, 0.10 * lado), p(-1.30, 0.2, 0.30 * lado), p(-1.15, 0.25, 0.1 * lado), 90 * kk, rola=(-0.10 * lado, -0.02))      # 'onda': as fibras de perto, com a batida correndo

    def estados(self):
        """Seis quadros que contam o filme (preview_stills)."""
        meio = lambda tipos: next(((a + z) // 2 for t, a, z, _ in self.planos if t in tipos), None); no = lambda b: self.quadro(self.td + b * self.u)
        fim = next(z for t, a, z, _ in self.planos if t == 'capa')
        return {'1_calma': self.quadro(self.ACORDA + 0.2), '2_kick': meio(('vivo', 'cornea')) or self.quadro(self.td * 0.5), '3_caixa': no(-1.6), '4_hat': no(1.5), '5_baixo': min(fim, no(9)), '6_drop': meio(('degraus', 'onda')) or self.NF}

    def resumo(self):
        return 'acorda em %.2f s, mergulha em %.2f s; revelacao em %.2f s; titulo fecha em %.2f s; planos %s; rosto a no maximo %.1f graus' % (
            self.ACORDA, self.MERGULHA, self.td, self.TITULO, ' '.join('%s@%.2f' % (p[0], (p[1] - 1) / self.fps) for p in self.planos), self.graus)
