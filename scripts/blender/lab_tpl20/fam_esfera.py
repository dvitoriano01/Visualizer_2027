# Familia F5 - ESFERA-HEROI sobre plateia de silhuetas (tecnica da ref 10; elementos nossos, paleta trocavel).
# gatilho -> verbo -> elemento (estados bem diferentes entre si):
#   kick  -> pupila dilata (olho) / cristais e nucleo pulsam (cristal) + a CASCA INTEIRA pulsa (escala)
#   caixa -> FLASH EM ARCO dos modulos emissivos (a fase 'onda' diz onde o arco esta) + feixes
#   hat   -> cintilar dos celulares da plateia + filetes finos (laterais) dos modulos
#   baixo -> fumaca adensa + brilho de base (luz do palco por baixo) + casca respira
#   drop  -> a casca ABRE (modulos deslizam para fora e voltam), sem explodir.
# Variantes (spec): esfera_olho (olho realista: esclera com vasos, iris radial, pupila) e esfera_cristal (joia: cristais facetados refratando).
import math, random
from mathutils import Vector, Matrix, Quaternion
import bpy, bmesh
import tpl_core as K
import tpl_params as C
import core_esfera as E


def _led_arco(nome, cor, i, n):
    """Modulo emissivo: pilha baixa sempre + onda que corre fraca (sempre) + FLASH EM ARCO na caixa (largura 3.2 modulos) + drop."""
    onda = K.expr_onda(i, n, 1.4)
    arco = K.expr_onda(i, n, 3.4)
    expr = '0.10*base + 0.32*%s*(0.3+0.7*base) + 4.5*caixa*caixa*%s + 0.45*drop' % (onda, arco)
    return K.emissivo(nome, cor, expr, 1.0, 0.0)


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
    hole = 0.74 if not cristal else 0.95                 # angulo da abertura (rad)
    TI = 0.60                                            # raio angular da iris
    if not cristal:
        hole = 0.98

    # --- mundo de estudio: o que as superficies refletem (camera ve fundo escuro) ---
    L, A = pal['luz'], pal['alt']
    if not cristal:
        E.mundo_estudio(pal, [
            dict(n=(-0.55, -0.75, 0.50), hw=0.28, hh=0.34, cor=(1.0, 0.95, 0.88), inten=30.0, janela=True),   # janela (reflexo na cornea)
            dict(n=(0.90, -0.40, 0.15), hw=0.04, hh=0.35, cor=A, inten=7.0, expr='caixa*caixa', piso=2.0),
        ])
    else:
        E.mundo_estudio(pal, [
            dict(n=(0.10, -0.30, 0.95), hw=0.60, hh=0.45, cor=(0.85, 0.95, 1.0), inten=7.0),
            dict(n=(-0.85, -0.45, 0.20), hw=0.05, hh=0.60, cor=(0.6, 0.9, 1.0), inten=22.0, expr='caixa*caixa', piso=9.0),
            dict(n=(0.85, -0.45, 0.20), hw=0.05, hh=0.60, cor=(1.0, 0.62, 0.42), inten=18.0, expr='caixa*caixa', piso=7.0),
            dict(n=(0.0, -0.9, -0.10), hw=0.9, hh=0.06, cor=A, inten=6.0),
            dict(n=(0.0, 0.9, 0.15), hw=0.9, hh=0.35, cor=(0.9, 0.95, 1.0), inten=5.0),
        ])

    # --- materiais da casca ---
    metal = K.metal_escovado('casca_metal', (0.17, 0.175, 0.19), 0.24, escala=14.0)
    costura = K.emissivo('casca_costura', pal['alt'], '0.02*base + 1.8*hat*hat + 0.25*drop', 2.0, 0.0)
    leds = [_led_arco('casca_led_%d' % i, pal['luz'] if i % 3 else pal['alt'], i, n_led) for i in range(n_led)]
    mats = [metal, costura] + leds

    me, dirs, chave_dir = E.casca('casca', R, mats, n_led, sd, buraco=hole, eixo=(0, -1, 0), n=22, gap=0.16, mod=3)
    casca = K.obj('casca', me, 'heroi', loc=tuple(cen), bevel=0.012 * R)
    casca.modifiers['bevel'].segments = 2
    E.shape_abertura(casca, R, 22, 3, chave_dir, dirs, sd, desloc=0.34, expr='min(1.0, drop*drop*1.0 + 0.0*drop)')
    sk2 = casca.shape_key_add(name='respira')                          # baixo: a casca respira
    for i, v in enumerate(me.vertices):
        sk2.data[i].co = v.co * 1.025
    K.driver(sk2, 'value', 'min(1.0, baixo*baixo)', 1.0, 0.0)
    for i in range(3):                                                   # kick: pulso da casca inteira
        K.driver(casca, 'scale', 'kick*kick', 0.05, 1.0, idx=i)

    # --- globo interno: olho ou geoda escura + gema ---
    if not cristal:
        gme = E.globo_olho('globo', 1.0, TI, hole)
        gme.materials.append(E.material_olho('olho', pal, hole, TI))
        globo = K.obj('globo', gme, 'heroi', loc=tuple(cen), esc=(R * 0.93,) * 3)
    else:
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])                      # concava: so a metade de tras aparece (culling)
        gme = bpy.data.meshes.new('geoda'); bm.to_mesh(gme); bm.free()
        for p in gme.polygons:
            p.use_smooth = True
        mg = K.emissivo('geoda', pal['luz'], '0.06*base + 0.4*kick*kick + 0.2*drop', 0.14, 0.0, base=(0.004, 0.006, 0.012))
        mg.use_backface_culling = True
        gme.materials.append(mg)
        globo = K.obj('globo', gme, 'heroi', loc=tuple(cen), esc=(R * 0.93,) * 3)
        globo.visible_shadow = False
        globo.visible_shadow = False

    # olhar vagando (casca e globo giram juntos e devagar)
    for o in (casca, globo):
        o.rotation_euler = (math.radians(6), 0, math.radians(-14)) if not cristal else (0, 0, 0)
        d = o.driver_add('rotation_euler', 2).driver
        d.expression = '%f + 0.18*sin(frame*0.021 + %f)' % (math.radians(-14) if not cristal else 0.0, sd)
        d2 = o.driver_add('rotation_euler', 0).driver
        d2.expression = '%f + 0.08*sin(frame*0.017)' % (math.radians(6) if not cristal else 0.0)

    # --- cristais de joia (esfera_cristal) ---
    if cristal:
        gv = E.cristal_vidro('joia_a', pal, 1.9)
        gv2 = E.cristal_vidro('joia_b', pal, 2.1)
        malhas = []
        for i in range(10):
            malhas.append(E.malha_cristal('cris_%d' % i, gv if i % 2 else gv2, rnd, comp=1.0, larg=0.20 + 0.018 * (i % 5), lados=(5, 6, 6, 7)[i % 4]))
        classes = [(12, 0.85, 1.15, 1.00), (16, 0.48, 0.75, 0.85), (14, 0.20, 0.38, 0.65)]
        k = 0
        for qtd, c0, c1, esp in classes:
            for _ in range(qtd):
                a = rnd.uniform(0, 2 * math.pi)
                t = (rnd.random() ** 0.6) * 1.0
                dirv = Vector((math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a)))
                comp = rnd.uniform(c0, c1) * R
                q = Vector((0, 0, 1)).rotation_difference(dirv) @ Quaternion((0, 0, 1), rnd.uniform(0, 6.28))
                base = dirv * R * rnd.uniform(0.08, 0.22)
                o = K.obj('cristal_%02d' % k, malhas[rnd.randrange(10)], 'heroi', loc=tuple(cen + base), esc=(comp,) * 3, bevel=0.011)
                o.modifiers['bevel'].segments = 1
                o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
                for ax in range(3):                                      # kick/drop: cristais crescem um pouco
                    K.driver(o, 'scale', 'kick*kick + 1.2*drop', comp * 0.05, comp, idx=ax)
                k += 1
        # gema facetada no coracao (brilho interno)
        gema = K.obj('gema', E.malha_gema('gema', R * 0.30, rnd, E.material_nucleo('gema', pal)), 'heroi', loc=tuple(cen + Vector((0, -R * 0.02, 0))))
        gema.visible_shadow = False
        for sx, cor in ((-1, (0.65, 0.9, 1.0)), (1, (1.0, 0.7, 0.5))):
            K.luz('lz_facetas_%d' % sx, 'AREA', (cen.x + sx * 9.0, cen.y - R * 1.4, cen.z + 1.5), tuple(cen), cor,
                  K.grupo('heroi') + ' + 0.6*caixa', 9.0e3, tam=(1.2, 7.0))
        K.luz('lz_cristal', 'POINT', tuple(cen + Vector((0, -R * 0.2, 0))), None, pal['alt'], K.grupo('heroi') + ' + 0.5*caixa*caixa', 2.5e4, tam=(0.8,), sombra=False)
        # caustica falsa: foco atras da gema atravessa os cristais e risca a fumaca (feixes coloridos)
        lc = K.luz('lz_caustica', 'SPOT', tuple(cen + Vector((0, R * 0.55, 0))), tuple(cen + Vector((0, -R * 4, -R * 0.4))), pal['alt'],
                   K.grupo('heroi') + ' + 0.9*caixa*caixa', 7.0e5)
        lc.data.spot_size = math.radians(52); lc.data.spot_blend = 0.35

    # --- luzes ---
    if not cristal:
        lk = K.luz('lz_olho_key', 'AREA', (cen.x - 27.0, cen.y - R * 1.3, cen.z + 10.0), tuple(cen), (1.0, 0.93, 0.85),
              '0.22*base', 2.2e5, tam=(9, 9))
        lr = K.luz('lz_olho_rim', 'POINT', (cen.x + R * 1.5, cen.y + R * 0.9, cen.z + R * 0.9), None, pal['luz'], '0.3*base + 0.25*kick*kick + 0.3*drop', 4.0e4, tam=(1.5,))
        lk.data.volume_factor = 0.0; lr.data.volume_factor = 0.0
    K.luz('lz_frente', 'POINT', (cen.x + 6.0, cen.y - R * 1.7, cen.z + 2.0), None, pal['luz'] if cristal else (1.0, 0.85, 0.7), K.grupo('heroi') if cristal else '0.3*base', 2.0e4 if cristal else 9.0e3, tam=(3.0,))
    if cristal:
        K.luz('lz_centro', 'POINT', tuple(cen), None, pal['alt'], K.grupo('heroi'), 1.4e5, tam=(1.0,), sombra=True)
    K.luz('lz_soft_a', 'AREA', (-26.0, 14.0, 24.0), tuple(cen), (1.0, 0.95, 0.9), K.grupo('ambiente'), 6.0e3, tam=(14, 14))
    K.luz('lz_soft_b', 'AREA', (26.0, 20.0, 22.0), tuple(cen), pal['luz'], K.grupo('heroi'), 8.0e3, tam=(14, 14))
    # baixo: brilho de base (luz do palco por baixo da esfera, acende a fumaca)
    K.luz('lz_base', 'POINT', (cen.x, cen.y - R * 0.6, 1.2), None, pal['luz'], 'baixo*baixo + 0.35*drop', 2.5e4, tam=(2.0,), sombra=False)
    # feixes: holofotes saindo da esfera em leque, enxergados na fumaca
    for k, (ax, az) in enumerate([(-0.55, 0.45), (-0.2, 0.7), (0.25, 0.65), (0.6, 0.4)]):
        alvo = (cen.x + ax * 40, 8.0, cen.z + az * 22 - 12)
        lo = K.luz('feixe_%d' % k, 'SPOT', (cen.x + ax * 5, cen.y - R * 1.05, cen.z + 2.0), alvo, pal['alt'],
                   K.grupo('caixa') + ' + 0.2*kick*kick', 6.0e5)
        lo.data.spot_size = math.radians(14); lo.data.spot_blend = 0.6

    # --- plateia ---
    mat_pessoa = K.penumbra(E.material_plateia('plateia', pal), 3.0, 24.0, spec.get('penumbra', 0.4))
    pele = K.penumbra(K.pbr('plateia_pele', (0.004, 0.0035, 0.0035), 0.0, 0.7), 3.0, 24.0, spec.get('penumbra', 0.4))
    corpo_cel = K.pbr('celular_corpo', (0.01, 0.01, 0.012), 0.6, 0.3)
    tela = E.material_tela_celular('celular_tela', pal)
    NV = 6
    pessoas = [E.malha_pessoa('pessoa_%d' % v, mat_pessoa, rnd, v) for v in range(NV)]
    angs = (8, 18, 30, 42, 54)
    bracos = {}
    for ang in angs:
        for lado in (-1, 1):
            bracos[(ang, lado)] = E.malha_braco_celular('braco_%d_%d' % (ang, lado), pele, corpo_cel, tela, ang, lado)
    maos = {}
    for ang in (4, 14, 26):
        for lado in (-1, 1):
            maos[(ang, lado)] = E.malha_mao_erguida('mao_%d_%d' % (ang, lado), pele, ang, lado)
    n_p = 0
    fila = 0
    y = 3.4
    while y < 24.0:
        esp = 0.40 + 0.010 * y
        zc = 0.045 * y + rnd.uniform(-0.03, 0.05)
        half = y * 0.85 + 2.5                                             # mesma plateia nos dois formatos: so a camera muda (dono da Zentraw, 23/12)
        maos_fila = (fila % 7 == 3)                                      # uma fileira de maos erguidas
        onda_f = rnd.uniform(0, 6.3)
        x = -half + rnd.uniform(0, esp)
        while x < half:
            x += esp * rnd.uniform(0.85, 1.2)
            if rnd.random() < 0.04:
                continue                                                  # buraco na plateia
            jx, jy = rnd.uniform(-0.14, 0.14), rnd.uniform(-0.20, 0.20)
            sx = rnd.uniform(0.88, 1.2); sz = sx * rnd.uniform(0.92, 1.08)
            alt = 1.58 + max(-0.16, min(0.18, rnd.gauss(0.0, 0.07))) + (0.13 if rnd.random() < 0.10 else 0.0)
            o = K.obj('p_%04d' % n_p, pessoas[rnd.randrange(NV)], 'plateia', loc=(x + jx, y + jy, zc + alt),
                      esc=(sx, sx * rnd.uniform(0.9, 1.15), sz),
                      rot=(rnd.uniform(-0.06, 0.06), rnd.uniform(-0.07, 0.07), rnd.uniform(-0.8, 0.8)))
            n_p += 1
            lig = rnd.random()
            if maos_fila and lig < 0.78:
                for lado in ((-1, 1) if rnd.random() < 0.5 else (rnd.choice((-1, 1)),)):
                    ob = K.obj('m_%04d' % n_p, maos[(rnd.choice((4, 14, 26)), lado)], 'plateia', loc=(x + jx, y + jy, zc + alt), esc=(sx, sx, sz),
                               rot=(0, 0, rnd.uniform(-0.2, 0.2)))
                    dd = ob.driver_add('rotation_euler', 1).driver
                    dd.expression = '%f*sin(frame*%f + %f)' % (rnd.uniform(0.04, 0.10), rnd.uniform(0.05, 0.10), onda_f)
                    n_p += 1
            elif lig < spec.get('p_celular', 0.26 + 0.004 * y) + 0.07:
                if lig < 0.07:                                            # mao erguida solta (sem celular)
                    lado = rnd.choice((-1, 1))
                    ob = K.obj('m_%04d' % n_p, maos[(rnd.choice((4, 14, 26)), lado)], 'plateia', loc=(x + jx, y + jy, zc + alt), esc=(sx, sx, sz),
                               rot=(0, 0, rnd.uniform(-0.2, 0.2)))
                else:
                    ang = rnd.choice(angs); lado = rnd.choice((-1, 1))
                    ob = K.obj('b_%04d' % n_p, bracos[(ang, lado)], 'plateia', loc=(x + jx, y + jy, zc + alt), esc=(sx, sx, sz),
                               rot=(0, 0, rnd.uniform(-0.25, 0.25)))
                n_p += 1
                dd = ob.driver_add('rotation_euler', 1).driver
                dd.expression = '%f*sin(frame*%f + %f)' % (rnd.uniform(0.03, 0.12), rnd.uniform(0.05, 0.12), rnd.uniform(0, 6.3))
        y += 0.62
        fila += 1
    # chao escuro
    cm_ = K.malha('chao', [(-80, -5, 0), (80, -5, 0), (80, 120, 0), (-80, 120, 0)], [(0, 1, 2, 3)], K.pbr('chao', (0.0004, 0.0004, 0.0005), 0.0, 1.0))
    K.obj('chao', cm_, 'cenario', loc=(0, 0, -0.2))

    # --- fumaca (volume com grumos): o baixo adensa ---
    mf = E.material_fumaca('fumaca', pal, dens=0.0020, ganho=0.0045)
    me_f = K.caixa('fumaca', (110, 100, 22), mf)
    f = K.obj('fumaca', me_f, 'atmosfera', loc=(0, 42, 9))
    f.display_type = 'BOUNDS'; f.visible_shadow = False

    # --- contraluz da plateia: faz as pessoas aparecerem como silhuetas com borda de luz (penumbra) contra a nevoa ---
    K.luz('contraluz_plateia', 'AREA', (0.0, 27.0, 5.5), (0.0, -2.0, 1.8), pal['alt'], '0.55 + 0.45*base + 0.3*kick*kick', spec.get('contraluz', 1.2e4),
          tam=(80.0, 8.0), col='plateia')
    # --- camera ---
    if retrato:
        cam = K.camera((0.0, -0.5, 2.9), (0.0, 46.0, 13.5), formato, lente=spec.get('lente', 22.0))
    else:
        cam = K.camera((0.0, -0.5, 2.9), (0.0, 46.0, 12.0), formato)
    d = cam.driver_add('location', 2).driver
    d.expression = '2.9 + 0.04*sin(frame*0.03)'
    print('plateia:', n_p, 'objetos')
    return cam
