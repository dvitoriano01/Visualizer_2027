# Biblioteca do TEXTO FX nativo no Blender (extraida de texto_fx.py em 2026-12-12; o experimento texto_fx.py importa daqui sem mudar de comportamento).
# Warp por inverse mapping em shader (formula do FX Lab, warpFast: arch, arc, arcLower/Upper, shellLower/Upper), chromatic e glitch no compositor.
# Usada pelo rodar_job.py (campo texto do 3dv.render_spec.v0.2) pela classe TextoVideo (fim do arquivo).
import bpy, sys, os, json, time, math, re
import numpy as np


def barra(p):
    return str(p).replace('\\', '/')


SINAIS = {'kick': 'kick', 'caixa': 'snare', 'snare': 'snare', 'hat': 'hat', 'baixo': 'bass', 'bass': 'bass'}


# ------------------------------------------------------------------ funcao pura do warp (a mesma da capa) + referencia numpy
TIPOS_WARP = {'arch': 1, 'arc': 2, 'arcLower': 3, 'arcUpper': 4, 'shellLower': 5, 'shellUpper': 6}      # codigos do warp.mjs (WARP_CODES)


def _suave(ny):
    s_ = np.clip((ny + 1) / 2, 0, 1)
    return s_ * s_ * (3 - 2 * s_)


def warp_ponto(nx, ny, e, bend, fase=0.0):
    """(nx,ny) do pixel de SAIDA -> (sx,sy) da FONTE, em [-1,1], y para baixo (aceita escalares ou arrays numpy).
    Receita (bloco warp do fxlab.text_recipe.v1): {type, bend, h, v, orientation, profile}. Leitura literal de warp.mjs/warpFast, familia de arcos (codigos 1-6)."""
    if e['type'] not in TIPOS_WARP:
        raise ValueError('warp nao suportado neste experimento (arch, arc, arcLower, arcUpper, shellLower, shellUpper): %s' % e['type'])
    code = TIPOS_WARP[e['type']]
    vert = e.get('orientation', 'horizontal') == 'vertical'
    pro = e.get('profile', 'pro') != 'v4'
    if vert:
        nx, ny = ny, nx
    hD = min(1.0, max(-1.0, float(e.get('h', 0)))); vD = min(1.0, max(-1.0, float(e.get('v', 0))))
    nx = nx / np.maximum(0.2, 1 - ny * hD * 0.4)
    ny = ny / np.maximum(0.2, 1 - nx * vD * 0.4)        # usa o nx ja corrigido (como no warp.mjs)
    b = bend * 0.85
    cx = np.clip(nx, -1, 1)
    shape = np.cos(cx * (np.pi / 2)) if pro else 1 - cx * cx
    ci = 1 + ny * 0.3 if pro else 1.0
    w = 1.0
    if code in (3, 5):
        w = _suave(ny)
    elif code in (4, 6):
        w = 1 - _suave(ny)
    sx, sy = nx, ny + b * shape * ci * w
    if code == 1:
        sx = nx * (1 + (sy - b * 0.4) * b * 0.35) if pro else nx / np.maximum(0.2, 1 + (sy - b * 0.5) * b * 0.5)
    elif code >= 5:
        sx = nx / np.maximum(0.2, 1 + 0.5 * b * w)
    liq = e.get('liquid')
    if liq and float(liq.get('amp', 0)) > 0:          # liquido do FX Lab (aditivo a (sx,sy); fase = 2*pi*speed*t, acumulada pelo chamador)
        A, F = float(liq['amp']), float(liq.get('freq', 2))
        sx = sx + A * 0.05 * np.sin(ny * np.pi * F + fase)
        sy = sy + A * 0.025 * np.sin(nx * np.pi * F * 0.8 + fase * 1.3 + 1.7)
    if vert:
        sx, sy = sy, sx
    return sx, sy


def warp_ref_imagem(src, e, bend, n_out=None):
    """Referencia numpy: amostragem bilinear (como o Worker JS). src = (H,W) float, origem no TOPO. Fora da fonte = 0."""
    H, W = src.shape
    n = n_out or W
    ys, xs = np.mgrid[0:n, 0:n]
    nx = (xs + 0.5) / n * 2 - 1
    ny = (ys + 0.5) / n * 2 - 1
    sx, sy = warp_ponto(nx, ny, e, bend)
    px = (sx + 1) * W / 2 - 0.5
    py = (sy + 1) * H / 2 - 0.5
    x0 = np.floor(px).astype(int); y0 = np.floor(py).astype(int)
    fx = px - x0; fy = py - y0
    def g(yy, xx):
        ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
        return np.where(ok, src[np.clip(yy, 0, H - 1), np.clip(xx, 0, W - 1)], 0.0)
    return (g(y0, x0) * (1 - fx) * (1 - fy) + g(y0, x0 + 1) * fx * (1 - fy) + g(y0 + 1, x0) * (1 - fx) * fy + g(y0 + 1, x0 + 1) * fx * fy)


# ------------------------------------------------------------------ bitmap do texto (cena temporaria, Workbench plano)
def renderiza_bitmap(tx, N, saida_png):
    """Texto -> PNG NxN (RGB=1, alfa = forma). Escala o texto para largura_rel do canvas ([-1,1]). Retorna alfa (N,N) topo-origem e info."""
    fonte = bpy.data.fonts.load(tx['fonte'])
    sc = bpy.data.scenes.new('txbmp')
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = sc.render.resolution_y = N; sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'; sc.display.shading.single_color = (1, 1, 1)
    sc.display.render_aa = '32'
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 2.0
    co = bpy.data.objects.new('c', cd); co.location = (0, 0, 5); sc.collection.objects.link(co); sc.camera = co
    cv = bpy.data.curves.new('t', 'FONT'); cv.body = tx['conteudo']; cv.font = fonte
    cv.align_x = 'CENTER'; cv.align_y = 'CENTER'; cv.space_line = float(tx.get('espaco_linha', 1.0)); cv.size = 1.0
    ob = bpy.data.objects.new('t', cv); sc.collection.objects.link(ob)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = barra(saida_png)

    def passe(esc):
        ob.scale = (esc, esc, esc)
        bpy.ops.render.render(write_still=True, scene='txbmp')
        im = bpy.data.images.load(saida_png, check_existing=False)
        a = np.array(im.pixels[:], np.float32).reshape(N, N, 4)[::-1, :, 3].copy()   # topo-origem
        bpy.data.images.remove(im)
        return a
    if tx.get('escala'):                         # tamanho ja decidido (linhas de letra: todas com o mesmo corpo)
        esc = float(tx['escala'])
    else:
        med = 0.3
        while True:
            a = passe(med)
            cols = np.nonzero(a.max(0) > 0.5)[0]
            if len(cols) == 0:
                raise RuntimeError('texto nao apareceu no bitmap (fonte/escala)')
            if med > 0.02 and (cols[0] == 0 or cols[-1] == N - 1 or a[0].max() > 0.5 or a[-1].max() > 0.5):
                med /= 2                          # linha longa cortada na medida: mede menor
                continue
            break
        larg1 = (cols[-1] - cols[0] + 1) / N * 2.0
        esc = med * (2.0 * float(tx['largura_rel'])) / larg1
    a = passe(esc)
    # grava RGB=1 com alfa da forma (alfa reto)
    rgba = np.ones((N, N, 4), np.float32); rgba[..., 3] = a
    im = bpy.data.images.new('txbmp_final', N, N, alpha=True); im.alpha_mode = 'STRAIGHT'
    im.pixels = rgba[::-1].ravel().tolist(); im.filepath_raw = barra(saida_png); im.file_format = 'PNG'; im.save()
    linhas = np.nonzero(a.max(1) > 0.5)[0]; cols = np.nonzero(a.max(0) > 0.5)[0]
    info = dict(fonte=tx['fonte'], escala=round(esc, 4), bbox_norm=dict(x=[round(cols[0] / N * 2 - 1, 3), round((cols[-1] + 1) / N * 2 - 1, 3)],
                y=[round(linhas[0] / N * 2 - 1, 3), round((linhas[-1] + 1) / N * 2 - 1, 3)]))
    bpy.data.scenes.remove(sc)
    return a, info, im


# ------------------------------------------------------------------ material do warp (nos Math sobre o UV = inverse mapping)
def cadeia_warp(nt, e):
    """Nos Math do warp (mesma formula de warp_ponto) sobre o UV. Retorna (su, sv, sx, sy, bend_node): su/sv = UV de amostragem da fonte; sx/sy = coordenadas
    normalizadas da fonte (y para baixo), usadas tambem pela sonda de fidelidade."""
    L = nt.links

    def M(op, a, b=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    uv = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sep.inputs[0])
    u, v = sep.outputs['X'], sep.outputs['Y']
    nx = M('SUBTRACT', M('MULTIPLY', u, 2.0), 1.0)           # nx = 2u - 1
    ny = M('SUBTRACT', 1.0, M('MULTIPLY', v, 2.0))           # ny = 1 - 2v   (y para BAIXO como no canvas da capa)
    cv = e.get('conv')                                        # convencao de pixel do FX Lab (indice do pixel, sem +0,5): dest = canvas em px, src = bitmap em px
    if cv:
        nx = M('SUBTRACT', nx, 1.0 / float(cv['dest'])); ny = M('SUBTRACT', ny, 1.0 / float(cv['dest']))
    vert = e.get('orientation', 'horizontal') == 'vertical'
    if vert:
        nx, ny = ny, nx
    hD, vD = float(e.get('h', 0)), float(e.get('v', 0))
    hD = min(1.0, max(-1.0, hD)); vD = min(1.0, max(-1.0, vD))
    nx = M('DIVIDE', nx, M('MAXIMUM', 0.2, M('SUBTRACT', 1.0, M('MULTIPLY', ny, hD * 0.4))))
    ny = M('DIVIDE', ny, M('MAXIMUM', 0.2, M('SUBTRACT', 1.0, M('MULTIPLY', nx, vD * 0.4))))     # usa o nx ja corrigido (warp.mjs)
    bend = nt.nodes.new('ShaderNodeValue'); bend.label = 'bend'; bend.name = 'bend'; bend.outputs[0].default_value = float(e['bend'])
    b = M('MULTIPLY', bend.outputs[0], 0.85)
    pro = e.get('profile', 'pro') != 'v4'
    code = TIPOS_WARP[e['type']]
    cx = M('MINIMUM', M('MAXIMUM', nx, -1.0), 1.0)
    shape = M('COSINE', M('MULTIPLY', cx, math.pi / 2)) if pro else M('SUBTRACT', 1.0, M('MULTIPLY', cx, cx))
    termo = M('MULTIPLY', b, shape)
    if pro:
        termo = M('MULTIPLY', termo, M('ADD', 1.0, M('MULTIPLY', ny, 0.3)))                 # ci = 1 + ny*0.3
    w = None
    if code in (3, 4, 5, 6):                                                                  # peso suave em y (Lower: sobe com ny; Upper: 1 - suave)
        s_ = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('ADD', ny, 1.0), 0.5), 0.0), 1.0)
        w = M('MULTIPLY', M('MULTIPLY', s_, s_), M('SUBTRACT', 3.0, M('MULTIPLY', s_, 2.0)))
        if code in (4, 6):
            w = M('SUBTRACT', 1.0, w)
        termo = M('MULTIPLY', termo, w)
    sx, sy = nx, M('ADD', ny, termo)
    if code == 1:        # arch: sx depende de sy
        if pro:
            sx = M('MULTIPLY', nx, M('ADD', 1.0, M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', sy, M('MULTIPLY', b, 0.4)), b), 0.35)))
        else:
            sx = M('DIVIDE', nx, M('MAXIMUM', 0.2, M('ADD', 1.0, M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', sy, M('MULTIPLY', b, 0.5)), b), 0.5))))
    elif code >= 5:      # shell: abertura em leque
        sx = M('DIVIDE', nx, M('MAXIMUM', 0.2, M('ADD', 1.0, M('MULTIPLY', M('MULTIPLY', b, w), 0.5))))
    liq = e.get('liquid')
    if liq and float(liq.get('amp', 0)) > 0:
        F = float(liq.get('freq', 2))
        amp = nt.nodes.new('ShaderNodeValue'); amp.name = amp.label = 'liq_amp'; amp.outputs[0].default_value = float(liq['amp'])
        fase = nt.nodes.new('ShaderNodeValue'); fase.name = fase.label = 'liq_fase'; fase.outputs[0].default_value = 0.0
        sx = M('ADD', sx, M('MULTIPLY', amp.outputs[0], M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', ny, math.pi * F), fase.outputs[0])), 0.05)))
        sy = M('ADD', sy, M('MULTIPLY', amp.outputs[0], M('MULTIPLY', M('SINE', M('ADD', M('ADD', M('MULTIPLY', nx, math.pi * F * 0.8), M('MULTIPLY', fase.outputs[0], 1.3)), 1.7)), 0.025)))
    if vert:
        sx, sy = sy, sx
    su = M('MULTIPLY', M('ADD', sx, 1.0), 0.5)
    sv = M('MULTIPLY', M('SUBTRACT', 1.0, sy), 0.5)
    if cv:
        su = M('ADD', su, 0.5 / float(cv['src'])); sv = M('SUBTRACT', sv, 0.5 / float(cv['src']))
    return su, sv, sx, sy, bend


def material_probe(e):
    """Sonda: mesmo shader, mas emite (sx,sy) como cor (RGB = sx*0.25+0.5, sy*0.25+0.5, 0) para renderizar em EXR 32 bits e comparar com a fixture."""
    mat = bpy.data.materials.new('warp_sonda')
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    _su, _sv, sx, sy, bend = cadeia_warp(nt, e)
    L = nt.links
    def M(op, a, b=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    L.new(M('ADD', M('MULTIPLY', sx, 0.25), 0.5), comb.inputs['X']); L.new(M('ADD', M('MULTIPLY', sy, 0.25), 0.5), comb.inputs['Y'])
    em = nt.nodes.new('ShaderNodeEmission'); L.new(comb.outputs[0], em.inputs['Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], out.inputs['Surface'])
    return mat, bend


def material_warp(img, e, cor, intensidade):
    mat = bpy.data.materials.new('warp_texto')
    mat.use_nodes = True
    try:
        mat.surface_render_method = 'BLENDED'
    except Exception:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    L = nt.links
    su, sv, _sx, _sy, bend = cadeia_warp(nt, e)
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); L.new(su, comb.inputs['X']); L.new(sv, comb.inputs['Y'])
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Linear'; tex.extension = 'CLIP'
    L.new(comb.outputs[0], tex.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; L.new(tex.outputs['Color'], mix.inputs['A'])
    mix.inputs['B'].default_value = (cor[0] * intensidade, cor[1] * intensidade, cor[2] * intensidade, 1.0)
    em = nt.nodes.new('ShaderNodeEmission'); L.new(mix.outputs['Result'], em.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader')
    L.new(tex.outputs['Alpha'], ms.inputs['Fac']); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L.new(ms.outputs[0], out.inputs['Surface'])
    return mat, bend


def imagem_pm(nome, N):
    """Imagem float N x N com RGB PRE-MULTIPLICADO e alfa independentes (CHANNEL_PACKED: a filtragem bilinear fica pre-multiplicada, como no FX Lab)."""
    im = bpy.data.images.new(nome, N, N, alpha=True, float_buffer=True)
    im.alpha_mode = 'CHANNEL_PACKED'
    return im


def grava_pm(im, a):
    """a: (N,N,4) origem no topo."""
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1], np.float32).ravel()); im.update()


def material_warp_pm(img, e):
    """Como material_warp, mas a textura ja traz cor (texto + raios) pre-multiplicada."""
    mat = bpy.data.materials.new('warp_texto_pm')
    mat.use_nodes = True
    try:
        mat.surface_render_method = 'BLENDED'
    except Exception:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    L = nt.links
    su, sv, _sx, _sy, bend = cadeia_warp(nt, e)
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); L.new(su, comb.inputs['X']); L.new(sv, comb.inputs['Y'])
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Linear'; tex.extension = 'CLIP'
    L.new(comb.outputs[0], tex.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(tex.outputs['Alpha'], mx.inputs[0]); mx.inputs[1].default_value = 1e-6
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'DIVIDE'; inv.inputs[0].default_value = 1.0; L.new(mx.outputs[0], inv.inputs[1])
    esc = nt.nodes.new('ShaderNodeVectorMath'); esc.operation = 'SCALE'; L.new(tex.outputs['Color'], esc.inputs[0]); L.new(inv.outputs[0], esc.inputs['Scale'])
    em = nt.nodes.new('ShaderNodeEmission'); L.new(esc.outputs[0], em.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader')
    L.new(tex.outputs['Alpha'], ms.inputs['Fac']); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L.new(ms.outputs[0], out.inputs['Surface'])
    return mat, bend


def cena_texto(nome, res, img, e, tx, centro_xy, larg_rel, ortho_h, sonda=False, empacotado=False):
    """Cena do texto: camera ortografica + plano com o material do warp. ortho_h: escala horizontal (=2 -> x em [-1,1])."""
    sc = bpy.data.scenes.new(nome)
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    try:
        sc.eevee.taa_render_samples = 4
    except Exception:
        pass
    cd = bpy.data.cameras.new(nome + '_cam'); cd.type = 'ORTHO'; cd.ortho_scale = ortho_h; cd.sensor_fit = 'HORIZONTAL'
    co = bpy.data.objects.new(nome + '_cam', cd); co.location = (0, 0, 5); sc.collection.objects.link(co); sc.camera = co
    me = bpy.data.meshes.new(nome + '_plano')
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new(name='UV')
    for lp in me.loops:
        vx, vy, _ = me.vertices[lp.vertex_index].co
        uvl.data[lp.index].uv = ((vx + 1) / 2, (vy + 1) / 2)
    po = bpy.data.objects.new(nome + '_plano', me)
    po.scale = (larg_rel * ortho_h / 2, larg_rel * ortho_h / 2, 1); po.location = (centro_xy[0], centro_xy[1], 0)
    sc.collection.objects.link(po)
    if sonda:
        mat, bend = material_probe(e)
    elif empacotado:
        mat, bend = material_warp_pm(img, e)
    else:
        mat, bend = material_warp(img, e, tx.get('cor', [1, 1, 1]), float(tx.get('intensidade', 1.0)))
    po.data.materials.append(mat)
    return sc, bend


# ------------------------------------------------------------------ compositor (cena A): glitch por faixas + chromatic + alpha over
class Comp:
    def __init__(self, scA, scB, W, H, canvas_px, cfg, reusar_grupo=False):
        """cfg: dict(texto=bool, glitch=dict|None, chromatic=dict|None). canvas_px = (y0_px_da_base, altura_px) da regiao do texto.
        reusar_grupo=True: insere o texto NO FIM do compositor que a cena A ja tem (ex.: T1_Pos do ico_tunel), em vez de substitui-lo (o experimento original substitui)."""
        self.glitch_tr, self.chroma = [], None
        if reusar_grupo and scA.compositing_node_group is not None:
            ng = scA.compositing_node_group
            N = ng.nodes; L = ng.links
            out = [n for n in N if n.bl_idname == 'NodeGroupOutput'][0]
            lk = [l for l in L if l.to_node == out and l.to_socket == out.inputs[0]][0]
            bg = lk.from_socket; L.remove(lk)
        else:
            ng = bpy.data.node_groups.new('textfx', 'CompositorNodeTree'); scA.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            N = ng.nodes; L = ng.links
            out = N.new('NodeGroupOutput')
            rlA = N.new('CompositorNodeRLayers'); rlA.scene = scA
            bg = rlA.outputs['Image']
        self.ng = ng
        if not cfg.get('texto'):
            L.new(bg, out.inputs['Image']); return
        rlB = N.new('CompositorNodeRLayers'); rlB.scene = scB
        cur = rlB.outputs['Image']
        g = cfg.get('glitch')
        if g:
            n = int(g['bandas']); y0, hh = canvas_px
            acc = None
            for i in range(n):
                cr = N.new('CompositorNodeCrop'); L.new(rlB.outputs['Image'], cr.inputs['Image'])
                cr.inputs['X'].default_value = 0; cr.inputs['Width'].default_value = W
                cr.inputs['Y'].default_value = int(y0 + hh * i / n); cr.inputs['Height'].default_value = int(math.ceil(hh / n)) + 1
                cr.inputs['Alpha Crop'].default_value = True
                tr = N.new('CompositorNodeTranslate'); L.new(cr.outputs['Image'], tr.inputs['Image']); self._bilinear(tr)
                self.glitch_tr.append(tr)
                if acc is None:
                    acc = tr.outputs['Image']
                else:
                    ao = N.new('CompositorNodeAlphaOver'); L.new(acc, ao.inputs['Background']); L.new(tr.outputs['Image'], ao.inputs['Foreground']); acc = ao.outputs['Image']
            cur = acc
        c = cfg.get('chromatic')
        if c:
            trR = N.new('CompositorNodeTranslate'); trB = N.new('CompositorNodeTranslate')
            for t in (trR, trB):
                L.new(cur, t.inputs['Image']); self._bilinear(t)
            sR, sG, sB = [N.new('CompositorNodeSeparateColor') for _ in range(3)]
            L.new(trR.outputs['Image'], sR.inputs['Image']); L.new(cur, sG.inputs['Image']); L.new(trB.outputs['Image'], sB.inputs['Image'])
            cb = N.new('CompositorNodeCombineColor')
            L.new(sR.outputs['Red'], cb.inputs['Red']); L.new(sG.outputs['Green'], cb.inputs['Green']); L.new(sB.outputs['Blue'], cb.inputs['Blue'])
            m1 = N.new('ShaderNodeMath'); m1.operation = 'MAXIMUM'; L.new(sR.outputs['Alpha'], m1.inputs[0]); L.new(sG.outputs['Alpha'], m1.inputs[1])
            m2 = N.new('ShaderNodeMath'); m2.operation = 'MAXIMUM'; L.new(m1.outputs[0], m2.inputs[0]); L.new(sB.outputs['Alpha'], m2.inputs[1])
            L.new(m2.outputs[0], cb.inputs['Alpha'])
            self.chroma = (trR, trB); cur = cb.outputs['Image']
        ao = N.new('CompositorNodeAlphaOver'); L.new(bg, ao.inputs['Background']); L.new(cur, ao.inputs['Foreground'])
        L.new(ao.outputs['Image'], out.inputs['Image'])

    @staticmethod
    def _bilinear(tr):
        try:
            tr.inputs['Interpolation'].default_value = 'Bilinear'
        except Exception:
            pass


# ------------------------------------------------------------------ pipeline
def sinal(S, nome):
    return np.asarray(S.clip(getattr(S, SINAIS[nome])), np.float32)


def valores_quadro(i, E, S_cache, W, seed_base):
    """Parametros por quadro (indice 0-based). Retorna dict(bend, chroma_px, glitch=[dx_px por faixa])."""
    v = {}
    a = E.get('arc')
    if a:
        au = a.get('audio') or {}
        v['bend'] = min(1.5, max(-1.5, float(a['bend']) + (float(au.get('ganho', 0)) * S_cache[au['sinal']][i] if au else 0.0)))   # limite do bendAt do FX Lab (+-1,5)
    c = E.get('chromatic')
    if c:
        au = c.get('audio') or {}
        v['chroma_px'] = (float(c['dist_rel']) + (float(au.get('ganho', 0)) * S_cache[au['sinal']][i] if au else 0.0)) * W
    g = E.get('glitch')
    if g:
        au = g['audio']; on = S_cache[au['sinal']][i] >= float(au['limiar'])
        rng = np.random.RandomState((int(g['seed']) * 100003 + i) % (2 ** 31))
        n = int(g['bandas']); sel = rng.rand(n) < float(g['prob_faixa']); dx = rng.uniform(-1, 1, n) * float(g['max_rel']) * W
        v['glitch'] = [float(d) if (on and s) else 0.0 for d, s in zip(dx, sel)]
        v['glitch_on'] = bool(on)
    return v


def aplica(v, bendnode, comp):
    if 'bend' in v and bendnode is not None:
        bendnode.outputs[0].default_value = v['bend']
    if comp is not None:
        if 'chroma_px' in v and comp.chroma:
            comp.chroma[0].inputs['X'].default_value = v['chroma_px']; comp.chroma[1].inputs['X'].default_value = -v['chroma_px']
        if 'glitch' in v and comp.glitch_tr:
            for tr, dx in zip(comp.glitch_tr, v['glitch']):
                tr.inputs['X'].default_value = dx



# ================================================================== contrato 3dv.render_spec.v0.2: campo `texto`
RECEITA_CHAVES = ('v', 'name', 'canvas', 'text', 'warp', 'glow', 'shadow', 'bolts', 'fx', 'anim', 'seed')
RECEITA_TEXT = ('value', 'font', 'weight', 'size', 'tracking', 'color', 'x', 'y', 'strokeW', 'strokeColor')
RECEITA_WARP = ('type', 'bend', 'h', 'v', 'orientation', 'profile', 'liquid')
RECEITA_FX = ('pixelate', 'glitch', 'chromatic', 'duotone', 'scanlines', 'grain')
WARP_ENUM = ('none', 'arch', 'arc', 'arcLower', 'arcUpper', 'shellLower', 'shellUpper', 'flag', 'wave', 'bulge')
SINAIS_ENUM = ('kick', 'caixa', 'hat', 'baixo')
BITMAP_PX = 1024
LARGURA_MIN_REL = 0.5           # a folga automatica nunca reduz abaixo de 50% da largura pedida


def hex_rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def normaliza_texto(tx, falha, ler_receita=None):
    """Valida o campo `texto` do spec v0.2 e devolve a configuracao interna. falha(msg) levanta o erro 2 do contrato.
    ler_receita(path) -> dict (le o .json; levanta FileNotFoundError se nao existir) ou None para so validar a forma (sem tocar em disco)."""
    def so(d, ok, onde):
        for k in d:
            if k not in ok:
                falha('%s: campo desconhecido "%s"' % (onde, k))
    if not isinstance(tx, dict):
        falha('texto deve ser objeto ou null')
    so(tx, ('receita', 'fonte', 'layout', 'janela_s', 'trechos', 'reacao'), 'texto')
    for k in ('receita', 'fonte', 'layout'):
        if k not in tx:
            falha('texto.%s obrigatorio' % k)
    rc = tx['receita']
    if not isinstance(rc, dict):
        falha('texto.receita deve ser objeto (receita inline ou {path})')
    if 'path' in rc:
        so(rc, ('path',), 'texto.receita')
        if not (isinstance(rc['path'], str) and os.path.isabs(rc['path'])):
            falha('texto.receita.path deve ser caminho ABSOLUTO')
        if ler_receita is not None:
            rc = ler_receita(rc['path'])
            if not isinstance(rc, dict):
                falha('receita do FX Lab ilegivel (precisa ser objeto JSON)')
        else:
            rc = {}                                  # so a forma: a receita em arquivo e lida/validada em rodar()
    so(rc, RECEITA_CHAVES, 'receita')
    if 'v' in rc and rc['v'] != 1:
        falha('receita.v deve ser 1 (fxlab.text_recipe.v1)')
    rt, rw, rfx = rc.get('text') or {}, rc.get('warp') or {}, rc.get('fx') or {}
    for d, ok, onde in ((rt, RECEITA_TEXT, 'receita.text'), (rw, RECEITA_WARP, 'receita.warp'), (rfx, RECEITA_FX, 'receita.fx')):
        if not isinstance(d, dict):
            falha('%s deve ser objeto' % onde)
        so(d, ok, onde)
    valor = rt.get('value', 'PUMP IT UP')
    if not (isinstance(valor, str) and 1 <= len(valor) <= 200):
        falha('receita.text.value deve ser texto de 1 a 200 caracteres')
    wt = rw.get('type', 'arch')
    if wt not in WARP_ENUM:
        falha('receita.warp.type invalido: %s' % wt)
    for k, lo, hi in (('bend', -1, 1), ('h', -1, 1), ('v', -1, 1)):
        if k in rw and not (_num(rw[k]) and lo <= rw[k] <= hi):
            falha('receita.warp.%s fora de %g..%g' % (k, lo, hi))
    if rw.get('orientation', 'horizontal') not in ('horizontal', 'vertical'):
        falha('receita.warp.orientation invalida')
    if rw.get('profile', 'pro') not in ('pro', 'v4'):
        falha('receita.warp.profile invalido')
    if (rfx.get('duotone') or {}).get('on'):
        falha('efeito nao suportado no video: fx.duotone')

    def faixa(d, k, lo, hi, onde):
        if k in d and not (_num(d[k]) and lo <= d[k] <= hi):
            falha('%s.%s fora de %g..%g' % (onde, k, lo, hi))

    def hexcor(d, k, onde):
        if k in d and not (isinstance(d[k], str) and re.fullmatch(r'#[0-9a-fA-F]{6}', d[k])):
            falha('%s.%s deve ser "#rrggbb"' % (onde, k))
    lq, glo, sha, scn = rw.get('liquid') or {}, rc.get('glow') or {}, rc.get('shadow') or {}, rfx.get('scanlines') or {}
    for k, lo, hi in (('amp', 0, 1), ('freq', 0.5, 8), ('speed', 0, 4)):
        faixa(lq, k, lo, hi, 'receita.warp.liquid')
    for k, lo, hi in (('size', 2, 200), ('gain', 0, 4), ('pulse', 0, 1), ('speed', 0, 6)):
        faixa(glo, k, lo, hi, 'receita.glow')
    hexcor(glo, 'color', 'receita.glow')
    for k, lo, hi in (('x', -100, 100), ('y', -100, 100), ('blur', 0, 100), ('opacity', 0, 1)):
        faixa(sha, k, lo, hi, 'receita.shadow')
    hexcor(sha, 'color', 'receita.shadow')
    faixa(scn, 'amount', 0, 1, 'receita.fx.scanlines'); faixa(scn, 'period', 2, 20, 'receita.fx.scanlines')
    for k in ('chromatic', 'glitch', 'grain'):
        faixa(rfx.get(k) or {}, 'amount', 0, 1, 'receita.fx.' + k)
    faixa(rfx.get('pixelate') or {}, 'size', 0.05, 1, 'receita.fx.pixelate')
    blt = rc.get('bolts') or {}
    for k, lo, hi in (('count', 1, 8), ('intensity', 0, 1), ('rate', 1, 30)):
        faixa(blt, k, lo, hi, 'receita.bolts')
    hexcor(blt, 'color', 'receita.bolts')
    faixa(rfx.get('glitch') or {}, 'rate', 1, 30, 'receita.fx.glitch')
    # fonte
    f = tx['fonte']
    if not isinstance(f, dict):
        falha('texto.fonte deve ser objeto')
    so(f, ('arquivo',), 'texto.fonte')
    if not (isinstance(f.get('arquivo'), str) and os.path.isabs(f['arquivo']) and f['arquivo'].lower().endswith(('.ttf', '.otf'))):
        falha('texto.fonte.arquivo deve ser caminho ABSOLUTO de um .ttf/.otf')
    # layout
    ly = tx['layout']
    if not isinstance(ly, dict):
        falha('texto.layout deve ser objeto')
    so(ly, ('centro_x', 'centro_y', 'largura_rel', 'canvas_larg_rel', 'espaco_linha', 'intensidade', 'cor'), 'texto.layout')
    for k in ('centro_x', 'centro_y', 'largura_rel'):
        if k not in ly:
            falha('texto.layout.%s obrigatorio' % k)
    for k in ('centro_x', 'centro_y'):
        if not (_num(ly[k]) and -1 <= ly[k] <= 1):
            falha('texto.layout.%s fora de -1..1' % k)
    if not (_num(ly['largura_rel']) and 0 < ly['largura_rel'] <= 1):
        falha('texto.layout.largura_rel fora de (0, 1]')
    for k, lo, hi in (('canvas_larg_rel', 0, 1.5), ('espaco_linha', 0.5, 2), ('intensidade', 0, 10)):
        if k in ly and not (_num(ly[k]) and lo <= ly[k] <= hi and (k != 'canvas_larg_rel' or ly[k] > 0)):
            falha('texto.layout.%s fora dos limites' % k)
    if 'cor' in ly and not (isinstance(ly['cor'], list) and len(ly['cor']) == 3 and all(_num(c) and 0 <= c <= 1 for c in ly['cor'])):
        falha('texto.layout.cor deve ter 3 valores 0..1')
    # janela
    jn = tx.get('janela_s') or {}
    if not isinstance(jn, dict):
        falha('texto.janela_s deve ser objeto')
    so(jn, ('de', 'ate'), 'texto.janela_s')
    de, ate = jn.get('de', 0.0), jn.get('ate')
    if not (_num(de) and de >= 0) or not (ate is None or (_num(ate) and ate >= 0)):
        falha('texto.janela_s invalida')
    if ate is not None and ate <= de:
        falha('texto.janela_s.ate deve ser maior que de')
    # trechos
    trechos = tx.get('trechos')
    if trechos is not None:
        if not (isinstance(trechos, list) and len(trechos) <= 8):
            falha('texto.trechos deve ser lista de ate 8 itens')
        for t in trechos:
            if not isinstance(t, dict):
                falha('texto.trechos: item deve ser objeto')
            so(t, ('de_s', 'warp'), 'texto.trechos[]')
            if not (_num(t.get('de_s')) and t['de_s'] >= 0) or t.get('warp') not in TIPOS_WARP:
                falha('texto.trechos[]: de_s>=0 e warp em %s' % '/'.join(TIPOS_WARP))
    elif wt not in TIPOS_WARP and wt != 'none':
        falha('warp "%s" nao suportado no video (use arch, arc, arcLower, arcUpper, shellLower ou shellUpper)' % wt)
    # reacao
    rea = tx.get('reacao') or {}
    if not isinstance(rea, dict):
        falha('texto.reacao deve ser objeto')
    so(rea, ('warp', 'chromatic', 'glitch', 'glow', 'liquid'), 'texto.reacao')       # glow e liquid: campos ADITIVOS propostos em 2026-12-12 (ainda fora do schema v0.2)
    lim = {'warp': ((-1.5, 1.5),), 'chromatic': ((0, 0.2),), 'glow': ((-2, 2),), 'liquid': ((0, 4),)}
    for nome in ('warp', 'chromatic', 'glow', 'liquid'):
        if nome in rea:
            r = rea[nome]
            if not isinstance(r, dict):
                falha('texto.reacao.%s deve ser objeto' % nome)
            so(r, ('sinal', 'ganho'), 'texto.reacao.' + nome)
            if r.get('sinal') not in SINAIS_ENUM or not (_num(r.get('ganho')) and lim[nome][0][0] <= r['ganho'] <= lim[nome][0][1]):
                falha('texto.reacao.%s: sinal em %s e ganho em %s' % (nome, '/'.join(SINAIS_ENUM), lim[nome][0]))
    if 'glitch' in rea:
        r = rea['glitch']
        if not isinstance(r, dict):
            falha('texto.reacao.glitch deve ser objeto')
        so(r, ('sinal', 'limiar', 'bandas', 'max_rel', 'prob_faixa', 'seed', 'rate'), 'texto.reacao.glitch')
        if r.get('sinal') not in SINAIS_ENUM:
            falha('texto.reacao.glitch.sinal invalido')
        for k, lo, hi in (('limiar', 0, 1), ('max_rel', 0, 0.2), ('prob_faixa', 0, 1)):
            if k in r and not (_num(r[k]) and lo <= r[k] <= hi):
                falha('texto.reacao.glitch.%s fora de %g..%g' % (k, lo, hi))
        if 'bandas' in r and not (isinstance(r['bandas'], int) and not isinstance(r['bandas'], bool) and 1 <= r['bandas'] <= 32):
            falha('texto.reacao.glitch.bandas fora de 1..32')
        if 'rate' in r and not (_num(r['rate']) and 0 < r['rate'] <= 60):
            falha('texto.reacao.glitch.rate fora de (0, 60]')
        if 'seed' in r and not (isinstance(r['seed'], int) and not isinstance(r['seed'], bool)):
            falha('texto.reacao.glitch.seed deve ser inteiro')
    # ---- configuracao interna
    base = dict(bend=float(rw.get('bend', 0.5)), h=float(rw.get('h', 0)), v=float(rw.get('v', 0)), orientation=rw.get('orientation', 'horizontal'), profile=rw.get('profile', 'pro'))
    aw = rea.get('warp')
    audio_w = dict(sinal=aw['sinal'], ganho=float(aw['ganho'])) if aw else None
    if trechos:
        tipos = sorted([(float(t['de_s']), t['warp']) for t in trechos])
        if tipos[0][0] > 0:
            tipos.insert(0, (0.0, wt if wt in TIPOS_WARP else 'arc'))
    else:
        tipos = [(0.0, wt if wt in TIPOS_WARP else 'arc')]
        if wt == 'none':
            base['bend'] = 0.0; audio_w = None
    warps = [dict(base, type=tp, audio=audio_w, de_s=d) for d, tp in tipos]
    # ---- efeitos do FX Lab (formulas do doc 04): valores brutos aqui; pixels por quadro em params_fx() (dependem de u = canvas/1000)
    def rd(nome):
        r_ = rea.get(nome)
        return dict(sinal=r_['sinal'], ganho=float(r_['ganho'])) if r_ else None
    liq = None
    if float(lq.get('amp', 0)) > 0 or 'liquid' in rea:
        liq = dict(amp=float(lq.get('amp', 0.5 if 'liquid' in rea and not lq else 0)), freq=float(lq.get('freq', 2)), speed=float(lq.get('speed', 0.5)), audio=rd('liquid'))
        for w_ in warps:
            w_['liquid'] = dict(amp=liq['amp'], freq=liq['freq'], speed=liq['speed'])
    cr, gl = rfx.get('chromatic') or {}, rfx.get('glitch') or {}
    chromatic = glitch = glow = shadow = scan = None
    if cr.get('on') or 'chromatic' in rea:
        chromatic = dict(amount=float(cr.get('amount', 0.4)) if cr.get('on') else 0.0, audio=rd('chromatic'))
    if gl.get('on') or 'glitch' in rea:
        ag = rea.get('glitch')
        glitch = dict(amount=float(gl.get('amount', 0.4)), rate=float((ag or {}).get('rate', gl.get('rate', 10))), bandas=int((ag or {}).get('bandas', 28)), seed=int((ag or {}).get('seed', rc.get('seed', 1337))),
                      prob=(float(ag['prob_faixa']) if ag and 'prob_faixa' in ag else None), max_rel=(float(ag['max_rel']) if ag and 'max_rel' in ag else None),
                      audio=(dict(sinal=ag['sinal'], limiar=float(ag.get('limiar', 0.35))) if ag else None))
    if glo.get('on') or 'glow' in rea:
        glow = dict(rgb=hex_rgb(glo.get('color', '#00f2ff')), size=float(glo.get('size', 40)), gain=float(glo.get('gain', 2.2)), pulse=float(glo.get('pulse', 0)),
                    speed=float(glo.get('speed', 1)), audio=rd('glow'), on=bool(glo.get('on')))
    if sha.get('on'):
        shadow = dict(rgb=hex_rgb(sha.get('color', '#000000')), x=float(sha.get('x', 0)), y=float(sha.get('y', 14)), blur=float(sha.get('blur', 22)), opacity=float(sha.get('opacity', 0.6)))
    if scn.get('on'):
        scan = dict(amount=float(scn.get('amount', 0.5)), period=float(scn.get('period', 6)))
    pixel = grain = bolts = None
    px_, gn_ = rfx.get('pixelate') or {}, rfx.get('grain') or {}
    semente = int(rc.get('seed', 1337))                        # padrao do FX Lab (DEFAULT_RECIPE.seed)
    if px_.get('on'):
        pixel = dict(size=float(px_.get('size', 0.3)))
    if gn_.get('on'):
        grain = dict(amount=float(gn_.get('amount', 0.4)), seed=semente)
    if blt.get('on'):
        bolts = dict(rgb=hex_rgb(blt.get('color', '#00f2ff')), count=int(blt.get('count', 3)), intensity=float(blt.get('intensity', 0.6)), rate=float(blt.get('rate', 12)), seed=semente)
    cor = ly.get('cor')
    if cor is None:
        hx = rt.get('color', '#ffffff').lstrip('#')
        cor = [(int(hx[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)] if len(hx) == 6 else [1, 1, 1]
    return dict(
        texto=dict(conteudo=valor, fonte=f['arquivo'], cor=cor, intensidade=float(ly.get('intensidade', 1.0)), largura_rel=float(ly['largura_rel']),
                   espaco_linha=float(ly.get('espaco_linha', 1.0)), bitmap_px=BITMAP_PX),
        layout=dict(centro_x=float(ly['centro_x']), centro_y=float(ly['centro_y']), canvas_larg_rel=float(ly.get('canvas_larg_rel', 1.0))),
        warps=warps, chromatic=chromatic, glitch=glitch, glow=glow, shadow=shadow, scan=scan, liquid=liq, pixel=pixel, grain=grain, bolts=bolts, janela=(float(de), None if ate is None else float(ate)),
        ignorado=dict(text_xy_size=[rt.get(k) for k in ('x', 'y', 'size') if k in rt]))


# ================================================================== texto sobre a cena A (usado pelo rodar_job.py)
def _jsround(v):
    return int(math.floor(v + 0.5))          # Math.round do JS


def margem_fx(cfg, canvas_px, W):
    """Pior caso (fracao de W) que glitch, chromatic, glow e sombra espalham o texto para fora do bitmap: entra na folga automatica de largura_rel."""
    u = canvas_px / 1000.0; px = 0.0
    g = cfg.get('glitch')
    if g:
        px += (g['max_rel'] * W) if g['max_rel'] is not None else g['amount'] * 120 * u
    c = cfg.get('chromatic')
    if c:
        px += c['amount'] * 30 * u + (abs(c['audio']['ganho']) * W if c.get('audio') else 0.0)
    gl = cfg.get('glow')
    if gl:
        pfm = 1 + gl['pulse'] * 0.5 + (abs(gl['audio']['ganho']) if gl.get('audio') else 0.0)
        px += 3 * gl['size'] * u * pfm / 2
    sh = cfg.get('shadow')
    if sh:
        px += max(abs(sh['x']), abs(sh['y'])) * u + 3 * sh['blur'] * u / 2
    lq = cfg.get('liquid')
    if lq:
        px += lq['amp'] * 0.05 * canvas_px / 2          # o liquido desloca a amostragem ate amp*0,05 (x) em coordenadas normalizadas do canvas
    if cfg.get('pixel'):
        px += _jsround(cfg['pixel']['size'] * 40 * u)
    return px / W


def cfg_compfx(cfg, canvas_px, linear=True):
    """Configuracao estatica do CompFX (texto_fx_efeitos.py). linear=True: cores de glow/sombra do hex (sRGB) para linear de cena (como a cor do texto); False: valores crus (paridade)."""
    u = canvas_px / 1000.0
    cv = (lambda rgb: [c ** 2.2 for c in rgb]) if linear else (lambda rgb: list(rgb))
    o = {}
    if cfg.get('glow'):
        o['glow'] = dict(rgb=cv(cfg['glow']['rgb']))
    if cfg.get('shadow'):
        sh = cfg['shadow']
        o['shadow'] = dict(rgb=cv(sh['rgb']), dx=_jsround(sh['x'] * u), dy=_jsround(sh['y'] * u), sigma=sh['blur'] * u / 2, opacity=sh['opacity'])
    if cfg.get('glitch'):
        o['glitch'] = dict(bandas=cfg['glitch']['bandas'])
    if cfg.get('chromatic'):
        o['chroma'] = True
    if cfg.get('scan'):
        o['scan'] = dict(amount=cfg['scan']['amount'], period=max(2.0, cfg['scan']['period'] * u))
    if cfg.get('pixel'):
        o['pixel'] = dict(p=max(1, _jsround(cfg['pixel']['size'] * 40 * u)))
    if cfg.get('grain'):
        o['grain'] = dict(amount=cfg['grain']['amount'], seed=cfg['grain']['seed'], linear=linear)
    return o


def params_fx(cfg, canvas_px, W, t, niv):
    """Parametros por instante t (s) conforme resolveFrame do FX Lab. niv(sinal) -> nivel 0..1 no quadro (so para a reacao; None = sem audio).
    Retorna glow_sigma/glow_gain, glitch_dx (px inteiros por faixa), chroma_px (inteiro)."""
    from texto_fx_efeitos import glitch_deslocamentos
    u = canvas_px / 1000.0; p = {}
    gl = cfg.get('glow')
    if gl:
        pf = 1 + gl['pulse'] * 0.5 * math.sin(2 * math.pi * gl['speed'] * t) if gl['pulse'] > 0 else 1.0
        if gl.get('audio') and niv:
            pf += gl['audio']['ganho'] * niv(gl['audio']['sinal'])
        pf = max(0.0, pf)
        p['glow_sigma'] = gl['size'] * u * pf / 2; p['glow_gain'] = gl['gain'] * pf
    c = cfg.get('chromatic')
    if c:
        px = _jsround(c['amount'] * 30 * u) if c['amount'] > 0 else 0
        if c.get('audio') and niv:
            px += _jsround(c['audio']['ganho'] * niv(c['audio']['sinal']) * W)
        p['chroma_px'] = px
    g = cfg.get('glitch')
    if g:
        on = True
        if g.get('audio') and niv:
            on = niv(g['audio']['sinal']) >= g['audio']['limiar']
        prob = g['prob'] if g['prob'] is not None else g['amount'] * 0.6
        mx = g['max_rel'] * W if g['max_rel'] is not None else g['amount'] * 120 * u
        p['glitch_dx'] = glitch_deslocamentos(g['bandas'], int(math.floor(t * g['rate'])), g['seed'], prob, mx) if on else [0] * g['bandas']
        p['glitch_on'] = on and any(p['glitch_dx'])
    if cfg.get('grain'):
        p['grao_passo'] = int(math.floor(t * 24))
    if cfg.get('bolts'):
        p['raio_passo'] = int(math.floor(t * cfg['bolts']['rate']))
    return p


def bitmaps_linhas(tx, linhas, N, pasta):
    """Um bitmap por texto distinto, todos com o mesmo corpo (a linha mais larga ocupa largura_rel). -> (alfa da uniao, info, imagem da 1a, {linha: imagem}).
    A folga conferida na uniao vale para cada linha."""
    valores = list(dict.fromkeys(ln['valor'] for ln in linhas))
    png = lambda n: barra(os.path.join(pasta, 'texto_linha_%03d.png' % n))
    escalas = []
    for n, v in enumerate(valores):
        _a, info, im = renderiza_bitmap(dict(tx, conteudo=v), N, png(n))
        escalas.append(info['escala']); bpy.data.images.remove(im)
    esc = min(escalas)
    uniao, info0, por_valor = None, None, {}
    for n, v in enumerate(valores):
        a, info, im = renderiza_bitmap(dict(tx, conteudo=v, escala=esc), N, png(n))
        uniao = a if uniao is None else np.maximum(uniao, a)
        info0 = info0 or info; por_valor[v] = im
    return uniao, info0, por_valor[valores[0]], {k: por_valor[ln['valor']] for k, ln in enumerate(linhas)}


def prepara_linha_no_material(mat):
    """Devolve o no de textura do material do warp e insere um fator de opacidade entre o alfa e a mistura (1.0 = identico)."""
    nt = mat.node_tree
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    mix = next(n for n in nt.nodes if n.type == 'MIX_SHADER')
    fac = mix.inputs['Fac'].links[0].from_socket
    op = nt.nodes.new('ShaderNodeMath'); op.operation = 'MULTIPLY'; op.inputs[1].default_value = 1.0
    nt.links.new(fac, op.inputs[0]); nt.links.new(op.outputs[0], mix.inputs['Fac'])
    return tex, op


class TextoVideo:
    """Constroi a cena do texto (cena B), a folga automatica de largura_rel, o compositor (no fim do da cena A) e aplica os parametros por quadro."""

    def __init__(self, cfg, scA, W, H, fps, S, pasta, falha):
        self.cfg, self.sc, self.W, self.H, self.fps = cfg, scA, W, H, fps
        tx, lay, warps = dict(cfg['texto']), cfg['layout'], cfg['warps']
        N = int(tx['bitmap_px']); lr0 = tx['largura_rel']
        self.canvas_px = lay['canvas_larg_rel'] * W
        for w_ in warps:
            w_['conv'] = dict(dest=self.canvas_px, src=int(tx['bitmap_px']))
        E = dict(margem=margem_fx(cfg, self.canvas_px, W))
        self.E = E
        centro = (lay['centro_x'], lay['centro_y'] * (H / W)); cs = lay['canvas_larg_rel']
        png = barra(os.path.join(pasta, 'texto_bitmap.png'))
        lr, passos, ok = lr0, 0, False
        self.linhas = cfg.get('linhas'); imgs_linhas = {}
        while True:
            tx['largura_rel'] = lr
            if self.linhas:
                alfa, info_bmp, img, imgs_linhas = bitmaps_linhas(tx, self.linhas, N, pasta)
            else:
                alfa, info_bmp, img = renderiza_bitmap(tx, N, png)
            folga, quadro, ok_c, ok_q = self._folga(alfa, warps, lay, E, N, centro, cs, H / W)
            if ok_c and ok_q:
                ok = True; break
            for im_ in ({i_.name: i_ for i_ in imgs_linhas.values()}.values() if self.linhas else (img,)):
                bpy.data.images.remove(im_)
            lr *= 0.95; passos += 1
            if lr < LARGURA_MIN_REL * lr0 - 1e-9:
                break
        self.largura_pedida, self.largura_efetiva, self.folga_ok = lr0, lr, ok
        self.erro_folga = None if ok else 'texto_fora_do_quadro: nem %.0f%% da largura pedida (%.3f) cabe com o bend maximo, chromatic e glitch' % (LARGURA_MIN_REL * 100, lr0 * LARGURA_MIN_REL)
        if not ok:
            falha(self.erro_folga)
        self.info_bmp, self.folga, self.quadro, self.passos = info_bmp, folga, quadro, passos
        self.raios = None
        bl_ = cfg.get('bolts')
        if bl_:                                 # texto + raios num bitmap pre-multiplicado, redesenhado a cada passo (rate por segundo)
            k_ = float(tx.get('intensidade', 1.0))
            bx = info_bmp['bbox_norm']['x']
            geo = (N / 2.0, N / 2.0, (bx[1] - bx[0]) / 2.0 * N, info_bmp['escala'] * N / 2.0)
            lin = lambda rgb: [(c ** 2.2) * k_ for c in rgb]
            bpy.data.images.remove(img)
            img = imagem_pm('texto_raios', N)
            self.raios = dict(img=img, alfa=alfa, cor=[c * k_ for c in tx['cor']], geo=geo, u=N / 1000.0, passo=None,
                              cfg=dict(bl_, rgb=lin(bl_['rgb']), branco=[k_] * 3))
        self.scB, bn0 = cena_texto('texto', (W, H), img, warps[0], tx, centro, cs, 2.0, empacotado=bl_ is not None)
        self.plano = bpy.data.objects['texto_plano']
        self.mats = [self.plano.data.materials[0]]; self.bends = [bn0]
        for wd in warps[1:]:
            m_, bn_ = material_warp_pm(img, wd) if bl_ else material_warp(img, wd, tx['cor'], tx['intensidade'])
            self.mats.append(m_); self.bends.append(bn_)
        self.imgs_linhas, self.opacidade, self.tex_nos = imgs_linhas, [], []
        if self.linhas:                             # um plano so: a cada quadro troca a imagem da linha e a opacidade do fade
            from linhas_lib import agenda
            self.agenda = agenda(self.linhas, float(cfg['t0']), fps, int(cfg['nf']))
            for m_ in self.mats:
                no_tex, no_op = prepara_linha_no_material(m_)
                self.tex_nos.append(no_tex); self.opacidade.append(no_op)
        ch_px = cs * W; cy_px = H / 2 + lay['centro_y'] * H / 2
        from texto_fx_efeitos import CompFX
        top = int(round(H - cy_px - ch_px / 2))
        self.comp = CompFX(scA, self.scB, W, H, (top, int(round(ch_px))), cfg_compfx(cfg, ch_px, linear=True), reusar_grupo=True)
        self.S_cache = {k: sinal(S, k) for k in SINAIS_ENUM}
        self.glitch_ativos = 0; self.quadros = 0
        n_ = len(self.S_cache['kick']); self.fase = None
        lq = cfg.get('liquid')
        if lq:                                  # fase(i) = 2*pi*(speed*i/fps + ganho * soma_{k<i} nivel_k / fps): funcao so do quadro e da analise (render por faixa bate)
            soma = np.zeros(n_, np.float64)
            if lq.get('audio'):
                soma[1:] = lq['audio']['ganho'] * np.cumsum(self.S_cache[lq['audio']['sinal']].astype(np.float64))[:-1]
            self.fase = 2 * np.pi * (lq['speed'] * np.arange(n_) + soma) / fps

    @staticmethod
    def _folga(alfa, warps, lay, E, N, centro, cs, lim_y):
        """Bounding box: canvas (alfa na borda) e quadro (inclui chromatic e glitch maximos), no pior caso de bend de cada trecho."""
        folga, quadro = {}, {}
        fx_ = float(E.get('margem', 0.0))
        for k_, wd in enumerate(warps):
            g_ = float((wd.get('audio') or {}).get('ganho', 0)); lo = min(wd['bend'], wd['bend'] + g_); hi = max(wd['bend'], wd['bend'] + g_)
            lo, hi = max(-1.5, lo), min(1.5, hi)
            m = max(abs(lo), abs(hi))
            for b in (-m, m):
                o = warp_ref_imagem(alfa, wd, b)
                folga['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(alfa_na_borda=round(float(max(o[:2].max(), o[-2:].max(), o[:, :2].max(), o[:, -2:].max())), 3))
            for b in (lo, hi):
                o = warp_ref_imagem(alfa, wd, b)
                ys_, xs_ = np.nonzero(o > 0.05)
                if len(xs_) == 0:
                    continue
                x0 = centro[0] + (xs_.min() / N * 2 - 1) * cs - fx_ * 2; x1 = centro[0] + ((xs_.max() + 1) / N * 2 - 1) * cs + fx_ * 2
                y1 = centro[1] - (ys_.min() / N * 2 - 1) * cs; y0 = centro[1] - ((ys_.max() + 1) / N * 2 - 1) * cs
                quadro['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(x=[round(x0, 3), round(x1, 3)], y=[round(y0, 3), round(y1, 3)])
        ok_c = all(f['alfa_na_borda'] < 0.01 for f in folga.values())
        ok_q = all(q['x'][0] >= -0.97 and q['x'][1] <= 0.97 and q['y'][0] >= -lim_y * 0.97 and q['y'][1] <= lim_y * 0.97 for q in quadro.values())
        return folga, quadro, ok_c, ok_q

    def quadro_i(self, i):
        """Aplica os parametros do quadro i (0-based) antes de renderizar."""
        warps = self.cfg['warps']; t = i / self.fps
        sg = max(k for k, wd in enumerate(warps) if wd['de_s'] <= t + 1e-9)
        de, ate = self.cfg['janela']
        visivel = (t + 1e-9 >= de) and (ate is None or t < ate)
        if self.linhas:
            from linhas_lib import no_quadro
            k_ln, op_ = no_quadro(self.agenda, i)
            visivel = k_ln is not None
            if visivel:
                self.tex_nos[sg].image = self.imgs_linhas[k_ln]
                self.opacidade[sg].inputs[1].default_value = op_
        self.plano.hide_render = not visivel
        self.plano.data.materials[0] = self.mats[sg]
        n_ = len(self.S_cache['kick']); ii = min(i, n_ - 1)
        niv = lambda nome: float(self.S_cache[nome][ii])
        wd = warps[sg]; au = wd.get('audio')
        self.bends[sg].outputs[0].default_value = min(1.5, max(-1.5, wd['bend'] + (au['ganho'] * niv(au['sinal']) if au else 0.0)))
        if self.fase is not None:
            nd = self.mats[sg].node_tree.nodes.get('liq_fase')
            if nd is not None:
                nd.outputs[0].default_value = float(self.fase[ii])
        p = params_fx(self.cfg, self.canvas_px, self.W, t, niv)
        if not visivel and 'glitch_dx' in p:
            p['glitch_dx'] = [0] * len(p['glitch_dx']); p['glitch_on'] = False
        r_ = self.raios
        if r_ is not None and visivel and p['raio_passo'] != r_['passo']:
            from texto_fx_efeitos import camada_raios
            grava_pm(r_['img'], camada_raios(r_['alfa'], r_['cor'], r_['cfg'], p['raio_passo'], r_['geo'], r_['u'])); r_['passo'] = p['raio_passo']
        self.comp.quadro(p.get('glow_sigma'), p.get('glow_gain'), p.get('glitch_dx'), p.get('chroma_px'), p.get('grao_passo'))
        self.quadros += 1; self.glitch_ativos += 1 if p.get('glitch_on') else 0
        return p

    def _info_linhas(self):
        if not self.linhas:
            return {}
        nf = int(self.cfg['nf'])
        return dict(linhas_total=len(self.linhas), linhas=[dict(indice=self.linhas[a['linha']]['indice'], valor=self.linhas[a['linha']]['valor'],
                    quadro_ini=max(0, a['q_ini']) + 1, quadro_fim=min(nf, a['q_fim'])) for a in self.agenda])

    def info(self):
        return dict(self._info_linhas(), aplicado=True, fonte=os.path.basename(self.cfg['texto']['fonte']),
                    efeitos=['warp:' + '>'.join(w['type'] for w in self.cfg['warps'])] + [k for k in ('bolts', 'liquid', 'glow', 'shadow', 'pixel', 'chromatic', 'glitch', 'scan', 'grain') if self.cfg.get(k)],
                    largura_rel_pedida=round(self.largura_pedida, 4), largura_rel_efetiva=round(self.largura_efetiva, 4), passos_folga=self.passos,
                    folga=dict(canvas_ok=True, quadro_ok=True), glitch_quadros_ativos=self.glitch_ativos, ignorado=self.cfg['ignorado'], recusado=[])
