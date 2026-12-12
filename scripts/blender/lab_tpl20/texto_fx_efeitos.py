# Efeitos de pos-processamento do texto, alinhados ao pipeline de referencia do FX Lab (core/cpu-pipeline.mjs, renderCPU), em nos do compositor do Blender:
#   glow + sombra (blur do alfa, formula da camada do doc 04 sec. 2) -> glitch (28 faixas, hash32 bit a bit) -> cromatico (R de x-c, B de x+c, c inteiro) -> scanlines.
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


class CompFX:
    """cfg: glow=dict(rgb)|None, shadow=dict(rgb, dx, dy, sigma, opacity)|None, glitch=dict(bandas)|None, chroma=bool, scan=dict(amount, period)|None.
    canvas=(top_px, ch_px): linhas acima do canvas no quadro e altura do canvas. scA=None: so a cena do texto (paridade); senao insere no fim do compositor da cena A."""

    def __init__(self, scA, scB, W, H, canvas, cfg, reusar_grupo=True):
        self.glitch_tr, self.chroma, self.glow_blur, self.glow_gain = [], None, None, None
        top, ch = canvas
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
        sc_ = cfg.get('scan')
        if sc_:
            self.scan_img = imagem_scanlines(W, H, top, float(sc_['amount']), float(sc_['period']))
            im = N.new('CompositorNodeImage'); im.image = self.scan_img
            m = sep(im.outputs['Image']).outputs['Red']; sp = sep(cur)
            cb = N.new('CompositorNodeCombineColor')
            for nm in ('Red', 'Green', 'Blue', 'Alpha'):
                L.new(M('MULTIPLY', sp.outputs[nm], m).outputs[0], cb.inputs[nm])
            cur = cb.outputs['Image']
        if bg is not None:
            ao = N.new('CompositorNodeAlphaOver'); L.new(bg, ao.inputs['Background']); L.new(cur, ao.inputs['Foreground']); cur = ao.outputs['Image']
        L.new(cur, out.inputs['Image'])

    def quadro(self, glow_sigma=None, glow_gain=None, glitch_dx=None, chroma_px=None):
        if self.glow_blur is not None and glow_sigma is not None:
            s = float(glow_sigma) * SIGMA_PARA_TAMANHO if glow_sigma >= 0.3 else 0.0
            self.glow_blur.inputs['Size'].default_value = (s, s)
            self.glow_gain.inputs[1].default_value = float(glow_gain)
        if glitch_dx is not None:
            for t, dx in zip(self.glitch_tr, glitch_dx):
                t.inputs['X'].default_value = -float(dx)        # destino(x) = fonte(x + shift)  =>  translada -shift
        if chroma_px is not None and self.chroma:
            self.chroma[0].inputs['X'].default_value = float(chroma_px); self.chroma[1].inputs['X'].default_value = -float(chroma_px)
