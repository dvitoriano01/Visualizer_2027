# Renderiza quadros-chave do E6 e monta uma contact sheet (3 colunas).
# Uso: blender -b <E6.blend> --python render_e6.py -- <pasta_saida_ABSOLUTA> <percentual_resolucao> <f1,f2,...> <nome_montagem.png>
import bpy, os, sys
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
OUTDIR, PCT, FRAMES, NAME = a[0], int(a[1]), [int(x) for x in a[2].split(',')], a[3]
os.makedirs(OUTDIR, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
sc.render.image_settings.file_format = 'PNG'
paths = []
for f in FRAMES:
    sc.frame_set(f)
    p = os.path.join(OUTDIR, '_e6_f%03d.png' % f)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    paths.append(p)

imgs = []
for p in paths:
    im = bpy.data.images.load(p); w, h = im.size
    arr = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(arr); imgs.append(arr.reshape(h, w, 4))
cols = 3; rows = (len(imgs) + cols - 1) // cols; h, w = imgs[0].shape[:2]
sheet = np.zeros((rows * h, cols * w, 4), dtype=np.float32); sheet[..., 3] = 1.0
for i, im in enumerate(imgs):
    r, c = divmod(i, cols)
    sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = im   # origem do Blender e embaixo-esquerda
out = bpy.data.images.new('sheet', cols * w, rows * h, alpha=True)
out.pixels.foreach_set(sheet.reshape(-1)); out.filepath_raw = os.path.join(OUTDIR, NAME); out.file_format = 'PNG'; out.save()
for p in paths: os.remove(p)
print('MONTAGEM', out.filepath_raw, 'frames', FRAMES)
