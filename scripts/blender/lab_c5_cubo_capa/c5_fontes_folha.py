# C5 — folha de prova das fontes: o MESMO quadro com nenhuma / kick / caixa / chimbal acesos.
# blender -b <lab/c5/c5_tag.blend> --python c5_fontes_folha.py -- <saida.png> [quadro=70]
import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c5_params as P
a = sys.argv[sys.argv.index('--') + 1:]
saida = a[0]; kv = dict(x.split('=', 1) for x in a[1:] if '=' in x); quadro = int(kv.get('quadro', 70))
sc = bpy.context.scene; sc.cycles.samples = P.RENDER['spp']; sc.render.resolution_percentage = P.RENDER['pct']
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
luzes = [o for o in sc.objects if o.name.startswith('C5_Fonte_')]
sc.frame_set(quadro)
for o in luzes:
    o.data.animation_data_clear()
paineis = []
for estado in ('nenhum', 'kick', 'caixa', 'hat'):
    for o in luzes:
        canal = o.name.split('_')[2]
        o.data.energy = P.FONTES['base'] + (P.FONTES['pico'] * o['forca'] if canal == estado else 0.0)
    sc.render.filepath = P.LAB + '/fontes_%s.png' % estado
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath, check_existing=False); w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); paineis.append(px.reshape(h, w, 4)); bpy.data.images.remove(im)
sep = np.ones((paineis[0].shape[0], 8, 4), np.float32)
folha = np.concatenate([x for p in paineis for x in (p, sep)][:-1], axis=1)
out = bpy.data.images.new('folha', folha.shape[1], folha.shape[0], alpha=True)
out.pixels.foreach_set(folha.astype(np.float32).ravel()); out.filepath_raw = saida; out.file_format = 'PNG'; out.save()
print('C5 FOLHA fontes', saida, 'ordem: nenhum | kick | caixa | hat')
