# Familia F1 - TUNEL DE ANEIS (tecnica da ref 1: aneis concentricos de LED + raios + palco no fundo, piso refletindo).
# Mecanismo (gatilho -> verbo -> elemento): kick -> pulso nos aneis; onda (fase da batida) -> LED corre em profundidade;
# baixo -> neblina densa; drop -> tudo acende + feixes. Elementos, paleta e cenario sao NOSSOS e trocaveis.
import math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    n = spec.get('aneis', 22)
    R, zc, passo, y0 = 3.6, 2.15, 2.4, 2.0
    comp = n * passo

    K.mundo(pal['fundo'], 1.0)
    metal = K.metal_escovado('metal_aneis', (0.10, 0.105, 0.12), 0.30)
    casca_m = K.painel_escuro('casca', (0.016, 0.018, 0.024))
    piso_m = K.piso_molhado('piso', (0.010, 0.011, 0.015), poca=0.55)

    # casca do tunel (reflete a luz dos LEDs; sem ela os aneis flutuam no preto)
    K.obj('casca', K.cilindro_interno('casca', R + 0.55, comp + 16, casca_m, y0=y0 - 12.0), 'cenario', loc=(0, 0, zc))

    # piso: placas de alturas ligeiramente diferentes (degraus de milimetros) - quebra o espelho perfeito
    me = K.malha('piso_placas', [], [], piso_m)
    import bmesh
    bm = bmesh.new()
    lx, ly = 18, int((comp + 24) / 1.2)
    for ix in range(lx):
        for iy in range(ly):
            x0, y1 = -10.8 + ix * 1.2, y0 - 14.0 + iy * 1.2
            h = rnd.uniform(-0.02, 0.05) if rnd.random() < 0.35 else 0.0
            vs = [bm.verts.new(p) for p in ((x0, y1, h), (x0 + 1.17, y1, h), (x0 + 1.17, y1 + 1.17, h), (x0, y1 + 1.17, h),
                                            (x0, y1, -0.4), (x0 + 1.17, y1, -0.4), (x0 + 1.17, y1 + 1.17, -0.4), (x0, y1 + 1.17, -0.4))]
            for f in ((0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    K.obj('piso', me, 'cenario', bevel=0.012)

    # aneis: toro metalico + toro fino de LED (material proprio por anel -> sequencia em profundidade)
    me_metal = K.toro('toro_metal', R, 0.16, metal)
    me_led_cache = {}
    for i in range(n):
        y = y0 + i * passo
        led = K.led_seq('led_anel_%02d' % i, pal['luz'] if i % 3 else pal['alt'], i, n, ganho=10.0, larg=2.2)
        me_led = K.toro('toro_led_%02d' % i, R - 0.02, 0.055, led)
        rot = (0, 0, 0)          # o toro ja nasce no plano XZ (eixo = Y)
        K.obj('anel_%02d' % i, me_metal, 'aneis', loc=(0, y, zc), rot=rot, bevel=0)
        K.obj('led_%02d' % i, me_led, 'leds', loc=(0, y, zc - 0.0), rot=rot)
        # segundo aro interno mais fino (profundidade/escala)
        me_led2 = K.toro('toro_led2_%02d' % i, R - 0.38, 0.03, led)
        K.obj('led2_%02d' % i, me_led2, 'leds', loc=(0, y, zc), rot=rot)

    # barras longitudinais na casca: um segmento por vao entre aneis, cada um no seu LED (corre em profundidade)
    ang = [math.radians(a) for a in range(-30, 211, 20)]
    for i in range(n - 1):
        led = K.led_seq('led_barra_%02d' % i, pal['alt'] if i % 2 else pal['luz'], i, n, ganho=7.0, larg=3.0)
        seg = K.caixa('barra', (0.07, passo * 0.62, 0.07), led)
        for k, a in enumerate(ang):
            r = R + 0.28
            K.obj('barra_%02d_%02d' % (i, k), seg, 'leds', loc=(math.cos(a) * r, y0 + i * passo + passo / 2, zc + math.sin(a) * r),
                  rot=(0, -a + math.pi / 2, 0))

    # palco no fundo: plataforma + anel de luz + disco emissivo (elemento principal; 'heroi')
    yp = y0 + comp + 3.0
    plat = K.obj('palco', K.malha('palco', [], [], metal), 'heroi', loc=(0, yp, 0.0))
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=2.7, radius2=2.55, depth=0.5)
    bm.to_mesh(plat.data); bm.free()
    plat.location.z = 0.25
    for p in plat.data.polygons:
        p.use_smooth = True
    me_halo = K.toro('halo', 2.6, 0.06, K.emissivo('halo_palco', pal['luz'], K.grupo('heroi'), 9.0))
    me_halo.transform(Matrix.Rotation(math.radians(90), 4, 'X'))      # toro nasce em XZ; deitar no piso
    K.obj('halo_palco', me_halo, 'heroi', loc=(0, yp, 0.52))
    disco = K.malha('disco', [], [], K.emissivo('disco_palco', pal['alt'], K.grupo('heroi'), 2.2))
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=2.4)
    bm.to_mesh(disco); bm.free()
    K.obj('disco_palco', disco, 'heroi', loc=(0, yp, 0.505))

    # luzes: feixes no tunel (kick) + contraluz do palco (heroi) para a neblina ter o que espalhar
    for i in range(1, n, 3):
        K.luz('lz_%02d' % i, 'AREA', (0, y0 + i * passo, zc + R - 0.4), (0, y0 + i * passo + 1.5, 0.0), pal['luz'],
              K.grupo('kick'), 900.0, tam=(1.2, 3.0))
    K.luz('lz_palco', 'AREA', (0, yp - 0.2, 3.2), (0, yp - 8, 1.0), pal['alt'], K.grupo('heroi'), 1800.0, tam=(5, 5))
    K.neblina('nevoa', (0, y0 + comp / 2 - 5, zc), (R * 2.1, comp + 24, R * 2.0), pal['nevoa'], dens=0.0025, ganho=0.015)

    if spec.get('cabos'):
        cabos(spec, pal, n, passo, y0, zc, R, comp, yp)
    cam = K.camera((0.0, -8.5, 1.45), (0.0, y0 + comp, 2.1), formato)
    return cam


def cabos(spec, pal, n, passo, y0, zc, R, comp, yp):
    """Cabos tecnicos (flag spec['cabos']; core_cabos): feixes no teto do tunel, bandeja sobre o palco, chicote junto ao piso."""
    import core_cabos as CB
    o = spec['cabos'] if isinstance(spec['cabos'], dict) else {}
    sm = spec['semente'] * 0.173
    for s in (-1, 1):                                   # feixes suspensos sob os aneis (LED de cabo na cor alt)
        CB.cabos('feixe_teto', (s * 1.4, y0 - 4.0, zc + R - 1.65), (0, 0, 0), (2.2, 1, 2.2), sm + s, comp=comp + 8.0,
                 led=(pal['alt'], 10), semente=spec['semente'] + s)
        CB.cabos('chicote_piso', (s * 2.7, y0 + 1.0, 0.07), (0, 0, 0), (2.2, 1, 2.2), sm + 0.31 * s, comp=comp * 0.8, semente=spec['semente'] + 2 * s)
    CB.cabos('bandeja', (2.2, yp - 11.0, 4.3), (0, 0, 0), (2.2, 1, 2.2), sm + 0.5, comp=12.0, semente=spec['semente'])
    CB.cabos('descida_plateia', (2.2, yp + 0.9, 0.0), (0, 0, 0), (2.2, 1, 2.2), sm + 0.7, comp=4.3, semente=spec['semente'] + 5)
