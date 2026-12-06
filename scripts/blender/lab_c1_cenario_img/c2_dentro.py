# C2 v2 — ANIMACAO DENTRO DA FOTO (diretriz do usuario 2026-12-05). Abre um .blend do ANIM1 (T1), esconde tunel/terreno e
# monta a foto EM CAMADAS (06) ao redor dos elementos: o nucleo fica a 'alvo' x near DENTRO do volume da foto (camadas da
# frente passam na frente dele), a luz do nucleo ilumina o relevo. Animacao, luzes e audio do T1 intactos.
# blender -b <lab_t1_anim1_*.blend> --python c2_dentro.py -- <iter> <tag> <foto> <q1,q2,q3>
#   env: C2_ALVO (padrao 2.5), C2_LENS (multiplicador da lente, 0.75), C2_EMIT, C2_DIFF, C2_SAVE (.blend copia)
import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import importlib.util
import c1_params as P
sp = importlib.util.spec_from_file_location('c2l', os.path.join(HERE, '06_camadas.py')); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)

E = os.environ.get
D = dict(hide_col=('T1_Tunel', 'T1_Terreno'), hide_obj=('T1_Poeira',), alvo=float(E('C2_ALVO', 2.5)), lens=float(E('C2_LENS', 0.55)),
         emit=float(E('C2_EMIT', 0.65)), diff=float(E('C2_DIFF', 0.8)), pct=50, spp=24)
a = sys.argv[sys.argv.index('--') + 1:]; it, tag, foto, qs = int(a[0]), a[1], a[2], [int(q) for q in a[3].split(',')]
sc = bpy.context.scene; cam = sc.camera
for n in D['hide_col']:
    c = bpy.data.collections.get(n)
    if c: c.hide_render = c.hide_viewport = True
for n in D['hide_obj']:
    o = bpy.data.objects.get(n)
    if o: o.hide_render = o.hide_viewport = True
def _fcurves(idb):
    ad = getattr(idb, 'animation_data', None); act = ad.action if ad else None
    if not act: return []
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])): return list(act.fcurves)
    out = []   # Blender 5.x: acoes em camadas (slots)
    for ly in getattr(act, 'layers', []):
        for st in ly.strips:
            for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
    return out
lens_fc = [fc for fc in _fcurves(cam.data) if fc.data_path == 'lens']
for fc in lens_fc:   # a lente do T1 e ANIMADA: escala as chaves (senao o multiplicador some no proximo quadro)
    for kp in fc.keyframe_points: kp.co[1] *= D['lens']; kp.handle_left[1] *= D['lens']; kp.handle_right[1] *= D['lens']
cam.data.lens *= D['lens']
print('C2D lente animada:', len(lens_fc), 'curvas', flush=True)
nuc = bpy.data.objects.get('T1_Nucleo'); path = []
for f in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2, sc.frame_end):
    sc.frame_set(f); path.append((f, tuple(round(v, 2) for v in cam.matrix_world.translation), round((nuc.matrix_world.translation - cam.matrix_world.translation).length, 2)))
print('C2D camera (quadro, posicao, dist ao nucleo):', path, flush=True)
sc.frame_set(sc.frame_start); src = bpy.data.objects.new('C2_cam_foto', cam.data.copy()); sc.collection.objects.link(src); src.matrix_world = cam.matrix_world.copy()
src.data.lens = cam.data.lens * float(E('C2_OVER', 0.82))   # a foto cobre um campo MAIS LARGO que o quadro: a camera gira/anda sem mostrar a borda
dn = path[0][2]
d0, db, rb, inf0 = L.F05.layers(foto); scale = dn / (D['alvo'] * inf0['near'])   # nucleo a 'alvo' x near dentro da foto
cols, info = L.build_photo_layers(sc, src, foto, scale, tag, D['emit'], D['diff'])
if sc.world:
    try: sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0   # a luz ambiente vem da foto (emissao), nao do mundo
    except Exception: pass
fol = float(E('C2_FOLLOW', 0.75))   # a foto acompanha esta fracao do movimento da camera (paralaxe real porem contida)
if fol > 0:
    from mathutils import Matrix
    emp = bpy.data.objects.new('C2_FOTO_seguidor', None); sc.collection.objects.link(emp)
    for c in cols:
        for o in c.objects: o.parent = emp
    sc.frame_set(sc.frame_start); C0 = cam.matrix_world.copy(); l0, q0, _ = C0.decompose(); C0i = C0.inverted(); emp.rotation_mode = 'QUATERNION'
    for f in range(sc.frame_start, sc.frame_end + 1):   # camera "interpolada" (fol do caminho da camera real); a foto vai junto com ela
        sc.frame_set(f); lf, qf, _ = cam.matrix_world.decompose()
        Ci = Matrix.LocRotScale(l0.lerp(lf, fol), q0.slerp(qf, fol), None); emp.matrix_world = Ci @ C0i
        emp.keyframe_insert('location', frame=f); emp.keyframe_insert('rotation_quaternion', frame=f)
poe = float(E('C2_POEIRA', 0))   # >0: religa a poeira volumetrica do T1 com a densidade multiplicada (fachos de luz do nucleo DENTRO da foto)
po = bpy.data.objects.get('T1_Poeira')
if po and poe > 0:
    po.hide_render = po.hide_viewport = False
    for s in po.material_slots:
        if s.material and s.material.use_nodes:
            for n in s.material.node_tree.nodes:
                if 'Density' in n.inputs and not n.inputs['Density'].is_linked: n.inputs['Density'].default_value *= poe
                elif n.type == 'MATH' and n.label.lower().startswith('dens'): n.inputs[1].default_value *= poe
excl = [s for s in E('C2_EXCL', 'T1_Contraluz').split(',') if s]   # luzes do template que NAO tocam a foto (light linking): so o nucleo ilumina o relevo
for ln in excl:
    lo = bpy.data.objects.get(ln)
    if not lo: continue
    rc = bpy.data.collections.new('C2_excl_' + ln); lo.light_linking.receiver_collection = rc
    for c in cols:
        for o in c.objects: rc.objects.link(o)
    if po and poe > 0: rc.objects.link(po)   # o contraluz azul tambem nao tinge a poeira
    for co in rc.collection_objects: co.light_linking.link_state = 'EXCLUDE'
print('C2D foto', {k: v for k, v in info.items() if k != 'malha'}, flush=True)
sc.render.resolution_percentage = D['pct']; sc.cycles.samples = D['spp']; sc.render.image_settings.file_format = 'PNG'
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
tiles = []
for q in qs:
    sc.frame_set(q); f = P.LAB + '/c2d_%s_q%04d.png' % (tag, q); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(f); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); tiles.append(px.reshape(h, w, 4)); bpy.data.images.remove(img)
h, w = tiles[0].shape[:2]; g = 6; out = np.zeros((h, len(tiles) * w + (len(tiles) - 1) * g, 4), np.float32); out[..., 3] = 1
for i, t in enumerate(tiles): out[:, i * (w + g):i * (w + g) + w] = t
o = bpy.data.images.new('c2d', out.shape[1], h); o.pixels.foreach_set(out.ravel()); o.filepath_raw = P.ITER + '/c2_iter%02d_dentro_%s.png' % (it, tag); o.file_format = 'PNG'; o.save()
print('C2D FIM', o.filepath_raw, flush=True)
if E('C2_SAVE'): sc.frame_set(qs[len(qs) // 2]); bpy.ops.wm.save_as_mainfile(filepath=E('C2_SAVE'), copy=True); print('C2D SALVO', E('C2_SAVE'), flush=True)
