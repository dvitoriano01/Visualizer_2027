# Familia EVOLUCAO - evolui os templates JA existentes (T1, T2, T3, T4c) sem perder profundidade/camera/reacao.
# Despacha por spec['base']; interface build(spec, formato) -> camera. Os scripts antigos sao EXECUTADOS (nao editados);
# as reacoes antigas (keyframes por analise) viram drivers sobre o AUDIO_BANDS do tpl_core (mesmo .blend, qualquer audio).
# Cada template tem um MAPA canal -> verbo proprio (dict REACOES): nem tudo reage, e nao reage igual entre templates.
import bpy, math, random
from mathutils import Vector, Matrix
import tpl_core as K
import tpl_params as C
import core_evolucao as E

REACOES = {
    't3': dict(   # galeria_agua: original = kick laterais / caixa meio / hat filetes / baixo fundo / drop linhas
        ondula='kick*kick + 0.5*baixo + 0.6*drop',       # kick -> agua ondula (anel) - verbo NOVO
        feixe='caixa*caixa + 0.7*drop',                  # caixa -> feixes do teto atravessam a nevoa
        led='0.15*base + 0.5*drop',                      # onda -> LED corre na borda da agua
        faisca='drop', glitch='drop'),
    't1': dict(   # tunel_runico: original = grade (batida) -> nucleo; aqui kick -> onda de escala nos aneis
        anel='kick*kick', nucleo='0.25*base + 0.8*kick*kick + 0.9*drop', grave='baixo*baixo + 0.2*drop',
        runa='hat*hat + 0.4*drop', fragmento='caixa*caixa', explode='drop', ondula='baixo*baixo + 0.4*drop',
        feixe='hat*hat + 0.6*drop', faisca='drop', glitch='drop'),
    't2': dict(   # monolitos_fog: baixo -> monolitos SOBEM; kick -> magma pulsa; hat -> glifos; drop -> estilhacos
        nucleo='0.3*base + 0.8*kick*kick + 0.8*drop', magma='0.25*base + kick*kick + 0.6*drop',
        sobe='baixo*baixo + 0.3*drop', glifo='0.2*base + 0.8*hat*hat + 0.5*drop', explode='drop',
        nevoa='0.4*base + baixo*baixo + 0.3*drop', feixe='caixa*caixa + 0.6*drop', faisca='drop', glitch='drop'),
    't4c': dict(  # artefato_alien: original = kick/baixo/hat nos veios, drop abre. Aqui caixa -> satelites, onda -> grade
        veio_a='0.25 + 3.2*kick*kick + 1.5*drop', veio_b='0.25 + 3.2*baixo*baixo + 1.5*drop', veio_c='0.25 + 2.0*hat*hat + 1.5*drop',
        abre='drop', luz='0.2 + 0.8*kick*kick + 0.35*baixo + 1.2*drop', satelite='caixa*caixa',
        feixe='hat*hat + 0.7*drop', ondula='kick*kick + 0.6*drop', faisca='drop', glitch='drop'),
}


# =====================================================================  T3 -> galeria_agua
def _galeria(spec, formato, pal, rnd, R, simbolo=True, tema='ultravioleta'):
    import sys
    if E.VB + '/lab_t3_galeria' not in sys.path:
        sys.path.insert(0, E.VB + '/lab_t3_galeria')
    import t3_params as C3
    C3.P['tema'], C3.P['formato'] = tema, formato
    capa = C.ROOT + '/reference/capas/GPR001_too_sweet.png'
    import os
    C3.P['capa'] = capa if os.path.exists(capa) else None     # local (fora do Git); sem ela: marca provisoria
    K.bands()                                                  # AUDIO_BANDS com 'onda' antes dos drivers antigos
    for nome in ('01_arquitetura', '02_simbolo', '03_luzes') if simbolo else ('01_arquitetura', '03_luzes'):
        E.carrega('lab_t3_galeria', nome).build()
    K.mundo((0, 0, 0), 1.0)
    G = C3.G
    # agua entre as canaletas (o piso antigo continua por baixo/ao lado: borda molhada)
    E.agua('agua', -2.0, 2.0, -6.0, G['fundo_y'] - 3.2, 0.025, R['ondula'], 0.35)
    # feixes do teto: um par por portico, cruzando a nevoa ate o piso
    for i, y in enumerate(G['porticos'][:6]):
        for s in (-1, 1):
            E.feixe('feixe_%d_%d' % (i, s), (s * 2.4, y + 0.6, G['cume'] - 0.3), (-s * 0.6, y + 2.2, 0.0),
                    pal['luz'] if i % 2 else pal['alt'], R['feixe'], 2600.0, 6.0)
    # LED sequencial embutido na borda da agua (corre em profundidade com a 'onda')
    for s in (-1, 1):
        E.fita_led('led_borda_%d' % s, (s * 2.03, 2.0, 0.03), (s * 2.03, G['fundo_y'] - 4, 0.03), 26, pal['luz'],
                   0.035, 9.0, R['led'])
    return G


def _t3(spec, formato, pal, rnd):
    R = REACOES['t3']
    G = _galeria(spec, formato, pal, rnd, R)
    S = G['simbolo']
    E.faiscas('faisca', (0, S['y'], S['z']), 2.2, 70, pal['alt'], rnd, R['faisca'])
    E.glitch(R['glitch'])
    vert = formato == '9x16'
    return K.camera((0.0, 0.0, 2.5), (0.0, 10.0, 2.5), formato, lente=24.0 if vert else 22.0, shift_y=0.13 if vert else 0.07)


# =====================================================================  T1 -> tunel_runico
def _t1(spec, formato, pal, rnd):
    R = REACOES['t1']
    E.carrega('lab_t1_tunel', 't1_lib')
    import t1_params as TP
    TH = dict(TP.THEME); TH.update(led=pal['luz'], rune_wall=pal['alt'], rim=pal['alt'])
    P = TP.PARAMS
    ctx = dict(P=P, TH=TH)
    K.bands()
    for nome in ('01_tunel', '02_terreno', '03_nucleo', '04_fraturas', '05_runas', '06_luzes_camera'):
        E.carrega('lab_t1_tunel', nome).build(ctx)
    bpy.context.view_layer.update()
    rings = ctx['rings']; n = len(rings); cy = P['core_y']
    for i, r in enumerate(rings):
        perto = 1.0 - abs(r['y'] - cy) / cy                                  # onda de escala mais forte perto do nucleo
        for k in range(3):
            K.driver(r['empty'], 'scale', '%s + %r*drop' % (R['anel'], P['drop_ring_open'] / 0.07 * perto), 0.07 * perto, 1.0, idx=k)
        for s in r['segs']:
            K.driver(s, '["glow"]', '0.3*base + 1.4*%s + 0.6*drop' % K.expr_onda(i, n, 2.0), P['led_gain'], P['led_base'])
    K.driver(ctx['heart'], '["heat"]', R['nucleo'], P['heart_kick'], P['heart_base'])
    K.driver(ctx['light'], 'energy', R['nucleo'], P['light_kick'], P['light_base'])
    K.driver(ctx['light_bass'], 'energy', R['grave'], P['bass_light_gain'], P['bass_light_base'])
    K.driver(ctx['core'], 'location', R['grave'], P['note_lift'], P['core_z'], idx=2)
    portal = Vector((0, ctx['portal_y'], P['core_z']))
    for o in ctx['frags']:
        d = (o.matrix_world.translation - portal).normalized()
        for k in range(3):
            K.driver(o, 'delta_location', '%s*%r + drop*%r' % (R['fragmento'], P['snare_dist'], P['drop_dist']), d[k], 0.0, idx=k)
        K.driver(o, '["sep"]', '%s + drop' % R['fragmento'], P['sep_glow'], 0.0)
    for o in bpy.data.objects:
        if 'pc' in o.keys():
            K.driver(o, '["glow"]', R['runa'], P['rune_flash'], P['rune_base'])
    # NOVO: agua no canal do tunel (reflete aneis e nucleo), feixes pelos vaos de cima, faiscas no drop, glitch
    fz = P['floor_z'] + 0.3
    E.agua('agua', -P['terrain_channel'], P['terrain_channel'], -4.0, cy + 8, fz, R['ondula'], 0.4)
    for i in range(2, n - 2, 4):
        y = rings[i]['y'] + P['ring_step'] / 2
        E.feixe('feixe_%d' % i, (0.0, y, 6.5), (0.0, y + 1.2, fz), pal['alt'], R['feixe'], 1800.0, 9.0)
    ctx['rim'].visible_glossy = False                    # o disco da contraluz estourava no reflexo da agua
    E.faiscas('faisca', (0, cy, P['core_z']), 2.4, 80, TH['core'], rnd, R['faisca'])
    E.glitch(R['glitch'])
    cam = ctx['cam']
    sh = P['shots'][0]
    cam.data.lens = 32.0 if formato == '16x9' else 26.0                     # user: lente x0,8 (~32 mm)
    cam.location = sh['loc']
    cam.rotation_euler = (Vector(sh['target']) - Vector(sh['loc'])).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam
    return cam


# =====================================================================  T2 -> monolitos_fog (o T2 so tinha params)
def _prisma_z(nome, pts, h, mat):
    nn = len(pts)
    v = [(x, y, 0) for x, y in pts] + [(x, y, h) for x, y in pts]
    f = [tuple(range(nn - 1, -1, -1)), tuple(range(nn, 2 * nn))] + [(i, (i + 1) % nn, (i + 1) % nn + nn, i + nn) for i in range(nn)]
    return K.malha(nome, v, f, mat)


def _t2(spec, formato, pal, rnd):
    R = REACOES['t2']
    E.carrega('lab_t2_monolitos', 't2_lib')
    import t2_params as T2
    P, TH = T2.PARAMS, dict(T2.THEMES['indigo_magma'])
    TH.update(core=pal['alt'], magma=pal['luz'], sym_base=pal['luz'])
    K.mundo(pal['fundo'], 0.5)
    az = P['art_z']
    pedra = K.painel_escuro('pedra_mono', TH['stone'], 2.0)
    placa = K.metal_escovado('basalto', TH['plate'], 0.55, 6.0)
    # chao: placas com fendas sobre um plano de magma (kick pulsa)
    K.obj('magma', K.malha('magma', [(-40, -40, -0.25), (40, -40, -0.25), (40, 40, -0.25), (-40, 40, -0.25)], [(0, 1, 2, 3)],
                           K.emissivo('magma', TH['magma'], R['magma'], 3.0, 0.2)), 'cenario')
    pl = K.caixa('placa', (1.0, 1.0, 0.5), placa)
    for ix in range(-14, 15):
        for iy in range(-14, 15):
            r = math.hypot(ix, iy)
            if r > 14.5:
                continue
            s = 1.7 + 0.06 * r
            x, y = ix * 1.85 + rnd.uniform(-0.1, 0.1), iy * 1.85 + rnd.uniform(-0.1, 0.1)
            K.obj('placa', pl, 'cenario', loc=(x, y, -0.22 + rnd.uniform(0, 0.05)),
                  rot=(rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), rnd.uniform(-0.1, 0.1)), esc=(1.7, 1.7, 1), bevel=0.03)
    E.agua('agua', -40, 40, -40, 40, -0.02, 'kick*kick + 0.5*drop', 0.25)        # poca rasa entre as placas
    # monolitos (layout do T2) com glifos emissivos que correm em sequencia (onda pelo anel)
    nm = len(P['mono_layout'])
    for i, (tipo, rr, ang, alt, esc) in enumerate(P['mono_layout']):
        a = math.radians(ang)
        if tipo == 'R':
            me = K.toro('anel_mono_%d' % i, P['ring_ro'] * esc * 0.85, 0.28, pedra, seg=48, seg_r=6)
            z0 = P['ring_ro'] * esc * 0.85 - 0.6
        else:
            lados = {'P': 6, 'O': 4, 'T': 3}[tipo]
            rb = P['mono_r'] * esc * (1.25 if tipo == 'O' else 1.0)
            me = _prisma_z('mono_%d' % i, [(math.cos(2 * math.pi * k / lados) * rb, math.sin(2 * math.pi * k / lados) * rb)
                                            for k in range(lados)], alt * esc, pedra)
            z0 = -P['mono_sink']
        o = K.obj('mono_%d' % i, me, 'monolitos', loc=(math.cos(a) * rr, math.sin(a) * rr, z0),
                  rot=(0, 0, a + math.pi / 2), bevel=P['mono_bevel'])
        K.driver(o, 'location', R['sobe'], P['bass_rise'] * (0.6 + 0.4 * (i % 3) / 2), z0, idx=2)
        if tipo != 'R':
            gm = K.led_seq('glifo_%d' % i, pal['luz'], i, nm, 10.0, 1.6, R['glifo'])
            for g in range(rnd.randint(*P['glyph_n'])):
                gz = 1.0 + g * (P['glyph_h'] + P['glyph_gap'])
                if gz > alt * esc - 1.6:
                    break
                gl = K.obj('glifo_%d_%d' % (i, g), K.caixa('glifo', (P['glyph_w'] * rnd.uniform(0.5, 1), 0.02, P['glyph_stroke']), gm),
                           'monolitos', loc=(0, -P['mono_r'] * esc * 0.87, gz + P['mono_sink']))
                gl.parent = o
    # artefato: coracao + casca de 20 paineis com frestas + 3 aneis com LED; estilhacos no drop
    core = K.obj('coracao', K.malha('coracao', [], [], K.emissivo('coracao', TH['core'], R['nucleo'], 18.0, 2.0)), 'heroi', loc=(0, 0, az))
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=P['core_r']); bm.to_mesh(core.data); bm.free()
    for p in core.data.polygons:
        p.use_smooth = True
    met = K.metal_escovado('casca', TH['metal'], 0.3)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=P['shell_r'])
    ico_v = [v.co.copy() for v in bm.verts]; ico_f = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    for j, f in enumerate(ico_f):
        cen = sum((ico_v[k] for k in f), Vector()) / 3
        pts = [cen + (ico_v[k] - cen) * P['shell_gap'] for k in f]
        nrm = cen.normalized() * P['shell_thick']
        me = K.malha('painel_%d' % j, [tuple(p) for p in pts] + [tuple(p + nrm) for p in pts],
                     [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], met)
        o = K.obj('painel_%d' % j, me, 'heroi', loc=(0, 0, az), bevel=0.01)
        for k in range(3):
            K.driver(o, 'location', R['explode'], cen.normalized()[k] * 1.4, (0, 0, az)[k], idx=k)
    for j, (rr, (tx, tz)) in enumerate(zip(P['art_ring_r'], P['art_ring_tilt'])):
        me = K.toro('anel_art_%d' % j, rr, P['art_ring_w'] / 2, met, seg=96, seg_r=8)
        K.obj('anel_art_%d' % j, me, 'heroi', loc=(0, 0, az), rot=(math.radians(90 + tx), 0, math.radians(tz)))
        led = K.toro('led_art_%d' % j, rr - 0.09, 0.025, K.led_seq('led_art_%d' % j, pal['alt'], j, 3, 9.0, 1.2, R['nucleo']))
        K.obj('led_art_%d' % j, led, 'heroi', loc=(0, 0, az), rot=(math.radians(90 + tx), 0, math.radians(tz)))
    K.luz('luz_art', 'POINT', (0, 0, az), None, TH['core'], R['nucleo'], 9000.0, tam=(0.4, 0.4))
    K.luz('luz_grave', 'POINT', (0, 0, az - 1.8), None, pal['luz'], 'baixo*baixo + 0.3*drop', 4000.0, tam=(1.0, 1.0))
    # NEVOA densa (o 'fog' do nome) + feixes de cima + faiscas + glitch
    K.neblina('nevoa', (0, 0, 7), (60, 60, 14), TH['fog'], dens=0.006, expr=R['nevoa'], ganho=0.008, aniso=0.5)
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        E.feixe('feixe_%d' % i, (math.cos(a) * 9, math.sin(a) * 9, 18), (math.cos(a) * 2, math.sin(a) * 2, 0), pal['alt'],
                R['feixe'], 5000.0, 6.0)
    E.faiscas('faisca', (0, 0, az), 3.4, 90, pal['luz'], rnd, R['faisca'])
    E.glitch(R['glitch'])
    sh = P['shots'][0]
    a = math.radians(85.0)                               # vao entre monolitos (62 e 108 graus): heroi livre
    vert = formato == '9x16'
    return K.camera((math.cos(a) * 23.0, math.sin(a) * 23.0, 3.2), (0, 0, sh['tz'] + 0.4), formato,
                    lente=(26.0 if vert else sh['lens']))


# =====================================================================  T4c -> artefato_alien
def _t4c(spec, formato, pal, rnd):
    R = REACOES['t4c']
    G = _galeria(spec, formato, pal, rnd, dict(ondula=R['ondula'], feixe=R['feixe'], led='0.15*base + 0.5*drop'),
                 simbolo=False, tema='cobalto_acido')
    T = E.T4C
    r4 = random.Random(T['semente'])
    centro = Vector((0.0, 12.0, 4.7)); L = T['lado']
    mats = [E.pedra('T4c_Pedra_%d' % i, c, (R['veio_a'], R['veio_b'], R['veio_c'], R['veio_a'])[i], T['quente'])
            for i, c in enumerate(T['pedra'])]
    heroi = bpy.data.objects.new('T4c_Heroi', None); K.colecao('heroi').objects.link(heroi)
    heroi.location = centro; heroi.rotation_euler = (math.radians(4), math.radians(-5), math.radians(40))
    pecas = E.artefato('T4c_P', L, T['grade'], T['grandes'], heroi, mats, r4, corte=T['grade'] // 2)
    for o, p0, fora in pecas:                    # drop: os 8 blocos ABREM pelo centro (nao explodem) + fora da face
        bloco = Vector(tuple(1.0 if x >= 0 else -1.0 for x in p0))
        for k in range(3):
            K.driver(o, 'location', R['abre'], bloco[k] * T['abre'] * L + fora[k] * 0.12, o.location[k], idx=k)
    nuc = bpy.data.objects.new('T4c_Nucleo', E.cubo('T4c_Nucleo', L * 0.84, K.emissivo('T4c_Nucleo', T['quente'], R['luz'], 6.0, 1.0)))
    K.colecao('heroi').objects.link(nuc); nuc.parent = heroi
    bv = nuc.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = L * 0.05, 1
    K.luz('T4c_Luz', 'POINT', tuple(centro), None, T['quente'], R['luz'], 160.0, tam=(0.5, 0.5))
    K.luz('T4c_Chao', 'AREA', tuple(centro + Vector((0, 0, -2.2))), tuple(centro + Vector((0, 0, -6))), T['quente'], R['luz'], 190.0, tam=(1.2, 1.2))
    for i in range(6):                          # satelites (mini artefatos), caixa -> pulso de escala
        s = bpy.data.objects.new('T4c_Sat_%d' % i, None); K.colecao('heroi').objects.link(s)
        a = i * math.pi / 3 + r4.uniform(-0.2, 0.2); rr = 2.4 + 0.2 * (i % 2)
        s.location = centro + Vector((rr * math.cos(a), rr * math.sin(a) * 0.6, 1.4 if i % 2 else -1.3))
        s.rotation_euler = (a, a * 0.7, a * 1.3)
        E.artefato('T4c_S%d' % i, r4.uniform(0.34, 0.6), 3, 0, s, mats, r4)
        for k in range(3):
            K.driver(s, 'scale', R['satelite'], 0.3, 1.0, idx=k)
    # grade no chao virou LED sequencial (onda corre do centro para fora)
    for k in range(7):
        for sx in (-1, 1):
            d = k * 0.75
            m = K.led_seq('grade_%d_%d' % (k, sx), pal['luz'], k, 7, 4.0, 1.5, '0.15*base + 0.5*drop')
            for a_, b_ in (((sx * d, -4.5), (sx * d, 4.5)), ((-4.5, sx * d), (4.5, sx * d))):
                a3, b3 = Vector((a_[0], a_[1], 0.06)) + Vector((0, 12, 0)), Vector((b_[0], b_[1], 0.06)) + Vector((0, 12, 0))
                dd = b3 - a3
                o = K.obj('grade', K.caixa('grade', (0.012, 0.012, dd.length), m), 'leds', loc=(a3 + b3) / 2)
                o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = dd.to_track_quat('Z', 'Y')
    E.faiscas('faisca', tuple(centro), 2.0, 70, T['quente'], rnd, R['faisca'])
    E.glitch(R['glitch'])
    az, el, d = math.radians(-12), math.radians(19), 15.5
    loc = centro + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    return K.camera(tuple(loc), tuple(centro - Vector((0, 0, 0.25))), formato, lente=(40.0 if formato == '9x16' else 50.0))


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    return {'t3': _t3, 't1': _t1, 't2': _t2, 't4c': _t4c}[spec['base']](spec, formato, pal, rnd)
