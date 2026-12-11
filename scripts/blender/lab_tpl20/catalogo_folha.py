"""Folha de catalogo: 1 miniatura por template (estado dado), em grade. Roda sob Blender -b.
uso: blender -b --factory-startup --python catalogo_folha.py -- <dir_catalogo/9x16> <saida.png> [thumb=thumb_2_kick.jpg] [colunas=7] [larg_tile=270]"""
import sys, os
import bpy, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
raiz, saida = a[0], a[1]
nome = a[2] if len(a) > 2 else 'thumb_2_kick.jpg'
cols = int(a[3]) if len(a) > 3 else 7
tw = int(a[4]) if len(a) > 4 else 270
ids = [d for d in sorted(os.listdir(raiz)) if os.path.isfile(os.path.join(raiz, d, 'out', nome))]
tiles = []
for i in ids:
    im = bpy.data.images.load(os.path.join(raiz, i, 'out', nome)); w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    th = int(round(tw * h / w))
    yi = (np.arange(th) * h / th).astype(int); xi = (np.arange(tw) * w / tw).astype(int)
    tiles.append(px[yi][:, xi]); bpy.data.images.remove(im)
th = tiles[0].shape[0]; rows = (len(tiles) + cols - 1) // cols
folha = np.full((rows * th, cols * tw, 4), 0.02, np.float32); folha[..., 3] = 1
for k, t in enumerate(tiles):
    r, c = divmod(k, cols); folha[(rows - 1 - r) * th:(rows - r) * th, c * tw:(c + 1) * tw] = t  # origem inferior
out = bpy.data.images.new('f', cols * tw, rows * th, alpha=False); out.pixels = folha.ravel().tolist()
out.filepath_raw = saida; out.file_format = 'PNG'; out.save()
print('ids', ids)
