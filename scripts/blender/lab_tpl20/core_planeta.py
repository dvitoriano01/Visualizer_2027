# TPL20 - helpers da familia PLANETA: terreno procedural (picos), ceu estrelado com nebulosa, planetas com atmosfera,
# agua com ondulacao reativa, neblina baixa com altura reativa. So geometria/material novos; luz/camera/agua base = tpl_core.
# Tudo recebe parametros (dict) - nada de valor de cena solto aqui. Tecnica das refs 4/5/6 (so mecanismo, nao a estetica).
import math
import numpy as np
import bpy
from mathutils import noise, Vector
import tpl_core as K


def _no(m, tipo, **kw):
    n = m.node_tree.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _val(m, expr, ganho=1.0, piso=0.0):
    """No 'Value' cujo valor e um driver sobre os canais do AUDIO_BANDS (para entrar em qualquer cadeia de nos)."""
    n = m.node_tree.nodes.new('ShaderNodeValue')
    K.driver(n.outputs[0], 'default_value', expr, ganho, piso)
    return n


def _eixo(m, d0, k, ini=0.0, sim=True):
    v = [ini]
    while v[-1] < m:
        v.append(v[-1] + d0 + k * (v[-1] - ini))
    v = np.array(v)
    return np.concatenate([-v[:0:-1], v]) if sim else v


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------- terreno ----------------
def terreno(nome, P, rnd, mat):
    """Malha de resolucao crescente com a distancia (65k verts); relevo = bacia do lago + serras ridged + picos gaussianos
    em potencia + rochas baixas. Retorna (objeto-malha, funcao de altura amostrada em (x,y) via grade)."""
    xs = _eixo(P['x_max'], P['dx0'], P['dx_k'])
    ys = _eixo(P['y_max'], P['dy0'], P['dy_k'], ini=P['y_min'], sim=False)
    X, Y = np.meshgrid(xs, ys)
    lx, ly, ax, ay = P['lago']
    d = np.hypot((X - lx) / ax, (Y - ly) / ay)
    s = smooth(P['borda'][0], P['borda'][1], d)
    off = rnd.uniform(0, 100)

    def campo(fn, sc):
        return np.array([fn(Vector((x * sc + off, y * sc, 0.0))) for x, y in zip(X.ravel(), Y.ravel())]).reshape(X.shape)
    fb = campo(lambda p: noise.fractal(p, 0.7, 2.0, 5), P['esc_rolo'])
    fb2 = campo(lambda p: noise.fractal(p, 0.8, 2.0, 4), P['esc_rolo'] * 6.0)
    rid = campo(lambda p: noise.ridged_multi_fractal(p, 1.0, 2.1, 6, 0.95, 1.8), P['esc_serra'])
    rid = np.clip(rid / max(np.percentile(rid, 96), 1e-6), 0, 1.3)
    det = campo(lambda p: noise.ridged_multi_fractal(p, 1.0, 2.0, 4, 0.9, 1.6), P['esc_detalhe'])
    det = np.clip(det / max(np.percentile(det, 96), 1e-6), 0, 1.2)
    mont = smooth(P['serra_ini'], P['serra_fim'], d)
    h = s * (P['rolo'][0] + P['rolo'][1] * fb) + (1 - s) * (P['fundo_lago'] + 0.5 * fb2)
    h = h + mont * rid ** P['serra_pot'] * P['serra_alt'] * (1.0 + P['serra_dist'] * np.maximum(Y, 0))
    # picos (gaussiana em potencia, silhueta serrilhada por modulacao angular)
    for (px, py, Hs, w, pw) in P['picos']:
        dx, dy = X - px, Y - py
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        w_ef = w * (0.72 + 0.28 * np.cos(rnd.randint(3, 7) * th + rnd.uniform(0, 6.28)))
        prof = np.clip(1.0 - r / w_ef, 0, 1) ** pw
        h = np.maximum(h, np.where(d > P['borda'][1] - 0.05, Hs * prof * (0.85 + 0.3 * rid), -99))
    h = h + det * P['detalhe'] * smooth(1.5, 14.0, h) * np.where(d > 1.0, 1.0, 0.0)
    h = np.maximum(h, np.where(d > 1.05, P['piso_min'], -99))
    cx, cy, cr = P['cam_plano']
    h = h + (P['cam_z0'] - h) * np.exp(-(np.hypot(X - cx, Y - cy) / cr) ** 2)
    ny, nx = X.shape
    verts = np.stack([X, Y, h], -1).reshape(-1, 3).tolist()
    idx = np.arange(ny * nx).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()
    me = K.malha(nome, [tuple(v) for v in verts], [tuple(f) for f in faces], mat)
    for p in me.polygons:
        p.use_smooth = True

    def altura(x, y):
        i = int(np.clip(np.searchsorted(xs, x), 0, nx - 1)); j = int(np.clip(np.searchsorted(ys, y), 0, ny - 1))
        return float(h[j, i])
    return me, altura, (xs, ys)


def rocha(nome, cor_a, cor_b, cor_poeira, escala=0.03):
    """Rocha estratificada: faixas em Z distorcidas por ruido, poeira nas faces planas (normal.z), cracks Voronoi no relevo,
    rugosidade variavel. Parametros de cor vem da paleta."""
    m = K.pbr(nome, cor_a, 0.0, 0.8)
    b = m.node_tree.nodes['Principled BSDF']
    L = m.node_tree.links.new
    tc = _no(m, 'ShaderNodeTexCoord'); ge = _no(m, 'ShaderNodeNewGeometry'); sp = _no(m, 'ShaderNodeSeparateXYZ')
    ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.12; ns.inputs['Detail'].default_value = 6.0
    ns.inputs['Distortion'].default_value = 0.6
    wv = _no(m, 'ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.wave_profile = 'SAW'
    wv.inputs['Scale'].default_value = escala; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 2.0
    cr = _no(m, 'ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*cor_a, 1); cr.color_ramp.elements[1].color = (*cor_b, 1)
    sp_z = _no(m, 'ShaderNodeSeparateXYZ')
    pz = _no(m, 'ShaderNodeMapRange'); pz.inputs['From Min'].default_value = 0.35; pz.inputs['From Max'].default_value = 0.85
    mx = _no(m, 'ShaderNodeMix'); mx.data_type = 'RGBA'
    vo = _no(m, 'ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 0.9
    n2 = _no(m, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 5.0; n2.inputs['Detail'].default_value = 5.0
    ad = _no(m, 'ShaderNodeMath'); ad.operation = 'ADD'
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 1.2
    rr = _no(m, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.55; rr.inputs['To Max'].default_value = 0.95
    L(tc.outputs['Object'], ns.inputs['Vector']); L(tc.outputs['Object'], wv.inputs['Vector'])
    L(ns.outputs['Fac'], wv.inputs['Phase Offset'])
    L(wv.outputs['Fac'], cr.inputs['Fac'])
    L(ge.outputs['Normal'], sp_z.inputs['Vector']); L(sp_z.outputs['Z'], pz.inputs['Value'])
    mx.inputs['B'].default_value = (*cor_poeira, 1)
    L(cr.outputs['Color'], mx.inputs['A']); L(pz.outputs['Result'], mx.inputs['Factor'])
    L(mx.outputs['Result'], b.inputs['Base Color'])
    L(tc.outputs['Object'], vo.inputs['Vector']); L(tc.outputs['Object'], n2.inputs['Vector'])
    L(vo.outputs['Distance'], ad.inputs[0]); L(n2.outputs['Fac'], ad.inputs[1])
    L(ad.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    L(n2.outputs['Fac'], rr.inputs['Value']); L(rr.outputs['Result'], b.inputs['Roughness'])
    return m


# ---------------- ceu ----------------
def ceu(P, pal, hat_expr, kick_expr, drop_expr):
    """Mundo procedural: degrade (zenite escuro -> horizonte luminoso), nebulosa de ruido, estrelas Voronoi com brilho
    aleatorio por estrela. hat -> cintilacao; drop -> clareia o horizonte; kick -> pulso leve do horizonte."""
    w = bpy.data.worlds.new('ceu'); w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N = nt.nodes.new
    L = nt.links.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs['Vector'])
    # degrade vertical
    g = N('ShaderNodeValToRGB'); e = g.color_ramp.elements
    e.new(0.5)
    e[0].position, e[1].position, e[2].position = 0.0, 0.16, 0.7
    e[0].color = (*[c * P['horizonte'] for c in pal['nevoa']], 1)
    e[1].color = (*[c * 0.18 for c in pal['nevoa']], 1)
    e[2].color = (*[c for c in pal['fundo']], 1)
    L(sp.outputs['Z'], g.inputs['Fac'])
    # nebulosa
    nb = N('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = P['nebulosa_esc']; nb.inputs['Detail'].default_value = 10.0
    nb.inputs['Distortion'].default_value = 0.9
    L(tc.outputs['Generated'], nb.inputs['Vector'])
    nr = N('ShaderNodeValToRGB'); nr.color_ramp.elements[0].position = 0.42; nr.color_ramp.elements[1].position = 0.78
    nr.color_ramp.elements[0].color = (0, 0, 0, 1); nr.color_ramp.elements[1].color = (*[c * P['nebulosa_int'] for c in pal['luz']], 1)
    L(nb.outputs['Fac'], nr.inputs['Fac'])
    # estrelas
    vo = N('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = P['estrelas_esc']
    L(tc.outputs['Generated'], vo.inputs['Vector'])
    pt = N('ShaderNodeMath'); pt.operation = 'LESS_THAN'; pt.inputs[1].default_value = P['estrela_raio']
    L(vo.outputs['Distance'], pt.inputs[0])
    rc = N('ShaderNodeSeparateColor'); L(vo.outputs['Color'], rc.inputs['Color'])
    thr = N('ShaderNodeMath'); thr.operation = 'GREATER_THAN'; thr.inputs[1].default_value = 1.0 - P['estrela_dens']
    L(rc.outputs['Red'], thr.inputs[0])
    pk = N('ShaderNodeMath'); pk.operation = 'MULTIPLY'; L(pt.outputs[0], pk.inputs[0]); L(thr.outputs[0], pk.inputs[1])
    # brilho por estrela (verde) x cintilacao (hat * azul)
    br = N('ShaderNodeMath'); br.operation = 'POWER'; br.inputs[1].default_value = 2.0; L(rc.outputs['Green'], br.inputs[0])
    hv = N('ShaderNodeValue'); K.driver(hv.outputs[0], 'default_value', hat_expr, P['cintila'], 0.0)
    tw = N('ShaderNodeMath'); tw.operation = 'MULTIPLY'; L(hv.outputs[0], tw.inputs[0]); L(rc.outputs['Blue'], tw.inputs[1])
    tw1 = N('ShaderNodeMath'); tw1.operation = 'ADD'; tw1.inputs[1].default_value = 1.0; L(tw.outputs[0], tw1.inputs[0])
    sb = N('ShaderNodeMath'); sb.operation = 'MULTIPLY'; L(br.outputs[0], sb.inputs[0]); L(tw1.outputs[0], sb.inputs[1])
    st = N('ShaderNodeMath'); st.operation = 'MULTIPLY'; L(pk.outputs[0], st.inputs[0]); L(sb.outputs[0], st.inputs[1])
    s2 = N('ShaderNodeMath'); s2.operation = 'MULTIPLY'; s2.inputs[1].default_value = P['estrela_forca']; L(st.outputs[0], s2.inputs[0])
    # horizonte reativo (drop/kick)
    gl = N('ShaderNodeMath'); gl.operation = 'SUBTRACT'; gl.inputs[1].default_value = 0.0; L(sp.outputs['Z'], gl.inputs[0])
    g2 = N('ShaderNodeMath'); g2.operation = 'POWER'; g2.inputs[1].default_value = 2.0; L(gl.outputs[0], g2.inputs[0])
    g3 = N('ShaderNodeMath'); g3.operation = 'MULTIPLY'; g3.inputs[1].default_value = -P['horizonte_larg']; L(g2.outputs[0], g3.inputs[0])
    g4 = N('ShaderNodeMath'); g4.operation = 'EXPONENT'; L(g3.outputs[0], g4.inputs[0])
    dv = N('ShaderNodeValue'); K.driver(dv.outputs[0], 'default_value', drop_expr, P['drop_horizonte'], 0.0)
    kv = N('ShaderNodeValue'); K.driver(kv.outputs[0], 'default_value', kick_expr, P['kick_horizonte'], 1.0)
    gd = N('ShaderNodeMath'); gd.operation = 'MULTIPLY'; L(dv.outputs[0], gd.inputs[0]); L(g4.outputs[0], gd.inputs[1])
    gk = N('ShaderNodeMath'); gk.operation = 'MULTIPLY'; L(kv.outputs[0], gk.inputs[0]); L(g4.outputs[0], gk.inputs[1])
    gk2 = N('ShaderNodeMath'); gk2.operation = 'ADD'; L(gd.outputs[0], gk2.inputs[0]); L(gk.outputs[0], gk2.inputs[1])
    hc = N('ShaderNodeVectorMath'); hc.operation = 'SCALE'; hc.inputs['Vector'].default_value = tuple(c * P['horizonte'] for c in pal['alt'])
    L(gk2.outputs[0], hc.inputs['Scale'])
    # soma
    a1 = N('ShaderNodeMix'); a1.data_type = 'RGBA'; a1.blend_type = 'ADD'; a1.inputs['Factor'].default_value = 1.0
    L(g.outputs['Color'], a1.inputs['A']); L(nr.outputs['Color'], a1.inputs['B'])
    a2 = N('ShaderNodeMix'); a2.data_type = 'RGBA'; a2.blend_type = 'ADD'; a2.inputs['Factor'].default_value = 1.0
    L(a1.outputs['Result'], a2.inputs['A']); L(hc.outputs['Vector'], a2.inputs['B'])
    a3 = N('ShaderNodeMix'); a3.data_type = 'RGBA'; a3.blend_type = 'ADD'; a3.inputs['Factor'].default_value = 1.0
    L(a2.outputs['Result'], a3.inputs['A'])
    stc = N('ShaderNodeCombineColor'); [L(s2.outputs[0], stc.inputs[k]) for k in ('Red', 'Green', 'Blue')]
    L(stc.outputs['Color'], a3.inputs['B'])
    bg = N('ShaderNodeBackground'); bg.inputs['Strength'].default_value = P['ceu_forca']
    L(a3.outputs['Result'], bg.inputs['Color'])
    out = N('ShaderNodeOutputWorld'); L(bg.outputs['Background'], out.inputs['Surface'])
    bpy.context.scene.world = w
    return w


# ---------------- planetas ----------------
def planeta_mat(nome, tipo, cor_a, cor_b, cor_atm, expr_pulso, pulso, brilho_base, raio, rim=2.5, esc=2.4, semente=0.0):
    """Corpo do planeta: PBR (rugosidade variavel + relevo) + emissao em veias (tipo 'veias', ref 5) / bandas / crateras
    + brilho de borda (atmosfera) ; kick pulsa a emissao e o rim."""
    m = K.pbr(nome, cor_a, 0.0, 0.8)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (semente, semente * 0.7, 0)
    mp.inputs['Scale'].default_value = (esc / raio,) * 3
    L(tc.outputs['Object'], mp.inputs['Vector'])
    ns = N('ShaderNodeTexNoise'); ns.inputs['Detail'].default_value = 12.0; ns.inputs['Roughness'].default_value = 0.62
    L(mp.outputs['Vector'], ns.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*cor_a, 1); cr.color_ramp.elements[1].color = (*cor_b, 1)
    if tipo == 'veias':
        ns.inputs['Scale'].default_value = 1.3; ns.inputs['Distortion'].default_value = 1.4
        sb = N('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = 0.5; L(ns.outputs['Fac'], sb.inputs[0])
        ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(sb.outputs[0], ab.inputs[0])
        ve = N('ShaderNodeValToRGB'); ve.color_ramp.elements[0].position = 0.0; ve.color_ramp.elements[1].position = 0.028
        ve.color_ramp.elements[0].color = (1, 1, 1, 1); ve.color_ramp.elements[1].color = (0, 0, 0, 1)
        L(ab.outputs[0], ve.inputs['Fac'])
        L(ns.outputs['Fac'], cr.inputs['Fac'])
        mask = ve.outputs['Color']
    elif tipo == 'bandas':
        wv = N('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 2.2
        wv.inputs['Distortion'].default_value = 5.0; wv.inputs['Detail'].default_value = 3.0
        L(mp.outputs['Vector'], wv.inputs['Vector']); L(ns.outputs['Fac'], wv.inputs['Phase Offset'])
        ns.inputs['Scale'].default_value = 1.8
        L(wv.outputs['Fac'], cr.inputs['Fac'])
        ve = N('ShaderNodeValToRGB'); ve.color_ramp.elements[0].position = 0.72; ve.color_ramp.elements[1].position = 0.9
        L(ns.outputs['Fac'], ve.inputs['Fac'])
        mask = ve.outputs['Color']
    else:                                                    # cratera / lua
        vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 5.0
        L(mp.outputs['Vector'], vo.inputs['Vector'])
        ns.inputs['Scale'].default_value = 3.0
        L(ns.outputs['Fac'], cr.inputs['Fac'])
        ve = N('ShaderNodeValToRGB'); ve.color_ramp.elements[0].position = 0.5; ve.color_ramp.elements[1].position = 0.9
        L(ns.outputs['Fac'], ve.inputs['Fac'])
        mask = ve.outputs['Color']
    b = N('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.78
    L(cr.outputs['Color'], b.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; L(ns.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    # emissao das veias
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*cor_b, 1)
    ev = _val(m, expr_pulso, pulso, brilho_base)
    mm = N('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L(ev.outputs[0], mm.inputs[0])
    mk = N('ShaderNodeRGBToBW'); L(mask, mk.inputs['Color'])
    mm2 = N('ShaderNodeMath'); mm2.operation = 'MULTIPLY'; L(mk.outputs[0], mm2.inputs[0]); L(mm.outputs[0], mm2.inputs[1])
    mm.inputs[1].default_value = 1.0
    L(mm2.outputs[0], em.inputs['Strength'])
    # rim de atmosfera
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; L(lw.outputs['Facing'], pw.inputs[0])
    rv = _val(m, expr_pulso, pulso * 0.8, 1.0)
    rm = N('ShaderNodeMath'); rm.operation = 'MULTIPLY'; L(pw.outputs[0], rm.inputs[0]); L(rv.outputs[0], rm.inputs[1])
    rm2 = N('ShaderNodeMath'); rm2.operation = 'MULTIPLY'; rm2.inputs[1].default_value = rim; L(rm.outputs[0], rm2.inputs[0])
    er = N('ShaderNodeEmission'); er.inputs['Color'].default_value = (*cor_atm, 1); L(rm2.outputs[0], er.inputs['Strength'])
    a1 = N('ShaderNodeAddShader'); L(b.outputs['BSDF'], a1.inputs[0]); L(em.outputs['Emission'], a1.inputs[1])
    a2 = N('ShaderNodeAddShader'); L(a1.outputs[0], a2.inputs[0]); L(er.outputs['Emission'], a2.inputs[1])
    out = N('ShaderNodeOutputMaterial'); L(a2.outputs[0], out.inputs['Surface'])
    return m


def halo_mat(nome, cor, expr, ganho, base, pot=3.0):
    """Casca de atmosfera: transparente no centro, emissiva na borda (anel de luz). Blended, sem sombra."""
    m = bpy.data.materials.new(nome); m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.15
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = pot; L(lw.outputs['Facing'], pw.inputs[0])
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*cor, 1)
    v = _val(m, expr, ganho, base)
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(pw.outputs[0], mu.inputs[0]); L(v.outputs[0], mu.inputs[1])
    L(mu.outputs[0], em.inputs['Strength'])
    tr = N('ShaderNodeBsdfTransparent')
    mx = N('ShaderNodeMixShader'); L(pw.outputs[0], mx.inputs['Fac']); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    out = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], out.inputs['Surface'])
    return m


def esfera(nome, centro, raio, mat, seg=96, col='planetas'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=raio, location=centro)
    o = bpy.context.active_object
    o.name = nome
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    for c in o.users_collection:
        c.objects.unlink(o)
    K.colecao(col).objects.link(o)
    o.visible_shadow = False
    return o


# ---------------- agua ----------------
def lago(nome, xs, ys, P, pal, expr_baixo, expr_amb):
    """Plano com a grade do terreno; Displace (ruido nuvem em coords de um Empty que anda com o tempo) com amplitude
    reativa ao baixo + bump fino reativo; material = K.agua (IOR 1,33, reflexo forte)."""
    X, Y = np.meshgrid(xs, ys)
    ny, nx = X.shape
    verts = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3)
    idx = np.arange(ny * nx).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    mat = K.agua('agua', tuple(c * P['agua_cor'] for c in pal['nevoa']), P['agua_rug'])
    nt = mat.node_tree; b = nt.nodes['Principled BSDF']
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = P['ondas_esc']; ns.inputs['Detail'].default_value = 5.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.35, 1.0)
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.1
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    K.driver(bp.inputs['Strength'], 'default_value', expr_baixo, P['onda_bump'], P['onda_bump_base'])
    me = K.malha(nome, [tuple(v) for v in verts.tolist()], [tuple(f) for f in faces.tolist()], mat)
    for p in me.polygons:
        p.use_smooth = True
    o = K.obj(nome, me, 'cenario')
    tx = bpy.data.textures.new('ondas', 'CLOUDS'); tx.noise_scale = P['ondas_desl_esc']; tx.noise_depth = 3
    emp = bpy.data.objects.new('ondas_coord', None); K.colecao('cenario').objects.link(emp)
    d = emp.driver_add('location', 1).driver; d.expression = 'frame*%r' % P['ondas_vel']
    m = o.modifiers.new('ondas', 'DISPLACE')
    m.texture, m.texture_coords, m.texture_coords_object, m.mid_level = tx, 'OBJECT', emp, 0.5
    K.driver(m, 'strength', expr_baixo, P['onda_amp'], P['onda_amp_base'])
    return o


# ---------------- neblina baixa ----------------
def nevoa_baixa(nome, centro, dim, cor, P, expr):
    """Volume em caixa com densidade = ruido 3D x queda por altura; a altura da camada sobe com o baixo e a densidade com baixo/drop."""
    me = K.caixa(nome, dim)
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new
    pv = N('ShaderNodeVolumePrincipled'); out = N('ShaderNodeOutputMaterial')
    pv.inputs['Color'].default_value = (*cor, 1); pv.inputs['Anisotropy'].default_value = P['nevoa_aniso']
    gp = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(gp.outputs['Position'], sp.inputs['Vector'])
    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = P['nevoa_esc']; ns.inputs['Detail'].default_value = 6.0
    mpp = N('ShaderNodeMapping'); mpp.inputs['Scale'].default_value = (1.0, 1.0, 2.5); L(gp.outputs['Position'], mpp.inputs['Vector'])
    L(mpp.outputs['Vector'], ns.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.25; mr.inputs['To Max'].default_value = 1.6
    L(ns.outputs['Fac'], mr.inputs['Value'])
    dv = N('ShaderNodeMath'); dv.operation = 'DIVIDE'; L(sp.outputs['Z'], dv.inputs[0])
    K.driver(dv.inputs[1], 'default_value', expr, P['nevoa_alt_g'], P['nevoa_alt'])
    cl = N('ShaderNodeMath'); cl.operation = 'SUBTRACT'; cl.inputs[0].default_value = 1.0; L(dv.outputs[0], cl.inputs[1])
    cl2 = N('ShaderNodeMath'); cl2.operation = 'MAXIMUM'; cl2.inputs[1].default_value = 0.0; L(cl.outputs[0], cl2.inputs[0])
    cl3 = N('ShaderNodeMath'); cl3.operation = 'POWER'; cl3.inputs[1].default_value = 1.5; L(cl2.outputs[0], cl3.inputs[0])
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L(mr.outputs['Result'], m1.inputs[0]); L(cl3.outputs[0], m1.inputs[1])
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L(m1.outputs[0], m2.inputs[0])
    K.driver(m2.inputs[1], 'default_value', expr, P['nevoa_dens_g'], P['nevoa_dens'])
    L(m2.outputs[0], pv.inputs['Density'])
    L(pv.outputs['Volume'], out.inputs['Volume'])
    me.materials.append(m)
    o = K.obj(nome, me, 'atmosfera', loc=centro)
    o.display_type = 'BOUNDS'
    o.visible_shadow = False
    return o
