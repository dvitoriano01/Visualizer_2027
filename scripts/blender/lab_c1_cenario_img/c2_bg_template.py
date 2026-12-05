# C2 — FOTO DO USUARIO COMO BG DO TEMPLATE (EXPERIMENT 2026-12-05). Abre um .blend do ANIM1 (T1) e troca SO o fundo:
# esconde tunel/terreno e poe atras o cenario C1 (foto + profundidade procedural), alinhado a camera do T1. Elementos,
# animacao, luzes e audio ficam intactos. Renderiza quadros-chave e monta a comparacao.
# blender -b <lab_t1_anim1_*.blend> --python c2_bg_template.py -- <iter> <tag> <foto> <tunel|horizonte> <p1> <p2> <q1,q2,q3>
#   tunel: p1,p2 = ponto de fuga (fracao, 0,0 = canto inferior esquerdo); horizonte: p1 = altura da linha do horizonte, p2 ignorado.
import bpy, sys, os, importlib.util, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P

C2 = dict(hide=('T1_Tunel', 'T1_Terreno'), near_mult=1.6, far_mult=14.0, bg_gain=0.7, pct=50, spp=16)   # parametros do BG
C2['bg_gain'] = float(os.environ.get('C2_GAIN', C2['bg_gain'])); C2_HIDE_OBJ = [s for s in os.environ.get('C2_HIDE_OBJ', '').split(',') if s]   # variacoes de teste (ex.: T1_Poeira)


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def horizon_disparity(W, H, yh, near, far):
    """Plano aberto: chao ate a linha do horizonte (z = near*yh/(yh-y), base do quadro = near), acima = far. Linha 0 = baixo."""
    y = (np.arange(H) + 0.5) / H; z = np.where(y < yh - 1e-3, near * yh / np.maximum(yh - y, 1e-3), far)
    z = np.minimum(z, far)[:, None].repeat(W, 1); return np.clip((1 / z - 1 / far) / (1 / near - 1 / far), 0, 1)


a = sys.argv[sys.argv.index('--') + 1:]; it, tag, foto, modo, p1, p2 = int(a[0]), a[1], a[2], a[3], float(a[4]), float(a[5]); qs = [int(q) for q in a[6].split(',')]
sc = bpy.context.scene; cam = sc.camera
for cn in C2['hide']:
    c = bpy.data.collections.get(cn)
    if c: c.hide_render = True; c.hide_viewport = True   # tambem na janela (senao o tunel tampa a foto ao abrir o .blend)
for on in C2_HIDE_OBJ:
    o = bpy.data.objects.get(on)
    if o: o.hide_render = True; o.hide_viewport = True
mid = (sc.frame_start + sc.frame_end) // 2; sc.frame_set(mid)
src = bpy.data.objects.new('C2_cam_foto', cam.data.copy()); sc.collection.objects.link(src); src.matrix_world = cam.matrix_world.copy()
nuc = bpy.data.objects.get('T1_Nucleo'); d = (nuc.matrix_world.translation - src.matrix_world.translation).length if nuc else 5.0
near, far = d * C2['near_mult'], d * C2['far_mult']; P.SENSOR_MM = src.data.sensor_width
F01, F02 = _mod('01_fonte_teste.py'), _mod('02_cenario.py'); F02.disp_to_z.__defaults__ = (near, far)
im = bpy.data.images.load(foto); W, H = im.size; ww, wh = P.WORK_W, int(round(P.WORK_W * H / W))
if modo == 'tunel': dsp = _mod('04_profundidade_tunel.py').tunnel_disparity(ww, wh, (p1, p2), None, near, far)
else: dsp = horizon_disparity(ww, wh, p1, near, far)
dp = P.LAB + '/c2_disp_%s.exr' % tag; os.makedirs(P.LAB, exist_ok=True); F01.save_gray(dsp, dp, True)
rec, info = F02.build_mesh(sc, src, foto, dp, col_name='C2_BG')
for m in bpy.data.materials:
    if m.name.startswith('C1_img'):
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': n.inputs['Strength'].default_value = C2['bg_gain']
print('C2 malha', info, 'nucleo a %.2f m; near %.1f far %.1f' % (d, near, far), flush=True)
sc.render.resolution_percentage = C2['pct']; sc.cycles.samples = C2['spp']; sc.render.image_settings.file_format = 'PNG'
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
tiles = []
for q in qs:
    sc.frame_set(q); f = P.LAB + '/c2_%s_q%04d.png' % (tag, q); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(f); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); tiles.append(px.reshape(h, w, 4)); bpy.data.images.remove(img)
h, w = tiles[0].shape[:2]; g = 6; out = np.zeros((h, len(tiles) * w + (len(tiles) - 1) * g, 4), np.float32); out[..., 3] = 1
for i, t in enumerate(tiles): out[:, i * (w + g):i * (w + g) + w] = t
o = bpy.data.images.new('c2', out.shape[1], h); o.pixels.foreach_set(out.ravel()); o.filepath_raw = P.ITER + '/c2_iter%02d_%s.png' % (it, tag); o.file_format = 'PNG'; o.save()
print('C2 FIM', o.filepath_raw, flush=True)

if os.environ.get('C2_SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['C2_SAVE'], copy=True); print('C2 SALVO', os.environ['C2_SAVE'], flush=True)   # copia; o .blend do ANIM1 nao e alterado
