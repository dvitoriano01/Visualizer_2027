# TPL20 - texturas PBR reais (Megascans/Freepik locais) com triplanar, quebra de repeticao e paleta do tema.
# Duas partes:
#  (1) PREPARO (autoria, uma vez):  blender -b --factory-startup --python core_texturas.py -- preparar
#      le as fontes autorizadas (SOMENTE LEITURA em F:/FAB LIBRARY, F:/FREEPIK), reduz a 2K e grava em
#      assets/third_party/tpl20/texturas/<conjunto>/ (FORA do Git). Origem/licenca: assets/third_party/tpl20/ORIGENS.md
#  (2) RUNTIME: pbr_de_pasta(...), rocha_lib(...), metal_sujo(...), concreto(...). Se a textura nao existir no disco o material
#      cai para o procedural do nucleo (K.*), entao o SaaS nunca quebra. Sem UV: projecao BOX no espaco do objeto.
import bpy, os, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import tpl_params as C

DIR = C.ROOT + '/assets/third_party/tpl20/texturas'
SUFIXOS = dict(                       # tipo -> sufixos aceitos no nome do arquivo (minusculo)
    cor=('basecolor', 'albedo', 'color', 'diffuse', 'cor'),
    rug=('roughness', 'rough', 'rug'),
    normal=('normal', 'nor', 'nrm'),
    alt=('displacement', 'height', 'disp', 'bump', 'alt'),
    ao=('ao', 'occlusion'),
    metal=('metallic', 'metal'),
)


def achar(pasta):
    """pasta -> {tipo: caminho}; casa por sufixo do nome (ex.: Palm_Bark_..._BaseColor.jpg -> 'cor')."""
    if not os.path.isdir(pasta):
        return {}
    r = {}
    for f in sorted(os.listdir(pasta)):
        base = os.path.splitext(f)[0].lower().replace('-', '_')
        for tipo, sufs in SUFIXOS.items():
            if tipo not in r and any(base.endswith('_' + s) or base == s for s in sufs):
                r[tipo] = os.path.join(pasta, f)
    return r


_cache_img = {}


def _img(caminho, dados=False):
    k = (caminho, dados)
    try:                                           # cache invalido apos reset da cena (read_factory_settings)
        ok = k in _cache_img and bpy.data.images.get(_cache_img[k].name) is _cache_img[k]
    except ReferenceError:
        ok = False
    if not ok:
        im = bpy.data.images.load(caminho, check_existing=False)
        im.colorspace_settings.name = 'Non-Color' if dados else 'sRGB'
        _cache_img[k] = im
    return _cache_img[k]


def _no(m, tipo, **kw):
    n = m.node_tree.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _amostra(m, caminho, dados, escala, rot_z=0.0, desl=(0, 0, 0), vetor=None, mistura=0.25):
    """Image Texture com projecao BOX (triplanar) a `escala` metros por repeticao; sem UV."""
    L = m.node_tree.links.new
    mp = _no(m, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 / escala,) * 3
    mp.inputs['Rotation'].default_value = (0.0, 0.0, rot_z)
    mp.inputs['Location'].default_value = desl
    L(vetor, mp.inputs['Vector'])
    t = _no(m, 'ShaderNodeTexImage', image=_img(caminho, dados), projection='BOX', interpolation='Cubic')
    t.projection_blend = mistura
    L(mp.outputs['Vector'], t.inputs['Vector'])
    return t


def _dupla(m, caminho, dados, escala, vetor, fator):
    """Duas amostras (escala/rotacao diferentes) misturadas por `fator` (ruido) = sem repeticao visivel. -> socket de cor."""
    a = _amostra(m, caminho, dados, escala, 0.0, (0, 0, 0), vetor)
    b = _amostra(m, caminho, dados, escala * 0.43, math.radians(31), (0.37, 0.11, 0.23), vetor)
    mx = _no(m, 'ShaderNodeMix'); mx.data_type = 'RGBA'
    m.node_tree.links.new(fator, mx.inputs['Factor'])
    m.node_tree.links.new(a.outputs['Color'], mx.inputs['A'])
    m.node_tree.links.new(b.outputs['Color'], mx.inputs['B'])
    return mx.outputs['Result']


def _fator_ruido(m, vetor, escala=0.35):
    ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = escala; ns.inputs['Detail'].default_value = 3.0
    rp = _no(m, 'ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.35; rp.inputs['From Max'].default_value = 0.65
    m.node_tree.links.new(vetor, ns.inputs['Vector']); m.node_tree.links.new(ns.outputs['Fac'], rp.inputs['Value'])
    return rp.outputs['Result']


def pbr_de_pasta(nome, pasta, escala=2.0, pasta2=None, tinta=None, tinta_forca=0.0, rug_mult=1.0, normal_forca=1.0,
                 bump_forca=0.0, metal=None, escala_mistura=0.25):
    """Principled a partir de uma pasta de mapas (por sufixo). `pasta2`: 2o conjunto misturado por ruido (macro).
    tinta/tinta_forca: puxa a cor para a paleta do tema (multiplicativo suave). Retorna None se a pasta nao tem BaseColor."""
    S1 = achar(pasta)
    if 'cor' not in S1:
        return None
    S2 = achar(pasta2) if pasta2 else {}
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord'); vet = tc.outputs['Object']
    fa = _fator_ruido(m, vet, 0.8)              # quebra de repeticao dentro do conjunto
    fb = _fator_ruido(m, vet, 0.11)             # mistura entre conjuntos 1 e 2
    um = lambda S, t, dados: _dupla(m, S[t], dados, escala, vet, fa) if t in S else None

    def juntar(t, dados):
        x1 = um(S1, t, dados)
        if x1 is None:
            return None
        x2 = um(S2, t, dados) if t in S2 else None
        if x2 is None:
            return x1
        mx = _no(m, 'ShaderNodeMix'); mx.data_type = 'RGBA'
        L(fb, mx.inputs['Factor']); L(x1, mx.inputs['A']); L(x2, mx.inputs['B'])
        return mx.outputs['Result']

    cor = juntar('cor', False)
    ao = juntar('ao', True)
    if tinta and tinta_forca > 0:               # cor final = cor * lerp(1, tinta*k, forca)
        mt = _no(m, 'ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'
        mt.inputs['Factor'].default_value = tinta_forca
        mt.inputs['B'].default_value = (*[min(1.0, c * 2.2) for c in tinta], 1)
        L(cor, mt.inputs['A']); cor = mt.outputs['Result']
    if ao is not None:
        ma = _no(m, 'ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.inputs['Factor'].default_value = 0.8
        L(cor, ma.inputs['A']); L(ao, ma.inputs['B']); cor = ma.outputs['Result']
    L(cor, b.inputs['Base Color'])
    rug = juntar('rug', True)
    if rug is not None:
        sr = _no(m, 'ShaderNodeSeparateColor'); L(rug, sr.inputs['Color'])
        mr = _no(m, 'ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.use_clamp = True; mr.inputs[1].default_value = rug_mult
        L(sr.outputs['Red'], mr.inputs[0]); L(mr.outputs[0], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = 0.7
    nor = juntar('normal', True)
    alt = juntar('alt', True)
    if nor is not None:
        nm = _no(m, 'ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal_forca
        L(nor, nm.inputs['Color']); nrm = nm.outputs['Normal']
        if alt is not None and bump_forca > 0:
            bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump_forca; bp.inputs['Distance'].default_value = 0.02
            L(alt, bp.inputs['Height']); L(nrm, bp.inputs['Normal']); nrm = bp.outputs['Normal']
        L(nrm, b.inputs['Normal'])
    elif bump_forca > 0:                         # sem normal: relevo pela luminancia da cor (ou altura)
        bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump_forca; bp.inputs['Distance'].default_value = 0.03
        L(alt if alt is not None else cor, bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    if metal is not None:
        b.inputs['Metallic'].default_value = metal
    return m


# ---------------------------------------------------------------- materiais prontos (biblioteca + ruido + paleta)
def _ramp(m, cor_a, cor_b, p0=0.3, p1=0.7):
    cr = _no(m, 'ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (*cor_a, 1), (*cor_b, 1)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = p0, p1
    return cr


def rocha_lib(nome, cor_a, cor_b, cor_poeira, escala=2.6, escala_macro=140.0, forca_bump=0.9, fallback=None):
    """Rocha: detalhe de seixos/rocha escaneada (luminancia do Megascans 'rocha_pedregulho') x tom da paleta (cor_a..cor_b por
    estratos macro do Megascans 'terreno_estratos'), rugosidade pela propria textura, poeira nas faces para cima (como CP.rocha).
    Mapas que faltam no detalhe (normal/rugosidade/AO) sao DERIVADOS da luminancia. Sem arquivos -> `fallback()` (procedural)."""
    det = achar(DIR + '/rocha_pedregulho'); mac = achar(DIR + '/terreno_estratos')
    if 'cor' not in det:
        return fallback() if fallback else None
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord'); ge = _no(m, 'ShaderNodeNewGeometry')
    vet = tc.outputs['Object']
    fa = _fator_ruido(m, vet, 0.8)
    d = _dupla(m, det['cor'], False, escala, vet, fa)
    ld = _no(m, 'ShaderNodeRGBToBW'); L(d, ld.inputs['Color'])             # luminancia do detalhe (0..1)
    # estratos macro: planar vista de cima (XY), 1 amostra grande
    if 'cor' in mac:
        t = _amostra(m, mac['cor'], False, escala_macro, 0.0, (0, 0, 0), vet, 0.0); t.projection = 'FLAT'
        lm = _no(m, 'ShaderNodeRGBToBW'); L(t.outputs['Color'], lm.inputs['Color']); macro = lm.outputs['Val']
    else:
        ns = _no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.03; L(vet, ns.inputs['Vector']); macro = ns.outputs['Fac']
    mr = _no(m, 'ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.15; mr.inputs['From Max'].default_value = 0.75
    L(macro, mr.inputs['Value'])
    cr = _ramp(m, cor_a, cor_b); L(mr.outputs['Result'], cr.inputs['Fac'])
    gan = _no(m, 'ShaderNodeMath'); gan.operation = 'MULTIPLY_ADD'; gan.inputs[1].default_value = 1.7; gan.inputs[2].default_value = 0.30
    L(ld.outputs['Val'], gan.inputs[0])                                     # 0.30 + 1.7*lum  (~1 na media)
    cm = _no(m, 'ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs['Factor'].default_value = 1.0
    L(cr.outputs['Color'], cm.inputs['A'])
    gv = _no(m, 'ShaderNodeCombineColor'); [L(gan.outputs[0], gv.inputs[i]) for i in range(3)]
    L(gv.outputs['Color'], cm.inputs['B'])
    # poeira: faces pouco inclinadas (normal.z) com borda irregular
    sz = _no(m, 'ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sz.inputs['Vector'])
    nd = _no(m, 'ShaderNodeTexNoise'); nd.inputs['Scale'].default_value = 1.8; nd.inputs['Detail'].default_value = 8.0; L(vet, nd.inputs['Vector'])
    ad = _no(m, 'ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.5; ad.inputs[2].default_value = -0.25
    L(nd.outputs['Fac'], ad.inputs[0])
    s2 = _no(m, 'ShaderNodeMath'); s2.operation = 'ADD'; L(sz.outputs['Z'], s2.inputs[0]); L(ad.outputs[0], s2.inputs[1])
    pz = _no(m, 'ShaderNodeMapRange'); pz.inputs['From Min'].default_value = 0.55; pz.inputs['From Max'].default_value = 0.9
    L(s2.outputs[0], pz.inputs['Value'])
    cp = _no(m, 'ShaderNodeMix'); cp.data_type = 'RGBA'; cp.inputs['B'].default_value = (*cor_poeira, 1)
    L(cm.outputs['Result'], cp.inputs['A']); L(pz.outputs['Result'], cp.inputs['Factor'])
    L(cp.outputs['Result'], b.inputs['Base Color'])
    # rugosidade: seixo mais liso/claro, fenda aspera; derivada da luminancia (mapa de rugosidade nao existe no pack)
    rr = _no(m, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.95; rr.inputs['To Max'].default_value = 0.55
    L(ld.outputs['Val'], rr.inputs['Value'])
    L(rr.outputs['Result'], b.inputs['Roughness'])
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = forca_bump; bp.inputs['Distance'].default_value = 0.05
    L(ld.outputs['Val'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _mascara(nome, escala, vetor, m, dados=True):
    p = DIR + '/mascaras/' + nome
    if not os.path.exists(p):
        return None
    fa = _fator_ruido(m, vetor, 0.7)
    return _dupla(m, p, dados, escala, vetor, fa)


def metal_sujo(nome, cor=(0.10, 0.105, 0.12), rug=0.34, escala=1.6, sujeira=0.55, fallback=None):
    """Metal sujo: rugosidade = escovado (mascara 'metal_escovado') + manchas de sujeira ('sujeira_a'), riscos finos
    ('riscos') clareiam a cor e levantam a rugosidade. Sem mascaras -> `fallback()`."""
    if not os.path.exists(DIR + '/mascaras/metal_escovado.jpg'):
        return fallback() if fallback else None
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord'); vet = tc.outputs['Object']
    esc = _mascara('metal_escovado.jpg', escala, vet, m)
    suj = _mascara('sujeira_a.jpg', escala * 2.2, vet, m)
    ris = _mascara('riscos.jpg', escala * 0.8, vet, m)
    be, bs, br = (_no(m, 'ShaderNodeRGBToBW') for _ in range(3))
    L(esc, be.inputs['Color']); L(suj, bs.inputs['Color']); L(ris, br.inputs['Color'])
    # rugosidade = rug * (0.55 + 0.9*escovado) + sujeira*0.5 + riscos*0.3
    r1 = _no(m, 'ShaderNodeMath'); r1.operation = 'MULTIPLY_ADD'; r1.inputs[1].default_value = 0.9 * rug; r1.inputs[2].default_value = 0.55 * rug
    L(be.outputs['Val'], r1.inputs[0])
    r2 = _no(m, 'ShaderNodeMath'); r2.operation = 'MULTIPLY_ADD'; r2.inputs[1].default_value = 0.5 * sujeira; L(bs.outputs['Val'], r2.inputs[0]); L(r1.outputs[0], r2.inputs[2])
    r3 = _no(m, 'ShaderNodeMath'); r3.operation = 'MULTIPLY_ADD'; r3.inputs[1].default_value = 0.3; r3.use_clamp = True
    L(br.outputs['Val'], r3.inputs[0]); L(r2.outputs[0], r3.inputs[2]); L(r3.outputs[0], b.inputs['Roughness'])
    # cor: base escurecida pela sujeira, riscos clareiam
    cm = _no(m, 'ShaderNodeMath'); cm.operation = 'MULTIPLY_ADD'; cm.inputs[1].default_value = -0.45 * sujeira; cm.inputs[2].default_value = 1.0
    L(bs.outputs['Val'], cm.inputs[0])
    cm2 = _no(m, 'ShaderNodeMath'); cm2.operation = 'MULTIPLY_ADD'; cm2.inputs[1].default_value = 1.6; L(br.outputs['Val'], cm2.inputs[0]); L(cm.outputs[0], cm2.inputs[2])
    cc = _no(m, 'ShaderNodeVectorMath'); cc.operation = 'SCALE'; cc.inputs['Scale']
    cc.inputs[0].default_value = cor; L(cm2.outputs[0], cc.inputs['Scale'])
    L(cc.outputs[0], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.9
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.004
    L(be.outputs['Val'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def concreto(nome, cor=(0.05, 0.055, 0.065), escala=2.4, manchas=0.6, fallback=None):
    """Concreto escuro: grao ('concreto_a') na rugosidade/relevo/valor + manchas de umidade ('sujeira_b') + escorridos."""
    if not os.path.exists(DIR + '/mascaras/concreto_a.jpg'):
        return fallback() if fallback else None
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']
    tc = _no(m, 'ShaderNodeTexCoord'); vet = tc.outputs['Object']
    g = _mascara('concreto_a.jpg', escala, vet, m); s = _mascara('sujeira_b.jpg', escala * 3.0, vet, m)
    bg, bs = _no(m, 'ShaderNodeRGBToBW'), _no(m, 'ShaderNodeRGBToBW')
    L(g, bg.inputs['Color']); L(s, bs.inputs['Color'])
    v = _no(m, 'ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = 2.2; v.inputs[2].default_value = 0.35
    L(bg.outputs['Val'], v.inputs[0])
    v2 = _no(m, 'ShaderNodeMath'); v2.operation = 'MULTIPLY_ADD'; v2.inputs[1].default_value = -0.5 * manchas; v2.inputs[2].default_value = 1.0
    L(bs.outputs['Val'], v2.inputs[0])
    v3 = _no(m, 'ShaderNodeMath'); v3.operation = 'MULTIPLY'; L(v.outputs[0], v3.inputs[0]); L(v2.outputs[0], v3.inputs[1])
    cc = _no(m, 'ShaderNodeVectorMath'); cc.operation = 'SCALE'; cc.inputs[0].default_value = cor; L(v3.outputs[0], cc.inputs['Scale'])
    L(cc.outputs[0], b.inputs['Base Color'])
    rr = _no(m, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.92; rr.inputs['To Max'].default_value = 0.5
    L(bs.outputs['Val'], rr.inputs['Value']); L(rr.outputs['Result'], b.inputs['Roughness'])
    bp = _no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.01
    L(bg.outputs['Val'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- PREPARO (autoria; nao roda no SaaS)
def _ler(p):
    import numpy as np
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def _reduz(a, lado):
    import numpy as np
    h, w, _ = a.shape
    s = max(h, w) / lado
    if s <= 1:
        return a
    ys = (np.arange(int(h / s)) * s).astype(int); xs = (np.arange(int(w / s)) * s).astype(int)
    k = max(int(s), 1)
    # media em blocos k x k (antialias barato) e amostragem
    h2, w2 = h // k * k, w // k * k
    b = a[:h2, :w2].reshape(h2 // k, k, w2 // k, k, 4).mean((1, 3))
    ys = np.clip((np.arange(int(h / s)) * (h2 // k) / int(h / s)).astype(int), 0, b.shape[0] - 1)
    xs = np.clip((np.arange(int(w / s)) * (w2 // k) / int(w / s)).astype(int), 0, b.shape[1] - 1)
    return b[ys][:, xs]


def _sem_costura(a):
    """Torna o quadrado periodico: janela cos^2 + copia deslocada de meia tela (padrao 'make seamless')."""
    import numpy as np
    n = a.shape[0]
    t = (np.arange(n) + 0.5) / n
    w1 = np.sin(np.pi * t) ** 2
    w = (w1[:, None] * w1[None, :])[:, :, None]
    r = np.roll(np.roll(a, n // 2, 0), n // 2, 1)
    out = a * w + r * (1 - w)
    out[:, :, 3] = 1.0
    return out


def _gravar(a, caminho, jpg=True, gray=False, q=90):
    import numpy as np
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    h, w, _ = a.shape
    if gray:
        l = a[:, :, :3].mean(2, keepdims=True); a = np.concatenate([l, l, l, a[:, :, 3:]], 2)
    im = bpy.data.images.new('tmp', w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB'                  # bytes = valores gravados (sem conversao em mapas de dados)
    im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel())
    s = bpy.context.scene.render.image_settings
    s.file_format = 'JPEG' if jpg else 'PNG'; s.quality = q; s.color_mode = 'RGB'
    im.save_render(caminho, scene=bpy.context.scene)
    bpy.data.images.remove(im)
    print('  gravado', os.path.relpath(caminho, DIR), '%dx%d' % (w, h), '%.0f KB' % (os.path.getsize(caminho) / 1024), flush=True)


def _quadrado(a, n):
    h, w, _ = a.shape
    y0, x0 = max(h // 2 - n // 2, 0), max(w // 2 - n // 2, 0)
    return a[y0:y0 + n, x0:x0 + n]


def preparar():
    M = 'F:/FAB LIBRARY/MEGASCANS/'
    G = 'F:/FREEPIK/IMAGENS/OVERLAYS - TEXTURES/GRUNGE/'
    # 1) casca de palmeira: conjunto PBR completo (tileavel) -> 2K no lado maior
    pb = M + 'palm_bark_tiildgqu_4k/Palm_Bark_tiildgqu_4K_'
    for suf, nome, gray, jpg in (('BaseColor', 'cor', 0, 1), ('Roughness', 'rug', 1, 1), ('Normal', 'normal', 0, 1), ('Displacement', 'alt', 1, 1), ('AO', 'ao', 1, 1)):
        _gravar(_reduz(_ler(pb + suf + '.jpg'), 2048), DIR + '/casca_palma/casca_palma_' + nome + '.jpg', gray=bool(gray))
    # 2) seixos (RiverRocks.jpg, atlas 8K): recorte central de 2048 px, tornado periodico
    rr = _ler(M + 'river-rocks-scan/textures/RiverRocks.jpg')
    h, w, _ = rr.shape
    c = rr[h // 2 - 1024 - 300:h // 2 + 1024 - 300, w // 2 - 1024:w // 2 + 1024]
    _gravar(_sem_costura(c), DIR + '/rocha_pedregulho/rocha_pedregulho_cor.jpg')
    # 3) macro de terreno (atlas de cena 4K): cor/normal em 2K, AO(R) e rugosidade(G) em 2K
    for pasta, slug in (('great-rocks-coast-211110-01-scene-output-4096', 'terreno_costa'), ('tutorial-10a-advanced-rivers-scene-output-4096', 'terreno_estratos')):
        t = M + pasta + '/textures/'
        _gravar(_reduz(_ler(t + 'gltf_embedded_0.png'), 2048), DIR + '/%s/%s_cor.jpg' % (slug, slug))
        _gravar(_reduz(_ler(t + 'gltf_embedded_2.png'), 2048), DIR + '/%s/%s_normal.jpg' % (slug, slug))
        for ch, tipo in (('R', 'ao'), ('G', 'rug')):
            p = t + 'gltf_embedded_1@channels=%s.png' % ch
            if os.path.exists(p):
                _gravar(_reduz(_ler(p), 2048), DIR + '/%s/%s_%s.jpg' % (slug, slug, tipo), gray=True)
    # 4) mascaras Freepik (recorte central 2048, periodicas, cinza)
    for arq, nome in (('SILVER_gray-metallic-paper-textured-background', 'metal_escovado'), ('lined-stone-texture', 'riscos'),
                      ('photo-ground-texture-pattern', 'sujeira_a'), ('concrete-wall-texture', 'sujeira_b'), ('grunge-wall-texture (3)', 'concreto_a')):
        a = _ler(G + arq + '.jpg')
        n = min(2048, a.shape[0], a.shape[1])
        _gravar(_sem_costura(_quadrado(a, n)), DIR + '/mascaras/' + nome + '.jpg', gray=True)


if __name__ == '__main__' or (len(sys.argv) > 1 and sys.argv[-1] == 'preparar'):
    if sys.argv[-1] == 'preparar':
        preparar()
