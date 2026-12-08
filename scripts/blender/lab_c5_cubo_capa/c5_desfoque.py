# DESFOQUE do cenario: so a foto (cubo, particulas e textos continuam nitidos). O cenario fica desfocado a maior parte
# do tempo e ganha foco nos impactos. Mistura a foto com uma copia borrada dela, com o peso animado.
import bpy, os, numpy as np
import c5_assunto


def _borrada(origem, destino, larg=270, raio=4):
    im = bpy.data.images.load(origem, check_existing=False); w, h = im.size
    alt = max(int(round(larg * h / w)), 8); im.scale(larg * 2, alt * 2)
    a = np.empty(larg * alt * 16, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(alt, 2, larg, 2, 4).mean((1, 3))[..., :3]
    for _ in range(3):
        a = c5_assunto._borra(a, raio)
    px = np.ones((alt, larg, 4), np.float32); px[..., :3] = a
    o = bpy.data.images.new('desfoque', larg, alt); o.pixels.foreach_set(px.ravel()); o.filepath_raw = destino; o.file_format = 'PNG'; o.save()
    bpy.data.images.remove(o)
    return bpy.data.images.load(destino, check_existing=False)


def aplica(P, tag, ch, nf):
    D = P.DESFOQUE
    if D['base'] <= 0:
        return
    t = np.arange(nf) / P.AUDIO['fps']
    foco = np.zeros(nf)
    for i in range(1, nf):   # cada impacto traz o foco, que volta ao desfoque devagar
        foco[i] = max(foco[i - 1] * np.exp(-1.0 / (P.AUDIO['fps'] * D['foco_dura_s'])), float(ch['drop'][i]))
    peso = D['base'] * (1 - D['foco'] * np.clip(foco, 0, 1))
    peso[t < D.get('cartoes_ate', 0.0)] = 1.0
    peso[t >= D.get('cartoes_de', 1e9)] = 1.0
    feitas, n = {}, 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        for tx in [x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image and x.interpolation == 'Cubic']:
            origem = bpy.path.abspath(tx.image.filepath)
            if origem not in feitas:
                feitas[origem] = _borrada(origem, P.LAB + '/%s_desfoque%d.png' % (tag, len(feitas)))
            b = nt.nodes.new('ShaderNodeTexImage'); b.image = feitas[origem]; b.extension = tx.extension; b.interpolation = 'Cubic'
            if tx.inputs['Vector'].links:
                nt.links.new(tx.inputs['Vector'].links[0].from_socket, b.inputs['Vector'])
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
            destinos = [l.to_socket for l in tx.outputs['Color'].links]
            nt.links.new(tx.outputs['Color'], mix.inputs[6]); nt.links.new(b.outputs['Color'], mix.inputs[7])
            for d in destinos:
                nt.links.new(mix.outputs[2], d)
            for i in range(nf):
                mix.inputs[0].default_value = float(peso[i]); mix.inputs[0].keyframe_insert('default_value', frame=i + 1)
            n += 1
    print('C5 desfoque: %d texturas, peso medio %.2f' % (n, float(peso.mean())), flush=True)
