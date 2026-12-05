# C2 — teste do EXTRUSOR (05) em varias fotos: para cada foto, profundidade + malha + 3 vistas de camera (origem, entrando
# na foto, orbita). Montagem por foto: [vista de origem | profundidade | entrando | orbita]. EXPERIMENT 2026-12-05.
# blender -b --factory-startup --python test_c2_extrusor.py -- <iter> <foto1> [<foto2> ...]
import bpy, sys, os, importlib.util, json, time, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P

T = dict(tile=(480, 270), spp=8, poses=[('origem', (0, 0, 0), 0.0), ('entrando', (0.25, 0.1, -0.9), 0.0), ('orbita', (0, 0, 0), 5.0)], pivot_mult=2.5, fill=os.environ.get('C2_FILL', 'cortar'))


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, F02, F05 = _mod('01_fonte_teste.py'), _mod('02_cenario.py'), _mod('05_extrusor.py')


def gpu(sc):
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
    for tp in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
            if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
        except Exception: pass
    sc.cycles.samples = T['spp']; sc.cycles.use_denoising = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.resolution_x, sc.render.resolution_y = T['tile']; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'


def rgb_of(path):
    img = bpy.data.images.load(path, check_existing=False); w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[..., :3]


def fit(im, w, h):
    """Redimensiona (vizinho) para caber em w x h, centralizado em fundo escuro."""
    H, W = im.shape[:2]; s = min(w / W, h / H); nw, nh = max(1, int(W * s)), max(1, int(H * s))
    ys = (np.arange(nh) / s).astype(int).clip(0, H - 1); xs = (np.arange(nw) / s).astype(int).clip(0, W - 1)
    out = np.full((h, w, 3), 0.06, np.float32); y0, x0 = (h - nh) // 2, (w - nw) // 2; out[y0:y0 + nh, x0:x0 + nw] = im[ys][:, xs]; return out


def main():
    a = sys.argv[sys.argv.index('--') + 1:]; it, fotos = int(a[0]), a[1:]; sc = bpy.context.scene; gpu(sc); os.makedirs(P.LAB, exist_ok=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    w, h = T['tile']; rows, log = [], {}
    for fp in fotos:
        t0 = time.time(); tag = os.path.splitext(os.path.basename(fp))[0][7:27]
        d, db, rb, info = F05.layers(fp); dp = P.LAB + '/c2x_%s.exr' % tag; F01.save_gray(d, dp, True)
        dbp = P.LAB + '/c2x_%s_fundo.exr' % tag; F01.save_gray(db, dbp, True); tbp = P.LAB + '/c2x_%s_fundo.png' % tag
        ti = bpy.data.images.new('tb', rb.shape[1], rb.shape[0]); px = np.ones(rb.shape[:2] + (4,), np.float32); px[..., :3] = rb; ti.pixels.foreach_set(px.ravel()); ti.filepath_raw = tbp; ti.file_format = 'PNG'; ti.save(); bpy.data.images.remove(ti)
        F02.disp_to_z.__defaults__ = (info['near'], info['far'])
        cd = bpy.data.cameras.new('cam'); cd.lens = 35.0; cd.sensor_width = 36.0; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.01; cd.clip_end = 1e5
        cam = bpy.data.objects.new('cam_foto', cd); sc.collection.objects.link(cam); cam.matrix_world = Matrix.Identity(4); P.SENSOR_MM = 36.0
        col, minfo = F02.build_mesh(sc, cam, fp, dp, col_name='C2X', fill=T['fill'], back_card=False)
        colb, _ = F02.build_mesh(sc, cam, tbp, dbp, col_name='C2X_fundo', fill='esticar_fundo') if T['fill'] == 'cortar' else (None, None)
        tiles = []
        for name, off, yaw in T['poses']:
            M = Matrix.Translation(Vector(off))
            if yaw:
                piv = Vector((0, 0, -info['near'] * T['pivot_mult'])); M = Matrix.Translation(piv) @ Matrix.Rotation(np.radians(yaw), 4, 'Y') @ Matrix.Translation(-piv)
            c2 = bpy.data.objects.new('cam_' + name, cd.copy()); c2.data.lens = 35.0 * P.CROP; sc.collection.objects.link(c2); c2.matrix_world = M
            sc.camera = c2; f = P.LAB + '/c2x_%s_%s.png' % (tag, name); sc.render.filepath = f; bpy.ops.render.render(write_still=True); tiles.append(rgb_of(f))
        dimg = fit(np.repeat(d[..., None], 3, -1), w, h)
        rows.append([tiles[0], dimg, tiles[1], tiles[2]]); log[tag] = dict(info, malha=minfo, s=round(time.time() - t0, 1)); print('C2X', tag, log[tag], flush=True)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
        for im in list(bpy.data.images): bpy.data.images.remove(im)
        for mt in list(bpy.data.materials): bpy.data.materials.remove(mt)
        bpy.data.collections.remove(col)
        if colb: bpy.data.collections.remove(colb)
    g = 4; nr, nc = len(rows), 4; out = np.full((nr * h + (nr - 1) * g, nc * w + (nc - 1) * g, 4), 0.1, np.float32); out[..., 3] = 1
    for i, r in enumerate(rows):
        y0 = (nr - 1 - i) * (h + g)
        for j, im in enumerate(r): out[y0:y0 + h, j * (w + g):j * (w + g) + w, :3] = im
    o = bpy.data.images.new('m', out.shape[1], out.shape[0]); o.pixels.foreach_set(out.ravel()); o.filepath_raw = P.ITER + '/c2_iter%02d_extrusor.png' % it; o.file_format = 'PNG'; o.save()
    json.dump(log, open(P.LAB + '/c2_iter%02d_extrusor.json' % it, 'w'), indent=1); print('C2X FIM', o.filepath_raw, flush=True)


main()
