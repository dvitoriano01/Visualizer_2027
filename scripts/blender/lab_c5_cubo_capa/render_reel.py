# Video do ROTEIRO: renderiza os quadros (retomavel), aplica as transicoes (zoom com desfoque, vazamento de luz, clarao)
# nos cortes dos atos e junta com o audio.
# blender -b lab/c5/c5_<tag>.blend --python render_reel.py -- <saida.mp4> <pasta_quadros> [pct=50] [spp=16] [de=1] [ate=n]
import bpy, sys, os, time, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c5_params as P, c5_roteiro

TR = dict(grao=0.018, vinheta=0.22,                                    # acabamento de filme
          meia=0.27, zoom=0.0, copias=18, luz=0.55, clarao=0.12, cor=(1.0, 0.72, 0.18))

a = sys.argv[sys.argv.index('--') + 1:]; saida, pasta = a[0], a[1]; kv = dict(x.split('=', 1) for x in a[2:] if '=' in x)
sc = bpy.data.scenes[kv['cena']] if 'cena' in kv else bpy.context.scene   # cena=9x16_Reels | 16x9_YouTube
for _w in bpy.context.window_manager.windows:                             # sem ativar, a cena nao anima (ISSUE-2026-12-08-05)
    _w.scene = sc
wav, fps = kv.get('wav', P.AUDIO['wav']), sc.render.fps
P.AUDIO.update(slug=kv.get('musica', P.AUDIO['slug']), t0=float(kv.get('t0', 0.0)), seg=sc.frame_end / fps)
A = c5_roteiro.plano(P) if kv.get('cortes', '1') != '0' else None
sc.cycles.samples = int(kv.get('spp', 16)); sc.render.resolution_percentage = int(kv.get('pct', 100))
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
brutos, finais = pasta + '/bruto', pasta + '/final'
os.makedirs(brutos, exist_ok=True); os.makedirs(finais, exist_ok=True)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
de, ate = int(kv.get('de', sc.frame_start)), int(kv.get('ate', sc.frame_end))
t0 = time.time()
sc.render.use_sequencer = False
for f in range(de, ate + 1):
    p = '%s/q%04d.jpg' % (brutos, f)
    if not os.path.exists(p):
        sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True, scene=sc.name)
print('REEL quadros %d-%d em %.0f s' % (de, ate, time.time() - t0), flush=True)

cortes = [] if A is None else [(A['chamada'], 0.7), (A['gravadora'], 0.6), (A['nasce'], 0.5), (A['cubo'], 1.0), (A['final'], 1.0)] + [(t, 0.8) for t in A['trechos']]


def le(p):
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); bpy.data.images.remove(im)
    return x.reshape(h, w, 4)


def transicao(x, s, lado):
    h, w = x.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    soma = np.zeros_like(x[..., :3])
    for k in range(TR['copias'] if TR['zoom'] else 1):
        z = 1 + TR['zoom'] * s * k / (TR['copias'] - 1)
        iy = np.clip(((yy - h / 2) / z + h / 2).astype(int), 0, h - 1); ix = np.clip(((xx - w / 2) / z + w / 2).astype(int), 0, w - 1)
        soma += x[iy, ix, :3]
    y = soma / (TR['copias'] if TR['zoom'] else 1)
    d = (xx / w if lado else 1 - xx / w)
    vaza = (np.clip(d, 0, 1) ** 2.2 * (0.6 + 0.4 * yy / h))[..., None] * np.array(TR['cor'], np.float32) * TR['luz'] * s
    y = 1 - (1 - y) * (1 - vaza)                       # soma em modo "tela": nao estoura
    out = x.copy(); out[..., :3] = np.clip(y + TR['clarao'] * s * s, 0, 1)
    return out



def glitch(x, s, semente):
    """Falha digital (forca 0..1): canais separados, faixas deslocadas, linhas de varredura e piscada."""
    r = np.random.default_rng(semente); h, w = x.shape[:2]; y = x.copy()
    d = int(w * 0.022 * s)
    y[..., 0] = np.roll(x[..., 0], d, axis=1); y[..., 2] = np.roll(x[..., 2], -d, axis=1)
    for _ in range(int(2 + 10 * s)):
        a_ = int(r.integers(0, h - 2)); b_ = min(h, a_ + int(r.integers(2, int(h * 0.06 * s) + 4)))
        y[a_:b_] = np.roll(y[a_:b_], int(r.uniform(-1, 1) * w * 0.14 * s), axis=1)
    y[::3, :, :3] *= 1 - 0.28 * s
    if s > 0.9 and semente % 3 == 0:
        y[..., :3] = np.clip(y[..., :3] * 1.45 + 0.05, 0, 1)
    return y


forcas = json.load(open(kv['glitch'])) if 'glitch' in kv else None   # glitch=<json com a forca por quadro>
quadros = []
for f in range(de, ate + 1):
    t = (f - 1) / fps
    s, lado = 0.0, 0
    for n, (c, forca) in enumerate(cortes):
        u = 1 - abs(t - c) / TR['meia']
        if u > 0 and forca * u * u > s:
            s, lado = forca * u * u, n % 2
    q = '%s/q%04d.jpg' % (finais, f)
    x = le('%s/q%04d.jpg' % (brutos, f))
    if s > 0.02:
        x = transicao(x, s, lado)
    if forcas and f <= len(forcas) and forcas[f - 1] > 0.05:
        x = glitch(x, forcas[f - 1], f // 2)
    h_, w_ = x.shape[:2]
    yy_, xx_ = np.mgrid[0:h_, 0:w_]
    r2 = ((xx_ / w_ - 0.5) ** 2 + (yy_ / h_ - 0.5) ** 2) * 2
    ruido = np.random.default_rng(f).normal(0, TR['grao'], (h_, w_)).astype(np.float32)
    x[..., :3] = np.clip(x[..., :3] * (1 - TR['vinheta'] * r2 ** 1.5)[..., None] + ruido[..., None], 0, 1)
    im = bpy.data.images.new('f', x.shape[1], x.shape[0], alpha=True); im.pixels.foreach_set(x.ravel())
    im.filepath_raw = q; im.file_format = 'JPEG'; im.save(quality=93); bpy.data.images.remove(im)
    quadros.append(q)
larg, alt = x.shape[1], x.shape[0]
print('REEL transicoes ok', flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene                                # cena vazia so para juntar quadros e audio
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = larg, alt, 100
sc.render.fps = fps; sc.frame_start, sc.frame_end = 1, len(quadros)
sc.view_settings.view_transform = 'Standard'
ed = sc.sequence_editor_create()
tiras = ed.strips if hasattr(ed, 'strips') else ed.sequences
img = tiras.new_image('q', quadros[0], 1, 1)
for q in quadros[1:]:
    img.elements.append(os.path.basename(q))
som = tiras.new_sound('som', wav, 2, 1 - int(round((float(kv.get('t0', 0.0)) + (de - 1) / fps) * fps)))
try: sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'
r = sc.render.ffmpeg; r.format, r.codec, r.constant_rate_factor = 'MPEG4', 'H264', 'MEDIUM'; r.audio_codec, r.audio_bitrate = 'AAC', 192
sc.render.filepath = saida
bpy.ops.render.render(animation=True)
print('REEL VIDEO', saida, '%d quadros, total %.0f s' % (len(quadros), time.time() - t0), flush=True)
