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
    't3': dict(   # galeria_agua (refino 12-10): no drop as lamelas APAGAM e a capa (heroi) + feixes + LED assumem
        laterais='kick*kick*(1 - 0.85*drop)',            # kick -> lamelas laterais (somem no drop: legibilidade)
        meio='caixa*caixa*(1 - 0.8*drop)',               # caixa -> porticos do meio
        filetes='hat*hat*(1 - 0.8*drop)',                # hat -> filetes do teto
        fundo='baixo*baixo + 0.25*drop',                 # baixo -> abside e nevoa do fundo
        linhas='0.5*drop', simbolo='0.35*base + 0.25*kick + 1.2*drop',   # drop -> a capa ACENDE (heroi)
        ondula='kick*kick + 0.5*baixo + 0.6*drop',       # kick -> agua ondula (anel) - verbo NOVO
        feixe='0.6*caixa*caixa + drop',                  # caixa (leve) / drop (cheio) -> feixes do teto na nevoa
        led='0.05*base + 0.6*drop',                      # onda -> LED corre na borda da agua
        faisca='drop', glitch='drop'),
    't1': dict(   # tunel_runico: original = grade (batida) -> nucleo; aqui kick -> onda de escala nos aneis
        anel='kick*kick', nucleo='0.25*base + 0.8*kick*kick + 0.9*drop', grave='baixo*baixo + 0.2*drop',
        runa='hat*hat + 0.4*drop', fragmento='caixa*caixa', explode='drop', ondula='baixo*baixo + 0.4*drop',
        feixe='hat*hat + 0.6*drop', faisca='drop', glitch='drop'),
    't2': dict(   # monolitos_fog: baixo -> monolitos SOBEM + nevoa; kick -> nucleo/magma; caixa -> aneis giram; hat -> glifos
        nucleo='0.3*base + 0.8*kick*kick + 0.9*drop', magma='0.15*base + 0.8*kick*kick + 0.5*drop',
        sobe='baixo*baixo + 0.3*drop', glifo='0.12*base + 0.9*hat*hat + 0.6*drop', explode='drop',
        anel='0.4*caixa*caixa + 0.15*drop', nevoa='0.3*base + baixo*baixo + 0.4*drop', feixe='0.35*caixa*caixa + drop',
        faisca='drop', glitch='drop'),
    't4c': dict(  # artefato_alien: kick -> veios A + luz interna; baixo -> veios B + nevoa; hat -> veios C + feixes;
                  # caixa -> satelites pulsam; onda -> grade do piso corre para fora; drop -> 8 blocos ABREM
        veio_a='0.2 + 3.2*kick*kick + 1.5*drop', veio_b='0.2 + 3.2*baixo*baixo + 1.5*drop', veio_c='0.2 + 2.0*hat*hat + 1.5*drop',
        abre='drop', luz='0.2 + 0.8*kick*kick + 0.35*baixo + 1.4*drop', satelite='caixa*caixa',
        feixe='0.7*hat*hat + 0.8*drop', nevoa='0.3*base + baixo*baixo + 0.4*drop', grade='0.03*base + 0.4*drop',
        faisca='drop', glitch='drop'),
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
    # refino 12-10: mapa do T3 reescrito EM MEMORIA (o arquivo antigo nao muda): grupos por template + lamelas mais baixas
    C3.GRUPOS.update({k: R[k] for k in ('laterais', 'meio', 'filetes', 'fundo', 'linhas', 'simbolo') if k in R})
    C3.GANHO.update(lamela_em=3.2, lamela_w=70.0, filete_em=6.0, meio_em=5.0)
    K.bands()                                                  # AUDIO_BANDS com 'onda' antes dos drivers antigos
    for nome in ('01_arquitetura', '02_simbolo', '03_luzes') if simbolo else ('01_arquitetura', '03_luzes'):
        E.carrega('lab_t3_galeria', nome).build()
    K.mundo((0, 0, 0), 1.0)
    G = C3.G
    # agua entre as canaletas (o piso antigo continua por baixo/ao lado: borda molhada)
    E.agua('agua', -2.0, 2.0, -6.0, G['fundo_y'] - 3.2, 0.025, R['ondula'], 0.35)
    # feixes do teto: 3 pares (porticos alternados), cruzando a nevoa ate a agua - menos fontes, mais fortes
    for i, y in enumerate(G['porticos'][1:6:2]):
        for s in (-1, 1):
            E.feixe('feixe_%d_%d' % (i, s), (s * 2.4, y + 0.6, G['cume'] - 0.3), (-s * 0.5, y + 2.4, 0.0),
                    pal['luz'], R['feixe'], 4200.0, 5.0)
    # LED sequencial embutido na borda da agua (corre em profundidade com a 'onda')
    for s in (-1, 1):
        E.fita_led('led_borda_%d' % s, (s * 2.03, 2.0, 0.03), (s * 2.03, G['fundo_y'] - 4, 0.03), 26, pal['luz'],
                   0.035, 9.0, R['led'])
    return G


def _t3(spec, formato, pal, rnd):
    R = REACOES['t3']
    G = _galeria(spec, formato, pal, rnd, R)
    S = G['simbolo']
    E.faiscas('faisca', (0, S['y'], S['z']), 2.4, 22, pal['luz'], rnd, R['faisca'], 0.7)   # poucas: nao competem com a capa
    E.glitch(R['glitch'], 0.018)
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
    placa = K.piso_molhado('basalto_molhado', TH['plate'], 0.55, 0.9)      # refino 12-10: piso MOLHADO (pocas espelhadas)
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
        if tipo == 'R':                                   # refino 12-10: anel de pedra pesado no 1o plano REMOVIDO
            continue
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
                # glifo = runa de 2-3 tracos (haste + diagonais), embutido na face voltada ao centro
                for t in range(rnd.randint(2, 3)):
                    ang_t = (0.0, rnd.choice((-0.7, 0.7)), rnd.choice((0.0, 1.5708)))[t]
                    comp = P['glyph_h'] * (1.0 if t == 0 else rnd.uniform(0.45, 0.7))
                    dx = 0.0 if t == 0 else rnd.uniform(-0.12, 0.12)
                    gl = K.obj('glifo_%d_%d_%d' % (i, g, t), K.caixa('glifo', (P['glyph_stroke'], 0.02, comp), gm), 'monolitos',
                               loc=(dx, -P['mono_r'] * esc * 0.87, gz + P['mono_sink'] + (0 if t == 0 else rnd.uniform(-0.15, 0.15))),
                               rot=(0, ang_t, 0))
                    gl.parent = o
    # artefato: coracao + casca de 20 paineis com frestas + 3 aneis com LED; estilhacos no drop
    # refino 12-10: tudo num PIVO escalado (heroi 1,45x maior e legivel); aneis giram (1 volta/compasso) e a caixa da um tranco
    HS = 1.45
    pivo = bpy.data.objects.new('heroi_pivo', None); K.colecao('heroi').objects.link(pivo)
    pivo.location, pivo.scale = (0, 0, az), (HS, HS, HS)

    def filho(o):
        o.parent = pivo
        return o
    core = filho(K.obj('coracao', K.malha('coracao', [], [], K.emissivo('coracao', TH['core'], R['nucleo'], 12.0, 1.5)), 'heroi'))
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
        o = filho(K.obj('painel_%d' % j, me, 'heroi', bevel=0.01))
        for k in range(3):
            K.driver(o, 'location', R['explode'], cen.normalized()[k] * 1.1, 0.0, idx=k)
    for j, (rr, (tx, tz)) in enumerate(zip(P['art_ring_r'], P['art_ring_tilt'])):
        sp = (1, -1, 1)[j] * 6.2832
        me = K.toro('anel_art_%d' % j, rr, P['art_ring_w'] / 2, met, seg=96, seg_r=8)
        led = K.toro('led_art_%d' % j, rr - 0.09, 0.025, K.led_seq('led_art_%d' % j, pal['alt'], j, 3, 9.0, 1.2, R['nucleo']))
        for nm_, me_ in (('anel_art_%d' % j, me), ('led_art_%d' % j, led)):
            o = filho(K.obj(nm_, me_, 'heroi', rot=(math.radians(90 + tx), 0, math.radians(tz))))
            K.driver(o, 'rotation_euler', 'onda + %s' % R['anel'], sp, math.radians(tz), idx=2)
    K.luz('luz_art', 'POINT', (0, 0, az), None, TH['core'], R['nucleo'], 9000.0, tam=(0.4, 0.4))
    K.luz('luz_grave', 'POINT', (0, 0, 0.6), None, pal['luz'], 'baixo*baixo + 0.3*drop', 2500.0, tam=(1.0, 1.0))
    # NEVOA BAIXA (o 'fog' do nome, rente ao piso) + poeira alta p/ os feixes + faiscas + glitch
    K.neblina('nevoa', (0, 0, 0.6), (60, 60, 1.2), TH['fog'], dens=0.012, expr=R['nevoa'], ganho=0.03, aniso=0.3)
    K.neblina('ar', (0, 0, 9), (60, 60, 16), TH['fog'], dens=0.001, expr='0.3*base + drop', ganho=0.0012, aniso=0.7)
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.9
        E.feixe('feixe_%d' % i, (math.cos(a) * 8, math.sin(a) * 8, 18), (math.cos(a) * 1.0, math.sin(a) * 1.0, 0), pal['alt'],
                R['feixe'], 7000.0, 5.0)
    E.faiscas('faisca', (0, 0, az), 3.8, 34, pal['luz'], rnd, R['faisca'], 0.8)
    E.glitch(R['glitch'], 0.015)
    sh = P['shots'][0]
    a = math.radians(85.0)                               # vao entre monolitos (62 e 108 graus, o anel de 108 saiu)
    vert = formato == '9x16'
    return K.camera((math.cos(a) * 15.0, math.sin(a) * 15.0, 3.4), (0, 0, az - 0.6), formato,
                    lente=(24.0 if vert else 30.0))


# =====================================================================  T4c -> artefato_alien
def _t4c(spec, formato, pal, rnd):
    # refino 12-10: SEM a galeria (confundia o drop). Salao escuro: piso molhado, nevoa baixa, grade de LED no piso.
    R = REACOES['t4c']
    K.bands()
    K.mundo((0.0012, 0.0016, 0.0028), 1.0)
    T = E.T4C
    r4 = random.Random(T['semente'])
    centro = Vector((0.0, 0.0, 3.0)); L = 2.6
    E.piso('piso', 30.0, 0.0)
    E.grade_led('grade', (0.0, 0.0), 9, 1.1, pal['luz'], 3.0, R['grade'])
    K.neblina('nevoa', (0, 0, 1.0), (60, 60, 2.2), (0.55, 0.62, 0.75), dens=0.018, expr=R['nevoa'], ganho=0.03, aniso=0.4)
    K.neblina('ar', (0, 0, 8.0), (60, 60, 12.0), (0.7, 0.75, 0.85), dens=0.0035, expr='0.3*drop', ganho=0.004, aniso=0.6)
    for i in range(3):                           # feixes de cima (hat/drop), cruzando o heroi
        a = math.radians(90 + 120 * i + 20)
        E.feixe('feixe_%d' % i, (math.cos(a) * 5.0, math.sin(a) * 5.0, 13.0), (math.cos(a) * 0.6, math.sin(a) * 0.6, 0.0),
                pal['luz'], R['feixe'], 5200.0, 5.5)
    K.luz('contra', 'AREA', (0.0, 7.0, 6.5), tuple(centro), pal['luz'], '0.25*base + 0.3*drop', 900.0, tam=(6.0, 2.0))
    mats = [E.pedra('T4c_Pedra_%d' % i, c, (R['veio_a'], R['veio_b'], R['veio_c'], R['veio_a'])[i], T['quente'])
            for i, c in enumerate(T['pedra'])]
    heroi = bpy.data.objects.new('T4c_Heroi', None); K.colecao('heroi').objects.link(heroi)
    heroi.location = centro; heroi.rotation_euler = (math.radians(4), math.radians(-5), math.radians(40))
    pecas = E.artefato('T4c_P', L, T['grade'], T['grandes'], heroi, mats, r4, corte=T['grade'] // 2)
    for o, p0, fora in pecas:                    # drop: os 8 blocos ABREM pelo centro (nao explodem) + fora da face
        bloco = Vector(tuple(1.0 if x >= 0 else -1.0 for x in p0))
        for k in range(3):
            K.driver(o, 'location', R['abre'], bloco[k] * T['abre'] * L + fora[k] * 0.12, o.location[k], idx=k)
    nuc = bpy.data.objects.new('T4c_Nucleo', E.cubo('T4c_Nucleo', L * 0.84, K.emissivo('T4c_Nucleo', T['quente'], R['luz'], 3.2, 0.6)))
    K.colecao('heroi').objects.link(nuc); nuc.parent = heroi
    bv = nuc.modifiers.new('chanfro', 'BEVEL'); bv.width, bv.segments = L * 0.05, 1
    K.luz('T4c_Luz', 'POINT', tuple(centro), None, T['quente'], R['luz'], 260.0, tam=(0.5, 0.5))
    K.luz('T4c_Chao', 'AREA', tuple(centro + Vector((0, 0, -2.0))), tuple(centro + Vector((0, 0, -6))), T['quente'], R['luz'], 260.0, tam=(1.4, 1.4))
    for i in range(4):                          # 4 fragmentos-satelite GIRANDO (1 volta por compasso), caixa -> pulso
        s = bpy.data.objects.new('T4c_Sat_%d' % i, None); K.colecao('heroi').objects.link(s)
        a = i * math.pi / 2 + 0.5 + r4.uniform(-0.2, 0.2); rr = 2.9 + 0.3 * (i % 2)
        s.location = centro + Vector((rr * math.cos(a), rr * math.sin(a) * 0.5, 1.2 if i % 2 else -1.0))
        s.rotation_euler = (a, a * 0.7, a * 1.3)
        E.artefato('T4c_S%d' % i, r4.uniform(0.36, 0.52), 3, 0, s, mats, r4)
        for k in range(3):
            K.driver(s, 'scale', R['satelite'], 0.35, 1.0, idx=k)
        K.driver(s, 'rotation_euler', 'onda', 6.2832 * (1 if i % 2 else -1), a * 1.3, idx=2)
    E.faiscas('faisca', tuple(centro), 2.6, 26, T['quente'], rnd, R['faisca'], 0.7)
    E.glitch(R['glitch'], 0.015)
    vert = formato == '9x16'
    az, el, d = math.radians(-16), math.radians(10), (19.0 if vert else 17.5)
    loc = centro + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    return K.camera(tuple(loc), tuple(centro - Vector((0, 0, 0.35))), formato, lente=(35.0 if vert else 50.0))


def build(spec, formato):
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    return {'t3': _t3, 't1': _t1, 't2': _t2, 't4c': _t4c}[spec['base']](spec, formato, pal, rnd)
