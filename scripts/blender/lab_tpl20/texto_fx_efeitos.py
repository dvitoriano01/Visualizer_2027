# Efeitos de pos-processamento do texto, alinhados ao pipeline de referencia do FX Lab (core/cpu-pipeline.mjs, renderCPU), em nos do compositor do Blender:
#   glow + sombra (blur do alfa, formula da camada do doc 04 sec. 2) -> glitch (28 faixas, hash32 bit a bit) -> cromatico (R de x-c, B de x+c, c inteiro) -> pixelate -> scanlines -> grao.
# (No FX Lab o pixelate vem antes do glitch, mas so muda ONDE se amostra: fora(x,y) = M(qx,qy) com M = glitch+cromatico, entao aplicar o pixelate depois da o mesmo resultado.)
# Raios (doc 04 sec. 4) sao desenhados no bitmap do texto ANTES do warp (bolt_path + camada_raios).
# O warp (+ liquido) fica no shader (texto_fx_lib.py). Ordem do FX Lab: warp -> sombra/glow -> FX.
import bpy, math
import numpy as np

SIGMA_PARA_TAMANHO = 3.03        # medido (lab/fx_parity/probe_blur.py): sigma da gaussiana do no Blur = Size / 3,03


def hash32(a, b=0, c=0, d=0):
    """Bit a bit como recipe.mjs (Math.imul / >>> 0)."""
    M = 0xFFFFFFFF
    x = ((a * 0x9E3779B1) & M) ^ ((b * 0x85EBCA6B) & M) ^ ((c * 0xC2B2AE35) & M) ^ ((d * 0x27D4EB2F) & M)
    x ^= x >> 16; x = (x * 0x7FEB352D) & M
    x ^= x >> 15; x = (x * 0x846CA68B) & M
    x ^= x >> 16
    return x & M


def rand(a, b=0, c=0, d=0):
    return hash32(int(a), int(b), int(c), int(d)) / 4294967296.0


def glitch_deslocamentos(bandas, passo, seed, prob, max_shift_px):
    """Deslocamento (px, inteiro) por faixa, na regra do FX Lab: se rand(f,passo,seed,1) < prob, shift = round((rand(f,passo,seed,2)-0.5)*2*maxShift) (round do JS: meio para cima)."""
    out = []
    for f in range(bandas):
        if rand(f, passo, seed, 1) < prob:
            v = (rand(f, passo, seed, 2) - 0.5) * 2 * max_shift_px
            out.append(int(math.floor(v + 0.5)))
        else:
            out.append(0)
    return out


def imagem_scanlines(W, H, top_px, amount, period):
    """Multiplicador m(y) = 1 - amount*(0,5+0,5*cos(2*pi*y/periodo)), y = linha dentro do canvas (0 = topo do canvas). Imagem float W x H (linha 0 do Blender = base)."""
    ys = np.arange(H)[::-1] - top_px                       # linha do quadro a partir do topo - topo do canvas
    m = 1 - amount * (0.5 + 0.5 * np.cos(2 * np.pi * ys / period))
    a = np.ones((H, W, 4), np.float32); a[..., :3] = m[:, None, None]
    im = bpy.data.images.new('scanlines_m', W, H, alpha=True, float_buffer=True)
    im.pixels.foreach_set(a.ravel())
    return im


def hash32_np(a, b, c, d):
    """hash32 vetorizado (mesmos bits de hash32); aceita escalares e arrays com broadcast."""
    u = lambda v: np.asarray(v, np.int64).astype(np.uint32)
    with np.errstate(over='ignore'):
        x = (u(a) * np.uint32(0x9E3779B1)) ^ (u(b) * np.uint32(0x85EBCA6B)) ^ (u(c) * np.uint32(0xC2B2AE35)) ^ (u(d) * np.uint32(0x27D4EB2F))
        x = x ^ (x >> np.uint32(16)); x = x * np.uint32(0x7FEB352D)
        x = x ^ (x >> np.uint32(15)); x = x * np.uint32(0x846CA68B)
        x = x ^ (x >> np.uint32(16))
    return x


def grao_valores(W, H, top, left, amount, passo, seed):
    """n(x,y) = (rand(x, y, passo, seed+77) - 0,5) * amount * 0,6, com x,y relativos ao canvas (y para baixo). Devolve (H,W) com a linha 0 na BASE (ordem do Blender)."""
    xs = np.arange(W) - left; ys = np.arange(H) - top
    r = hash32_np(xs[None, :], ys[:, None], passo, seed + 77).astype(np.float64) / 4294967296.0
    return ((r - 0.5) * amount * 0.6).astype(np.float32)[::-1]


def pixelate_uv(W, H, top, left, cw, ch, p):
    """Mapa UV (H,W,4; linha 0 = base) que amostra o centro do bloco: q = min(lado-1, floor(x/p)*p + p>>1), x,y relativos ao canvas."""
    def q(n, off, lado):
        x = np.arange(n) - off; v = (x // p) * p + (p >> 1)
        return np.where(x < lado, np.minimum(v, lado - 1), v) + off
    qx, qy = q(W, left, cw), q(H, top, ch)
    a = np.ones((H, W, 4), np.float32)          # o no Map UV usa o 3o canal como mascara de alfa: 1
    a[..., 0] = ((qx + 0.5) / W)[None, :]; a[..., 1] = (1.0 - (qy + 0.5) / H)[:, None]
    return a[::-1]


def bolt_path(seed, passo, i, cx, cy, tw, th, intensity, u):
    """Igual a boltPath de recipe.mjs (14 segmentos)."""
    r = lambda k: rand(seed, passo, i * 131 + k, 7)
    segs = 14
    x = cx + (r(1) - 0.5) * tw; y = cy + (r(2) - 0.5) * th
    ang = r(3) * math.pi * 2
    ln = ((80 + intensity * 260) * u) / segs; jit = (10 + intensity * 70) * u
    pts = [(x, y)]
    for k in range(segs):
        x += math.cos(ang) * ln + (r(10 + k * 2) - 0.5) * jit * 2
        y += math.sin(ang) * ln + (r(11 + k * 2) - 0.5) * jit * 2
        pts.append((x, y))
    return pts


def cobertura_traco(W, H, pts, largura):
    """Cobertura 0..1 de um traco de pontas e juncoes redondas (distancia ate a polilinha; borda suavizada de 1 px), como o stroke do canvas 2D. (H,W), origem no topo."""
    d = np.full((H, W), 1e9, np.float32); r = largura / 2.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        xa = max(0, int(min(x0, x1) - r - 2)); xb = min(W, int(max(x0, x1) + r + 3))
        ya = max(0, int(min(y0, y1) - r - 2)); yb = min(H, int(max(y0, y1) + r + 3))
        if xa >= xb or ya >= yb:
            continue
        px = np.arange(xa, xb, dtype=np.float32)[None, :] + 0.5; py = np.arange(ya, yb, dtype=np.float32)[:, None] + 0.5
        dx, dy = x1 - x0, y1 - y0; l2 = dx * dx + dy * dy
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / l2, 0, 1) if l2 > 0 else 0.0
        d[ya:yb, xa:xb] = np.minimum(d[ya:yb, xa:xb], np.hypot(px - (x0 + t * dx), py - (y0 + t * dy)))
    return np.clip(r - d + 0.5, 0, 1)


def camada_raios(alfa, cor_texto, cfg, passo, geo, u):
    """Bitmap PRE-MULTIPLICADO (N,N,4, origem no topo): texto (alfa, cor_texto) + raios por cima (cor, depois nucleo branco a 35% da largura), como ui.js drawText.
    cfg: dict(rgb, branco, count, intensity, seed); geo = (cx, cy, largura_texto, tamanho_fonte) em px do bitmap; u = canvas/1000 em px do bitmap."""
    H, W = alfa.shape
    out = np.empty((H, W, 4), np.float32)
    out[..., :3] = alfa[..., None] * np.asarray(cor_texto, np.float32); out[..., 3] = alfa
    lw = (4 + cfg['intensity'] * 6) * u
    for i in range(cfg['count']):
        pts = bolt_path(cfg['seed'], passo, i, geo[0], geo[1], geo[2], geo[3], cfg['intensity'], u)
        for cor, larg in ((cfg['rgb'], lw), (cfg['branco'], lw * 0.35)):
            c = cobertura_traco(W, H, pts, larg)
            out *= (1 - c)[..., None]
            out[..., :3] += c[..., None] * np.asarray(cor, np.float32); out[..., 3] += c
    return out


class CompFX:
    """cfg: glow=dict(rgb)|None, shadow=dict(rgb, dx, dy, sigma, opacity)|None, glitch=dict(bandas)|None, chroma=bool, pixel=dict(p)|None, scan=dict(amount, period)|None, grain=dict(amount, seed, linear)|None.
    canvas=(top_px, ch_px): linhas acima do canvas no quadro e altura do canvas. scA=None: so a cena do texto (paridade); senao insere no fim do compositor da cena A."""

    def __init__(self, scA, scB, W, H, canvas, cfg, reusar_grupo=True):
        self.glitch_tr, self.chroma, self.glow_blur, self.glow_gain = [], None, None, None
        self.grao = None
        top, ch = canvas
        left = int(round((W - ch) / 2))                    # canvas quadrado, centrado na largura
        if scA is not None and reusar_grupo and scA.compositing_node_group is not None:
            ng = scA.compositing_node_group; N = ng.nodes; L = ng.links
            out = [n for n in N if n.bl_idname == 'NodeGroupOutput'][0]
            lk = [l for l in L if l.to_node == out and l.to_socket == out.inputs[0]][0]
            bg = lk.from_socket; L.remove(lk)
            host = scA
        else:
            host = scA if scA is not None else scB
            ng = bpy.data.node_groups.new('textfx_fx', 'CompositorNodeTree'); host.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            N = ng.nodes; L = ng.links; out = N.new('NodeGroupOutput'); bg = None
            if scA is not None:
                rlA = N.new('CompositorNodeRLayers'); rlA.scene = scA; bg = rlA.outputs['Image']
        host.render.use_compositing = True
        self.ng = ng

        def M(op, a, b=None):
            n = N.new('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = float(v)
                else:
                    L.new(v, n.inputs[i])
            return n
        self._M = M

        def sep(sock):
            s = N.new('CompositorNodeSeparateColor'); L.new(sock, s.inputs['Image']); return s

        def blur(sock):
            b = N.new('CompositorNodeBlur'); b.inputs['Type'].default_value = 'Gaussian'; L.new(sock, b.inputs['Image']); return b
        rlB = N.new('CompositorNodeRLayers'); rlB.scene = scB
        cur = rlB.outputs['Image']
        S0 = sep(cur); T = [S0.outputs['Red'], S0.outputs['Green'], S0.outputs['Blue']]; A = S0.outputs['Alpha']
        gl, sh = cfg.get('glow'), cfg.get('shadow')
        if gl or sh:
            k = M('SUBTRACT', 1.0, A).outputs[0]
            ga = sa = None
            if gl:
                self.glow_blur = blur(A); self.glow_blur.inputs['Size'].default_value = (0.0, 0.0)
                self.glow_gain = M('MULTIPLY', sep(self.glow_blur.outputs['Image']).outputs['Red'], 1.0)
                ga = M('MINIMUM', self.glow_gain.outputs[0], 1.0).outputs[0]
            if sh:
                b2 = blur(A); s_ = float(sh['sigma']) * SIGMA_PARA_TAMANHO; b2.inputs['Size'].default_value = (s_, s_)
                tr = N.new('CompositorNodeTranslate'); L.new(b2.outputs['Image'], tr.inputs['Image'])
                tr.inputs['X'].default_value = float(sh['dx']); tr.inputs['Y'].default_value = -float(sh['dy'])
                try:
                    tr.inputs['Interpolation'].default_value = 'Bilinear'
                except Exception:
                    pass
                sa = M('MULTIPLY', sep(tr.outputs['Image']).outputs['Red'], float(sh['opacity'])).outputs[0]
            outc = []
            for c in range(3):
                g = M('MULTIPLY', ga, float(gl['rgb'][c])).outputs[0] if gl else None
                s = None
                if sh:
                    s = M('MULTIPLY', sa, float(sh['rgb'][c])).outputs[0]
                    if gl:
                        s = M('MULTIPLY', s, M('SUBTRACT', 1.0, ga).outputs[0]).outputs[0]
                layer = g if s is None else (s if g is None else M('ADD', g, s).outputs[0])
                outc.append(M('ADD', T[c], M('MULTIPLY', k, layer).outputs[0]).outputs[0])
            if gl and sh:
                la = M('ADD', ga, M('MULTIPLY', M('SUBTRACT', 1.0, ga).outputs[0], sa).outputs[0]).outputs[0]
            else:
                la = ga if gl else sa
            oa = M('ADD', A, M('MULTIPLY', k, la).outputs[0]).outputs[0]
            cb = N.new('CompositorNodeCombineColor')
            for nm, sck in zip(('Red', 'Green', 'Blue', 'Alpha'), outc + [oa]):
                L.new(sck, cb.inputs[nm])
            cur = cb.outputs['Image']

        def tr_node(sock):
            t = N.new('CompositorNodeTranslate'); L.new(sock, t.inputs['Image'])
            try:
                t.inputs['Interpolation'].default_value = 'Bilinear'
            except Exception:
                pass
            return t
        g = cfg.get('glitch')
        if g:
            n = int(g['bandas']); acc = None
            edges = [int(math.ceil(i * ch / n)) for i in range(n + 1)]
            for i in range(n):
                cr = N.new('CompositorNodeCrop'); L.new(cur, cr.inputs['Image'])
                cr.inputs['X'].default_value = 0; cr.inputs['Width'].default_value = W
                cr.inputs['Y'].default_value = int(H - (top + edges[i + 1])); cr.inputs['Height'].default_value = max(1, edges[i + 1] - edges[i])
                cr.inputs['Alpha Crop'].default_value = True
                t = tr_node(cr.outputs['Image']); self.glitch_tr.append(t)
                if acc is None:
                    acc = t.outputs['Image']
                else:
                    ao = N.new('CompositorNodeAlphaOver'); L.new(acc, ao.inputs['Background']); L.new(t.outputs['Image'], ao.inputs['Foreground']); acc = ao.outputs['Image']
            cur = acc
        if cfg.get('chroma'):
            trR, trB = tr_node(cur), tr_node(cur)
            sR, sG, sB = sep(trR.outputs['Image']), sep(cur), sep(trB.outputs['Image'])
            cb = N.new('CompositorNodeCombineColor')
            L.new(sR.outputs['Red'], cb.inputs['Red']); L.new(sG.outputs['Green'], cb.inputs['Green']); L.new(sB.outputs['Blue'], cb.inputs['Blue'])
            m2 = M('MAXIMUM', M('MAXIMUM', sR.outputs['Alpha'], sG.outputs['Alpha']).outputs[0], sB.outputs['Alpha']).outputs[0]
            L.new(m2, cb.inputs['Alpha'])
            self.chroma = (trR, trB); cur = cb.outputs['Image']
        px_ = cfg.get('pixel')
        if px_ and px_['p'] > 1:
            uvi = bpy.data.images.new('pixelate_uv', W, H, alpha=True, float_buffer=True)
            uvi.pixels.foreach_set(pixelate_uv(W, H, top, left, ch, ch, int(px_['p'])).ravel())
            im = N.new('CompositorNodeImage'); im.image = uvi
            mu = N.new('CompositorNodeMapUV'); mu.inputs['Interpolation'].default_value = 'Nearest'
            L.new(cur, mu.inputs['Image']); L.new(im.outputs['Image'], mu.inputs['UV']); cur = mu.outputs['Image']
        sc_ = cfg.get('scan')
        if sc_:
            self.scan_img = imagem_scanlines(W, H, top, float(sc_['amount']), float(sc_['period']))
            im = N.new('CompositorNodeImage'); im.image = self.scan_img
            m = sep(im.outputs['Image']).outputs['Red']; sp = sep(cur)
            cb = N.new('CompositorNodeCombineColor')
            for nm in ('Red', 'Green', 'Blue', 'Alpha'):
                L.new(M('MULTIPLY', sp.outputs[nm], m).outputs[0], cb.inputs[nm])
            cur = cb.outputs['Image']
        gr = cfg.get('grain')
        if gr:
            gim = bpy.data.images.new('grao_n', W, H, alpha=True, float_buffer=True)
            im = N.new('CompositorNodeImage'); im.image = gim
            n_ = sep(im.outputs['Image']).outputs['Red']; sp = sep(cur); a_ = sp.outputs['Alpha']
            cb = N.new('CompositorNodeCombineColor'); L.new(a_, cb.inputs['Alpha'])
            for nm in ('Red', 'Green', 'Blue'):
                c_ = sp.outputs[nm]
                if gr.get('linear'):            # FX Lab soma o grao na cor codificada (sRGB, aprox. gama 2,2): codifica, soma, decodifica
                    enc = M('POWER', M('MAXIMUM', M('DIVIDE', c_, a_).outputs[0], 0.0).outputs[0], 1 / 2.2).outputs[0]
                    # texto emissivo passa de 1 (HDR) e a tela corta em 1: o grao negativo parte de min(enc,1), senao some nos claros; o positivo nao mexe no brilho
                    teto = M('ADD', M('ADD', 1.0, M('MINIMUM', n_, 0.0).outputs[0]).outputs[0], M('MULTIPLY', M('GREATER_THAN', n_, 0.0).outputs[0], M('MAXIMUM', M('SUBTRACT', enc, 1.0).outputs[0], 0.0).outputs[0]).outputs[0]).outputs[0]
                    novo = M('MAXIMUM', M('MINIMUM', M('ADD', enc, n_).outputs[0], teto).outputs[0], 0.0).outputs[0]
                    r_ = M('MULTIPLY', M('POWER', novo, 2.2).outputs[0], a_).outputs[0]
                else:
                    r_ = M('MINIMUM', M('MAXIMUM', M('ADD', c_, M('MULTIPLY', n_, a_).outputs[0]).outputs[0], 0.0).outputs[0], a_).outputs[0]
                L.new(r_, cb.inputs[nm])
            cur = cb.outputs['Image']
            self.grao = dict(img=gim, W=W, H=H, top=top, left=left, amount=float(gr['amount']), seed=int(gr['seed']), passo=None)
        if bg is not None:
            ao = N.new('CompositorNodeAlphaOver'); L.new(bg, ao.inputs['Background']); L.new(cur, ao.inputs['Foreground']); cur = ao.outputs['Image']
        L.new(cur, out.inputs['Image'])

    def quadro(self, glow_sigma=None, glow_gain=None, glitch_dx=None, chroma_px=None, grao_passo=None):
        g = self.grao
        if g is not None and grao_passo is not None and grao_passo != g['passo']:
            a = np.ones((g['H'], g['W'], 4), np.float32)
            a[..., :3] = grao_valores(g['W'], g['H'], g['top'], g['left'], g['amount'], int(grao_passo), g['seed'])[..., None]
            g['img'].pixels.foreach_set(a.ravel()); g['img'].update(); g['passo'] = grao_passo
        if self.glow_blur is not None and glow_sigma is not None:
            s = float(glow_sigma) * SIGMA_PARA_TAMANHO if glow_sigma >= 0.3 else 0.0
            self.glow_blur.inputs['Size'].default_value = (s, s)
            self.glow_gain.inputs[1].default_value = float(glow_gain)
        if glitch_dx is not None:
            for t, dx in zip(self.glitch_tr, glitch_dx):
                t.inputs['X'].default_value = -float(dx)        # destino(x) = fonte(x + shift)  =>  translada -shift
        if chroma_px is not None and self.chroma:
            self.chroma[0].inputs['X'].default_value = float(chroma_px); self.chroma[1].inputs['X'].default_value = -float(chroma_px)
