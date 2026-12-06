# C3 — teste da PROFUNDIDADE POR PISTAS (08, sem IA) + RELEVO passa-alta + LUZ de um elemento nosso, em varias fotos.
# blender -b --factory-startup --python build_c3_pistas.py -- <iter> <pasta_fotos> <todas|nome1,nome2> [salvar_blend_da_1a]
# Linha por foto: [foto | profundidade (branco = perto) | relevo | pose dolly | pose truck]. Paginas de 7 linhas.
import bpy, sys, os, importlib.util, numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3].replace('0', 'm'), os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, F03, G, F08 = _mod('01_fonte_teste.py'), _mod('03_camera.py'), _mod('07_foto3d_gn.py'), _mod('08_profundidade_pistas.py')
IA = os.environ.get('C3_FONTE') == 'ia'   # ia: profundidade do Depth Anything V2 Small (09); linha = foto | prof pistas | prof IA | truck pistas | truck IA
F09 = _mod('09_profundidade_ia.py') if IA else None
V2 = IA and os.environ.get('C3_V2') == '1'   # iter07: perto/longe por razao, corte de bordas + camada de fundo, elemento no volume
PFX = 'c3j' if V2 else ('c3i' if IA else 'c3p')
T = dict(pct=40, spp=24, poses=('dolly_in_1.5m', 'truck_0.8m'), rows_page=7, gap=6,
         suav=2, relevo=0.02, mat=dict(emit=0.55, diffuse=0.8, bump=0.6),
         luz_pos=(0.0, -0.8, -13.0), luz_w=900.0, luz_cor=(1.0, 0.45, 0.15), luz_raio=0.25,
         corte=1.15, suave=(1.06, 1.2), fundo_rec=0.97, luz_frac=0.55, alvo_centro=12.0, perto_min=2.0)   # V2: razao z_longe/z_perto entre vizinhos que corta; fundo um pouco atras; elemento a 55% da distancia do centro


def rgb_png(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[..., :3]


def fit(a, h, w):
    ys = (np.arange(h) * a.shape[0] / h).astype(int); xs = (np.arange(w) * a.shape[1] / w).astype(int); r = a[ys][:, xs]
    return np.repeat(r[..., None], 3, -1) if r.ndim == 2 else r


def save_rgb(path, arr):
    o = bpy.data.images.new('m', arr.shape[1], arr.shape[0]); px = np.ones(arr.shape[:2] + (4,), np.float32); px[..., :3] = arr
    o.pixels.foreach_set(px.ravel()); o.filepath_raw = path; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)


a = sys.argv[sys.argv.index('--') + 1:]; it, pasta, sel = int(a[0]), a[1], a[2]; salvar = a[3] if len(a) > 3 else None
fotos = sorted(f for f in os.listdir(pasta) if f.lower().endswith(('.jpg', '.jpeg', '.png')))
if sel != 'todas': fotos = [f for f in fotos if any(s in f for s in sel.split(','))]
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.cycles.samples = T['spp']; sc.cycles.use_denoising = True; sc.view_settings.view_transform = P.VT_REC; sc.view_settings.look = 'None'
sc.render.resolution_percentage = T['pct']; sc.render.image_settings.file_format = 'PNG'
if sc.world and sc.world.node_tree: sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0   # luz = foto (emissao) + o nosso elemento
os.makedirs(P.LAB, exist_ok=True); rows = []; G.build_group()
for k, foto in enumerate(fotos):
    tag = foto.split('-')[1] if '-' in foto else foto[:10]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new('C3_cam_fonte'); cd.lens = P.FOCAL_MM; cd.sensor_width = P.SENSOR_MM; cd.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new('C3_cam_fonte', cd); sc.collection.objects.link(cam); cam.matrix_world = Matrix.Identity(4)
    im = bpy.data.images.load(os.path.join(pasta, foto), check_existing=True); W, H = im.size; ww, wh = P.WORK_W, int(round(P.WORK_W * H / W / 2)) * 2
    sc.render.resolution_x, sc.render.resolution_y = ww, wh
    d, rel, info = F08.depth_cues(os.path.join(pasta, foto)); d_pistas = d
    if IA: d = F09.ia_disparity(F08.F05.load_small(os.path.join(pasta, foto), F08.X['work_w']).astype(np.float32)); info = dict(fonte='IA DA-V2 Small')
    dp, rp = P.LAB + '/%s_%s_prof.exr' % (PFX, tag), P.LAB + '/%s_%s_relevo.exr' % (PFX, tag); F01.save_gray(d, dp, True); F01.save_gray(rel, rp, True)
    ex = {'Suavizar': T['suav'], 'Relevo': T['relevo']}; near = P.NEAR; mat_frente = T['mat']
    if V2:   # PERTO calibrado por foto + FRENTE cortada nos saltos + FUNDO (lado longe, cor reconstruida) aparecendo no corte
        d, wfin = F09.afina(d); F01.save_gray(d, dp, True); info['fino_%'] = round(100 * float((wfin > 0.5).mean()), 1)
        near = F09.calibra_perto(d, T['alvo_centro'], T['perto_min'], P.FAR); info['perto'] = round(near, 2)
        mk = P.LAB + '/%s_%s_mascara.exr' % (PFX, tag); F01.save_gray(F09.mascara_borda(d, near, P.FAR), mk, True)
        mki = bpy.data.images.load(mk, check_existing=False); mki.colorspace_settings.name = 'Non-Color'
        df = F09.fundo(d); mat_frente = dict(T['mat'], suave=mki if os.environ.get('C3_MASC') == '1' else T['suave']); dbp = P.LAB + '/%s_%s_fundo.exr' % (PFX, tag); F01.save_gray(df * T['fundo_rec'], dbp, True)   # padrao: corte suave pela malha (iter94); a mascara de imagem (C3_MASC=1) piorou as arvores (iter95)
        cor = F09.fundo_cor(F08.F05.load_small(os.path.join(pasta, foto), d.shape[1]).astype(np.float32), d, df); cbp = P.LAB + '/%s_%s_fundo_cor.png' % (PFX, tag)
        save_rgb(cbp, cor)
        G.add_foto3d(sc, cam.matrix_world.copy(), cbp, dbp, near, P.FAR, P.FOCAL_MM, P.SENSOR_MM, res=P.GRID_COLS // 2,
                     name='Foto3D_fundo_' + tag, detail_path=rp, mat=T['mat'], **{'Suavizar': T['suav']})
    G.add_foto3d(sc, cam.matrix_world.copy(), os.path.join(pasta, foto), dp, near, P.FAR, P.FOCAL_MM, P.SENSOR_MM, res=P.GRID_COLS,
                 name='Foto3D_' + tag, detail_path=rp, mat=mat_frente, **ex)
    lpos, lw, lr = T['luz_pos'], T['luz_w'], T['luz_raio']
    if V2:   # elemento DENTRO do volume: a uma fracao da distancia mediana do centro da foto, potencia ~ distancia^2
        hh, wd = d.shape; cen = d[int(hh * 0.3):int(hh * 0.7), int(wd * 0.3):int(wd * 0.7)]
        ze = max(near * 1.2, T['luz_frac'] * float(F09.z_de(np.median(cen), near, P.FAR))); s = ze / abs(T['luz_pos'][2])
        lpos, lw, lr = (0.0, -0.1 * ze, -ze), T['luz_w'] * s * s, T['luz_raio'] * s; info['elemento_z'] = round(ze, 1)
    ld = bpy.data.lights.new('C3_elemento_luz', 'POINT'); ld.energy = lw; ld.color = T['luz_cor']; ld.shadow_soft_size = lr
    lo = bpy.data.objects.new('C3_elemento_luz', ld); sc.collection.objects.link(lo); lo.location = lpos
    bpy.ops.mesh.primitive_uv_sphere_add(radius=lr, location=lpos); el = bpy.context.object; el.name = 'C3_elemento'
    me = bpy.data.materials.new('C3_elemento_mat'); me.use_nodes = True; bs = me.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value = T['luz_cor'] + (1,); bs.inputs['Emission Strength'].default_value = 15.0; el.data.materials.append(me)
    el.visible_shadow = False
    cams = dict(F03.make_pose_cameras(sc, cam)); tiles = []
    for pn in T['poses']:
        sc.camera = cams[pn]; f = P.LAB + '/%s_%s_%s.png' % (PFX, tag, pn); sc.render.filepath = f; bpy.ops.render.render(write_still=True); tiles.append(rgb_png(f))
    th, tw = tiles[0].shape[:2]; src = fit(F08.F05.load_small(os.path.join(pasta, foto), tw), th, tw)
    row = [src, fit(d, th, tw), fit(rel, th, tw)] + tiles; g = T['gap']
    if IA:
        tp = P.LAB + '/c3p_%s_truck_0.8m.png' % tag; antes = rgb_png(tp) if os.path.exists(tp) else np.zeros_like(tiles[-1])
        row = [src, fit(d_pistas, th, tw), fit(d, th, tw), fit(antes, th, tw), tiles[-1]]
    if V2:   # foto | prof IA calibrada | truck iter06 | truck novo | dolly novo
        tp = P.LAB + '/c3i_%s_truck_0.8m.png' % tag; antes = rgb_png(tp) if os.path.exists(tp) else np.zeros_like(tiles[-1])
        row = [src, fit(d, th, tw), fit(antes, th, tw), tiles[-1], tiles[0]]
    R = np.full((th, len(row) * tw + (len(row) - 1) * g, 3), 0.1, np.float32)
    for j, x in enumerate(row): R[:, j * (tw + g):j * (tw + g) + tw] = x
    rows.append(R); print('C3P', k + 1, '/', len(fotos), tag, info, flush=True)
    if salvar and k == 0: sc.camera = cam; bpy.ops.wm.save_as_mainfile(filepath=salvar, copy=True); print('C3P SALVO', salvar, flush=True)
for p in range(0, len(rows), T['rows_page']):
    pg = rows[p:p + T['rows_page']]; g = T['gap']; Wm = max(r.shape[1] for r in pg); Hm = sum(r.shape[0] for r in pg) + g * (len(pg) - 1)
    out = np.full((Hm, Wm, 3), 0.1, np.float32); y = Hm
    for r in pg:   # Image.pixels: linha 0 = BAIXO -> a 1a foto fica no topo
        y -= r.shape[0]; out[y:y + r.shape[0], :r.shape[1]] = r; y -= g
    fn = P.ITER + '/c3_iter%02d_%s_p%d.png' % (it, 'ia2' if V2 else ('ia' if IA else 'pistas'), p // T['rows_page'] + 1); save_rgb(fn, out); print('C3P PAGINA', fn, flush=True)
