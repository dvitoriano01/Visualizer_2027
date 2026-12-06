# C3 — refaz o C1 (caverna, iter04) com o node group NATIVO "Foto3D" (07) e compara lado a lado com o C1 original.
# blender -b --factory-startup --python build_c3_gn.py -- <iter> <foto> <vp_x> <vp_y> <c1_prefixo|-> <saida.blend>
#   c1_prefixo: lab/c1/img_rec_ (renders do C1 iter04 por pose) ou '-' para nao comparar.
import bpy, sys, os, importlib.util, numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, F03, F04, G = _mod('01_fonte_teste.py'), _mod('03_camera.py'), _mod('04_profundidade_tunel.py'), _mod('07_foto3d_gn.py')


def rgb(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[..., :3]


a = sys.argv[sys.argv.index('--') + 1:]; it, foto, vp, c1p, out_blend = int(a[0]), a[1], (float(a[2]), float(a[3])), a[4], a[5]
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
cd = bpy.data.cameras.new('C3_cam_fonte'); cd.lens = P.FOCAL_MM; cd.sensor_width = P.SENSOR_MM; cd.sensor_fit = 'HORIZONTAL'
cam = bpy.data.objects.new('C3_cam_fonte', cd); sc.collection.objects.link(cam); cam.matrix_world = Matrix.Identity(4)
im = bpy.data.images.load(foto); W, H = im.size; ww, wh = P.WORK_W, int(round(P.WORK_W * H / W / 2)) * 2
sc.render.resolution_x, sc.render.resolution_y = ww, wh
d = F04.tunnel_disparity(ww, wh, vp); dp = P.LAB + '/c3_disp_tunel.exr'; F01.save_gray(d, dp, True)
E = os.environ.get   # C3_SUAV (passadas), C3_RECORTE (limiar de disparidade), C3_PORTAL (1 = placeholder do nosso 3D atras)
ext = {'Suavizar': int(E('C3_SUAV', 0)), 'Recorte do fundo': float(E('C3_RECORTE', -1))}
ob = G.add_foto3d(sc, cam.matrix_world.copy(), foto, dp, P.NEAR, P.FAR, P.FOCAL_MM, P.SENSOR_MM, res=P.GRID_COLS, **ext)
if E('C3_PORTAL'):   # PLACEHOLDER do nosso cenario atras do portal: aros emissivos (tunel neutro) no raio do ponto de fuga
    mt = bpy.data.materials.new('C3_portal_aro'); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value = (1.0, 0.35, 0.05, 1); bs.inputs['Emission Strength'].default_value = 6.0; bs.inputs['Base Color'].default_value = (0, 0, 0, 1)
    kx = (vp[0] - 0.5) * P.SENSOR_MM / P.FOCAL_MM; ky = (vp[1] - 0.5) * P.SENSOR_MM * wh / ww / P.FOCAL_MM
    for i, zz in enumerate(range(28, 90, 5)):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.035, major_segments=64, minor_segments=8, location=(kx * zz, ky * zz, -zz))
        t = bpy.context.object; t.name = 'C3_portal_aro_%02d' % i; t.scale = (2.4, 1.35, 1.0); t.data.materials.append(mt)
    print('C3 portal: aros', i + 1, flush=True)
cams = F03.make_pose_cameras(sc, cam)
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.cycles.samples = P.SPP_REC; sc.cycles.use_denoising = False; sc.view_settings.view_transform = P.VT_REC; sc.view_settings.look = 'None'
sc.render.resolution_percentage = P.TILE_PCT; sc.render.image_settings.file_format = 'PNG'
rows = []
for name, c in cams:
    sc.camera = c; f = P.LAB + '/c3_gn_%s.png' % name; sc.render.filepath = f; bpy.ops.render.render(write_still=True); B = rgb(f)
    A = rgb(c1p + name + '.png') if c1p != '-' and os.path.exists(c1p + name + '.png') else np.zeros_like(B)
    err = float(np.abs(A - B).mean()) if c1p != '-' else -1; rows.append([A, B]); print('C3 pose', name, 'dif C1 x GN %.4f' % err, flush=True)
h, w = rows[0][0].shape[:2]; g = 6; out = np.full((len(rows) * h + (len(rows) - 1) * g, 2 * w + g, 4), 0.1, np.float32); out[..., 3] = 1
for i, r in enumerate(rows):
    y0 = (len(rows) - 1 - i) * (h + g)
    for j, x in enumerate(r): out[y0:y0 + h, j * (w + g):j * (w + g) + w, :3] = x
o = bpy.data.images.new('m', out.shape[1], out.shape[0]); o.pixels.foreach_set(out.ravel()); o.filepath_raw = P.ITER + '/c3_iter%02d_gn_x_c1.png' % it; o.file_format = 'PNG'; o.save()
sc.camera = cam; bpy.ops.wm.save_as_mainfile(filepath=out_blend); print('C3 FIM', o.filepath_raw, out_blend, flush=True)
