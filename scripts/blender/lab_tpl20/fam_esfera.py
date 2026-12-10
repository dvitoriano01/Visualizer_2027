# Familia F5 - ESFERA-HEROI sobre plateia de silhuetas (tecnica da ref 10; elementos nossos, paleta trocavel).
# gatilho -> verbo -> elemento:  kick -> pupila dilata / nucleo pulsa | onda -> regioes emissivas da casca correm ao redor (sequencia) |
# hat -> mais telas de celular acendem | caixa -> cristais brilham / feixes | baixo -> fumaca adensa e a casca 'respira' |
# drop -> a casca ABRE (modulos deslizam para fora e voltam), sem explodir.
# Variantes (spec): esfera_olho (iris radial + pupila)  e  esfera_cristal (aglomerado de cristais refratando na abertura).
import math, random
from mathutils import Vector, Matrix
import bpy, bmesh
import tpl_core as K
import tpl_params as C
import core_esfera as E


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    sd = spec['semente']
    cristal = spec['id'].endswith('cristal') or spec.get('cristal', False)
    retrato = formato == '9x16'
    sc = bpy.context.scene
    sc.eevee.volumetric_end = 120.0

    R = spec.get('raio', 10.5)
    cen = Vector((0.0, 46.0, 15.5))
    n_led = 8
    hole = 0.74 if not cristal else 0.85                 # angulo da abertura (rad)

    K.mundo(pal['fundo'], 0.35)

    # --- materiais da casca ---
    metal = K.metal_escovado('casca_metal', (0.16, 0.165, 0.18), 0.27, escala=14.0)
    costura = K.emissivo('casca_costura', pal['alt'], '0.25*base + 0.9*kick*kick + 0.7*drop + 0.5*baixo', 1.6, 0.10)
    leds = [K.led_seq('casca_led_%d' % i, pal['luz'] if i % 3 else pal['alt'], i, n_led, ganho=0.75, larg=1.6,
                      base_expr='0.15*base + 0.70*kick*kick + 0.45*drop + 0.25*caixa*caixa') for i in range(n_led)]
    mats = [metal, costura] + leds

    me, dirs, chave_dir = E.casca('casca', R, mats, n_led, sd, buraco=hole, eixo=(0, -1, 0), n=22, gap=0.16, mod=3)
    casca = K.obj('casca', me, 'heroi', loc=tuple(cen), bevel=0.012 * R)
    casca.modifiers['bevel'].segments = 2
    E.shape_abertura(casca, R, 22, 3, chave_dir, dirs, sd, desloc=0.34, expr='min(1.0, drop*drop*1.0 + 0.0*drop)')
    # 'respira' com o baixo: segunda key, escala radial leve
    sk2 = casca.shape_key_add(name='respira')
    for i, v in enumerate(me.vertices):
        sk2.data[i].co = casca.data.vertices[i].co * 1.035 if False else v.co * 1.035
    K.driver(sk2, 'value', 'min(1.0, baixo*baixo)', 1.0, 0.0)

    # --- globo interno: olho ou nucleo ---
    r_in = R * (0.93 if not cristal else 0.42)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1.0)
    gme = bpy.data.meshes.new('globo'); bm.to_mesh(gme); bm.free()
    for p in gme.polygons:
        p.use_smooth = True
    if not cristal:
        gm = E.material_olho('olho', pal, hole)
    else:
        gm = E.material_nucleo('nucleo', pal)
    gme.materials.append(gm)
    globo = K.obj('globo', gme, 'heroi', loc=tuple(cen), esc=(r_in,) * 3)

    # olhar vagando (casca e globo giram juntos e devagar)
    for o in (casca, globo):
        o.rotation_euler = (math.radians(6), 0, math.radians(-14)) if not cristal else (0, 0, 0)
        d = o.driver_add('rotation_euler', 2).driver
        d.expression = '%f + 0.18*sin(frame*0.021 + %f)' % (math.radians(-14) if not cristal else 0.0, sd)
        d2 = o.driver_add('rotation_euler', 0).driver
        d2.expression = '%f + 0.08*sin(frame*0.017)' % (math.radians(6) if not cristal else 0.0)

    # --- cristais (esfera_cristal) ---
    if cristal:
        gv = E.cristal_vidro('cristal', (pal['luz'][0] * 0.5 + 0.25, pal['luz'][1] * 0.5 + 0.25, pal['luz'][2] * 0.5 + 0.25))
        gv2 = E.cristal_vidro('cristal_b', (pal['alt'][0] * 0.5 + 0.2, pal['alt'][1] * 0.5 + 0.2, pal['alt'][2] * 0.5 + 0.2))
        cm = [E.malha_cristal('cris_%d' % i, gv if i % 2 else gv2, rnd, comp=1.0, larg=0.26 + 0.10 * (i % 3)) for i in range(6)]
        for i in range(34):
            # direcao dentro do cone frontal (-Y), mais densa no centro
            a = rnd.uniform(0, 2 * math.pi)
            t = rnd.random() ** 0.6 * 1.25
            dirv = Vector((math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a)))
            comp = rnd.uniform(0.45, 0.9) * R
            base = dirv * R * 0.25
            q = Vector((0, 0, 1)).rotation_difference(dirv)
            esc = comp
            o = K.obj('cristal_%02d' % i, cm[i % 6], 'heroi', loc=tuple(cen + base), esc=(esc, esc, esc))
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = q
            o.parent = None
        # nucleo interno brilhante entre os cristais
        for sx in (-1, 1):
            K.luz('lz_facetas_%d' % sx, 'AREA', (cen.x + sx * 9.0, cen.y - R * 1.4, cen.z + 1.5), tuple(cen), (0.85, 0.95, 1.0),
                  K.grupo('heroi') + ' + 0.6*caixa', 9.0e3, tam=(1.2, 7.0))
        K.luz('lz_cristal', 'POINT', tuple(cen + Vector((0, -R * 0.15, 0))), None, pal['alt'], K.grupo('heroi') + ' + 0.5*caixa*caixa', 2.5e4, tam=(0.8,))

    # --- luzes: o heroi ilumina a plateia (contraluz) e o proprio metal ---
    K.luz('lz_frente', 'POINT', (cen.x + 6.0, cen.y - R * 1.7, cen.z + 2.0), None, pal['luz'], K.grupo('heroi'), 2.0e4, tam=(3.0,))
    K.luz('lz_centro', 'POINT', tuple(cen), None, pal['alt'], K.grupo('heroi'), 1.4e5, tam=(1.0,), sombra=True)
    K.luz('lz_soft_a', 'AREA', (-26.0, 14.0, 24.0), tuple(cen), (1.0, 0.95, 0.9), K.grupo('ambiente'), 6.0e3, tam=(14, 14))
    K.luz('lz_soft_b', 'AREA', (26.0, 20.0, 22.0), tuple(cen), pal['luz'], K.grupo('heroi'), 8.0e3, tam=(14, 14))
    # feixes: holofotes saindo da esfera em leque, enxergados na fumaca
    for k, (ax, az) in enumerate([(-0.55, 0.45), (-0.2, 0.7), (0.25, 0.65), (0.6, 0.4)]):
        alvo = (cen.x + ax * 40, 8.0, cen.z + az * 22 - 12)
        lo = K.luz('feixe_%d' % k, 'SPOT', (cen.x + ax * 5, cen.y - R * 1.05, cen.z + 2.0), alvo, pal['alt'],
                   K.grupo('caixa') + ' + 0.2*kick*kick', 6.0e5)
        lo.data.spot_size = math.radians(14); lo.data.spot_blend = 0.6

    # --- plateia ---
    mat_pessoa = K.pbr('plateia', (0.004, 0.004, 0.005), 0.0, 0.75)
    pele = K.pbr('plateia_pele', (0.006, 0.005, 0.005), 0.0, 0.65)
    corpo_cel = K.pbr('celular_corpo', (0.01, 0.01, 0.012), 0.6, 0.3)
    tela = E.material_tela_celular('celular_tela', pal)
    pessoas = [E.malha_pessoa('pessoa_%d' % v, mat_pessoa, rnd, v) for v in range(3)]
    bracos = {}
    for ang in (14, 28, 42):
        for lado in (-1, 1):
            bracos[(ang, lado)] = E.malha_braco_celular('braco_%d_%d' % (ang, lado), pele, corpo_cel, tela, ang, lado)
    n_p = 0
    fila = 0
    y = 3.4
    pasto = []
    while y < 24.0:
        esp = 0.40 + 0.010 * y
        zc = 0.045 * y
        half = y * (0.85 if not retrato else 0.55) + 2.5
        x = -half + rnd.uniform(0, esp)
        while x < half:
            jx, jy = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.18, 0.18)
            esc = rnd.uniform(0.9, 1.18)
            alt = 1.58 + rnd.uniform(-0.1, 0.12)
            o = K.obj('p_%04d' % n_p, pessoas[rnd.randrange(3)], 'plateia', loc=(x + jx, y + jy, zc + alt), esc=(esc, esc, esc),
                      rot=(0, 0, rnd.uniform(-0.5, 0.5) + math.pi * 0.0))
            n_p += 1
            if rnd.random() < spec.get('p_celular', 0.26 + 0.004 * y):
                ang = rnd.choice((14, 28, 42)); lado = rnd.choice((-1, 1))
                ob = K.obj('b_%04d' % n_p, bracos[(ang, lado)], 'plateia', loc=(x + jx, y + jy, zc + alt), esc=(esc, esc, esc),
                           rot=(0, 0, rnd.uniform(-0.12, 0.12)))
                dd = ob.driver_add('rotation_euler', 1).driver
                dd.expression = '%f*sin(frame*%f + %f)' % (rnd.uniform(0.03, 0.12), rnd.uniform(0.05, 0.12), rnd.uniform(0, 6.3))
            x += esp * rnd.uniform(0.85, 1.2)
        y += 0.62
        fila += 1
    # chao escuro
    cm_ = K.malha('chao', [(-80, -5, 0), (80, -5, 0), (80, 120, 0), (-80, 120, 0)], [(0, 1, 2, 3)], K.pbr('chao', (0.0004, 0.0004, 0.0005), 0.0, 1.0))
    K.obj('chao', cm_, 'cenario', loc=(0, 0, -0.2))

    # --- fumaca (volume com grumos) ---
    mf = E.material_fumaca('fumaca', pal, dens=0.0025, ganho=0.0030)
    me_f = K.caixa('fumaca', (110, 100, 22), mf)
    f = K.obj('fumaca', me_f, 'atmosfera', loc=(0, 42, 9))
    f.display_type = 'BOUNDS'; f.visible_shadow = False

    # --- camera ---
    if retrato:
        cam = K.camera((0.0, -0.5, 2.9), (0.0, 46.0, 13.5), formato, lente=spec.get('lente', 22.0))
    else:
        cam = K.camera((0.0, -0.5, 2.9), (0.0, 46.0, 12.0), formato)
    d = cam.driver_add('location', 2).driver
    d.expression = '2.9 + 0.04*sin(frame*0.03)'
    print('plateia:', n_p, 'pessoas')
    return cam
