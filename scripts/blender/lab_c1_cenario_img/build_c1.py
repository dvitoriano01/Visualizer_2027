# C1 "Cenario a partir de imagem" — reconstroi tudo do ZERO e mede o metodo (EXPERIMENT 2026-12-05).
# Uso (headless; NAO usar o Blender da porta 9876):
#   blender -b --factory-startup --python build_c1.py -- teste <iter_n>
#     teste: cena 3D neutra -> "foto" + profundidade exata -> reconstrucao so a partir da foto+profundidade ->
#            para cada pose: render do 3D REAL (gabarito) x render da RECONSTRUCAO, lado a lado em renders/iterations.
#   blender -b --factory-startup --python build_c1.py -- imagem <foto.png> <disparidade.png|exr> <saida.blend>
#     produto: so a reconstrucao (a disparidade vira de um modelo de profundidade local, a decidir/autorizar).
import bpy, sys, os, importlib.util, time, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, F02, F03 = _mod('01_fonte_teste.py'), _mod('02_cenario.py'), _mod('03_camera.py')


def setup_render(sc):
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; dev = 'CPU'
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            for d in pr.devices: d.use = (d.type == t)
            if any(d.type == t for d in pr.devices): dev = t; break
        except Exception: pass
    sc.cycles.device = 'GPU' if dev != 'CPU' else 'CPU'; sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.film_transparent = False
    sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    return dev


def render(sc, cam, path, vt, spp, pct, show, hide):
    sc.camera = cam; sc.view_settings.view_transform = vt; sc.cycles.samples = spp; sc.cycles.use_denoising = (vt == P.VT_GT); sc.render.resolution_percentage = pct
    for c in show: c.hide_render = False
    for c in hide: c.hide_render = True
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def load_rgb(path, step=1):
    img = bpy.data.images.load(path, check_existing=False); W, H = img.size
    a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(H, W, 4)[::step, ::step, :3]


def save_montage(rows, path, gap=6):
    """rows: lista de listas de imagens HxWx3 (mesmo tamanho); linha 0 da lista = TOPO da montagem."""
    h, w = rows[0][0].shape[:2]; nr, nc = len(rows), max(len(r) for r in rows)
    out = np.ones((nr * h + (nr - 1) * gap, nc * w + (nc - 1) * gap, 4), np.float32) * np.array([0.1, 0.1, 0.1, 1], np.float32)
    for i, r in enumerate(rows):
        y0 = (nr - 1 - i) * (h + gap)   # pixels do Blender comecam embaixo
        for j, im in enumerate(r): out[y0:y0 + h, j * (w + gap):j * (w + gap) + w, :3] = im
    H, W = out.shape[:2]; img = bpy.data.images.new('montagem', W, H); img.pixels.foreach_set(out.ravel())
    img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)


def clean():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]; mode = a[0]; t0 = time.time(); os.makedirs(P.LAB, exist_ok=True); clean(); sc = bpy.context.scene
    if mode == 'imagem':   # imagem <foto> <disparidade.png|exr|tunel> <iter_n> [vp_x vp_y]
        src_img, disp, it = a[1], a[2], int(a[3]); vp = (float(a[4]), float(a[5])) if len(a) > 5 else (0.5, 0.5)
        cd = bpy.data.cameras.new('C1_cam_fonte'); cd.lens = P.FOCAL_MM; cd.sensor_width = P.SENSOR_MM; cd.sensor_fit = 'HORIZONTAL'
        cam = bpy.data.objects.new('C1_cam_fonte', cd); sc.collection.objects.link(cam); sc.camera = cam
        im = bpy.data.images.load(src_img); W, H = im.size; ww, wh = P.WORK_W, int(round(P.WORK_W * H / W / 2)) * 2
        sc.render.resolution_x, sc.render.resolution_y = ww, wh
        if disp == 'tunel':
            F04 = _mod('04_profundidade_tunel.py'); d = F04.tunnel_disparity(ww, wh, vp); disp = P.LAB + '/disp_tunel.exr'
            F01.save_gray(d, disp, True); F01.save_gray(d, P.LAB + '/disp_tunel.png', False)
        rec, info = F02.build_mesh(sc, cam, src_img, disp); print('C1 malha', info, flush=True); setup_render(sc)
        cams = F03.make_pose_cameras(sc, cam); tiles = []
        for name, c in cams:
            pr = P.LAB + '/img_rec_%s.png' % name; render(sc, c, pr, P.VT_REC, P.SPP_REC, P.TILE_PCT, [rec], []); tiles.append(load_rgb(pr))
        dprev = disp[:-4] + '.png'
        dimg = np.repeat(load_rgb(dprev, 2)[..., :1], 3, -1) if os.path.exists(dprev) else np.zeros_like(tiles[0])
        rows = [[tiles[0], dimg]] + [tiles[i:i + 2] for i in range(1, len(tiles), 2)]
        rows = [r + [np.zeros_like(tiles[0])] * (2 - len(r)) for r in rows]
        out = P.ITER + '/c1_iter%02d_%s.png' % (it, os.path.splitext(os.path.basename(src_img))[0][:24])
        save_montage(rows, out); bpy.ops.wm.save_as_mainfile(filepath=P.ROOT + '/blender/lab_c1_imagem.blend')
        print('C1 FIM', out, info, 'em %.1fs' % (time.time() - t0), flush=True); return
    it = int(a[1]) if len(a) > 1 else 1
    gt = F01.build_gt(sc); cam = F01.build_source_camera(sc); dev = setup_render(sc)
    fonte = P.LAB + '/fonte.png'; render(sc, cam, fonte, P.VT_GT, P.SPP_GT, 100, [gt], [])
    disp, z = F01.measure_disparity(sc, cam); F01.save_gray(disp, P.LAB + '/disparidade.exr', True); F01.save_gray(disp, P.LAB + '/disparidade.png', False)
    print('C1 fonte ok (%s) z %.1f..%.1f em %.1fs' % (dev, z.min(), z.max(), time.time() - t0), flush=True)
    rec, info = F02.build_mesh(sc, cam, fonte, P.LAB + '/disparidade.exr'); print('C1 malha', info, flush=True)
    cams = F03.make_pose_cameras(sc, cam); s = int(round(100 / P.TILE_PCT))
    rows = [[load_rgb(fonte, s), np.repeat(load_rgb(P.LAB + '/disparidade.png', s)[..., :1], 3, -1)]]
    err = {}
    for name, c in cams:
        pg, pr = P.LAB + '/gt_%s.png' % name, P.LAB + '/rec_%s.png' % name
        render(sc, c, pg, P.VT_GT, P.SPP_GT, P.TILE_PCT, [gt], [rec]); render(sc, c, pr, P.VT_REC, P.SPP_REC, P.TILE_PCT, [rec], [gt])
        A, B = load_rgb(pg), load_rgb(pr); err[name] = round(float(np.abs(A - B).mean()), 4); rows.append([A, B])
        print('C1 pose', name, 'erro medio', err[name], flush=True)
    out = P.ITER + '/c1_iter%02d_comparacao.png' % it; save_montage(rows, out)
    bpy.ops.wm.save_as_mainfile(filepath=P.ROOT + '/blender/lab_c1_cenario.blend')
    print('C1 FIM', out, 'erros', err, 'em %.1fs' % (time.time() - t0), flush=True)


main()
