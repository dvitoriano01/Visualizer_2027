# TPL20 - CAMADA GLOBAL DE REALISMO (12-10, EXPERIMENT). Chamada por build_tpl/tpl_animar: core_realismo.aplicar(spec, cam)
# logo APOS a familia montar a cena e ANTES de K.cinema. Nao invasiva: percorre bpy.data, nao edita familias nem tpl_params.
#  1) AMBIENTE: panorama (JPG LDR da biblioteca do usuario, 4K em assets/third_party/tpl20/hdri/) como luz de preenchimento e reflexo
#     de BAIXA intensidade; invisivel para a camera (Light Path > Is Camera Ray -> fundo escuro original). Gira por template.
#  2) DESGASTE: em todo material NAO emissivo (Principled): rugosidade/cor/microrelevo moduladas por mascaras reais (Freepik grunge/
#     metal/riscos, ja reduzidas em texturas/mascaras) em triplanar (espaco do objeto) + desgaste de borda (AO invertida).
#     Pula: custom prop 'protegido'=1, emissivos, vidro/agua, volumes, materiais que ja tem imagem (cabos). Rocha -> rocha_lib (opcional).
#  3) LUZ: emissao e luzes dessaturadas (mistura com branco quente/frio), picos limitados, variacao suave ao longo do comprimento,
#     luzes de area maiores/spots mais macios, bloom mais fraco, view transform escolhido por P['view'].
# Desligar: variavel de ambiente TPL_REALISMO=0 (tudo) ou TPL_REALISMO_PARTES=amb,des,luz (so essas). TPL_VIEW=<nome> forca o view.
# Parametros: REALISMO (abaixo) e sobrescritos por C.P['realismo'] (dict parcial). Tudo falha em silencio (nunca derruba a montagem).
import bpy, os, sys, math, colorsys, re
AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
import tpl_params as C

HDRI_DIR = C.ROOT + '/assets/third_party/tpl20/hdri'
VIEWS = {                                  # nome -> (view_transform, look, exposicao extra EV)
    'neutral':    ('Khronos PBR Neutral', 'None', 0.0),
    'agx':        ('AgX', 'None', 0.5),
    'agx_punchy': ('AgX', 'AgX - Punchy', 0.6),   # AgX rende mais escuro que o Neutral: compensa +exposicao
    'agx_mhc':    ('AgX', 'AgX - Medium High Contrast', 0.6),
}
REALISMO = dict(
    view='agx_punchy',                     # ver VIEWS; C.P['view'] tem prioridade se existir
    # --- ambiente
    hdri_por_familia=dict(aneis='tunel_neon', corredor='sala_futurista', evolucao='sala_futurista', planeta='ceu_estrelado',
                          lua='lua', esfera='cidade_cyber', helice='sala_futurista'),
    hdri_por_id=dict(galeria_agua='agua_futurista'),
    hdri_forca=dict(aneis=0.30, corredor=0.35, evolucao=0.30, planeta=0.55, lua=0.55, esfera=0.30, helice=0.30),
    # --- desgaste
    desgaste=1.0,                          # 0 = nada; multiplica todos os efeitos de superficie
    rocha_lib=False,                       # troca materiais de rocha (planeta*/rocha/basalto) por core_texturas.rocha_lib
    # --- luz
    branco=0.24,                           # fracao de branco misturada na cor de emissao (nucleo de LED mais branco)
    branco_luz=0.18,                       # idem nas luzes
    branco_nevoa=0.18,
    emissao_mult=0.75, emissao_teto=14.0,  # escala e teto do Emission Strength (picos chapados)
    luz_mult=0.80, luz_teto=900.0,         # escala e teto (W) das luzes de ponto/area/spot; sol
    sol_teto=4.0,
    area_tam_mult=1.5, spot_blend_min=0.40, luz_raio_min=0.15,
    gradiente=0.10,                        # +-variacao de emissao ao longo do comprimento (ruido)
    bloom_mult=0.80,
)


def _R():
    r = dict(REALISMO)
    r.update(C.P.get('realismo', {}) or {})
    return r


def _partes():
    if os.environ.get('TPL_REALISMO', '1') == '0':
        return set()
    p = os.environ.get('TPL_REALISMO_PARTES')
    return set(x.strip() for x in p.split(',')) if p else {'amb', 'des', 'luz'}


def _no(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


# ---------------------------------------------------------------- utilidades
def _branco_para(cor, w):
    """Mistura a cor (linear) com branco FRIO se a cor e azulada, QUENTE caso contrario. w = fracao de branco."""
    r, g, b = cor[:3]
    if b >= r:
        br = (0.80, 0.92, 1.00) if g >= r else (0.96, 0.92, 1.00)     # ciano/azul: branco frio; violeta/magenta: quase neutro
    else:
        br = (1.00, 0.88, 0.70)
    return tuple(c * (1 - w) + k * w for c, k in zip((r, g, b), br))


def _escala_usuarios():
    """material -> maior escala (componente) entre os objetos que o usam (para texturar em metros no espaco do objeto)."""
    d = {}
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'CURVE', 'SURFACE'):
            continue
        s = max(abs(o.scale.x), abs(o.scale.y), abs(o.scale.z), 1e-3)
        for sl in o.material_slots:
            if sl.material:
                d[sl.material] = max(d.get(sl.material, 0.0), s)
    return d


def _bsdf(m):
    if not m.use_nodes or not m.node_tree:
        return None
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def _idx(b, nome):
    return list(b.inputs).index(b.inputs[nome])


def _emissivo(m, b):
    """True se o material emite (forca > 0 ou driver na Emission Strength) ou tem a emissao ligada a algum no."""
    es = b.inputs['Emission Strength']
    if es.is_linked or es.default_value > 0.01:
        return True
    ad = m.node_tree.animation_data
    i = _idx(b, 'Emission Strength')
    if ad:
        for d in ad.drivers:
            if ('inputs[%d]' % i) in d.data_path and b.name in d.data_path:
                return True
    return False


# ---------------------------------------------------------------- 3) LUZ
def _luz_emissao(R, escala_obj):
    n = 0
    for m in bpy.data.materials:
        b = _bsdf(m)
        if b is None or m.get('protegido') or not _emissivo(m, b):
            continue
        nt = m.node_tree
        ec, es = b.inputs['Emission Color'], b.inputs['Emission Strength']
        # (a) cor: nucleo mais branco
        if not ec.is_linked:
            cor = _branco_para(ec.default_value, R['branco'])
            ec.default_value = (*cor, 1.0)
            # (b2) variacao sutil ao longo do comprimento: cor * (1 +- g) por ruido no espaco do objeto
            if R['gradiente'] > 0:
                tc = _no(nt, 'ShaderNodeTexCoord'); mp = _no(nt, 'ShaderNodeMapping')
                s = escala_obj.get(m, 1.0)
                mp.inputs['Scale'].default_value = (s, s, s)
                ns = _no(nt, 'ShaderNodeTexNoise')
                ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = 0.9, 2.0
                rg = _no(nt, 'ShaderNodeMapRange')
                rg.inputs['From Min'].default_value, rg.inputs['From Max'].default_value = 0.30, 0.70
                rg.inputs['To Min'].default_value, rg.inputs['To Max'].default_value = 1 - R['gradiente'], 1 + R['gradiente']
                vm = _no(nt, 'ShaderNodeVectorMath'); vm.operation = 'SCALE'
                vm.inputs[0].default_value = cor
                L = nt.links.new
                L(tc.outputs['Object'], mp.inputs['Vector']); L(mp.outputs['Vector'], ns.inputs['Vector'])
                L(ns.outputs['Fac'], rg.inputs['Value']); L(rg.outputs['Result'], vm.inputs['Scale'])
                L(vm.outputs[0], ec)
        # (b) teto/escala do pico
        es.default_value = min(R['emissao_teto'], es.default_value * R['emissao_mult'])
        ad = nt.animation_data
        i = _idx(b, 'Emission Strength')
        if ad:
            for d in ad.drivers:
                if ('inputs[%d]' % i) in d.data_path and b.name in d.data_path and not d.driver.expression.startswith('min('):
                    d.driver.expression = 'min(%r, %r*(%s))' % (R['emissao_teto'], R['emissao_mult'], d.driver.expression)
        n += 1
    return n


def _luz_luzes(R):
    n = 0
    for l in bpy.data.lights:
        l.color = _branco_para(l.color, R['branco_luz'])
        teto = R['sol_teto'] if l.type == 'SUN' else R['luz_teto']
        ref = l.energy
        if l.animation_data:
            for d in l.animation_data.drivers:
                if d.data_path == 'energy':
                    mm = re.match(r'\s*([-\d.e+]+)\s*\+\s*([-\d.e+]+)\*', d.driver.expression)
                    if mm:
                        ref = max(ref, float(mm.group(2)))
        if l.type != 'SUN' and ref > 5.0e3:
            teto = 1.0e12                                                   # luz calibrada para longa distancia (feixes, contraluz): so a escala vale
        mult = 1.0 if l.type == 'SUN' else R['luz_mult']
        if l.type == 'AREA':
            l.size *= R['area_tam_mult']
            if l.shape in ('RECTANGLE', 'ELLIPSE'):
                l.size_y *= R['area_tam_mult']
        elif l.type == 'SPOT':
            l.spot_blend = max(l.spot_blend, R['spot_blend_min'])
            l.shadow_soft_size = max(l.shadow_soft_size, R['luz_raio_min'])
        elif l.type == 'POINT':
            l.shadow_soft_size = max(l.shadow_soft_size, R['luz_raio_min'])
        l.energy = min(teto, l.energy * mult)
        ad = l.animation_data
        if ad:
            for d in ad.drivers:
                if d.data_path == 'energy' and not d.driver.expression.startswith('min('):
                    d.driver.expression = 'min(%r, %r*(%s))' % (teto, mult, d.driver.expression)
        n += 1
    # neblina/volumes: cor menos saturada
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == 'PRINCIPLED_VOLUME' and not nd.inputs['Color'].is_linked:
                nd.inputs['Color'].default_value = (*_branco_para(nd.inputs['Color'].default_value, R['branco_nevoa']), 1.0)
    return n


def _view(R):
    sc = bpy.context.scene
    nome = os.environ.get('TPL_VIEW') or C.P.get('view') or R['view']
    vt, look, ev = VIEWS.get(nome, VIEWS['neutral'])
    try:
        sc.view_settings.view_transform = vt
        sc.view_settings.look = look
        sc.view_settings.exposure = C.P['exposicao'] + ev
    except Exception as e:
        print('TPL realismo: view', nome, 'falhou:', str(e)[:100], flush=True)
    b = dict(C.P.get('bloom') or dict(limiar=1.0, forca=0.5, tamanho=0.6))
    if not sc.get('realismo_bloom'):
        b['forca'] = b['forca'] * R['bloom_mult']
        C.P['bloom'] = b                      # K.cinema le C.P['bloom'] logo depois
        sc['realismo_bloom'] = 1
    return nome


# ---------------------------------------------------------------- 1) AMBIENTE
def _ambiente(spec, R):
    nome = R['hdri_por_id'].get(spec['id']) or R['hdri_por_familia'].get(spec['familia'], 'sala_futurista')
    arq = '%s/%s.jpg' % (HDRI_DIR, nome)
    if not os.path.exists(arq):
        return None
    forca = R['hdri_forca'].get(spec['familia'], 0.3)
    sc = bpy.context.scene
    w = sc.world
    if w is None:
        w = bpy.data.worlds.new('mundo'); sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    L = nt.links.new
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output), None) or _no(nt, 'ShaderNodeOutputWorld')
    orig = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].is_linked else None   # fundo original (ceu/estrelas)
    if orig is None:
        bgD = _no(nt, 'ShaderNodeBackground'); bgD.inputs['Color'].default_value = (0.002, 0.004, 0.01, 1.0)
        orig = bgD.outputs['Background']
    tc = _no(nt, 'ShaderNodeTexCoord'); mp = _no(nt, 'ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.0, 0.0, (spec.get('semente', 1) * 0.83 + 0.4) % (2 * math.pi))
    im = bpy.data.images.load(arq, check_existing=True); im.colorspace_settings.name = 'sRGB'
    et = _no(nt, 'ShaderNodeTexEnvironment', image=im); et.interpolation = 'Cubic'
    bgE = _no(nt, 'ShaderNodeBackground'); bgE.inputs['Strength'].default_value = forca
    lp = _no(nt, 'ShaderNodeLightPath'); mx = _no(nt, 'ShaderNodeMixShader')
    L(tc.outputs['Generated'], mp.inputs['Vector']); L(mp.outputs['Vector'], et.inputs['Vector'])
    L(et.outputs['Color'], bgE.inputs['Color'])
    L(lp.outputs['Is Camera Ray'], mx.inputs['Fac'])
    L(bgE.outputs['Background'], mx.inputs[1]); L(orig, mx.inputs[2])
    L(mx.outputs['Shader'], out.inputs['Surface'])
    return nome


# ---------------------------------------------------------------- 2) DESGASTE
ROCHA = ('planeta', 'rocha', 'basalto', 'pedra', 'terreno')
PULAR = ('nevoa', 'halo', 'silhueta', 'plateia', 'agua', 'vidro', 'cornea', 'fumaca', 'ar', 'portal')


def _mascara(T, m, arq, escala, vet, lo, hi):
    """Mascara 0..1 (cinza) de uma foto de grunge em triplanar duplo; contraste por MapRange(lo..hi)."""
    s = T._mascara(arq, escala, vet, m)
    if s is None:
        return None
    nt = m.node_tree
    bw = _no(nt, 'ShaderNodeRGBToBW'); nt.links.new(s, bw.inputs['Color'])
    rg = _no(nt, 'ShaderNodeMapRange', clamp=True)
    rg.inputs['From Min'].default_value, rg.inputs['From Max'].default_value = lo, hi
    nt.links.new(bw.outputs['Val'], rg.inputs['Value'])
    return rg.outputs['Result']


def _soma(nt, base, mask, k, esc_cor=False):
    """base + k*mask (escalar); base pode ser socket ou float."""
    mt = _no(nt, 'ShaderNodeMath'); mt.operation = 'MULTIPLY_ADD'; mt.inputs[1].default_value = k
    nt.links.new(mask, mt.inputs[0])
    if hasattr(base, 'node'):
        nt.links.new(base, mt.inputs[2])
    else:
        mt.inputs[2].default_value = base
    return mt.outputs[0]


def _desgaste_mat(T, m, b, s_obj, R):
    nt = m.node_tree; L = nt.links.new
    k = R['desgaste']
    metal = b.inputs['Metallic'].default_value > 0.5 and not b.inputs['Metallic'].is_linked
    esc = 1.0 / max(s_obj, 1e-3)                 # compensa a escala do objeto (textura em metros)
    tc = _no(nt, 'ShaderNodeTexCoord'); vet = tc.outputs['Object']
    sujo = _mascara(T, m, 'sujeira_a.jpg', 2.4 * esc, vet, 0.30, 0.80)       # poeira/manchas largas
    risc = _mascara(T, m, 'riscos.jpg', 1.1 * esc, vet, 0.58, 0.95)          # riscos finos (esparsos)
    mancha = _mascara(T, m, 'sujeira_b.jpg', 0.7 * esc, vet, 0.52, 0.85)     # marcas de dedo/mancha glossy
    micro = _mascara(T, m, 'metal_escovado.jpg' if metal else 'concreto_a.jpg', 0.5 * esc, vet, 0.25, 0.85)
    if sujo is None or risc is None or micro is None:
        return False
    # borda: AO invertida (convexo) quebrada pela sujeira => desgaste de tinta/pintura
    ao = _no(nt, 'ShaderNodeAmbientOcclusion'); ao.inside = True
    ao.inputs['Distance'].default_value = 0.08 * max(1.0, 0.5 * s_obj ** 0.5)
    inv = _no(nt, 'ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L(ao.outputs['AO'], inv.inputs[1])
    ed = _no(nt, 'ShaderNodeMapRange', clamp=True)
    ed.inputs['From Min'].default_value, ed.inputs['From Max'].default_value = 0.10, 0.45
    L(inv.outputs[0], ed.inputs['Value'])
    edm = _no(nt, 'ShaderNodeMath'); edm.operation = 'MULTIPLY'
    L(ed.outputs['Result'], edm.inputs[0]); L(sujo, edm.inputs[1])          # borda so onde ha 'desgaste' (quebrada)
    # rugosidade: poeira + riscos + manchas (so onde era liso) - borda (metal exposto fica mais liso)
    r = b.inputs['Roughness']
    rbase = r.links[0].from_socket if r.is_linked else r.default_value
    r1 = _soma(nt, rbase, sujo, 0.30 * k)
    r2 = _soma(nt, r1, risc, 0.14 * k)
    if mancha is not None:
        r2 = _soma(nt, r2, mancha, 0.20 * k)
    r3 = _soma(nt, r2, edm.outputs[0], -0.10 * k)
    cl = _no(nt, 'ShaderNodeClamp'); cl.inputs['Min'].default_value, cl.inputs['Max'].default_value = 0.04, 1.0
    L(r3, cl.inputs['Value']); L(cl.outputs[0], r)
    # cor: escurece com a poeira; riscos e borda clareiam; sem trocar a matiz
    c = b.inputs['Base Color']
    if not c.is_linked:
        cc = tuple(c.default_value)
        f1 = _soma(nt, 1.0, sujo, -0.30 * k)
        f2 = _soma(nt, f1, risc, 0.35 * k)
        f3 = _soma(nt, f2, edm.outputs[0], 0.45 * k)
        vm = _no(nt, 'ShaderNodeVectorMath'); vm.operation = 'SCALE'
        vm.inputs[0].default_value = (cc[0], cc[1], cc[2])
        L(f3, vm.inputs['Scale']); L(vm.outputs[0], c)
    # relevo: escovado/grao + riscos; encadeia no Normal existente (se houver)
    hh = _soma(nt, 0.0, micro, 0.6)
    hh = _soma(nt, hh, risc, 0.5)
    bp = _no(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = (0.14 if metal else 0.22) * k
    bp.inputs['Distance'].default_value = 0.004
    L(hh, bp.inputs['Height'])
    nn = b.inputs['Normal']
    if nn.is_linked:
        L(nn.links[0].from_socket, bp.inputs['Normal'])
    L(bp.outputs['Normal'], nn)
    return True


def _cores_rocha(m, b):
    """(cor_a, cor_b, poeira) do material de rocha: ColorRamp (primeiro/ultimo) ou Base Color constante."""
    rp = next((n for n in m.node_tree.nodes if n.type == 'VALTORGB'), None)
    if rp is not None:
        a, z = tuple(rp.color_ramp.elements[0].color)[:3], tuple(rp.color_ramp.elements[-1].color)[:3]
    elif not b.inputs['Base Color'].is_linked:
        a = tuple(b.inputs['Base Color'].default_value)[:3]; z = tuple(c * 1.6 for c in a)
    else:
        return None
    po = tuple(min(1.0, (x + y) * 0.5 * 1.5 + 0.03) for x, y in zip(a, z))
    return a, z, po


def _rochas(T, R, escala_obj):
    n = 0
    for o in bpy.data.objects:
        for sl in o.material_slots:
            m = sl.material
            if m is None or m.get('protegido') or not any(m.name.lower().startswith(p) for p in ROCHA):
                continue
            b = _bsdf(m)
            if b is None or _emissivo(m, b) or 'lib' in m.name:
                continue
            cs = _cores_rocha(m, b)
            if cs is None:
                continue
            novo = T.rocha_lib(m.name + '_lib', cs[0], cs[1], cs[2], fallback=lambda: None)
            if novo is not None:
                sl.material = novo; n += 1
    return n


def _desgaste(R, escala_obj):
    try:
        import core_texturas as T
    except Exception as e:
        print('TPL realismo: core_texturas indisponivel', str(e)[:80], flush=True)
        return 0, 0
    nr = _rochas(T, R, escala_obj) if R['rocha_lib'] else 0
    n = 0
    for m in list(bpy.data.materials):
        b = _bsdf(m)
        if b is None or m.get('protegido') or m.get('realismo_des') or m.users == 0:
            continue
        nl = m.name.lower()
        if any(nl.startswith(p) for p in PULAR) or _emissivo(m, b):
            continue
        if any(x.type == 'TEX_IMAGE' for x in m.node_tree.nodes):
            continue                                                        # ja texturizado (cabos, capa, rocha_lib)
        if b.inputs['Transmission Weight'].default_value > 0.3 or b.inputs['Alpha'].default_value < 0.99:
            continue
        try:
            if _desgaste_mat(T, m, b, escala_obj.get(m, 1.0), R):
                m['realismo_des'] = 1; n += 1
        except Exception as e:
            print('TPL realismo: desgaste falhou em', m.name, str(e)[:100], flush=True)
    return n, nr


# ---------------------------------------------------------------- entrada
def aplicar(spec, cam=None):
    P = _partes()
    if not P:
        print('TPL realismo: DESLIGADO (TPL_REALISMO=0)', flush=True)
        return
    R = _R()
    esc = _escala_usuarios()
    info = []
    try:
        if 'amb' in P:
            info.append('hdri=%s' % _ambiente(spec, R))
        if 'des' in P:
            n, nr = _desgaste(R, esc)
            info.append('desgaste=%d rocha_lib=%d' % (n, nr))
        if 'luz' in P:
            ne, nl = _luz_emissao(R, esc), _luz_luzes(R)
            info.append('emissivos=%d luzes=%d view=%s' % (ne, nl, _view(R)))
    except Exception as e:
        import traceback; traceback.print_exc()
        print('TPL realismo: parcial:', str(e)[:120], flush=True)
    print('TPL realismo:', spec['id'], ' '.join(info), flush=True)
