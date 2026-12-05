# T1 — renderiza quadros-chave e monta uma folha de contato (3 colunas) com rotulo de quadro no nome.
# Uso: blender -b <T1.blend> --python render_t1.py -- <saida.png ABSOLUTO> <percentual> <f1,f2,...> [amostras]
import bpy, os, sys, time
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
OUT, PCT, FRAMES = a[0], int(a[1]), [int(x) for x in a[2].split(',')]
SPP = int(a[3]) if len(a) > 3 else None
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
if SPP: sc.cycles.samples = SPP
sc.render.image_settings.file_format = 'PNG'
tmpdir = os.path.join(os.path.dirname(OUT), '_t1_tmp'); os.makedirs(tmpdir, exist_ok=True)
paths = []; t0 = time.time()
for f in FRAMES:
    sc.frame_set(f)
    p = os.path.join(tmpdir, 'f%03d.png' % f); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); paths.append(p)
    print('[T1] quadro', f, '%.1fs' % (time.time() - t0))
imgs = []
for p in paths:
    im = bpy.data.images.load(p); w, h = im.size
    arr = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(arr); imgs.append(arr.reshape(h, w, 4))
cols = min(3, len(imgs)); rows = (len(imgs) + cols - 1) // cols; h, w = imgs[0].shape[:2]
sheet = np.zeros((rows * h, cols * w, 4), dtype=np.float32); sheet[..., 3] = 1.0
for i, im in enumerate(imgs):
    r, c = divmod(i, cols)
    sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = im
out = bpy.data.images.new('sheet', cols * w, rows * h, alpha=True)
out.pixels.foreach_set(sheet.reshape(-1)); out.filepath_raw = OUT; out.file_format = 'PNG'; out.save()
for p in paths: os.remove(p)
os.rmdir(tmpdir)
print('[T1] MONTAGEM', OUT, 'quadros', FRAMES, 'tempo %.1fs' % (time.time() - t0))
