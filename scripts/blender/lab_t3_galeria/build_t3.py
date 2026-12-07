# Reconstroi a cena T3 do zero e (com --iter) renderiza os estados + folha 3x2.
# Uso: blender -b --factory-startup --python build_t3.py -- --iter 1 [--formato 16x9] [--capa C:/img.png]
#      [--tema cobalto_acido] [--escala 0.5] [--estados 1,6] [--engine CYCLES] [--amostras 64] [--blend C:/x.blend]
import sys, os, argparse, importlib.util
import numpy as np, bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import t3_params as C

ap = argparse.ArgumentParser()
ap.add_argument('--iter', type=int, default=0)
ap.add_argument('--formato', choices=list(C.FORMATOS))
ap.add_argument('--capa')
ap.add_argument('--tema', choices=list(C.TEMAS))
ap.add_argument('--engine', choices=['EEVEE', 'CYCLES'])
ap.add_argument('--amostras', type=int)
ap.add_argument('--escala', type=float, default=1.0)
ap.add_argument('--estados', default='')
ap.add_argument('--blend', default=C.ROOT + '/blender/lab_t3_galeria.blend')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
for k in ('formato', 'capa', 'tema', 'engine', 'amostras'):
    if getattr(a, k):
        C.P[k] = getattr(a, k)

bpy.ops.wm.read_factory_settings(use_empty=True)
for nome in ('01_arquitetura', '02_simbolo', '03_luzes', '04_camera_render'):
    spec = importlib.util.spec_from_file_location('t3_' + nome, os.path.join(AQUI, nome + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build()

sc = bpy.context.scene
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=a.blend)

if a.iter:
    sc.render.resolution_percentage = int(round(a.escala * 100))
    quais = [int(x) for x in a.estados.split(',') if x] or list(range(1, len(C.ESTADOS) + 1))
    saida = C.ROOT + '/renders/iterations/t3_iter%02d' % a.iter
    if C.P['formato'] != '9x16':
        saida += '_' + C.P['formato']
    arqs = []
    for i in quais:
        sc.frame_set(i)
        sc.render.filepath = '%s_%s.png' % (saida, C.ESTADOS[i - 1][0])
        bpy.ops.render.render(write_still=True)
        arqs.append(sc.render.filepath)
        print('QUADRO', sc.render.filepath, flush=True)

    def carrega(p):
        im = bpy.data.images.load(p)
        w, h = im.size
        v = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(v)
        bpy.data.images.remove(im)
        return v.reshape(h, w, 4)[::-1]

    if len(arqs) == 6:
        q = [carrega(p) for p in arqs]
        passo = max(1, round(q[0].shape[1] / (540 if C.P['formato'] == '9x16' else 640)))
        q = [x[:x.shape[0] // passo * passo, :x.shape[1] // passo * passo] for x in q]
        q = [x.reshape(x.shape[0] // passo, passo, x.shape[1] // passo, passo, 4).mean((1, 3)) for x in q]
        h, w = q[0].shape[:2]
        s = 10
        folha = np.ones((2 * h + s, 3 * w + 2 * s, 4), np.float32)
        folha[..., :3] = 0.75
        for n, x in enumerate(q):
            l, c = divmod(n, 3)
            folha[l * (h + s):l * (h + s) + h, c * (w + s):c * (w + s) + w] = x
        im = bpy.data.images.new('folha', folha.shape[1], folha.shape[0], alpha=True)
        im.pixels.foreach_set(np.ascontiguousarray(folha[::-1], np.float32).ravel())
        im.filepath_raw = saida + '_folha.png'
        im.file_format = 'PNG'
        im.save()
        print('FOLHA', im.filepath_raw)
