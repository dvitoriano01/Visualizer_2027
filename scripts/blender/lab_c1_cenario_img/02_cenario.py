# C1 / 02 — CENARIO A PARTIR DE IMAGEM (a parte do produto): imagem + disparidade (branco = perto) -> malha 3D.
# Diferente do "plano + Displace" (que empurra em linha reta e entorta a perspectiva), cada vertice vai para o seu
# lugar AO LONGO DO RAIO da camera da foto (des-projecao): de frente a imagem fica identica, e ao mover a camera a
# paralaxe e geometricamente correta. Faces em bordas de objeto (salto de profundidade) sao cortadas e um cartao de
# fundo preenche o buraco. Tudo procedural: trocar a imagem = mesmo script.
import bpy, numpy as np
from mathutils import Vector
import c1_params as P


def load_gray(path):
    img = bpy.data.images.load(path, check_existing=False); W, H = img.size
    a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(H, W, 4)[..., 0]


def disp_to_z(d, near=P.NEAR, far=P.FAR):
    return 1.0 / (np.clip(d, 0, 1) * (1.0 / near - 1.0 / far) + 1.0 / far)


def image_material(img_path, name='C1_img'):
    img = bpy.data.images.load(img_path, check_existing=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'EXTEND'; tx.interpolation = 'Cubic'
    em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m, img.size


def build_mesh(sc, cam, img_path, disp_path, col_name='C1_REC', fill=None, back_card=True):
    fill = fill or P.FILL
    col = bpy.data.collections.new(col_name); sc.collection.children.link(col)
    mat, (W, H) = image_material(img_path)
    D = load_gray(disp_path)
    if D.shape != (H, W):   # mapa em outra resolucao: amostra pelo vizinho mais proximo
        ry = (np.arange(H) * D.shape[0] / H).astype(int); rx = (np.arange(W) * D.shape[1] / W).astype(int); D = D[ry][:, rx]
    s = max(P.GRID_STEP, W // P.GRID_COLS); cols = np.unique(np.r_[np.arange(0, W, s), W - 1]); rows = np.unique(np.r_[np.arange(0, H, s), H - 1])
    Z = disp_to_z(D[np.ix_(rows, cols)])
    sh = P.SENSOR_MM * H / W; lens = cam.data.lens
    X = (((cols + 0.5) / W - 0.5) * P.SENSOR_MM / lens)[None, :] * Z; Y = (((rows + 0.5) / H - 0.5) * sh / lens)[:, None] * Z
    Mw = cam.matrix_world; R = np.array(Mw.to_3x3()); t = np.array(Mw.translation)
    Pc = np.stack([X, Y, -Z], -1).reshape(-1, 3); Pw = Pc @ R.T + t
    nr, nc = len(rows), len(cols); idx = np.arange(nr * nc).reshape(nr, nc)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    zq = np.stack([Z[:-1, :-1], Z[:-1, 1:], Z[1:, 1:], Z[1:, :-1]], -1).reshape(-1, 4); edge = (zq.max(-1) / zq.min(-1)) > (P.EDGE_CUT if fill == 'cortar' else P.EDGE_RATIO)
    F = np.stack([a, b, c, d], -1).reshape(-1, 4)
    keep = ~edge if fill == 'cortar' else np.ones(len(F), bool)
    uv = np.stack([((cols + 0.5) / W)[None, :].repeat(nr, 0), ((rows + 0.5) / H)[:, None].repeat(nc, 1)], -1).reshape(-1, 2)
    UVl = uv[F]                                   # (faces, 4 cantos, 2)
    if fill == 'esticar_fundo':                 # face de borda: os 4 cantos leem a cor do canto MAIS DISTANTE (fundo esticado, sem fantasma do objeto)
        far = zq.argmax(-1); UVl[edge] = UVl[edge, far[edge]][:, None, :]
    F, UVl = F[keep], UVl[keep]; keep = keep.reshape(nr - 1, nc - 1)
    me = bpy.data.meshes.new('C1_cenario'); me.from_pydata(Pw.tolist(), [], F.tolist()); me.update()
    me.uv_layers.new(name='UV').data.foreach_set('uv', UVl.reshape(-1).astype(np.float32)); me.materials.append(mat)
    o = bpy.data.objects.new('C1_cenario', me); col.objects.link(o)
    if not back_card: return col, dict(verts=len(Pw), faces=int(keep.sum()), cut=int((~keep).sum()), z_max=float(Z.max()))
    # cartao de fundo: imagem projetada da camera da foto num plano atras do ponto mais distante
    zb = float(Z.max()) * P.BACK_MULT; hx = 0.5 * P.SENSOR_MM / lens * zb * P.BACK_OVERSCAN; hy = 0.5 * sh / lens * zb * P.BACK_OVERSCAN
    cpts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    bv = [tuple(Mw @ Vector((x, y, -zb))) for x, y in cpts]
    bm = bpy.data.meshes.new('C1_fundo'); bm.from_pydata(bv, [], [(0, 1, 2, 3)]); bm.update()
    buv = [(0.5 + x / (2 * hx / P.BACK_OVERSCAN), 0.5 + y / (2 * hy / P.BACK_OVERSCAN)) for x, y in cpts]
    bm.uv_layers.new(name='UV').data.foreach_set('uv', np.array(buv, np.float32).ravel()); bm.materials.append(mat)
    ob = bpy.data.objects.new('C1_fundo', bm); col.objects.link(ob)
    return col, dict(verts=len(Pw), faces=int(keep.sum()), cut=int((~keep).sum()), z_max=float(Z.max()))
