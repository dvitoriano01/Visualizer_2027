# Junta folhas de estados lado a lado, reduzidas, para revisar varias fotos em uma imagem.
# Uso: blender -b --factory-startup --python c4_montagem.py -- <saida.png> <folha1.png> <folha2.png> ...
import sys, numpy as np, bpy


def carrega(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1]


args = sys.argv[sys.argv.index('--') + 1:]
partes = [carrega(p)[::2, ::2] for p in args[1:]]
h = max(p.shape[0] for p in partes)
sep = np.ones((h, 14, 4), np.float32)
sep[..., :3] = 0.9
linha = []
for p in partes:
    linha += [np.pad(p, ((0, h - p.shape[0]), (0, 0), (0, 0))), sep]
a = np.ascontiguousarray(np.concatenate(linha[:-1], 1)[::-1])
im = bpy.data.images.new('m', a.shape[1], a.shape[0], alpha=True)
im.pixels.foreach_set(a.ravel())
im.filepath_raw = args[0]
im.file_format = 'PNG'
im.save()
