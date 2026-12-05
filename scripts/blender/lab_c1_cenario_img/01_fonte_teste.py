# C1 / 01 — Fonte de TESTE com gabarito exato: cena 3D neutra (chao xadrez, pilares hard-surface, parede), renderiza a
# "foto" e mede a profundidade EXATA por raycast (disparidade normalizada, branco = perto, igual a saida de um modelo
# de profundidade). Serve para medir o metodo sem IA: depois a mesma camera e movida e o 3D real vira o gabarito.
import bpy, math, numpy as np
from mathutils import Vector, Matrix
import c1_params as P


def _mat(name, rgb, rough=0.45, checker=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if checker:
        ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = checker
        ck.inputs['Color1'].default_value = (*rgb, 1); ck.inputs['Color2'].default_value = (rgb[0] * 0.25, rgb[1] * 0.25, rgb[2] * 0.25, 1)
        nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*rgb, 1)
    return m


def _box(col, name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); o.data.materials.append(mat)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = 0.05; bv.segments = 2; bv.affect = 'EDGES'
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); return o


def build_gt(sc):
    col = bpy.data.collections.new('C1_GT'); sc.collection.children.link(col)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 20, 0)); g = bpy.context.object; g.name = 'GT_chao'
    g.data.materials.append(_mat('GT_chao', (0.55, 0.55, 0.6), 0.6, checker=60))
    for c in g.users_collection: c.objects.unlink(g)
    col.objects.link(g)
    _box(col, 'GT_parede', (0, 30, 6), (70, 1, 12), _mat('GT_parede', (0.05, 0.12, 0.6), 0.5, checker=14))
    pil = [((-3.0, 0.0), 3.0, (0.85, 0.08, 0.05)), ((2.6, 4.0), 5.0, (0.95, 0.45, 0.02)), ((-6.5, 10.0), 6.5, (0.02, 0.6, 0.55)),
           ((5.5, 14.0), 8.0, (0.8, 0.05, 0.6)), ((0.0, 21.0), 4.0, (0.95, 0.85, 0.05)), ((-1.2, 6.5), 1.2, (0.9, 0.9, 0.92))]
    for i, ((x, y), h, rgb) in enumerate(pil):
        _box(col, 'GT_pilar_%d' % i, (x, y, h / 2), (1.4, 1.4, h), _mat('GT_pilar_%d' % i, rgb, 0.35))
    sun = bpy.data.lights.new('GT_sol', 'SUN'); sun.energy = 3.5; so = bpy.data.objects.new('GT_sol', sun)
    so.rotation_euler = (math.radians(50), 0, math.radians(35)); col.objects.link(so)
    w = sc.world or bpy.data.worlds.new('C1_mundo'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.08, 0.03, 0.14, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    return col


def build_source_camera(sc):
    cd = bpy.data.cameras.new('C1_cam_fonte'); cd.lens = P.FOCAL_MM; cd.sensor_width = P.SENSOR_MM; cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = 0.1; cd.clip_end = 500
    c = bpy.data.objects.new('C1_cam_fonte', cd); sc.collection.objects.link(c)
    c.location = (0.0, -8.0, 2.0); c.rotation_euler = (math.radians(85), 0, 0)
    sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = P.RES; sc.render.resolution_percentage = 100
    return c


def ray_dirs(W, H, lens, sensor_w):
    """Direcoes no referencial da camera para o centro de cada pixel (linha 0 = BAIXO, como Image.pixels)."""
    sh = sensor_w * H / W
    xs = ((np.arange(W) + 0.5) / W - 0.5) * sensor_w; ys = ((np.arange(H) + 0.5) / H - 0.5) * sh
    X, Y = np.meshgrid(xs, ys)
    return X / lens, Y / lens   # ponto no plano z=-1 da camera: (X/lens, Y/lens, -1)


def measure_disparity(sc, cam):
    """Profundidade z (ao longo do eixo da camera) por raycast; devolve disparidade normalizada em [0,1] (1 = NEAR)."""
    W, H = P.RES; dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world; o = M.translation; R = M.to_3x3()
    ax, ay = ray_dirs(W, H, P.FOCAL_MM, P.SENSOR_MM); z = np.full((H, W), P.FAR)
    for r in range(H):
        for c in range(W):
            d = R @ Vector((ax[r, c], ay[r, c], -1.0)); ok, loc, *_ = sc.ray_cast(dg, o, d.normalized())
            if ok: z[r, c] = min(P.FAR, -(R.transposed() @ (loc - o)).z)
    disp = (1.0 / z - 1.0 / P.FAR) / (1.0 / P.NEAR - 1.0 / P.FAR)
    return np.clip(disp, 0, 1), z


def save_gray(arr, path, exr):
    H, W = arr.shape; img = bpy.data.images.new('tmp_gray', W, H, float_buffer=exr, is_data=True)
    px = np.ones((H, W, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = arr; img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path; img.file_format = 'OPEN_EXR' if exr else 'PNG'; img.save(); bpy.data.images.remove(img)
