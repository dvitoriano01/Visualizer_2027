# ESTUDO foto x nivel: abre a cena montada, aplica o nivel, mede o esticao da malha da foto e grava a sequencia PNG.
# blender -b <cena.blend> --python estudo_render.py -- <nivel> <pasta> [pct=33] [spp=16]
#   N1 = foto 3D + camera, luz parada, sem objetos | N2 = N1 + luz reagindo (centro + fontes da foto)
#   N3 = N2 + cubo, particulas, texto              | N4 = foto dentro do tunel T1 (cena do c3_dentro)
import bpy, sys, os, json, time, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
nivel, pasta = a[0], a[1]
kv = dict(x.split('=', 1) for x in a[2:] if '=' in x)
os.makedirs(pasta, exist_ok=True)
sc = bpy.context.scene
NF = 240
sc.frame_start, sc.frame_end = 1, NF
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(kv.get('pct', 33))
sc.cycles.samples = int(kv.get('spp', 16))
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception:
        pass

fotos = [o for o in sc.objects if '_Foto_' in o.name or '_FOTO_' in o.name]
fotos = [o for o in fotos if o.type == 'MESH']
if nivel in ('N1', 'N2'):
    for o in sc.objects:
        if o.type not in ('LIGHT', 'CAMERA', 'EMPTY') and o not in fotos:
            o.hide_render = True
    for o in [o for o in sc.objects if o.type == 'LIGHT']:
        if o.name.startswith('C5_Fonte_'):
            o.hide_render = nivel == 'N1'
        elif 'ontorno' in o.name:
            o.hide_render = True
        else:
            o.data.color = (1.0, 1.0, 1.0)      # sem cubo, a luz do centro e neutra: nao tinge a foto com a cor da capa
            if nivel == 'N1':
                sc.frame_set(1); e = o.data.energy; o.data.animation_data_clear(); o.data.energy = e


def esticao(quadro):
    """% da tela coberta por faces da foto ampliadas > 2,5x a mediana em relacao a foto original (borracha/rasgo)."""
    sc.frame_set(quadro)
    dg = bpy.context.evaluated_depsgraph_get()
    frente = [o for o in fotos if 'frente' in o.name]
    ob = (frente or fotos)[0].evaluated_get(dg)
    me = ob.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float64)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); v[:] = co; v = v.reshape(-1, 3)
    tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    ob.to_mesh_clear()
    cam = sc.camera
    M = np.array(cam.matrix_world.inverted() @ ob.matrix_world)
    vc = v @ M[:3, :3].T + M[:3, 3]
    h = sc.render.resolution_y / max(sc.render.resolution_x, sc.render.resolution_y)
    w = sc.render.resolution_x / max(sc.render.resolution_x, sc.render.resolution_y)
    s = cam.data.lens / cam.data.sensor_width
    tela = np.stack([vc[:, 0] / -vc[:, 2] * s / w + 0.5, vc[:, 1] / -vc[:, 2] * s / h + 0.5], 1)
    fonte = np.stack([v[:, 0] / -v[:, 2], v[:, 1] / -v[:, 2]], 1)

    def area(p):
        x, y, z = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
        return 0.5 * np.abs((y[:, 0] - x[:, 0]) * (z[:, 1] - x[:, 1]) - (y[:, 1] - x[:, 1]) * (z[:, 0] - x[:, 0]))
    at, af = area(tela), area(fonte)
    centro = tela[tri].mean(1)
    dentro = (centro[:, 0] > 0) & (centro[:, 0] < 1) & (centro[:, 1] > 0) & (centro[:, 1] < 1) & (vc[tri[:, 0], 2] < 0)
    r = at[dentro] / np.maximum(af[dentro], 1e-12)
    med = np.median(r)
    return float(at[dentro][r > 2.5 * med].sum() / max(at[dentro].sum(), 1e-9) * 100)


est = {q: round(esticao(q), 2) for q in (1, 120, 160, 240)} if fotos else {}
feitos = sum(os.path.exists(os.path.join(pasta, 'f_%04d.png' % i)) for i in range(1, NF + 1))
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.use_overwrite = False
sc.render.filepath = os.path.join(pasta, 'f_')
t = time.time()
bpy.ops.render.render(animation=True)
spq = (time.time() - t) / max(NF - feitos, 1)
json.dump(dict(nivel=nivel, esticao_pct=est, s_por_quadro=round(spq, 2)), open(os.path.join(pasta, 'render.json'), 'w'))
print('EST FIM', os.path.basename(pasta), 'esticao', est, 's/quadro %.2f' % spq, flush=True)
