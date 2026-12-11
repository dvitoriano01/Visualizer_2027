# Empilha PNGs (mesma largura) verticalmente. blender -b --python empilha_tiras.py -- saida.png a.png b.png ...
import sys, bpy, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; arrs = []
for p in a[1:]:
    im = bpy.data.images.load(p); w, h = im.size; arrs.append(np.array(im.pixels[:], np.float32).reshape(h, w, 4))
out = np.concatenate(arrs[::-1], axis=0)   # origem inferior: o primeiro arquivo fica no topo
img = bpy.data.images.new('s', out.shape[1], out.shape[0], alpha=False); img.pixels = out.ravel().tolist()
img.filepath_raw = a[0]; img.file_format = 'PNG'; img.save()
