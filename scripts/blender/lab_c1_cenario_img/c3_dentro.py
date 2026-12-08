# C3 / passo B — ANIMACAO DO T1 DENTRO DA FOTO, agora com o Foto3D (07) + profundidade por IA (09). EXPERIMENT 2026-12-06.
# Mesmo esqueleto do c2_dentro (C2 v2, pausado), trocando as camadas do extrusor pela Foto3D com IA: frente com corte suave +
# camada de fundo reconstruida. Abre um .blend do ANIM1 (T1), esconde tunel/terreno/poeira; animacao, luzes e audio intactos.
# blender -b <lab_t1_anim1_*.blend> --python c3_dentro.py -- <iter> <tag> <foto> <q1,q2,q3>
#   env: C3_LENS (mult. da lente, 0.55), C3_FOLLOW (0.75), C3_ALVO (mediana do centro da foto = C3_ALVO x distancia ao nucleo, 1.8),
#        C3_EXCL (luzes que nao tocam a foto, T1_Contraluz), C3_SAVE (.blend COPIA; o original nunca e sobrescrito)
import bpy, sys, os, importlib.util, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P


def _mod(fn):
    sp = importlib.util.spec_from_file_location('m' + fn[:2], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, G, F08, F09 = _mod('01_fonte_teste.py'), _mod('07_foto3d_gn.py'), _mod('08_profundidade_pistas.py'), _mod('09_profundidade_ia.py')
E = os.environ.get
D = dict(hide_col=('T1_Tunel', 'T1_Terreno'), hide_obj=('T1_Poeira',), lens=float(E('C3_LENS', 0.8)), fol=float(E('C3_FOLLOW', 0.9)), fol_frente=float(E('C3_FOLLOW_FRENTE', 0.3)),   # iter12: 0,75 borrava a parede perto no drop; 1,0 = sem paralaxe
         centro=E('C3_CENTRO', '1') == '1', fundo_frac=0.03, centro_v=0.5, centro_max=8.0, centro_zona=(0.25, 0.80, 0.15, 0.85),   # iter11: o fundo da foto no eixo do nucleo. iter15: busca so na zona central (linhas de baixo p/ cima, colunas) e giro <= 8 graus (rochas: o ceu no canto girava 17 e mostrava a borda)
         # lente: x0,55 (iter09/10) dava 22 mm no repouso e 16 mm no drop -> bordas e elemento esticados (feedback 2026-12-06)
         alvo=float(E('C3_ALVO', 1.8)), over=0.85, perto_min_rel=0.25, longe_rel=4.0, pct=50, spp=24,   # over sobre a lente MAIS ABERTA do clipe (iter15; antes 0,82 e 0,72 sobre a de repouso, sem sobra no drop)
         rochas_esc=float(E('C3_ROCHAS', 0.7)),   # portal de rochas reduzido para nao extrapolar a cena
         clarao={'T1_Nucleo_Luz': ('energy', 2.0, 0.25), 'T1_Nucleo_Coracao': ('["heat"]', 3.0, 0.25)},   # joelho: acima de k x repouso so 25% passa (drop lavava a foto)
         mat=dict(emit=0.55, diffuse=0.8, bump=0.0), suave=(1.06, 1.2), suav=0, relevo=0.0, fundo_rec=0.97, zoom_fiel=0.12, zoom_ini=0.92, nevoa=float(E('C3_NEVOA', 0.2)))
a = sys.argv[sys.argv.index('--') + 1:]; it, tag, foto, qs = int(a[0]), a[1], a[2], [int(q) for q in a[3].split(',')]
sc = bpy.context.scene; cam = sc.camera
if E('C3_PORTAL', 'anel') == 'anel':   # iter12: o portal octogonal pesava a cena -> anel de energia fino (10), mesmo sinal
    _, rep = _mod('10_anel_energia.py').aplica(sc); D['hide_col'] += ('T1_Fraturas',); print('C3D', rep, flush=True)
elif E('C3_PORTAL') == 'rochas' and D['rochas_esc'] != 1.0:   # iter14: portal de rochas do T1, reduzido em torno do proprio centro
    fr = list(bpy.data.collections['T1_Fraturas'].all_objects); sc.frame_set(sc.frame_start)
    c0 = sum((o.matrix_world.translation for o in fr), Vector()) / len(fr)
    emp = bpy.data.objects.new('C3_Rochas_escala', None); sc.collection.objects.link(emp); emp.location = c0
    for o in fr: o.parent = emp; o.matrix_parent_inverse = Matrix.Translation(-c0)
    emp.scale = (D['rochas_esc'],) * 3; print('C3D portal de rochas x%.2f' % D['rochas_esc'], flush=True)
for n in D['hide_col']:
    c = bpy.data.collections.get(n)
    if c: c.hide_render = c.hide_viewport = True
for n in D['hide_obj']:
    o = bpy.data.objects.get(n)
    if o: o.hide_render = o.hide_viewport = True


for _n in (sc.world.node_tree.nodes if sc.world and sc.world.node_tree else []):   # a nevoa do tunel virava veu leitoso sobre a foto (estudo 12-07)
    if _n.type == 'PRINCIPLED_VOLUME':
        _n.inputs['Density'].default_value *= D['nevoa']; print('C3D nevoa %.4f' % _n.inputs['Density'].default_value, flush=True)


def _fcurves(idb):
    ad = getattr(idb, 'animation_data', None); act = ad.action if ad else None
    if not act: return []
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])): return list(act.fcurves)
    out = []   # Blender 5.x: acoes em camadas
    for ly in getattr(act, 'layers', []):
        for st in ly.strips:
            for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
    return out


for fc in [fc for fc in _fcurves(cam.data) if fc.data_path == 'lens']:   # lente ANIMADA: escala as chaves
    for kp in fc.keyframe_points: kp.co[1] *= D['lens']; kp.handle_left[1] *= D['lens']; kp.handle_right[1] *= D['lens']
cam.data.lens *= D['lens']
for on, (dp, k, passa) in D['clarao'].items():   # clarao do drop: joelho suave sobre as chaves ja assadas (so nesta copia)
    ob = bpy.data.objects.get(on)
    if not ob: continue
    for fc in [fc for fc in _fcurves(ob.data if ob.type == 'LIGHT' else ob) if fc.data_path == dp]:
        rep = float(np.median([fc.evaluate(f) for f in range(sc.frame_start, sc.frame_start + 100)])); lim = k * max(rep, 1e-6)
        for kp in fc.keyframe_points:
            for p in (kp.co, kp.handle_left, kp.handle_right):
                if p[1] > lim: p[1] = lim + (p[1] - lim) * passa
        print('C3D clarao %s %s: repouso %.0f, joelho %.0f' % (on, dp, rep, lim), flush=True)
nuc =bpy.data.objects.get('T1_Nucleo'); sc.frame_set(sc.frame_start)
dn = (nuc.matrix_world.translation - cam.matrix_world.translation).length
src = bpy.data.objects.new('C3_cam_foto', cam.data.copy()); sc.collection.objects.link(src); src.matrix_world = cam.matrix_world.copy()
lmin = min([cam.data.lens] + [fc.evaluate(f) for fc in _fcurves(cam.data) if fc.data_path == 'lens' for f in range(sc.frame_start, sc.frame_end + 1)])   # iter15: sobra pela lente MAIS ABERTA do clipe
src.data.animation_data_clear(); src.data.lens = lmin * D['over']; src.data.sensor_fit = 'HORIZONTAL'
# profundidade por IA (09) + estruturas finas suaves; escala: a mediana do centro da foto fica a alvo x distancia ao nucleo
rgb = F08.F05.load_small(foto, F08.X['work_w']).astype(np.float32); d = F09.ia_disparity(rgb); d, _ = F09.afina(d)
sys.path.insert(0, os.path.join(HERE, '..', 'lab_c5_cubo_capa')); import c5_planos   # retas retas (12-07)
from scipy import ndimage as _nd
_ds = _nd.gaussian_filter(d, 6.0).copy(); _h, _w = d.shape; _z0, _z1, _x0, _x1 = D['centro_zona']; _zn = np.zeros_like(_ds, bool)
_zn[int(_h * (1 - _z1)):int(_h * (1 - _z0)), int(_w * _x0):int(_w * _x1)] = True; _ds[~_zn] = np.inf
_ys, _xs = np.nonzero(_ds <= np.percentile(_ds[_zn], 100 * D['fundo_frac']))
d, _usados = c5_planos.caixa(d, (_xs.mean() + 0.5) / _w, (_ys.mean() + 0.5) / _h); print('C3D caixa', _usados, flush=True)
_, rel, _ = F08.depth_cues(foto); far = dn * D['alvo'] * D['longe_rel']
if D['centro']:   # gira a camera da foto para o ponto mais FUNDO da foto (fim do corredor/estrada) cair no eixo do nucleo
    import math
    from scipy import ndimage as ndi
    ds = ndi.gaussian_filter(d, 6.0); hh, wd = d.shape; z0, z1, x0, x1 = D['centro_zona']; ds = ds.copy(); zona = np.zeros_like(ds, bool)
    zona[int(hh * (1 - z1)):int(hh * (1 - z0)), int(wd * x0):int(wd * x1)] = True; ds[~zona] = np.inf   # linha 0 = BAIXO: corta o alto (ceu) e as bordas
    ys, xs = np.nonzero(ds <= np.percentile(ds[zona], 100 * D['fundo_frac']))
    u, v = (xs.mean() + 0.5) / wd, (ys.mean() + 0.5) / hh   # linha 0 = BAIXO -> v cresce para cima
    lim = math.radians(D['centro_max']); sw = src.data.sensor_width
    th = max(-lim, min(lim, math.atan((u - 0.5) * sw / src.data.lens)))
    al = max(-lim, min(lim, D['centro_v'] * math.atan((v - 0.5) * sw * hh / wd / src.data.lens)))
    src.matrix_world = src.matrix_world @ Matrix.Rotation(-al, 4, 'X') @ Matrix.Rotation(th, 4, 'Y')
    print('C3D centro: fundo da foto em u %.2f v %.2f -> giro %.1f / %.1f graus' % (u, v, math.degrees(th), math.degrees(al)), flush=True)
near = F09.calibra_perto(d, dn * D['alvo'], dn * D['perto_min_rel'], far)
os.makedirs(P.LAB, exist_ok=True); pre = P.LAB + '/c3d_%s' % tag
F01.save_gray(d, pre + '_prof.exr', True); F01.save_gray(rel, pre + '_relevo.exr', True)
df = F09.fundo(d); F01.save_gray(df * D['fundo_rec'], pre + '_fundo.exr', True)
cor = F09.fundo_cor(rgb, d, df); ci = bpy.data.images.new('c3cor', cor.shape[1], cor.shape[0]); px = np.ones(cor.shape[:2] + (4,), np.float32); px[..., :3] = cor
ci.pixels.foreach_set(px.ravel()); ci.filepath_raw = pre + '_fundo_cor.png'; ci.file_format = 'PNG'; ci.save(); bpy.data.images.remove(ci)
lens, sensor = src.data.lens, src.data.sensor_width
fb = G.add_foto3d(sc, src.matrix_world.copy(), pre + '_fundo_cor.png', pre + '_fundo.exr', near, far, lens, sensor, res=P.GRID_COLS // 2,
                  name='C3_FOTO_fundo', detail_path=pre + '_relevo.exr', mat=D['mat'], **{'Suavizar': D['suav']})
ff = G.add_foto3d(sc, src.matrix_world.copy(), foto, pre + '_prof.exr', near, far, lens, sensor, res=P.GRID_COLS,
                  name='C3_FOTO_frente', detail_path=pre + '_relevo.exr', mat=dict(D['mat'], suave=D['suave']), **{'Suavizar': D['suav'], 'Relevo': D['relevo']})
fotos = [fb, ff]
if sc.world and sc.world.node_tree:
    try: sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0   # a luz ambiente vem da foto (emissao)
    except Exception: pass
emp = bpy.data.objects.new('C3_FOTO_seguidor', None); sc.collection.objects.link(emp)
for o in fotos: o.parent = emp
sc.frame_set(sc.frame_start); C0 = cam.matrix_world.copy(); l0, q0, _ = C0.decompose(); C0i = C0.inverted(); emp.rotation_mode = 'QUATERNION'
fw = (q0 @ Vector((0, 0, -1))).normalized()   # iter17: o avanco (dolly) da camera ENTRA na foto (segue pouco); lateral/vertical/giro seguem fol


def _segue(fol, frente, giro):
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f); lf, qf, _ = cam.matrix_world.decompose(); dl = lf - l0; ax = fw * dl.dot(fw)
        emp.matrix_world = Matrix.LocRotScale(l0 + ax * frente + (dl - ax) * fol, q0.slerp(qf, giro), None) @ C0i
        emp.keyframe_insert('location', frame=f); emp.keyframe_insert('rotation_quaternion', frame=f)


if D['fol'] > 0:   # a foto acompanha fol do movimento da camera (paralaxe real porem contida)
    _segue(D['fol'], D['fol_frente'], D['fol'])
    import types, c5_receita   # porta (12-07): a foto nunca deforma; a mesma do C5
    _nf = sc.frame_end - sc.frame_start
    if not c5_receita.porta(types.SimpleNamespace(CENA={}), sc, ff, (sc.frame_start + int(_nf * 0.66), sc.frame_end)):
        _segue(1.0, 1.0, 0.85)
        _lc = [fc for fc in _fcurves(cam.data) if fc.data_path == 'lens']
        _base = [_lc[0].evaluate(f) if _lc else cam.data.lens for f in range(sc.frame_start, sc.frame_end + 1)]
        for i, l in enumerate(_base):   # zoom lento: o avanco volta sem deformar
            u = i / max(_nf, 1); u = u * u * (3 - 2 * u)
            cam.data.lens = l * (D['zoom_ini'] + D['zoom_fiel'] * u); cam.data.keyframe_insert('lens', frame=sc.frame_start + i)
for ln in [s for s in E('C3_EXCL', 'T1_Contraluz').split(',') if s]:   # so o nucleo ilumina o relevo da foto
    lo = bpy.data.objects.get(ln)
    if not lo: continue
    rc = bpy.data.collections.new('C3_excl_' + ln); lo.light_linking.receiver_collection = rc
    for o in fotos: rc.objects.link(o)
    for co in rc.collection_objects: co.light_linking.link_state = 'EXCLUDE'
print('C3D foto: dist nucleo %.1f m, perto %.2f, longe %.1f' % (dn, near, far), flush=True)
sc.render.resolution_percentage = D['pct']; sc.cycles.samples = D['spp']; sc.render.image_settings.file_format = 'PNG'
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
tiles = []
for q in qs:
    sc.frame_set(q); f = P.LAB + '/c3d_%s_q%04d.png' % (tag, q); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(f); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); tiles.append(px.reshape(h, w, 4)); bpy.data.images.remove(img)
h, w = tiles[0].shape[:2]; g = 6; nc = min(3, len(tiles)); nl = (len(tiles) + nc - 1) // nc   # grade de 3 colunas (quadros = decisao, sem video)
out = np.zeros((nl * h + (nl - 1) * g, nc * w + (nc - 1) * g, 4), np.float32); out[..., 3] = 1
for i, t in enumerate(tiles):
    y = (nl - 1 - i // nc) * (h + g); x = (i % nc) * (w + g); out[y:y + h, x:x + w] = t   # linha 0 = BAIXO -> 1o quadro no topo
o = bpy.data.images.new('c3d', out.shape[1], out.shape[0]); o.pixels.foreach_set(out.ravel()); o.filepath_raw = P.ITER + '/c3_iter%02d_dentro_%s.png' % (it, tag); o.file_format = 'PNG'; o.save()
print('C3D FIM', o.filepath_raw, flush=True)
if E('C3_SAVE'):
    import c5_texto, c5_params; c5_texto.para_abrir(sc, c5_params)
if E('C3_SAVE'): sc.frame_set(qs[len(qs) // 2]); bpy.ops.wm.save_as_mainfile(filepath=E('C3_SAVE'), copy=True); print('C3D SALVO', E('C3_SAVE'), flush=True)
