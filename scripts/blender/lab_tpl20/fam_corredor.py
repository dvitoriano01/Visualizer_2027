# Familia F2 - CORREDOR DE LEDs (tecnica das refs 2 e 3; so o MECANISMO, elementos/paleta/cenario sao NOSSOS e trocaveis).
# Mecanismo (gatilho -> verbo -> elemento):
#   onda (fase da batida)  -> barras de LED por baia acendem em SEQUENCIA em profundidade (K.led_seq/expr_onda)
#   kick                   -> pulso de luz do teto e dos trilhos do piso; caixa -> faixas do teto + fios dos pilares na cor alt
#   hat                    -> marcadores quadrados do piso e nos de circuito cintilam; baixo -> neblina densa e piso mais claro
#   drop                   -> portal do fundo (HEROI) explode de luz e tudo acende
# Variantes pelo dict spec: paleta, semente, circuito=True (trilhas ortogonais em vez de barras), e qualquer chave de CORREDOR.
import math, random
import bmesh
import tpl_core as K
import tpl_params as C
import core_corredor as CC

CORREDOR = dict(
    meia_larg=3.6, altura=4.6, passo=3.2, baias=20, y_ini=-10.0,        # geometria da galeria (metros)
    linhas=5,                                                           # barras de LED por baia (modo barras)
    larg_onda=1.7,                                                      # largura do pulso sequencial, em baias
    ganho_led=6.0, ganho_trilho=6.0, ganho_portal=8.0,
    trilhas=26, trilha_min=3, trilha_max=9, trilha_esp=0.06, no_tam=0.13,   # modo circuito
    greeble=5,                                                          # placas em relevo por baia (circuito)
    nevoa_dens=0.0010, nevoa_ganho=0.016,
    luz_par=70.0, luz_kick=500.0, luz_portal=1500.0,
    cam=(0.0, -8.0, 1.55), cam_alvo=(0.0, 40.0, 1.95),
    pilar_fio=True,
    acento=None,                                                        # None -> usa pal['alt']; circuito troca por outra paleta
)


PRESETS = {                                     # variacoes por id (nada solto no codigo da cena)
    'corredor_verde': dict(passo=2.6, baias=24, linhas=4, nevoa_ganho=0.007, luz_par=40.0, cam=(0.5, -8.0, 1.15), cam_alvo=(0.0, 40.0, 1.85)),
}


def build(spec, formato):
    p = dict(CORREDOR)
    p.update(PRESETS.get(spec['id'], {}))
    p.update({k: spec[k] for k in CORREDOR if k in spec})
    circ = bool(spec.get('circuito'))
    if circ and 'pilar_fio' not in spec:
        p['pilar_fio'] = False
    pal = C.PALETAS[spec['paleta']]
    acento = pal['alt']
    if circ:                                      # contraste de cor das trilhas: segunda paleta (ref 3: quente + frio)
        acento = C.PALETAS[spec.get('paleta2', 'ciano')]['luz']
    rnd = random.Random(spec['semente'])
    W, H, pas, n, ys = p['meia_larg'], p['altura'], p['passo'], p['baias'], p['y_ini']
    ye = ys + n * pas
    R = p['linhas']

    K.mundo(pal['fundo'], 1.0)
    import bpy
    bpy.context.scene.eevee.volumetric_end = 110.0
    metal = K.metal_escovado('metal_corr', (0.09, 0.095, 0.11), 0.34)
    parede = K.painel_escuro('parede', (0.020, 0.022, 0.030), escala=4.0 if circ else 6.0)
    teto_m = K.painel_escuro('teto', (0.014, 0.016, 0.022), escala=5.0)
    piso_m = K.piso_molhado('piso', (0.010, 0.011, 0.015), poca=0.56, escala=1.6)
    cache = {}

    def led(chave, cor, i, ganho, larg=None, base='0.25*base + 0.5*kick*kick + 0.6*drop'):
        k = (chave, i)
        if k not in cache:
            cache[k] = K.led_seq('led_%s_%03d' % (chave, i), cor, i, cache.get(('n', chave), n), ganho,
                                 larg or p['larg_onda'], base)
        return cache[k]

    # ---------- casca: piso, teto, paredes de fundo ----------
    bm = bmesh.new()
    CC.placas('piso', bm, -W - 0.6, W + 0.6, ys - 4, ye + 1, 0.0, 1.2, 0.02, rnd, sobe=True, pjit=0.35)
    K.obj('piso', CC.para_malha('piso', bm, piso_m), 'cenario', bevel=0.012)
    bm = bmesh.new()
    CC.placas('teto', bm, -W - 0.6, W + 0.6, ys - 4, ye + 1, H, 1.6, 0.04, rnd, esp=0.5, sobe=False, pjit=0.5, junta=0.05)
    K.obj('teto', CC.para_malha('teto', bm, teto_m), 'cenario', bevel=0.02)
    for lado, s in (('E', -1), ('D', 1)):
        bm = bmesh.new()
        CC.cubo(bm, (s * (W + 0.45), (ys - 4 + ye + 1) / 2, H / 2), (0.6, ye - ys + 5, H + 0.2))
        K.obj('parede_' + lado, CC.para_malha('parede_' + lado, bm, parede), 'cenario')
    bm = bmesh.new()
    CC.cubo(bm, (0, ye + 0.4, H / 2), (2 * W + 2, 0.6, H + 0.2))
    K.obj('parede_fundo', CC.para_malha('parede_fundo', bm, parede), 'cenario')

    # ---------- pilares (ritmo de perspectiva) + fio vertical de LED ----------
    for lado, s in (('E', -1), ('D', 1)):
        bm_p, bm_l, bm_t = bmesh.new(), {}, bmesh.new()
        for i in range(n):
            ya = ys + i * pas
            CC.cubo(bm_p, (s * (W - 0.28), ya + 0.22, H / 2), (0.56, 0.44, H))
            bm_l.setdefault(i, bmesh.new())
            CC.cubo(bm_l[i], (s * (W - 0.575), ya + 0.22, H / 2), (0.05, 0.07, H * 0.9))
            # trilho de piso (longitudinal) em pe na parede + LED por baia no topo
            CC.cubo(bm_t, (s * (W - 1.15), ya + pas / 2, 0.07), (0.45, pas - 0.06, 0.14))
        K.obj('pilares_' + lado, CC.para_malha('pil_' + lado, bm_p, metal), 'cenario', bevel=0.02)
        K.obj('trilho_' + lado, CC.para_malha('tri_' + lado, bm_t, metal), 'cenario', bevel=0.015)
        for i, b in (bm_l.items() if p['pilar_fio'] else ()):
            mat = led('pilar', acento, i, p['ganho_led'] * 0.55, base='0.18*base + 0.9*caixa*caixa + 0.5*drop')
            K.obj('fio_%s_%02d' % (lado, i), CC.para_malha('fio', b, mat), 'leds')
        for i in range(n):
            ya = ys + i * pas
            b = bmesh.new()
            CC.cubo(b, (s * (W - 1.15), ya + pas / 2, 0.145), (0.05, pas * 0.78, 0.03))
            K.obj('led_trilho_%s_%02d' % (lado, i), CC.para_malha('lt', b, led('trilho', pal['luz'], i, p['ganho_trilho'], 2.0)), 'leds')

    # ---------- paredes: modo barras (ref 2) ou trilhas ortogonais (ref 3) ----------
    if not circ:
        cache[('n', 'barra')] = n * R
        for lado, s in (('E', -1), ('D', 1)):
            bm_r = bmesh.new()
            for i in range(n):
                ya = ys + i * pas
                # moldura em relevo (trilho superior/inferior) do painel recuado
                CC.cubo(bm_r, (s * (W + 0.08), ya + 0.45 + (pas - 0.45) / 2, 0.45), (0.14, pas - 0.5, 0.1))
                CC.cubo(bm_r, (s * (W + 0.08), ya + 0.45 + (pas - 0.45) / 2, H - 0.55), (0.14, pas - 0.5, 0.1))
            K.obj('moldura_' + lado, CC.para_malha('mol', bm_r, metal), 'cenario', bevel=0.012)
            for i in range(n):
                ya = ys + i * pas
                for r in range(R):
                    z = 1.05 + r * (H - 2.45) / max(1, R - 1)
                    b = bmesh.new()
                    CC.cubo(b, (s * (W + 0.12), ya + 0.45 + (pas - 0.45) / 2, z), (0.05, (pas - 0.45) * 0.62, 0.055))
                    cor = pal['luz'] if r % 2 == 0 else pal['alt']
                    K.obj('barra_%s_%02d_%d' % (lado, i, r), CC.para_malha('barra', b, led('barra%d' % r, cor, i * R + r, p['ganho_led'], p['larg_onda'] * R)), 'leds')
    else:
        _circuito(p, pal, acento, rnd, led, metal, cache)

    # ---------- teto: faixas longitudinais (caixa) ----------
    for k, x in enumerate((-W * 0.55, 0.0, W * 0.55)):
        for i in range(n):
            b = bmesh.new()
            CC.cubo(b, (x, ys + i * pas + pas / 2, H - 0.54), (0.09, pas * 0.80, 0.03))
            mat = led('teto%d' % k, pal['luz'] if k == 1 else acento, i, p['ganho_led'] * 0.9, 2.2,
                      base='0.10*base + 1.1*caixa*caixa + 0.5*drop')
            K.obj('faixa_teto_%d_%02d' % (k, i), CC.para_malha('ft', b, mat), 'leds')

    # ---------- marcadores quadrados do piso (hat) ----------
    mh = K.emissivo('marcador_hat', acento, K.grupo('hat') + ' + 0.12*base', 10.0)
    b = bmesh.new()
    for lado in (-1, 1):
        for i in range(n):
            CC.cubo(b, (lado * (W - 0.6), ys + i * pas, 0.01), (0.22, 0.22, 0.03))
    K.obj('marcadores_hat', CC.para_malha('mk', b, mh), 'leds')
    # fio central do piso correndo contra a onda (ondas em sentidos opostos = vida)
    cache[('n', 'central')] = n
    for i in range(n):
        b = bmesh.new()
        CC.cubo(b, (0, ys + i * pas + pas / 2, 0.012), (0.05, pas * 0.5, 0.02))
        mat = led('central', pal['alt'], n - 1 - i, p['ganho_trilho'] * 0.8, 2.0)
        K.obj('fio_central_%02d' % i, CC.para_malha('fc', b, mat), 'leds')

    # ---------- portal do fundo (HEROI): moldura + painel luminoso + luz que a neblina espalha ----------
    pw, ph = 3.0, 3.5
    bm = bmesh.new()
    CC.cubo(bm, (-pw / 2 - 0.2, ye - 0.05, ph / 2), (0.4, 0.5, ph + 0.3))
    CC.cubo(bm, (pw / 2 + 0.2, ye - 0.05, ph / 2), (0.4, 0.5, ph + 0.3))
    CC.cubo(bm, (0, ye - 0.05, ph + 0.18), (pw + 0.8, 0.5, 0.36))
    K.obj('portal_moldura', CC.para_malha('pm', bm, metal), 'heroi', bevel=0.025)
    pm = CC.portal_mat('portal', pal['luz'], pal['alt'], K.grupo('heroi'), p['ganho_portal'])
    me = K.malha('portal', [(-pw / 2, ye - 0.12, 0), (pw / 2, ye - 0.12, 0), (pw / 2, ye - 0.12, ph), (-pw / 2, ye - 0.12, ph)], [(0, 1, 2, 3)], pm)
    K.obj('portal', me, 'heroi')
    K.luz('lz_portal', 'AREA', (0, ye - 0.6, ph * 0.5), (0, ys, 1.2), pal['luz'], K.grupo('heroi'), p['luz_portal'], tam=(pw, ph), sombra=True)

    # ---------- luzes: fill por parede (ambiente), kick do teto, neblina ----------
    for i in range(1, n, 3):
        y = ys + i * pas
        for s in (-1, 1):
            K.luz('lz_par_%d_%02d' % (s, i), 'AREA', (s * (W - 0.4), y, H * 0.62), (-s * 1.2, y + 2.0, 0.6),
                  pal['luz'] if i % 2 else acento, K.grupo('ambiente'), p['luz_par'], tam=(0.6, 2.2))
        K.luz('lz_kick_%02d' % i, 'AREA', (0, y, H - 0.7), (0, y + 1.0, 0.0), pal['luz'], K.grupo('kick'), p['luz_kick'], tam=(2.0, 1.2))
    K.neblina('nevoa', (0, (ys + ye) / 2, H / 2), (2 * W, ye - ys, H), pal['nevoa'], dens=p['nevoa_dens'], ganho=p['nevoa_ganho'])

    if spec.get('cabos', True):          # DEFAULT LIGADO (melhora comprovada, antes x depois 12-10); cabos=False desliga
        _cabos(spec, pal, acento, p)
    return K.camera(p['cam'], p['cam_alvo'], formato)


def _circuito(p, pal, acento, rnd, led, metal, cache):
    """Trilhas ortogonais de LED (so segmentos retos + saltos de 90 graus) nas paredes, piso e teto; nos nos cantos.
    Cada segmento pertence a uma baia -> material com o indice da baia -> o pulso corre em profundidade."""
    W, H, pas, n, ys = p['meia_larg'], p['altura'], p['passo'], p['baias'], p['y_ini']
    esp, nt = p['trilha_esp'], p['no_tam']
    cache[('n', 'trilha')] = n
    cache[('n', 'trilha2')] = n
    cache[('n', 'no')] = n
    # greeble: placas em relevo (profundidade/escala), todas num so objeto por parede
    for lado, s in (('E', -1), ('D', 1)):
        bm = bmesh.new()
        for i in range(n):
            ya = ys + i * pas
            for _ in range(p['greeble']):
                w, h = rnd.uniform(0.4, 1.6), rnd.uniform(0.3, 1.2)
                yy, zz = ya + rnd.uniform(0.2, pas - 0.2), rnd.uniform(0.4, H - 0.5)
                CC.cubo(bm, (s * (W + 0.07 + rnd.uniform(0.0, 0.1)), yy, zz), (0.16, w, h))
        K.obj('greeble_' + lado, CC.para_malha('gr', bm, metal), 'cenario', bevel=0.02)

    segs = {}                                    # (baia, cor, tipo) -> bmesh
    nos = {}

    def seg(i, cor, c, d):
        k = (min(max(i, 0), n - 1), cor)
        segs.setdefault(k, bmesh.new())
        CC.cubo(segs[k], c, d)

    def no(i, cor, c):
        k = (min(max(i, 0), n - 1), cor)
        nos.setdefault(k, bmesh.new())
        CC.cubo(nos[k], c, (p['no_tam'],) * 3)

    def baia(y):
        return int((y - ys) / pas)

    def trilha(plano, lado, nlin):
        """plano: 'parede' (coord2 = z), 'piso' (coord2 = x). Anda em y por baia, salta na coord2 em 90 graus."""
        for _ in range(nlin):
            cor = rnd.randint(0, 1)
            i = rnd.randint(0, n - 3)
            y = ys + i * pas
            c2 = rnd.uniform(0.5, H - 0.7) if plano == 'parede' else rnd.uniform(-W + 1.9, W - 1.9)
            lim = (0.45, H - 0.45) if plano == 'parede' else (-W + 1.9, W - 1.9)
            comp = rnd.randint(p['trilha_min'], p['trilha_max'])
            for _k in range(comp):
                if i >= n:
                    break
                y1 = ys + (i + 1) * pas
                ycorta = y1 if rnd.random() < 0.8 else y + (y1 - y) * rnd.uniform(0.4, 0.9)
                _reta(plano, lado, cor, i, y, ycorta, c2)
                y = ycorta
                if rnd.random() < 0.65 or ycorta != y1:        # salto ortogonal (vertical na parede / lateral no piso)
                    dz = rnd.choice((-1, 1)) * rnd.uniform(0.35, 1.3)
                    c2n = min(max(c2 + dz, lim[0]), lim[1])
                    _salto(plano, lado, cor, i, y, c2, c2n)
                    no(i, cor, _pt(plano, lado, y, c2))
                    no(i, cor, _pt(plano, lado, y, c2n))
                    c2 = c2n
                if ycorta == y1:
                    i += 1
            no(min(i, n - 1), cor, _pt(plano, lado, y, c2))

    def _pt(plano, lado, y, c2):
        return (lado * (W + 0.14), y, c2) if plano == 'parede' else (c2, y, 0.012)

    def _reta(plano, lado, cor, i, y0, y1, c2):
        cy, ly = (y0 + y1) / 2, abs(y1 - y0)
        if plano == 'parede':
            seg(i, cor, (lado * (W + 0.14), cy, c2), (0.03, ly, esp))
        else:
            seg(i, cor, (c2, cy, 0.012), (esp, ly, 0.02))

    def _salto(plano, lado, cor, i, y, a, b):
        c, l = (a + b) / 2, abs(b - a)
        if plano == 'parede':
            seg(i, cor, (lado * (W + 0.14), y, c), (0.03, esp, l))
        else:
            seg(i, cor, (c, y, 0.012), (l, esp, 0.02))

    for lado in (-1, 1):
        trilha('parede', lado, p['trilhas'])
    trilha('piso', 0, p['trilhas'] // 2 + 2)
    cores = (pal['luz'], acento)
    for (i, cor), b in segs.items():
        mat = led('trilha%d' % cor, cores[cor], i, p['ganho_trilho'], p['larg_onda'])
        K.obj('trilha_%02d_%d' % (i, cor), CC.para_malha('tr', b, mat), 'leds')
    for (i, cor), b in nos.items():
        mat = led('no%d' % cor, cores[cor], i, p['ganho_trilho'] * 1.6, p['larg_onda'],
                  base='0.35*base + 0.9*hat*hat + 0.7*drop')
        K.obj('no_%02d_%d' % (i, cor), CC.para_malha('no', b, mat), 'leds')


def _cabos(spec, pal, acento, p):
    """Cabos tecnicos (flag spec['cabos']; core_cabos): feixes sob o teto e cabos de parede entre os pilares."""
    import core_cabos as CB
    W, H, pas, n, ys = p['meia_larg'], p['altura'], p['passo'], p['baias'], p['y_ini']
    comp = n * pas + 6.0
    sm = spec['semente'] * 0.211
    for s in (-1, 1):
        CB.cabos('feixe_teto', (s * 1.05, ys - 3.0, H - 0.5), (0, 0, 0), (2.0, 1, 2.0), sm + s, comp=comp, led=(acento, 10), semente=spec['semente'] + s)
        CB.cabos('parede_corredor', (s * (W - 0.75), ys - 3.0, 1.9), (0, 0, 0), (2.0, 1, 2.0), sm + 0.4 * s, comp=comp, semente=spec['semente'] + 3 * s)
    CB.cabos('chicote_piso', (-1.0, ys, 0.07), (0, 0, 0), (1.5, 1, 2.0), sm + 0.9, comp=n * pas * 0.5, semente=spec['semente'] + 9)
