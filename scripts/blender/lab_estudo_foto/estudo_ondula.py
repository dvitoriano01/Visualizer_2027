# Mede a ONDULACAO local da foto 3D: numa janela pequena, quanto a projecao foge de uma deformacao de plano (homografia).
# blender -b <cena.blend> --python estudo_ondula.py -- <quadro> <u0> <u1> <v0> <v1>   (regiao da foto; v = 0 em cima)
import bpy, sys, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
q, u0, u1, v0, v1 = int(a[0]), *map(float, a[1:5])
sc = bpy.context.scene
ob = [o for o in sc.objects if o.type == 'MESH' and 'frente' in o.name and ('_Foto_' in o.name or '_FOTO_' in o.name)][0]
md = [m for m in ob.modifiers if m.type == 'NODES'][0]
ent = {i.name: i.default_value for i in md.node_group.interface.items_tree if getattr(i, 'in_out', '') == 'INPUT' and hasattr(i, 'default_value')}
lente, sensor, asp = ent['Lente'], ent['Sensor'], ent['Aspecto']
sc.frame_set(q)
ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
M = np.array(sc.camera.matrix_world.inverted() @ ob.matrix_world)
s = sc.camera.data.lens / sc.camera.data.sensor_width * 1920
n = 120
pts = np.full((n, n, 2), np.nan)
for j, v in enumerate(np.linspace(v0, v1, n)):
    for i, u in enumerate(np.linspace(u0, u1, n)):
        d = Vector(((u - 0.5) * sensor / lente, (0.5 - v) * sensor * asp / lente, -1.0)).normalized()
        ok, p, _, _ = ev.ray_cast(Vector((0, 0, 0)), d)
        if ok:
            c = M[:3, :3] @ np.array(p) + M[:3, 3]
            pts[j, i] = (c[0] / -c[2] * s + 540, 960 - c[1] / -c[2] * s)
res = []
for j in range(0, n - 12, 6):
    for i in range(0, n - 12, 6):
        P = pts[j:j + 12, i:i + 12].reshape(-1, 2)
        if np.isnan(P).any():
            continue
        y, x = np.mgrid[0:12, 0:12].reshape(2, -1) / 11.0
        A = np.zeros((288, 8)); b = P.ravel()
        A[0::2, 0], A[0::2, 1], A[0::2, 2] = x, y, 1; A[1::2, 3], A[1::2, 4], A[1::2, 5] = x, y, 1
        A[0::2, 6], A[0::2, 7] = -x * P[:, 0], -y * P[:, 0]; A[1::2, 6], A[1::2, 7] = -x * P[:, 1], -y * P[:, 1]
        h = np.linalg.lstsq(A, b, rcond=None)[0]
        den = h[6] * x + h[7] * y + 1
        Q = np.stack([(h[0] * x + h[1] * y + h[2]) / den, (h[3] * x + h[4] * y + h[5]) / den], 1)
        res.append(np.sqrt(((P - Q) ** 2).sum(1)).max())
res = np.array(res)
print('ONDULA janelas %d | desvio mediano %.2f px | p90 %.2f px | janelas > 3 px: %.0f%%' % (len(res), np.median(res), np.percentile(res, 90), (res > 3).mean() * 100), flush=True)
