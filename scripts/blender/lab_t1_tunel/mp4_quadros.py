# T1 — extrai quadros de um MP4 (sem ffmpeg externo: usa o VSE do Blender) e monta folha de contato 3 colunas.
# Uso: blender -b --factory-startup --python mp4_quadros.py -- <video.mp4> <saida.png ABSOLUTO> <f1,f2,...> [percentual]
import bpy, os, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
MP4, OUT, FR = a[0], a[1], [int(x) for x in a[2].split(',')]
PCT = int(a[3]) if len(a) > 3 else 100
sc = bpy.context.scene
se = sc.sequence_editor_create()
coll = se.strips if hasattr(se, 'strips') else se.sequences
st = coll.new_movie('v', MP4, 1, 1)
sc.render.resolution_x, sc.render.resolution_y = st.elements[0].orig_width, st.elements[0].orig_height
sc.render.resolution_percentage = PCT
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'
tmp = os.path.join(os.path.dirname(OUT), '_mp4_tmp'); os.makedirs(tmp, exist_ok=True)
imgs = []
for f in FR:
    sc.frame_set(f); p = os.path.join(tmp, '%03d.png' % f); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); w, h = im.size
    arr = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(arr); imgs.append(arr.reshape(h, w, 4)); os.remove(p)
os.rmdir(tmp)
cols = min(3, len(imgs)); rows = (len(imgs) + cols - 1) // cols; h, w = imgs[0].shape[:2]
sheet = np.zeros((rows * h, cols * w, 4), dtype=np.float32); sheet[..., 3] = 1
for i, im in enumerate(imgs):
    r, c = divmod(i, cols); sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = im
o = bpy.data.images.new('s', cols * w, rows * h, alpha=True); o.pixels.foreach_set(sheet.reshape(-1))
o.filepath_raw = OUT; o.file_format = 'PNG'; o.save()
print('[T1] QUADROS', OUT, FR)
