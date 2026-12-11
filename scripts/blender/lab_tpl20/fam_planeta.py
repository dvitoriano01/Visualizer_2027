# Familia F3 - PLANETA ALIENIGENA COM LAGO (tecnica das refs 4/5/6; so o MECANISMO - elementos, paleta, cenario SAO NOSSOS).
# Mecanismo (gatilho -> verbo -> elemento):
#   kick  -> brilho/veias do planeta principal (HEROI) e halo de atmosfera pulsam; baixo -> agua ondula (displace + bump)
#            e a neblina baixa sobe/adensa; hat -> estrelas cintilam (por estrela); caixa -> luas e luz de contorno
#   drop  -> horizonte clareia, tudo acende; onda (fase da batida) -> varredura de luz lenta na neblina (luz de contorno)
# Variacoes: paleta + semente (relevo, picos, planetas) + PRESETS por id (layout dos planetas, picos, lago).
import math, random
import bpy
from mathutils import Vector
import tpl_core as K
import tpl_params as C
import core_planeta as CP

PLANETA = dict(
    # terreno (malha com passo crescente com a distancia)
    x_max=700.0, y_max=560.0, y_min=-30.0, dx0=0.55, dx_k=0.011, dy0=0.55, dy_k=0.011, detalhe=8.0, esc_detalhe=0.09,
    lago=(0.0, 70.0, 75.0, 76.0),            # cx, cy, raio_x, raio_y da bacia (elipse)
    borda=(0.80, 1.06),                        # inicio/fim da margem (em unidades do raio)
    fundo_lago=-3.0, rolo=(2.2, 3.2), esc_rolo=0.02, esc_serra=0.0075, serra_ini=2.0, serra_fim=3.6,
    serra_alt=60.0, serra_pot=2.0, serra_dist=0.0018, piso_min=0.45,
    vao_central=70.0, n_picos_perto=12, n_picos_longe=12, n_rochas=46, pico_alt=(35.0, 90.0), pico_larg=(4.5, 10.0), lado=0,
    cam_plano=(0.0, -6.0, 1.8), cam_z0=0.6, cam_na_agua=0.88,   # camera sobre um molhe minusculo DENTRO do lago (sem lingua de terreno no 9:16)
    # camera / planetas (angulos em graus a partir da camera: az 0 = para frente, + = direita; el acima do horizonte)
    cam=(0.0, -6.0), cam_h=2.4, cam_alvo=(0.0, 120.0, 18.0), dist_planetas=1400.0,
    planetas=[dict(az=24, el=15, r=13.5, tipo='veias'), dict(az=-17, el=27, r=3.4, tipo='cratera'),
              dict(az=-34, el=12, r=1.6, tipo='bandas')],
    # ceu
    horizonte=0.9, horizonte_larg=26.0, nebulosa_esc=2.2, nebulosa_int=0.16, estrelas_esc=220.0, estrela_raio=0.11, estrela_dens=0.12,
    estrela_forca=7.0, cintila=5.0, ceu_forca=0.8, drop_horizonte=1.6, kick_horizonte=0.25,
    # agua
    agua_cor=0.07, agua_rug=0.012, ondas_esc=0.9, onda_bump=0.5, onda_bump_base=0.05, ondas_desl_esc=7.0, ondas_vel=0.012,
    onda_amp=0.55, onda_amp_base=0.02,
    # neblina baixa
    nevoa_aniso=0.4, nevoa_esc=0.018, nevoa_alt=5.0, nevoa_alt_g=6.0, nevoa_dens=0.0010, nevoa_dens_g=0.004,
    # luzes (sol = luz de chave do lado dos planetas; contorno)
    sol_chave=(5.5, 3.0), sol_contorno=2.4, sol_dir=(68.0, 16.0),
)

PRESETS = {
    'planeta_rosa': dict(macico_larg=0.95, n_picos_perto=9, estrato_mix=0.4),
    'planeta_azul': dict(lado=0, lago=(0.0, 90.0, 95.0, 92.0), pico_larg=(5.0, 11.0), n_picos_perto=9, n_picos_longe=34, serra_alt=45.0,
                         planetas=[dict(az=-4, el=8, r=15.0, tipo='bandas'), dict(az=32, el=28, r=6.5, tipo='cratera'),
                                   dict(az=-30, el=24, r=2.2, tipo='veias'), dict(az=18, el=16, r=1.1, tipo='cratera')],
                         cam_alvo=(0.0, 120.0, 14.0), nevoa_dens=0.0007, estrela_dens=0.2),
    'planeta_ambar': dict(lado=-1, lago=(0.0, 72.0, 72.0, 70.0), pico_alt=(40.0, 95.0), serra_alt=55.0, n_picos_perto=12,
                          planetas=[dict(az=-16, el=24, r=17.0, tipo='bandas', anel=True), dict(az=30, el=12, r=2.6, tipo='cratera')],
                          cam_alvo=(0.0, 120.0, 20.0), nevoa_dens=0.0008),
}


def _picos(P, rnd):
    lx, ly, ax, ay = P['lago']
    lst = []

    def anel(n, d0, d1, H, W, pw, evita):
        for _ in range(n):
            for _t in range(40):
                t, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(d0, d1)
                x, y = lx + ax * d * math.cos(t), ly + ay * d * math.sin(t)
                if evita(x, y):
                    continue
                # larguras crescem com a distancia (resolucao da malha cai); alturas tambem para manter a silhueta
                esc = 1.0 + 0.0035 * max(y, 0)
                lst.append((x, y, rnd.uniform(*H) * esc, rnd.uniform(*W) * esc, pw * rnd.uniform(0.9, 1.25)))
                break
    lado = P['lado']
    livre = lambda x, y: (abs(x) < 38 and y < 170) or (lado and x * lado < -8)
    anel(P['n_picos_perto'], 1.12, 1.7, P['pico_alt'], P['pico_larg'], 1.9, livre)
    anel(P['n_picos_longe'], 1.8, 4.2, (P['pico_alt'][0] * 1.4, P['pico_alt'][1] * 2.2), (P['pico_larg'][0] * 2.2, P['pico_larg'][1] * 2.8), 1.7,
         lambda x, y: abs(x) < P['vao_central'] or (lado and x * lado < -40))
    # rochas baixas (primeiro plano e margem)
    for _ in range(P['n_rochas']):
        for _t in range(40):
            x, y = rnd.uniform(-70, 70), rnd.uniform(-2, 60)
            d = math.hypot((x - lx) / ax, (y - ly) / ay)
            if d < 1.08 or (abs(x) < 2.5 and y < 14):
                continue
            lst.append((x, y, rnd.uniform(1.0, 5.5), rnd.uniform(1.6, 4.2), rnd.uniform(1.3, 2.0)))
            break
    return lst


def build(spec, formato):
    P = dict(PLANETA)
    P.update(PRESETS.get(spec['id'], {}))
    P.update({k: spec[k] for k in PLANETA if k in spec})
    pal = C.PALETAS[spec['paleta']]
    rnd = random.Random(spec['semente'])
    sc = bpy.context.scene
    sc.eevee.volumetric_end = 500.0
    sc.eevee.volumetric_tile_size = '4'
    sc.eevee.volumetric_samples = 96
    lx_, ly_, ax_, ay_ = P['lago']                                 # a camera fica DENTRO da bacia (d = cam_na_agua)
    P['lago'] = (lx_, ly_, ax_, max(ay_, (ly_ - P['cam'][1]) / P['cam_na_agua']))
    P['picos'] = _picos(P, rnd)

    # ---- ceu (mundo) ----
    CP.ceu(P, pal, K.grupo('hat'), K.grupo('kick'), K.grupo('drop'))

    # ---- terreno ----
    mix = lambda a, b, t: tuple(x * (1 - t) + y * t for x, y in zip(a, b))
    cor_a = mix((0.012, 0.011, 0.015), pal['nevoa'], 0.05)
    cor_b = mix((0.03, 0.028, 0.04), pal['nevoa'], 0.10)
    poeira = mix((0.10, 0.09, 0.105), pal['alt'], 0.10)
    mrocha = CP.rocha('rocha', cor_a, cor_b, poeira)
    if spec.get('textura_rocha'):              # Megascans + paleta do tema (core_texturas); sem arquivos cai no procedural acima
        import core_texturas as TX
        mrocha = TX.rocha_lib('rocha_lib', cor_a, cor_b, poeira, fallback=lambda: mrocha) or mrocha
    me, altura, (xs, ys) = CP.terreno('terreno', P, rnd, mrocha)
    K.obj('terreno', me, 'cenario')

    # ---- lago ----
    sub = (xs[(xs > -P['x_max'] * 0.55) & (xs < P['x_max'] * 0.55)], ys[(ys > -10) & (ys < P['y_max'] * 0.85)])
    CP.lago('lago', sub[0], sub[1], P, pal, K.grupo('baixo'), K.grupo('ambiente'))

    # ---- planetas (HEROI = o primeiro) ----
    cx, cy = P['cam']
    cz = altura(cx, cy) + P['cam_h']
    cam_pos = Vector((cx, cy, cz))
    for k, pl in enumerate(P['planetas']):
        az, el, r = math.radians(pl['az']), math.radians(pl['el']), math.radians(pl['r'])
        dirv = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        D = P['dist_planetas'] * (1.0 + 0.06 * k)
        raio = D * math.tan(r)
        centro = cam_pos + dirv * D
        heroi = k == 0
        grp = K.grupo('heroi') if heroi else K.grupo('caixa')
        base = pal['luz'] if (k % 2 == 0) else pal['alt']
        cor_a_p = tuple(c * 0.10 for c in base)
        cor_b_p = tuple(min(1.0, c * 1.0) for c in (pal['alt'] if heroi else base))
        m = CP.planeta_mat('planeta_%d' % k, pl['tipo'], cor_a_p, cor_b_p, base, grp, 2.2 if heroi else 1.4, 0.35, raio, rim=1.3 if heroi else 0.8,
                           semente=spec['semente'] * 3.7 + k * 11.3)
        CP.esfera('planeta_%d' % k, centro, raio, m, col='heroi' if heroi else 'planetas')
        CP.esfera('halo_%d' % k, centro, raio * 1.07, CP.halo_mat('halo_%d' % k, base, grp, 5.5 if heroi else 2.5, 0.7, pot=2.6), seg=64, col='planetas')
        if pl.get('anel'):
            _anel('anel_%d' % k, centro, raio, base, dirv, grp)

    # ---- luzes: chave em CONTRALUZ vinda do planeta heroi (contorno nos picos) + preenchimento frontal fraco ----
    kh, kt = P['sol_chave']
    p0 = P['planetas'][0]
    az0, el0 = math.radians(P['sol_dir'][0]), math.radians(P['sol_dir'][1])
    d0 = Vector((math.sin(az0) * math.cos(el0), math.cos(az0) * math.cos(el0), math.sin(el0)))
    sol = K.luz('sol_chave', 'SUN', tuple(d0 * 300 + Vector((0, 60, 0))), (0, 60, 0), pal['luz'], K.grupo('heroi'), kh, col='luzes')
    sol.data.angle = math.radians(2.5)
    ctr = K.luz('sol_contorno', 'SUN', (-120, -300, 160), (0, 60, 0), pal['alt'], K.grupo('caixa') + ' + 0.6*base', P['sol_contorno'], col='luzes')
    ctr.data.angle = math.radians(4.0)

    # ---- neblina baixa ----
    CP.nevoa_baixa('nevoa_baixa', (0, P['y_max'] * 0.4, 10), (2 * P['x_max'] * 0.5, P['y_max'] * 0.85, 40), pal['nevoa'], P, K.grupo('baixo'))

    cam = K.camera((cx, cy, cz), P['cam_alvo'], formato)
    cam.data.clip_end = 6000.0
    return cam


def _anel(nome, centro, raio, cor, dirv, grp):
    """Anel de luz/poeira: disco plano (anulo) inclinado, material semitransparente com bandas radiais emissivas."""
    import bmesh
    bm = bmesh.new()
    n = 160
    r0, r1 = raio * 1.25, raio * 1.95
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        v = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0.0)) for a, r in ((a0, r0), (a1, r0), (a1, r1), (a0, r1))]
        bm.faces.new(v)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(nome); m.use_nodes = True; m.surface_render_method = 'BLENDED'
    nt = m.node_tree
    for nn in list(nt.nodes):
        nt.nodes.remove(nn)
    N, L = nt.nodes.new, nt.links.new
    tc = N('ShaderNodeTexCoord'); ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(tc.outputs['Object'], ln.inputs[0])
    mp = N('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = r0; mp.inputs['From Max'].default_value = r1
    L(ln.outputs['Value'], mp.inputs['Value'])
    wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 14.0; wv.inputs['Distortion'].default_value = 2.0
    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3.0 / raio; ns.inputs['Detail'].default_value = 2.0
    L(tc.outputs['Object'], ns.inputs['Vector'])
    gr = N('ShaderNodeValToRGB'); e = gr.color_ramp.elements
    e[0].position, e[1].position = 0.0, 1.0
    e.new(0.3); e.new(0.55); e.new(0.62)
    for el, a in zip(e, (0.0, 0.0, 0.0, 0.0, 0.0)):
        el.color = (0, 0, 0, 1)
    gr.color_ramp.elements[0].color = (0.0, 0, 0, 1)
    L(ns.outputs['Fac'], gr.inputs['Fac'])
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*cor, 1); em.inputs['Strength'].default_value = 1.4
    tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader')
    sm = N('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = 0.6
    # opacidade = perfil radial (0 nas bordas, 1 no miolo) x ruido em bandas
    pr = N('ShaderNodeMath'); pr.operation = 'PINGPONG'; pr.inputs[1].default_value = 0.5
    L(mp.outputs['Result'], pr.inputs[0])
    pr2 = N('ShaderNodeMath'); pr2.operation = 'MULTIPLY'; pr2.inputs[1].default_value = 2.0; L(pr.outputs[0], pr2.inputs[0])
    bd = N('ShaderNodeMath'); bd.operation = 'SINE'
    bx = N('ShaderNodeMath'); bx.operation = 'MULTIPLY'; bx.inputs[1].default_value = 60.0; L(mp.outputs['Result'], bx.inputs[0]); L(bx.outputs[0], bd.inputs[0])
    ba = N('ShaderNodeMath'); ba.operation = 'MULTIPLY_ADD'; ba.inputs[1].default_value = 0.3; ba.inputs[2].default_value = 0.7; L(bd.outputs[0], ba.inputs[0])
    o1 = N('ShaderNodeMath'); o1.operation = 'MULTIPLY'; L(pr2.outputs[0], o1.inputs[0]); L(ba.outputs[0], o1.inputs[1])
    o2 = N('ShaderNodeMath'); o2.operation = 'MULTIPLY'; o2.inputs[1].default_value = 0.55; L(o1.outputs[0], o2.inputs[0])
    L(o2.outputs[0], mx.inputs['Fac']); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    ev = _drive_strength(m, em, grp)
    out = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], out.inputs['Surface'])
    me.materials.append(m)
    o = K.obj(nome, me, 'planetas', loc=centro)
    o.rotation_euler = (math.radians(68), 0.0, math.radians(-18))
    o.visible_shadow = False
    return o


def _drive_strength(m, em, grp):
    K.driver(em.inputs['Strength'], 'default_value', grp, 3.5, 0.9)
