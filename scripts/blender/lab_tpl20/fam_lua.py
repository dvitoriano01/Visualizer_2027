# Familia F4 - LUA GIGANTE + GRADE DE NEON + NOTAS 3D (tecnica das refs 7-9; elementos/paleta nossos e trocaveis).
# gatilho -> verbo -> elemento:  kick -> onda circular varre a grade e a lua pulsa | baixo -> o relevo sobe e a nevoa adensa |
# caixa -> notas 'seminima' e pauta acendem | hat -> notas pequenas/estrelas brilham | drop -> tudo abre (halo da lua cresce).
# Variantes por spec: agua=True (lago espelhado c/ reflexo da lua e aneis de onda) ; nuvens=True (volume c/ contraluz da lua).
import math, random
from mathutils import Vector, Matrix
import bpy
import tpl_core as K
import tpl_params as C
import core_lua as L


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    sd = spec['semente']
    agua = spec.get('agua', False)
    nuvens = spec.get('nuvens', False)
    retrato = formato == '9x16'
    sc = bpy.context.scene

    # geometria da cena (unidades = m). Camera em (0,-4,2.4); lua ao fundo.
    R = spec.get('raio_lua', 25.0)
    lua_p = Vector((spec.get('lua_x', 0.0), 140.0, spec.get('lua_z', 40.0)))
    cy = 62.0

    L.ceu_estrelado(pal, 1.0, 130.0)
    sc.eevee.volumetric_end = 260.0

    # --- lua (esfera 192x96 suave; relevo por Bump procedural de crateras 3 escalas) ---
    mat_lua = L.material_lua('lua', pal, sd)
    me = K.malha('lua', [], [], mat_lua)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=192, v_segments=96, radius=1.0)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    lua = K.obj('lua', me, 'heroi', loc=tuple(lua_p), esc=(R, R, R))
    lua.rotation_euler = (math.radians(70), 0, 0)
    d = lua.driver_add('rotation_euler', 2).driver
    d.expression = 'frame*0.0025 + %f' % (sd * 0.7)

    # --- halo/atmosfera (billboard virado para a camera) ---
    hm = L.halo_material('lua_halo', pal, raio_rel=1.0 / (2 * 3.4))
    hv = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]
    hme = K.malha('lua_halo', hv, [(0, 1, 2, 3)], hm)
    hme.uv_layers.new()
    ho = K.obj('lua_halo', hme, 'heroi', loc=tuple(lua_p + Vector((0, -2.0, 0))), esc=(R * 3.4, 1, R * 3.4))
    ho.visible_shadow = False
    ho.visible_glossy = False if agua else True

    # --- terreno + grade ---
    mat_t = L.material_terreno('terreno', pal, sd, centro_y=cy, lago=agua)
    terr, alt_fn = L.terreno_malha('terreno', mat_t, sd, lago=agua, amp=spec.get('amp_relevo', 1.0))

    # --- agua (lago central com reflexo da lua) ---
    if agua:
        mat_a = L.agua_lua('agua', pal, cy)
        av = [(-24, 6, -0.12), (24, 6, -0.12), (24, 200, -0.12), (-24, 200, -0.12)]
        # malha subdividida para o reflexo ser estavel
        ame = K.malha('agua', [], [], mat_a)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=96, size=1.0)
        for v in bm.verts:
            v.co = (v.co.x * 24, 95 + v.co.y * 105, -0.12)
        bm.to_mesh(ame); bm.free()
        ame.materials.append(mat_a)
        for p in ame.polygons:
            p.use_smooth = True
        K.obj('agua', ame, 'cenario')

    # --- pauta curva (5 linhas) sobre a pista: caixa acende ---
    mat_pauta = K.emissivo('pauta', pal['alt'], K.grupo('caixa') + ' + 0.25*base', 7.0, 0.5)
    amp = 5.5
    for k in range(5):
        off = (k - 2) * 0.55
        pts = []
        for i in range(70):
            t = i / 69.0
            y = 12 + t * 150
            x = amp * math.sin(t * 2 * math.pi * 1.25 + sd) * (0.4 + 0.6 * t) + off * (0.5 + t * 1.6)
            z = 0.28 + (0.0 if agua else 0.0) + alt_fn(x, y) * 0.0
            pts.append((x, y, z + 0.25 * (not agua)))
        K.obj('pauta_%d' % k, L.tubo('pauta_%d' % k, pts, 0.035 + 0.012 * (y / 160.0 if False else 0) + 0.02, mat_pauta), 'pauta')

    # --- notas 3D: 3 tipos x 3 grupos (caixa grande/kick medio/hat pequeno) ---
    tipos = ['seminima', 'colcheia', 'dupla']
    pn = C.PALETAS[spec.get('paleta_notas', 'magenta' if spec['paleta'] != 'magenta' else 'ciano')]
    grupos = [('caixa', pn['luz'], K.grupo('caixa')), ('hat', pn['alt'], K.grupo('hat')), ('kick', pn['luz'], K.grupo('kick'))]
    malhas = {}
    for gname, cor, ex in grupos:
        mat_n = L.material_nota('nota_' + gname, cor, ex, 5.0, 0.07 if gname != 'hat' else 0.05)
        for t in tipos:
            malhas[(gname, t)] = L.malha_nota('nota_%s_%s' % (gname, t), t, mat_n)
    n_notas = spec.get('notas', 16)
    feitas = 0
    for i in range(n_notas * 6):
        if feitas >= n_notas:
            break
        near = rnd.random() < 0.3
        y = rnd.uniform(18, 48) if near else rnd.uniform(50, 105)
        x = rnd.uniform(-1, 1) * (8 + y * 0.45)
        z = rnd.uniform(3.5, 8.5) + y * 0.12 if near else rnd.uniform(6, 20) + y * 0.07
        gname = rnd.choices(['caixa', 'hat', 'kick'], weights=[0.45, 0.40, 0.15])[0]
        t = rnd.choice(tipos[:2] if gname == 'hat' else tipos)
        esc = (0.55 + y * 0.025) * rnd.uniform(0.7, 1.3) * (0.5 if gname == 'hat' else 1.0)
        giro, vai = (0, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.35, 0.35)), (rnd.uniform(0.04, 0.08), rnd.uniform(0, 6.3))
        # sorteio inteiro ANTES do descarte, e descarte igual nos dois formatos: a mesma nota segue o mesmo instrumento em 9x16 e 16x9 (dono, 23/12)
        if any(math.hypot(q * x / y, (z - 2.4) / y - (lua_p.z - 2.4) / lua_p.y) < 1.2 * R / lua_p.y for q in (0.5, 1.0)):
            continue
        feitas += 1
        if retrato:
            x *= 0.5
        o = K.obj('nota_%02d' % i, malhas[(gname, t)], 'notas', loc=(x, y, z), rot=giro,
                  esc=(esc,) * 3)
        d = o.driver_add('location', 2).driver
        d.expression = '%f + %f*sin(frame*%f + %f)' % (z, 0.35 * esc + 0.1, *vai)

    # --- luzes: a lua e a luz principal. key (crateras/relevo), preenchimento da pista ---
    L_key = K.luz('lz_lua_key', 'POINT', tuple(lua_p + Vector((-R * 2.4, -R * 0.9, R * 0.6))), None, (0.85, 0.92, 1.0),
                  K.grupo('heroi'), 1.3e5 * (R / 17) ** 2, tam=(3,))
    L_key.data.specular_factor = 0.0
    K.luz('lz_lua_pista', 'AREA', tuple(lua_p + Vector((0, -12, -6))), (0, cy, 0), pal['luz'], K.grupo('heroi'), 1.6e5, tam=(40, 40))
    K.luz('lz_kick', 'AREA', (0, cy - 20, 18), (0, cy, 0), pal['luz'], K.grupo('kick'), 5.0e4, tam=(30, 30))

    # --- neblina de horizonte (adensa com baixo; feixes pela luz) ---
    K.neblina('nevoa', (0, 110, 5.5), (170, 250, 14), pal['nevoa'], dens=0.0014, expr='baixo*baixo + 0.25*drop', ganho=0.0030)

    # --- nuvens volumetricas (lua_nuvens): camadas largas, a lua fica ATRAS (contraluz) ---
    if nuvens:
        mat_c = L.material_nuvem('nuvem', pal, sd, dens=spec.get('dens_nuvem', 0.9))
        for k, (cx, cyy, cz, dx, dy, dz) in enumerate([(-18, 88, 14, 80, 36, 20), (30, 70, 9, 70, 30, 14), (0, 118, 33, 130, 30, 14),
                                                      (-45, 55, 6, 50, 24, 10)]):
            me_c = K.caixa('nuvem_%d' % k, (dx, dy, dz), mat_c)
            o = K.obj('nuvem_%d' % k, me_c, 'atmosfera', loc=(cx, cyy, cz))
            o.display_type = 'BOUNDS'; o.visible_shadow = False

    # --- camera ---
    if retrato:
        cam = K.camera((0.0, -4.0, 2.2), (0.0, 80.0, 17.0), formato, lente=spec.get('lente', 22.0))
    else:
        cam = K.camera((0.0, -4.0, 2.4), (0.0, 80.0, 11.0), formato)
    # respiracao lenta de camera (dolly) - 1 quadro de prova nao e afetado
    d = cam.driver_add('location', 1).driver
    d.expression = '-4.0 + frame*0.03'
    return cam
