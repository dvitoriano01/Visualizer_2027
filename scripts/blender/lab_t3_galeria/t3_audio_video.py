# T3 animada: canais da analise -> AUDIO_BANDS (os drivers por grupo ja existem) + camera que avanca na nave.
# REUSO: lab_c5_cubo_capa/c5_audio.canais (t1_signals) e c5_params.AUDIO; e6_sphere_ring/render_video_audio.py.
# blender -b <t3.blend> --python t3_audio_video.py -- <saida.mp4|folha.png> [pct=50] [amostras=24] [quadros=12,70,..]
import bpy, sys, os, runpy, time, importlib.util, numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import t3_params as C
from t3_lib import bands

CAMERA = dict(avanco=2.6, avanco_drop=1.6, sobe=0.35, kick_tremor=0.012, base_calma=2.2)


def _mod(path, nome):
    sp = importlib.util.spec_from_file_location(nome, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C5 = C.ROOT + '/scripts/blender/lab_c5_cubo_capa'
P5 = _mod(C5 + '/c5_params.py', 'c5_params')
ch = _mod(C5 + '/c5_audio.py', 'c5_audio').canais(P5)
nf = ch['nf']
a = sys.argv[sys.argv.index('--') + 1:]
saida = a[0]; kv = dict(x.split('=', 1) for x in a[1:] if '=' in x)

sc = bpy.context.scene
sc.render.fps = P5.AUDIO['fps']; sc.frame_start, sc.frame_end = 1, nf
sc.eevee.taa_render_samples = int(kv.get('amostras', 24))
pct = int(kv.get('pct', 50)); sc.render.resolution_percentage = pct

e = bands()
e.animation_data_clear()
cam = sc.camera
x0, y0, z0 = cam.location
apos = np.maximum.accumulate((ch['drop'] > 0.01).astype(np.float32))
empurra = 0.0
for i in range(nf):
    f = i + 1
    v = dict(kick=ch['kick'][i], caixa=ch['snare'][i], hat=ch['hat'][i], baixo=ch['bass'][i], drop=ch['drop'][i],
             base=CAMERA['base_calma'] + (1 - CAMERA['base_calma']) * ch['in_drop'][i])
    for c in C.CANAIS:
        e[c] = float(v[c]); e.keyframe_insert('["%s"]' % c, frame=f)
    u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
    empurra += (float(apos[i]) - empurra) * 0.06
    k = float(ch['kick'][i])
    cam.location = (x0, y0 + CAMERA['avanco'] * u + CAMERA['avanco_drop'] * empurra,
                    z0 + CAMERA['sobe'] * u + CAMERA['kick_tremor'] * k)
    cam.keyframe_insert('location', frame=f)

if kv.get('cameras'):          # cameras=1: duas cameras em close girando na galeria, cortes no tempo 1
    sys.path.insert(0, C5); import c5_cameras, t3_cameras
    from mathutils import Vector
    if nf / sc.render.fps < 12: P5.PLANOS['compassos'] = 1
    S = C.G['simbolo']
    planos = c5_cameras.plano_de_cortes(P5, ch, nf, 0.0, nf / sc.render.fps)
    t3_cameras.constroi(sc, Vector((0, S['y'], S['z'])), S['lado'], planos)
    if kv.get('legendas'):
        import c5_texto, t3_legendas
        t3_legendas.constroi(sc, P5, c5_texto, planos)

if kv.get('blend'):
    sys.path.insert(0, C5); import c5_texto
    c5_texto.para_abrir(sc, P5); sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=kv['blend'], copy=True); print('T3A SALVO', kv['blend'], flush=True)

t = time.time()
if saida.lower().endswith('.png'):
    paineis = []
    for q in (int(x) for x in kv.get('quadros', '12,70,130,160,196,236').split(',')):
        sc.frame_set(q); sc.render.filepath = C.ROOT + '/lab/c5/t3a_%03d.png' % q
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False); w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); paineis.append(px.reshape(h, w, 4)); bpy.data.images.remove(im)
    h, w = paineis[0].shape[:2]; s = 8
    folha = np.ones((2 * h + s, 3 * w + 2 * s, 4), np.float32)
    for n, x in enumerate(paineis[:6]):
        lin, col = divmod(n, 3)
        topo = (1 - lin) * (h + s)                       # imagens do Blender: linha 0 = baixo
        folha[topo:topo + h, col * (w + s):col * (w + s) + w] = x
    im = bpy.data.images.new('folha', folha.shape[1], folha.shape[0], alpha=True)
    im.pixels.foreach_set(folha.ravel()); im.filepath_raw = saida; im.file_format = 'PNG'; im.save()
    print('T3A FOLHA', saida, '%.1f s/quadro' % ((time.time() - t) / len(paineis)), flush=True)
else:
    sys.argv = [sys.argv[0], '--', saida, str(pct), P5.AUDIO['wav'], str(P5.AUDIO['t0'])]
    runpy.run_path(C.ROOT + '/scripts/blender/e6_sphere_ring/render_video_audio.py', run_name='__main__')
    print('T3A VIDEO', saida, '%d quadros em %.0f s' % (nf, time.time() - t), flush=True)
