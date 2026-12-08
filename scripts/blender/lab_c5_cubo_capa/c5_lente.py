# DESFOQUE DE LENTE SO NO FUNDO, no KICK do tempo 1 (a cada N compassos), por 1 s. Por padrao tudo nitido.
# Bokeh oval (disco de lente) calculado em luz linear apenas sobre a parte DISTANTE da foto, pela profundidade; o que
# esta perto nao desfoca nem vaza para o fundo. Cubo, particulas, chao proximo e textos nunca sao tocados.
import bpy, json, numpy as np


def momentos(P, ch, nf, ancora_s):
    """Tempos (s do clipe) do KICK UM que ligam o desfoque: tempo 1 a cada N compassos, alinhado a ancora."""
    J = json.load(open(P.ROOT + '/lab/export/%s.full.v02.json' % P.AUDIO['slug'], encoding='utf-8'))
    fps, t0, L = P.AUDIO['fps'], P.AUDIO['t0'], P.LENTE
    d = [t - t0 for t in J['tempo']['downbeats_s'] if -0.05 <= t - t0 < nf / fps]
    if not d:
        return []
    a = min(range(len(d)), key=lambda i: abs(d[i] - ancora_s))
    saida = []
    for t in d[a % L['a_cada']::L['a_cada']]:
        i = int(round(t * fps))
        perto = [j for j in range(max(i - 3, 1), min(i + 4, nf)) if ch['kick'][j] - ch['kick'][j - 1] > 0.15]
        saida.append(min(perto, key=lambda j: abs(j - i)) / fps if perto else t)   # gruda no kick detectado
    return saida


def _amplia(m, h, w):
    y = np.linspace(0, m.shape[0] - 1, h); x = np.linspace(0, m.shape[1] - 1, w)
    y0 = np.floor(y).astype(int); x0 = np.floor(x).astype(int)
    y1 = np.minimum(y0 + 1, m.shape[0] - 1); x1 = np.minimum(x0 + 1, m.shape[1] - 1)
    fy = (y - y0)[:, None]; fx = (x - x0)[None, :]
    return ((m[y0][:, x0] * (1 - fx) + m[y0][:, x1] * fx) * (1 - fy) + (m[y1][:, x0] * (1 - fx) + m[y1][:, x1] * fx) * fy)


def _salva(nome, rgb, destino):
    h, w = rgb.shape[:2]
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    o = bpy.data.images.new(nome, w, h); o.pixels.foreach_set(px.ravel()); o.filepath_raw = destino; o.file_format = 'PNG'; o.save()
    bpy.data.images.remove(o)
    return bpy.data.images.load(destino, check_existing=False)


def _bokeh(origem, disp, perto, longe, dist, L, pre):
    """-> (imagem com o fundo desfocado por disco de lente, mascara 'e fundo')."""
    im = bpy.data.images.load(origem, check_existing=False); w, h = im.size
    larg = min(L['largura'], w); alt = max(int(round(larg * h / w)), 8); im.scale(larg, alt)
    a = np.empty(larg * alt * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(alt, larg, 4)[..., :3]
    z = 1.0 / (_amplia(disp, alt, larg) * (1.0 / perto - 1.0 / longe) + 1.0 / longe)
    z0 = max(dist * L['fundo'][0], float(np.quantile(z, 1 - L['max_fundo'])))   # atras do cubo E entre o mais distante da foto
    z1 = max(min(z0 * (1 + L['fundo'][1]), float(np.quantile(z, 0.85))), z0 * 1.03)   # completa dentro do que a foto tem
    u = np.clip((z - z0) / (z1 - z0), 0, 1)
    print('C5 fundo: cubo a %.1f m; comeca em %.1f, completa em %.1f; foto de %.1f a %.1f m' % (dist, z0, z1, np.quantile(z, 0.05), np.quantile(z, 0.95)), flush=True)
    mask = u * u * (3 - 2 * u)

    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    luma = lin @ np.array([0.2126, 0.7152, 0.0722])
    lin = lin * (1 + L['realce'] * np.clip((luma - 0.35) / 0.4, 0, 1))[..., None]      # luzes viram discos de bokeh
    r = max(L['borrao'] * max(larg, alt), 2.0); ry = int(np.ceil(r)); rx = int(np.ceil(r / L['anamorfico']))
    yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1]
    k = np.clip((1.0 - np.sqrt((yy / r) ** 2 + (xx * L['anamorfico'] / r) ** 2)) * r + 0.5, 0, 1); k /= k.sum()
    H, W = alt + 2 * ry, larg + 2 * rx
    K = np.fft.rfft2(k, (H, W))

    def conv(m):
        m = np.pad(m, ((ry, ry), (rx, rx)), mode='edge')
        return np.fft.irfft2(np.fft.rfft2(m) * K, (H, W))[2 * ry:2 * ry + alt, 2 * rx:2 * rx + larg]   # janela alinhada

    peso = mask + 1e-3
    den = np.maximum(conv(peso), 1e-6)
    out = np.stack([conv(lin[..., c] * peso) / den for c in range(3)], -1)
    out = np.clip(out, 0, 1)
    out = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
    return _salva('bokeh', out, pre + '_bokeh.png'), _salva('fundo_mask', np.repeat(mask[..., None], 3, -1), pre + '_mask.png'), float(mask.mean())


def aplica(P, tag, ch, nf, ancora_s):
    L = P.LENTE
    if L['forca'] <= 0:
        return
    quando = momentos(P, ch, nf, ancora_s)
    t = np.arange(nf) / P.AUDIO['fps']
    liga = np.zeros(nf)
    for q in quando:
        u = t - q
        env = np.clip(np.minimum((u + 0.5 / P.AUDIO['fps']) / L['entra_s'], (L['dura_s'] - u) / L['sai_s']), 0, 1)
        env[u < -0.5 / P.AUDIO['fps']] = 0
        liga = np.maximum(liga, env * env * (3 - 2 * env))
    liga *= L['forca']
    d, df, perto, longe, dist = P.CENA['_prof']
    feitas, n = {}, 0
    for m in list(bpy.data.materials):
        if not m.use_nodes:
            continue
        nt = m.node_tree
        for tx in [x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image and x.interpolation == 'Cubic']:
            origem = bpy.path.abspath(tx.image.filepath)
            if origem not in feitas:
                feitas[origem] = _bokeh(origem, df if origem.endswith('_fundo_cor.png') else d, perto, longe, dist, L,
                                        P.LAB + '/%s_%d' % (tag, len(feitas)))
            img_b, img_m, _ = feitas[origem]
            novo = []
            for img in (img_b, img_m):
                no = nt.nodes.new('ShaderNodeTexImage'); no.image = img; no.extension = tx.extension
                if tx.inputs['Vector'].links:
                    nt.links.new(tx.inputs['Vector'].links[0].from_socket, no.inputs['Vector'])
                novo.append(no)
            img_m.colorspace_settings.name = 'Non-Color'
            fator = nt.nodes.new('ShaderNodeMath'); fator.operation = 'MULTIPLY'; fator.name = 'C5_desfoque_liga'
            nt.links.new(novo[1].outputs['Color'], fator.inputs[0])
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
            destinos = [l.to_socket for l in tx.outputs['Color'].links]
            nt.links.new(fator.outputs[0], mix.inputs[0])
            nt.links.new(tx.outputs['Color'], mix.inputs[6]); nt.links.new(novo[0].outputs['Color'], mix.inputs[7])
            for dest in destinos:
                nt.links.new(mix.outputs[2], dest)
            for i in range(nf):
                fator.inputs[1].default_value = float(liga[i]); fator.inputs[1].keyframe_insert('default_value', frame=i + 1)
            n += 1
    print('C5 desfoque so no fundo (%.0f%% da foto): kick 1 em %s, %.0f s cada (%.0f%% do tempo), %d texturas'
          % (100 * np.mean([v[2] for v in feitas.values()]), [round(q, 2) for q in quando], L['dura_s'], 100 * float((liga > 0.05).mean()), n), flush=True)
