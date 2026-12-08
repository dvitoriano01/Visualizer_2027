# ESTUDO foto x nivel: mede os clipes, monta folhas e um video lado a lado por foto (N0..N4, com audio).
# blender -b --factory-startup --python estudo_medir.py -- [video=1]
# N0 = controle "Ken Burns" (zoom plano 2D na foto, sem profundidade nem reacao).
import bpy, sys, os, json, importlib.util, numpy as np

R = 'F:/Projetos_2/Visualizer_2027'
S = R + '/scripts/blender'
OUT = R + '/lab/estudo'
IT = R + '/renders/iterations'
FOTOS = dict(carro='pexels-cicero-barbosa-439687521-15381774.jpg', rua='pexels-gije-16807912.jpg',
             lua='pexels-mo-eid-1268975-9888656.jpg', galpao='pexels-harsh-kushwaha-804217-2058752.jpg')
NIVEIS = ('N0', 'N1', 'N2', 'N3', 'N4')
NF, W, H = 240, 356, 632   # 1080x1920 a 33% = 356x633
kv = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x) if '--' in sys.argv else {}


def _mod(path, nome):
    sp = importlib.util.spec_from_file_location(nome, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, S + '/lab_c4_luz_zonas')
AN = _mod(S + '/lab_c4_luz_zonas/c4_analise.py', 'est_an')
P5 = _mod(S + '/lab_c5_cubo_capa/c5_params.py', 'c5_params')
CH = _mod(S + '/lab_c5_cubo_capa/c5_audio.py', 'c5_audio').canais(P5)


def carrega(p):
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]


def salva(p, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new('s', w, h, alpha=True)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = np.clip(rgb[::-1], 0, 1)
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def ken_burns(foto):
    from scipy import ndimage as ndi
    a = carrega(foto); h, w = a.shape[:2]; s = max(W / w, H / h)
    for i in range(NF):
        u = i / (NF - 1); u = u * u * (3 - 2 * u); z = s * (1.0 + 0.14 * u)
        yy = (np.arange(H) - (H - 1) / 2) / z + (h - 1) / 2
        xx = (np.arange(W) - (W - 1) / 2) / z + (w - 1) / 2
        g = np.meshgrid(yy, xx, indexing='ij')
        yield np.stack([ndi.map_coordinates(a[..., c], g, order=1, mode='nearest') for c in range(3)], -1).astype(np.float32)


def clipe(tag, n):
    if n == 'N0':
        return np.stack(list(ken_burns(R + '/assets/images/' + FOTOS[tag])))
    d = '%s/%s_%s' % (OUT, tag, n)
    if not os.path.exists(d + '/render.json'):
        return None
    return np.stack([carrega('%s/f_%04d.png' % (d, i))[:H, :W] for i in range(1, NF + 1)])


def media_movel(x, k):
    c = np.cumsum(np.concatenate([np.repeat(x[:1], k // 2 + 1, 0), x, np.repeat(x[-1:], k // 2, 0)]), 0)
    return (c[k:] - c[:-k]) / k


def desloc(a, b, win):
    F = np.fft.rfft2((a - a.mean()) * win) * np.conj(np.fft.rfft2((b - b.mean()) * win))
    r = np.fft.irfft2(F / (np.abs(F) + 1e-6), s=a.shape)
    y, x = np.unravel_index(np.argmax(r), r.shape); pico = r[y, x]

    def sub(m, c, p):
        d = m - 2 * c + p
        return 0.0 if abs(d) < 1e-9 else 0.5 * (m - p) / d
    ny, nx = r.shape
    dy = y + sub(r[y - 1, x], pico, r[(y + 1) % ny, x]); dx = x + sub(r[y, x - 1], pico, r[y, (x + 1) % nx])
    return -(dx - nx if dx > nx / 2 else dx), -(dy - ny if dy > ny / 2 else dy), pico


def movimento(cinza):
    """-> (movimento em % da altura por segundo, indice de paralaxe = o que um zoom/pan plano NAO explica)."""
    g = [np.hypot(*np.gradient(c)) for c in cinza]
    B, passo, dt = 48, 32, 6
    win = np.outer(np.hanning(B), np.hanning(B))
    movs, pars = [], []
    for i in range(0, NF - dt, 12):
        pts, fl = [], []
        for y in range(0, g[i].shape[0] - B + 1, passo):
            for x in range(0, g[i].shape[1] - B + 1, passo):
                a, b = g[i][y:y + B, x:x + B], g[i + dt][y:y + B, x:x + B]
                if a.std() < 0.01:
                    continue
                dx, dy, pico = desloc(a, b, win)
                if pico > 0.08 and abs(dx) < B / 4 and abs(dy) < B / 4:
                    pts.append((x + B / 2 - g[i].shape[1] / 2, y + B / 2 - g[i].shape[0] / 2)); fl.append((dx, dy))
        if len(pts) < 8:
            continue
        p, f = np.array(pts, float), np.array(fl, float)
        n = len(p)
        M = np.zeros((2 * n, 4)); M[0::2] = np.stack([p[:, 0], -p[:, 1], np.ones(n), np.zeros(n)], 1)
        M[1::2] = np.stack([p[:, 1], p[:, 0], np.zeros(n), np.ones(n)], 1)
        y_ = f.ravel(); peso = np.ones(2 * n)
        for _ in range(5):
            sol = np.linalg.lstsq(M * peso[:, None], y_ * peso, rcond=None)[0]
            res = np.hypot(*(y_ - M @ sol).reshape(n, 2).T)
            peso = np.repeat(1.0 / np.maximum(res, 0.25), 2) ** 0.5
        mag = np.median(np.hypot(f[:, 0], f[:, 1]))
        movs.append(mag * (30 / dt) / g[i].shape[0] * 100); pars.append(np.median(res) / max(mag, 0.5))
    return (float(np.median(movs)), float(np.median(pars))) if movs else (0.0, 0.0)


def mede(clip):
    luma = clip @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    meio = luma[:, :H // 2 * 2, :W // 2 * 2].reshape(NF, H // 2, 2, W // 2, 2).mean((2, 4))
    mov, par = movimento(meio)
    L = meio.mean((1, 2))
    E = np.maximum(np.maximum(CH['kick'], 0.8 * CH['snare']), CH['drop'])[:NF]
    hl, he = L - media_movel(L, 31), E - media_movel(E, 31)
    cor = {lag: float(np.corrcoef(np.roll(hl, -lag)[8:-8], he[8:-8])[0, 1]) for lag in range(-5, 6)}
    lag = max(cor, key=cor.get)
    peq = meio[:, :meio.shape[1] // 4 * 4, :meio.shape[2] // 4 * 4]
    peq = peq.reshape(NF, peq.shape[1] // 4, 4, peq.shape[2] // 4, 4).mean((2, 4))
    area = float((np.percentile(np.abs(peq - media_movel(peq, 15)), 95, axis=0) > 0.04).mean() * 100)
    return dict(movimento=round(mov, 2), paralaxe=round(par, 2),
                audio_r=round(cor[lag], 2), atraso_q=int(lag),
                impacto_drop=round(float(L[158:168].mean() / max(L[128:150].mean(), 1e-3)), 2),
                area_reativa=round(area, 1),
                estouro=round(float((clip[::8].max(-1) > 0.97).mean() * 100), 2),
                preto=round(float((luma[::8] < 0.03).mean() * 100), 1),
                luz_media=round(float(L.mean()), 3))


def junta(quadros, saida, larg, alt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = larg, alt
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.frame_start, sc.frame_end = 1, len(quadros)
    sc.view_settings.view_transform = 'Standard'
    ed = sc.sequence_editor_create()
    tiras = ed.strips if hasattr(ed, 'strips') else ed.sequences
    img = tiras.new_image('q', quadros[0], 1, 1)
    for q in quadros[1:]:
        img.elements.append(os.path.basename(q))
    tiras.new_sound('som', P5.AUDIO['wav'], 2, 1 - int(round(P5.AUDIO['t0'] * 30)))
    try:
        sc.render.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'FFMPEG'
    f = sc.render.ffmpeg
    f.format, f.codec, f.constant_rate_factor = 'MPEG4', 'H264', 'MEDIUM'
    f.audio_codec, f.audio_bitrate = 'AAC', 192
    sc.render.filepath = saida
    bpy.ops.render.render(animation=True)


NOMES = dict(N0='N0 FOTO PLANA', N1='N1 FOTO 3D', N2='N2 LUZ E AUDIO', N3='N3 COM OBJETO', N4='N4 TUNEL')
tabela, folhas = {}, {40: [], 160: []}
for tag in FOTOS:
    clips = {n: clipe(tag, n) for n in NIVEIS}
    for n, c in clips.items():
        if c is None:
            continue
        m = mede(c)
        if n != 'N0':
            m.update({k: v for k, v in json.load(open('%s/%s_%s/render.json' % (OUT, tag, n))).items() if k != 'nivel'})
        tabela['%s_%s' % (tag, n)] = m
        print('MED', tag, n, json.dumps(m), flush=True)
    vazio = np.zeros((NF, H, W, 3), np.float32)
    sep = 6
    lado = np.zeros((NF, H, 5 * W + 4 * sep, 3), np.float32)
    for k, n in enumerate(NIVEIS):
        c = clips[n] if clips[n] is not None else vazio
        lado[:, :, k * (W + sep):k * (W + sep) + W] = c
    for q in (40, 160):
        linha = lado[q].copy()
        for k, n in enumerate(NIVEIS):
            AN.escreve(linha, NOMES[n], k * (W + sep) + 10, 10, s=3)
        folhas[q].append(linha)
    if kv.get('video', '1') == '1':
        d = '%s/lado_%s' % (OUT, tag); os.makedirs(d, exist_ok=True)
        quadros = []
        for i in range(NF):
            fr = lado[i, :, :, :].copy()
            for k, n in enumerate(NIVEIS):
                AN.escreve(fr, NOMES[n], k * (W + sep) + 10, 10, s=3)
            salva('%s/q%04d.png' % (d, i + 1), fr[:H // 2 * 2, :fr.shape[1] // 2 * 2])
            quadros.append('%s/q%04d.png' % (d, i + 1))
        folhas.setdefault('videos', []).append((quadros, '%s/est_%s_N0aN4.mp4' % (IT, tag), (5 * W + 4 * sep) // 2 * 2))
    del clips, lado
json.dump(tabela, open(IT + '/est_medidas.json', 'w'), indent=1)
for q in (40, 160):
    if folhas[q]:
        alto = np.concatenate([x for l in folhas[q] for x in (l, np.ones((8, l.shape[1], 3), np.float32))][:-1], 0)
        salva(IT + '/est_folha_q%03d.png' % q, alto)
for quadros, saida, larg in folhas.get('videos', []):
    junta(quadros, saida, larg, H)
    print('MED VIDEO', saida, flush=True)
print('MED FIM', flush=True)
