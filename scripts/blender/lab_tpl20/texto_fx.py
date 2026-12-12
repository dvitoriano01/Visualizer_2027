# TEXTO FX nativo no Blender (experimento, frente C, 2026-12-11): texto "MIDNIGHT CITY" sobre o clipe do ico_tunel, com 3 efeitos lidos de um JSON:
#   arc       -> warp por INVERSE MAPPING no shader (nos Math sobre o UV do texto renderizado). FORMULA DO FX LAB (perfil 'pro', 2026-12-11, v2 deste arquivo;
#                Zentraw_2027/labs/fx-lab/core/warp.mjs, warpFast): orientacao (troca de eixos), H/V (nx /= max(0.2, 1-ny*h*0.4); ny /= max(0.2, 1-nx*v*0.4)),
#                b = bend*0.85; sy = ny + b*cos(clamp(nx,-1,1)*pi/2)*(1+ny*0.3); sx = nx. Perfil 'v4': forma 1-cx^2 e sem o fator (1+ny*0.3).
#                Coordenadas normalizadas [-1,1], eixos de tela (y para baixo), mapeamento INVERSO (destino -> origem): com bend>0 o centro do texto SOBE.
#                (v1 usava sy = ny - bend*(1 - nx^2) do doc 01 antigo: sinal oposto e 15% mais curva; substituida.) `bend` ligado ao kick
#                v3: tambem Arch PRO (arch), Arc Lower/Upper e Shell Lower/Upper (codigos 1 e 3-6 do warpFast); o efeito 'warp' alterna o tipo por trechos.
#   chromatic -> separacao de canais no compositor (R +d, B -d), distancia ligada ao kick
#   glitch    -> faixas horizontais deslocadas por quadro no compositor (semente fixa), disparadas pela caixa
# Nao altera CANON: reusa rodar_job.py (analise, janela, encode, faststart) e job_t1.py (cena T1) como biblioteca.
#   blender -b --factory-startup --python texto_fx.py -- spec=<json> [modo=render|bench|fidelidade]
import bpy, sys, os, json, time, math, importlib.util, shutil
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
_s = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
RJ = importlib.util.module_from_spec(_s); _s.loader.exec_module(RJ)
barra = RJ._barra

SINAIS = {'kick': 'kick', 'caixa': 'snare', 'snare': 'snare', 'hat': 'hat', 'baixo': 'bass', 'bass': 'bass'}


# ------------------------------------------------------------------ funcao pura do warp (a mesma da capa) + referencia numpy
TIPOS_WARP = {'arch': 1, 'arc': 2, 'arcLower': 3, 'arcUpper': 4, 'shellLower': 5, 'shellUpper': 6}      # codigos do warp.mjs (WARP_CODES)


def _suave(ny):
    s_ = np.clip((ny + 1) / 2, 0, 1)
    return s_ * s_ * (3 - 2 * s_)


def warp_ponto(nx, ny, e, bend):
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
    a = passe(0.3)
    cols = np.nonzero(a.max(0) > 0.5)[0]
    if len(cols) == 0:
        raise RuntimeError('texto nao apareceu no bitmap (fonte/escala)')
    larg1 = (cols[-1] - cols[0] + 1) / N * 2.0
    esc = 0.3 * (2.0 * float(tx['largura_rel'])) / larg1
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
    if vert:
        sx, sy = sy, sx
    su = M('MULTIPLY', M('ADD', sx, 1.0), 0.5)
    sv = M('MULTIPLY', M('SUBTRACT', 1.0, sy), 0.5)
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


def cena_texto(nome, res, img, e, tx, centro_xy, larg_rel, ortho_h, sonda=False):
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
    mat, bend = material_probe(e) if sonda else material_warp(img, e, tx.get('cor', [1, 1, 1]), float(tx.get('intensidade', 1.0)))
    po.data.materials.append(mat)
    return sc, bend


# ------------------------------------------------------------------ compositor (cena A): glitch por faixas + chromatic + alpha over
class Comp:
    def __init__(self, scA, scB, W, H, canvas_px, cfg):
        """cfg: dict(texto=bool, glitch=dict|None, chromatic=dict|None). canvas_px = (y0_px_da_base, altura_px) da regiao do texto."""
        self.glitch_tr, self.chroma = [], None
        ng = bpy.data.node_groups.new('textfx', 'CompositorNodeTree'); scA.compositing_node_group = ng
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        N = ng.nodes; L = ng.links
        out = N.new('NodeGroupOutput')
        rlA = N.new('CompositorNodeRLayers'); rlA.scene = scA
        if not cfg.get('texto'):
            L.new(rlA.outputs['Image'], out.inputs['Image']); return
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
        ao = N.new('CompositorNodeAlphaOver'); L.new(rlA.outputs['Image'], ao.inputs['Background']); L.new(cur, ao.inputs['Foreground'])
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


def main():
    args = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a)
    spec = json.load(open(args['spec'], encoding='utf-8'))
    modo = args.get('modo', 'render')
    E = {e['type']: e for e in spec['efeitos']}
    base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(args['spec'])), spec['base_spec']), encoding='utf-8'))
    base.update(spec.get('sobrescreve_base', {}))
    base['janela'] = spec['janela']
    out_dir = barra(spec['saida']['pasta']); os.makedirs(out_dir, exist_ok=True)
    base['saida'] = dict(pasta=out_dir, mux_audio=True)
    sp = RJ.validar(base)
    fps = sp['fps']; audio = sp['midia']['audio']
    tm = {}
    t = time.perf_counter()
    caminho, _s_an, _reus = RJ.resolver_analise(sp, out_dir)
    t0, dur, total = RJ.escolher_janela(sp, caminho, fps)
    nf = max(1, int(round(dur * fps)))
    print('TEXTOFX janela t0=%.3f dur=%.2f nf=%d' % (t0, dur, nf), flush=True)
    import job_t1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S, _ctx, _rel = job_t1.montar(sp, os.path.dirname(caminho), os.path.basename(caminho)[:-len(J.ANALISE_SUFIXO)], audio, t0, nf, fps)
    scA = bpy.context.scene
    W = int(scA.render.resolution_x * scA.render.resolution_percentage / 100); H = int(scA.render.resolution_y * scA.render.resolution_percentage / 100)
    # ---- texto
    N = int(spec['texto'].get('bitmap_px', 1024))
    alfa, info_bmp, img = renderiza_bitmap(spec['texto'], N, out_dir + '/texto_bitmap.png')
    # warps: efeito 'arc' (um tipo, compat.) ou 'warp' com 'trechos' [{de_s, warp:{type,bend,h,v,orientation,profile}}] e 'audio' comum (alterna o tipo por trecho)
    if 'warp' in E:
        wsp = E['warp']; warps = sorted([dict(t_['warp'], audio=wsp.get('audio'), de_s=float(t_['de_s'])) for t_ in wsp['trechos']], key=lambda d: d['de_s'])
    else:
        warps = [dict(E['arc'], de_s=0.0)]
    lay = spec['layout']
    centro = (lay['centro_x'] * 1.0, lay['centro_y'] * (H / W) * 1.0)           # y em unidades de largura (ortho horizontal = 2 -> x in [-1,1])
    gl = E.get('glitch'); cr_ = E.get('chromatic')
    folga_x = (float(gl['max_rel']) if gl else 0.0) + ((float(cr_['dist_rel']) + abs(float((cr_.get('audio') or {}).get('ganho', 0)))) if cr_ else 0.0)   # em fracao da largura (quadro x in [-1,1] = 2 larguras de meia)
    folga = {}; quadro = {}
    lim_y = H / W; cs = float(lay['canvas_larg_rel'])
    for k_, wd in enumerate(warps):
        # folga (bounding box): faixa percorrida pelo bend = base .. base+ganho (e simetrico no canvas); o texto deformado nao pode encostar na borda do canvas nem do quadro
        au = wd.get('audio') or {}
        g_ = float(au.get('ganho', 0)); b_lo = min(wd['bend'], wd['bend'] + g_); b_hi = max(wd['bend'], wd['bend'] + g_)
        for b in (-max(abs(b_lo), abs(b_hi)), max(abs(b_lo), abs(b_hi))):
            o = warp_ref_imagem(alfa, wd, b)
            folga['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(area_relativa=round(float(o.sum() / max(alfa.sum(), 1e-9)), 4), alfa_na_borda=round(float(max(o[:2].max(), o[-2:].max(), o[:, :2].max(), o[:, -2:].max())), 3))
        for b in (b_lo, b_hi):
            o = warp_ref_imagem(alfa, wd, b)
            ys_, xs_ = np.nonzero(o > 0.05)
            x0f = centro[0] + (xs_.min() / N * 2 - 1) * cs - folga_x * 2; x1f = centro[0] + ((xs_.max() + 1) / N * 2 - 1) * cs + folga_x * 2
            y1f = centro[1] - (ys_.min() / N * 2 - 1) * cs; y0f = centro[1] - ((ys_.max() + 1) / N * 2 - 1) * cs      # y mundo (cima positivo)
            quadro['%d_%s_bend_%+.2f' % (k_, wd['type'], b)] = dict(x=[round(x0f, 3), round(x1f, 3)], y=[round(y0f, 3), round(y1f, 3)])
    folga_ok = all(f['alfa_na_borda'] < 0.01 for f in folga.values())    # area_relativa e informativa: fatores do perfil pro estica/comprimem o texto (Jacobiano), nao e recorte
    print('TEXTOFX folga', json.dumps(folga), 'ok=%s' % folga_ok, flush=True)
    folga_quadro_ok = all(q['x'][0] >= -0.97 and q['x'][1] <= 0.97 and q['y'][0] >= -lim_y * 0.97 and q['y'][1] <= lim_y * 0.97 for q in quadro.values())
    print('TEXTOFX folga_quadro', json.dumps(quadro), 'ok=%s' % folga_quadro_ok, flush=True)
    scB, bn0 = cena_texto('texto', (W, H), img, warps[0], spec['texto'], centro, cs, 2.0)
    plano = bpy.data.objects['texto_plano']; mats = [plano.data.materials[0]]; bendnodes = [bn0]
    for wd in warps[1:]:
        m_, bn_ = material_warp(img, wd, spec['texto'].get('cor', [1, 1, 1]), float(spec['texto'].get('intensidade', 1.0))); mats.append(m_); bendnodes.append(bn_)
    seg_de = lambda i: max(k_ for k_, wd in enumerate(warps) if wd['de_s'] <= i / fps + 1e-9)
    arc = warps[0]; bendnode = bendnodes[0]
    S_cache = {k: sinal(S, k) for k in ('kick', 'caixa', 'hat', 'baixo')}
    # regiao (px, origem embaixo) ocupada pelo canvas, para as faixas do glitch
    ch_px = lay['canvas_larg_rel'] * W; cy_px = H / 2 + lay['centro_y'] * H / 2
    canvas_px = (int(cy_px - ch_px / 2), int(ch_px))
    cfg_full = dict(texto=True, glitch=E.get('glitch'), chromatic=E.get('chromatic'))

    def monta(cfg):
        scA.render.use_compositing = True
        return Comp(scA, scB, W, H, canvas_px, cfg)

    def render_quadro(q, caminho):
        scA.frame_set(q); scB.frame_current = q
        scA.render.image_settings.file_format = 'PNG'; scA.render.image_settings.color_mode = 'RGB'; scA.render.filepath = caminho
        bpy.ops.render.render(write_still=True)

    if modo == 'fidelidade':
        fidelidade(spec, arc, img, alfa, out_dir); return
    if modo == 'bench':
        bench(spec, E, S_cache, W, canvas_px, scA, scB, bendnode, nf, out_dir, monta, render_quadro); return
    # ---- render completo
    comp = monta(cfg_full)
    fdir = out_dir + '/frames'; shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    t = time.perf_counter(); por_quadro = []; vals = []
    for i in range(nf):
        sg = seg_de(i); plano.data.materials[0] = mats[sg]
        v = valores_quadro(i, dict(E, arc=warps[sg]), S_cache, W, 0); v['trecho'] = sg; v['tipo'] = warps[sg]['type']; vals.append(v); aplica(v, bendnodes[sg], comp)
        tq = time.perf_counter(); render_quadro(i + 1, barra('%s/f_%05d.png' % (fdir, i + 1))); por_quadro.append(time.perf_counter() - tq)
        print('TEXTOFX q %d/%d %.2fs' % (i + 1, nf, por_quadro[-1]), flush=True)
    tm['render'] = time.perf_counter() - t; tm['per_frame_avg'] = tm['render'] / nf
    # ---- "antes": mesmos quadros sem texto (compositor so com o fundo)
    k = np.asarray(S_cache['kick']); c = np.asarray(S_cache['caixa'])
    segs = np.array([v['trecho'] for v in vals])
    if len(warps) > 1:      # um quadro de pico de kick por trecho + pico da caixa + fim
        idx = sorted(set([int(np.where(segs == q_)[0][np.argmax(k[segs == q_])]) + 1 for q_ in range(len(warps)) if (segs == q_).any()] + [int(np.argmax(c)) + 1, nf]))
    else:
        idx = sorted(set([int(np.argmin(k + c)) + 1, int(np.argmax(k)) + 1, int(np.argmax(c)) + 1, nf // 2, int(nf * 0.8), nf]))
    comp0 = monta(dict(texto=False))
    antes = []
    for q in idx:
        p = barra('%s/antes_%05d.png' % (out_dir, q)); render_quadro(q, p); antes.append(p)
    depois = [barra('%s/f_%05d.png' % (fdir, q)) for q in idx]
    folha_antes_depois(antes, depois, idx, out_dir + '/folha_antes_depois.png', vals)
    # ---- encode + faststart + inspecao
    t = time.perf_counter()
    mp4 = barra(out_dir + '/' + spec['saida']['nome_mp4'])
    RJ.encode(fdir, nf, fps, W, H, audio, t0, mp4, True, False)
    import mp4_util
    mp4_util.faststart(mp4); info = mp4_util.inspeciona(mp4)
    tm['encode'] = time.perf_counter() - t
    for q in idx:
        pass
    shutil.rmtree(fdir, ignore_errors=True)
    res = dict(schema='visualizer.texto_fx.result.v0', mp4=mp4, nf=nf, fps=fps, t0=t0, dur=dur, resolucao=[W, H], motor=sp['motor'], amostras=sp['amostras'],
               timings_s={k: round(v, 3) for k, v in tm.items()}, por_quadro_s=[round(x, 3) for x in por_quadro], quadros_antes_depois=idx,
               texto=info_bmp, folga=dict(ok=folga_ok and folga_quadro_ok, canvas=folga, quadro=quadro), efeitos=spec['efeitos'], mp4_info=dict(faststart=info.get('faststart'), bytes=info.get('bytes')),
               glitch_quadros_ativos=sum(1 for v in vals if v.get('glitch_on')), trechos=[dict(de_s=wd['de_s'], warp={k_: wd[k_] for k_ in wd if k_ not in ('audio', 'de_s')}) for wd in warps])
    json.dump(res, open(out_dir + '/texto_fx_result.json', 'w'), indent=1)
    print('TEXTOFX_OK', json.dumps(dict(mp4=mp4, per_frame_avg=round(tm['per_frame_avg'], 3), render=round(tm['render'], 1))), flush=True)


def folha_antes_depois(antes, depois, idx, saida, vals):
    def lin(ps):
        return np.concatenate([RJ._carrega(p)[:, :, :3] for p in ps], axis=1)
    a, d = lin(antes), lin(depois)
    g = np.concatenate([d, a], axis=0)            # origem inferior: 'depois' em cima? (array bottom-origin: ultima linha do array = topo) -> a (antes) no topo
    g = np.concatenate([g, np.ones(g.shape[:2] + (1,), np.float32)], axis=2)
    RJ._grava(g[::2, ::2], saida)


def bench(spec, E, S_cache, W, canvas_px, scA, scB, bendnode, nf, out_dir, monta, render_quadro):
    """Tempo por efeito: mesmos quadros (os de maior kick/caixa) em 4 configuracoes; 1 quadro de aquecimento por configuracao."""
    k = S_cache['kick']; c = S_cache['caixa']
    ordem = list(np.argsort(-(k + c))[:8])
    cfgs = [('so_cena', dict(texto=False)), ('+arc', dict(texto=True)), ('+arc+chromatic', dict(texto=True, chromatic=E.get('chromatic'))),
            ('+arc+chromatic+glitch', dict(texto=True, chromatic=E.get('chromatic'), glitch=E.get('glitch')))]
    res = {}
    for nome, cfg in cfgs:
        comp = monta(cfg)
        render_quadro(1, barra(out_dir + '/bench_warm.png'))
        tt = []
        for i in ordem:
            v = valores_quadro(int(i), E, S_cache, W, 0); aplica(v, bendnode, comp)
            t = time.perf_counter(); render_quadro(int(i) + 1, barra(out_dir + '/bench.png')); tt.append(time.perf_counter() - t)
        res[nome] = round(float(np.median(tt)), 4)
        print('TEXTOFX bench', nome, res[nome], flush=True)
    json.dump(res, open(out_dir + '/bench.json', 'w'), indent=1)


def _render_fid(sc, n, caminho, exr=False):
    sc.render.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    sc.render.image_settings.color_mode = 'RGB' if exr else 'RGBA'
    if exr:
        sc.render.image_settings.color_depth = '32'
    sc.render.filepath = barra(caminho)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(caminho, check_existing=False)
    a = np.array(im.pixels[:], np.float32).reshape(n, n, 4)[::-1].copy(); bpy.data.images.remove(im)     # origem no topo
    return a


def fidelidade(spec, arc, img, alfa, out_dir):
    """Fidelidade contra o FX Lab (fixture gerada por gerar_fixture_warp.mjs a partir de warp.mjs): (1) warp_ponto vs fixture (grade 13x13 e centros 32x32);
    (2) shader (sonda EXR 32 bits, 32x32) vs fixture; (3) alfa do texto: shader vs replica Node do warpPass vs referencia numpy (MAE, IoU, centro de massa);
    (4) sentido do bend>0. Escreve fidelidade_fxlab.json."""
    import subprocess
    fx = json.load(open(os.path.join(AQUI, 'exemplos_spec', 'warp_fixture_fxlab.json')))
    res = dict(schema='visualizer.texto_fx.fidelidade_fxlab.v0', fixture_warp_sha1=fx['warp_sha1'], casos=[])
    N = alfa.shape[0]; n = 512
    # alfa em float32 para o Node (mesmo bitmap que o shader usa)
    f32 = out_dir + '/alfa_bitmap.f32'; np.ascontiguousarray(alfa, np.float32).tofile(f32)
    node = shutil.which('node')
    if node:
        subprocess.run([node, os.path.join(AQUI, 'gerar_fixture_warp.mjs'), '--imagem', f32, str(N), out_dir + '/fxlab_img'], check=True, capture_output=True)
    yy, xx = np.mgrid[0:n, 0:n]
    cm = lambda m: (float((m * xx).sum() / max(m.sum(), 1e-9)), float((m * yy).sum() / max(m.sum(), 1e-9)))
    iou_ = lambda a, b: float(((a > 0.5) & (b > 0.5)).sum() / max(1, ((a > 0.5) | (b > 0.5)).sum()))
    for c in fx['casos']:
        e = dict(arc, **c['warp']); b = float(e['bend'])
        # (1) funcao pura vs fixture
        g = np.array(c['grade']); sx, sy = warp_ponto(g[:, 0], g[:, 1], e, b)
        err_grade = float(max(np.abs(sx - g[:, 2]).max(), np.abs(sy - g[:, 3]).max()))
        k = c['centros']['n']; ii = (np.arange(k) + 0.5) / k * 2 - 1; px, py = np.meshgrid(ii, ii)
        sx2, sy2 = warp_ponto(px.ravel(), py.ravel(), e, b)
        err_cent = float(max(np.abs(sx2 - np.array(c['centros']['sx'])).max(), np.abs(sy2 - np.array(c['centros']['sy'])).max()))
        # (2) shader (sonda) vs fixture
        sc, _bn = cena_texto('sonda', (k, k), None, e, spec['texto'], (0, 0), 1.0, 2.0, sonda=True)
        sc.render.engine = 'BLENDER_EEVEE'; sc.render.filter_size = 0.0; sc.render.dither_intensity = 0.0
        try:
            sc.eevee.taa_render_samples = 1
        except Exception:
            pass
        sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
        a = _render_fid(sc, k, out_dir + '/sonda.exr', exr=True)
        shx = (a[..., 0] - 0.5) * 4; shy = (a[..., 1] - 0.5) * 4
        err_shader = float(max(np.abs(shx.ravel() - np.array(c['centros']['sx'])).max(), np.abs(shy.ravel() - np.array(c['centros']['sy'])).max()))
        bpy.data.scenes.remove(sc)
        # (3) alfa do texto
        sc, _bn = cena_texto('fid', (n, n), img, e, spec['texto'], (0, 0), 1.0, 2.0)
        al = _render_fid(sc, n, out_dir + '/fid.png')[..., 3]
        bpy.data.scenes.remove(sc)
        ref = warp_ref_imagem(alfa, e, b, n_out=n)
        r = dict(caso=c['nome'], erro_max_ponto_grade=err_grade, erro_max_ponto_centros=err_cent, erro_max_ponto_shader=err_shader,
                 shader_vs_numpy=dict(mae_alfa=round(float(np.abs(al - ref).mean()), 5), iou=round(iou_(al, ref), 4)))
        if node:
            fl = np.fromfile(out_dir + '/fxlab_img/' + c['nome'] + '.f32', np.float32).reshape(N, N)
            fl = fl.reshape(n, N // n, n, N // n).mean(axis=(1, 3))
            r['shader_vs_fxlab'] = dict(mae_alfa=round(float(np.abs(al - fl).mean()), 5), iou=round(iou_(al, fl), 4),
                                         dcm_px=[round(cm(al)[0] - cm(fl)[0], 3), round(cm(al)[1] - cm(fl)[1], 3)])
            r['numpy_vs_fxlab'] = dict(mae_alfa=round(float(np.abs(ref - fl).mean()), 5), iou=round(iou_(ref, fl), 4))
        res['casos'].append(r)
        print('TEXTOFX fid', json.dumps(r), flush=True)
    # (4) sentido: bend>0 -> centro sobe? linha do topo do texto na coluna central vs colunas laterais (topo-origem: menor indice = mais alto)
    ref = warp_ref_imagem(alfa, dict(arc, bend=0.4, h=0, v=0, orientation='horizontal'), 0.4, n_out=n)
    topo = lambda cols: int(np.nonzero(ref[:, cols].max(1) > 0.5)[0].min())
    res['sentido_bend_positivo'] = 'centro SOBE (arco convexo, tipo arch)' if topo(slice(n // 2 - 8, n // 2 + 8)) < topo(slice(int(n * 0.17), int(n * 0.23))) else 'centro DESCE'
    ious = [c['shader_vs_fxlab']['iou'] for c in res['casos'] if 'shader_vs_fxlab' in c]
    res['pior_iou_shader_vs_fxlab'] = min(ious) if ious else None
    res['pior_dcm_px'] = max(max(abs(d) for d in c['shader_vs_fxlab']['dcm_px']) for c in res['casos'] if 'shader_vs_fxlab' in c) if ious else None
    res['tolerancias'] = dict(erro_ponto=3e-3, iou=0.99)
    res['max_erro_ponto'] = max(max(c['erro_max_ponto_grade'], c['erro_max_ponto_centros'], c['erro_max_ponto_shader']) for c in res['casos'])
    res['ok'] = bool(res['max_erro_ponto'] <= 3e-3 and (res['pior_iou_shader_vs_fxlab'] or 1) >= 0.99)
    json.dump(res, open(out_dir + '/fidelidade_fxlab.json', 'w'), indent=1)
    print('TEXTOFX_FID_OK', json.dumps(dict(ok=res['ok'], max_erro_ponto=res['max_erro_ponto'], pior_iou=res['pior_iou_shader_vs_fxlab'], pior_dcm_px=res['pior_dcm_px'], sentido=res['sentido_bend_positivo'])), flush=True)


if __name__ == '__main__':
    main()
