# 02 - Suporte do simbolo (sem anel): estrado, coluna, placa de cantos chanfrados com garras e a capa do usuario.
import bpy, numpy as np
import t3_params as C
from t3_lib import *


def marca_provisoria(n=1024):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n - 0.5
    y = -y
    m = np.zeros((n, n), bool)
    for cx, h, base in ((-0.17, 0.30, -0.15), (0.0, 0.48, -0.20), (0.17, 0.30, -0.15)):
        inc = x - cx - 0.28 * (y - base - h / 2)      # barras inclinadas
        m |= (np.abs(inc) < 0.045) & (y > base) & (y < base + h)
    m |= (np.abs(y + 0.29) < 0.012) & (np.abs(x) < 0.27)
    a = np.ones((n, n, 4), np.float32)
    a[..., :3] = (0.012, 0.012, 0.016)
    a[m, :3] = (0.93, 0.95, 1.0)
    im = bpy.data.images.new('marca_provisoria', n, n, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    im.pack()
    return im


def octo(r, c):
    return [(-r + c, -r), (r - c, -r), (r, -r + c), (r, r - c), (r - c, r), (-r + c, r), (-r, r - c), (-r, -r + c)]


def build():
    S = C.G['simbolo']
    L, y, z = S['lado'], S['y'], S['z']
    h = L / 2
    col = 'simbolo'
    metal = pbr('suporte_metal', **C.MAT['metal'])
    escuro = pbr('suporte_corpo', **C.MAT['estrutura'])

    im = bpy.data.images.load(C.P['capa']) if C.P['capa'] else marca_provisoria()
    iw, ih = im.size
    du, dv = min(1.0, ih / iw) / 2, min(1.0, iw / ih) / 2          # recorte central quadrado

    def estrado(nome, hx, hy, alt, zb, mat):
        c = 0.35
        p = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]
        v = [(a, b, 0) for a, b in p] + [(a, b, alt) for a, b in p]
        f = [tuple(range(7, -1, -1)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]
        obj(nome, malha(nome, v, f, mat), col, (0, y + 0.2, zb), bevel=0.025)

    estrado('estrado_1', 1.65, 1.05, 0.22, 0.0, escuro)
    estrado('estrado_2', 1.20, 0.75, 0.22, 0.22, metal)
    # dois montantes laterais facetados: o centro fica aberto para a profundidade
    pe = prisma('montante_simbolo', [(-0.17, 0.44), (0.17, 0.44), (0.09, 1.2), (0.09, z - h + 0.35), (-0.09, z - h + 0.35), (-0.09, 1.2)], 0.24, metal)
    for s in (-1, 1):
        obj('montante_simbolo_%d' % s, pe, col, (s * (h - 0.28), y + 0.2, 0), bevel=0.02)
        barra('tirante_%d' % s, (s * 1.15, y + 0.2, 0.44), (s * (h - 0.28), y + 0.2, 1.9), 0.07, col, escuro)
    obj('travessa', caixa('travessa', (L - 0.3, 0.2, 0.18), escuro), col, (0, y + 0.2, z - h - 0.12), bevel=0.02)

    obj('placa_corpo', prisma('placa_corpo', octo(h + 0.09, 0.22), 0.16, escuro), col, (0, y + 0.09, z), bevel=0.02)
    for s in (-1, 1):
        for t in (-1, 1):
            r = h + 0.14
            p = [(s * r, t * (r - 0.62)), (s * r, t * (r - 0.24)), (s * (r - 0.24), t * r), (s * (r - 0.62), t * r),
                 (s * (r - 0.62), t * (r - 0.09)), (s * (r - 0.28), t * (r - 0.09)), (s * (r - 0.09), t * (r - 0.28)), (s * (r - 0.09), t * (r - 0.62))]
            obj('garra_%d_%d' % (s, t), prisma('garra_%d_%d' % (s, t), p, 0.3, metal), col, (0, y, z), bevel=0.012)

    # face com a imagem (um quad com UV)
    q = h - 0.07
    me = malha('face_capa', [(-q, 0, -q), (q, 0, -q), (q, 0, q), (-q, 0, q)], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, (u, v) in enumerate(((-du, -dv), (du, -dv), (du, dv), (-du, dv))):
        uv.data[i].uv = (0.5 + u, 0.5 + v)
    m = pbr('capa', (0.0, 0.0, 0.0), 0.0, 0.5)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Specular IOR Level'].default_value = 0.0
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = im
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    driver(b.inputs['Emission Strength'], 'default_value', 'simbolo', C.GANHO['simbolo_em'], 0.02)
    me.materials.append(m)
    obj('face_capa', me, col, (0, y - 0.005, z))

    # a luz principal sai do elemento central: cor media da propria imagem
    a = np.empty(iw * ih * 4, np.float32)
    im.pixels.foreach_get(a)
    cor = a.reshape(-1, 4)[::97, :3].mean(0)
    cor = np.clip(cor / max(float(cor.max()), 1e-3), 0.05, 1)
    cor = tuple(float(v) for v in 0.7 * cor + 0.3 * np.array(C.TEMAS[C.P['tema']]['branco']))
    area('luz_capa_piso', col, (0, y - 0.5, z - h * 0.4), (0, y - 3.0, 0), (L * 0.8, 0.4), cor, 'simbolo', C.GANHO['simbolo_w'], True)
    area('luz_capa_tras', col, (0, y + 0.7, z), (0, y + 5, z), (L, L), cor, 'simbolo', C.GANHO['simbolo_w'] * 0.7)
