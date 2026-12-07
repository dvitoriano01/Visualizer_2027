# Mede quanto as RETAS da foto entortam na cena 3D: acha segmentos retos na foto, leva cada ponto para a malha (raio da
# camera da foto) e projeta na camera do render nos quadros pedidos. Desvio em pixels de um quadro 1080x1920.
# blender -b <cena.blend> --python estudo_retas.py -- <foto> [quadros=1,160,240] [diag=<png>]
import bpy, sys, json, numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/lab/site')   # scipy local
from mathutils import Vector
from scipy import ndimage as ndi
a = sys.argv[sys.argv.index('--') + 1:]
foto = a[0]; kv = dict(x.split('=', 1) for x in a[1:] if '=' in x)
QS = [int(x) for x in kv.get('quadros', '1,160,240').split(',')]
sc = bpy.context.scene

im = bpy.data.images.load(foto, check_existing=False); w0, h0 = im.size
px = np.empty(w0 * h0 * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
g = px.reshape(h0, w0, 4)[::-1, :, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
H = 960; W = int(round(w0 * H / h0))
g = ndi.zoom(ndi.gaussian_filter(g, h0 / H * 0.5), (H / h0, W / w0), order=1)


def segmentos(g, minimo=90, quantos=60):
    gx, gy = ndi.sobel(g, 1), ndi.sobel(g, 0)
    mag = np.hypot(gx, gy)
    ys, xs = np.nonzero(mag > np.percentile(mag, 91))
    ang = np.arctan2(gy[ys, xs], gx[ys, xs])
    n = np.stack([np.cos(ang), np.sin(ang)], 1)
    yy, xx = ys.astype(float), xs.astype(float)
    m0 = mag[ys, xs]
    viz = [ndi.map_coordinates(mag, [yy + s * n[:, 1], xx + s * n[:, 0]], order=1) for s in (-1.2, 1.2)]
    fino = (m0 >= viz[0]) & (m0 >= viz[1])
    ys, xs, ang = ys[fino], xs[fino], ang[fino] % np.pi
    nt, passo_r = 180, 2.0
    diag = int(np.hypot(*g.shape)) + 2
    acc = np.zeros((nt, int(2 * diag / passo_r) + 1), np.int32)
    base = (ang / np.pi * nt).astype(int)
    for d in (-1, 0, 1):
        t = (base + d) % nt
        th = t * np.pi / nt
        r = ((xs * np.cos(th) + ys * np.sin(th) + diag) / passo_r).astype(int)
        np.add.at(acc, (t, r), 1)
    livre = np.ones(len(xs), bool)
    out = []
    ordem = np.argsort(acc.ravel())[::-1][:1500]
    for idx in ordem:
        t, r = np.unravel_index(idx, acc.shape)
        if acc[t, r] < minimo * 0.6 or len(out) >= quantos:
            break
        th = t * np.pi / nt
        rho = (r + 0.5) * passo_r - diag
        perto = livre & (np.abs(xs * np.cos(th) + ys * np.sin(th) - rho) < 1.8) & \
            (np.abs((ang - th + np.pi / 2) % np.pi - np.pi / 2) < np.radians(6))
        if perto.sum() < minimo * 0.6:
            continue
        ao = -xs[perto] * np.sin(th) + ys[perto] * np.cos(th)
        o = np.argsort(ao); ao = ao[o]
        ii = np.nonzero(perto)[0][o]
        for bloco in np.split(np.arange(len(ao)), np.nonzero(np.diff(ao) > 4)[0] + 1):
            if len(bloco) > 1 and ao[bloco[-1]] - ao[bloco[0]] >= minimo and len(bloco) > 0.6 * (ao[bloco[-1]] - ao[bloco[0]]):
                k = ii[bloco]
                x0, y0 = xs[k].mean(), ys[k].mean()
                d = np.array([-np.sin(th), np.cos(th)])
                s0, s1 = ao[bloco[0]], ao[bloco[-1]]
                c = (s0 + s1) / 2
                s = np.linspace(s0, s1, 25) - c
                m = ((ao[bloco[0]] + ao[bloco[-1]]) / 2) - ao[bloco].mean()
                pts = np.stack([x0 + d[0] * (s + m), y0 + d[1] * (s + m)], 1)
                out.append((s1 - s0, pts))
                livre[k] = False
    out.sort(key=lambda z: -z[0])
    return [p for _, p in out[:quantos]]


segs = segmentos(g)
frente = [o for o in sc.objects if o.type == 'MESH' and 'frente' in o.name and ('_Foto_' in o.name or '_FOTO_' in o.name)][0]
md = [m for m in frente.modifiers if m.type == 'NODES'][0]
ent = {i.name: i.default_value for i in md.node_group.interface.items_tree
       if getattr(i, 'in_out', '') == 'INPUT' and hasattr(i, 'default_value')}
lente, sensor, asp = ent['Lente'], ent['Sensor'], h0 / w0
dg = bpy.context.evaluated_depsgraph_get()
sc.frame_set(1)
ev = frente.evaluated_get(dg)
linhas = []
for p in segs:
    hits = []
    for x, y in p:
        u, v = x / (W - 1), y / (H - 1)
        d = Vector(((u - 0.5) * sensor / lente, (0.5 - v) * sensor * asp / lente, -1.0)).normalized()
        ok, loc, _, _ = ev.ray_cast(Vector((0, 0, 0)), d)
        if ok:
            hits.append(np.array(loc))
    if len(hits) >= 20:
        linhas.append(np.array(hits))

res = {}
cam = sc.camera
for q in QS:
    sc.frame_set(q)
    M = np.array(cam.matrix_world.inverted() @ frente.matrix_world)
    s = cam.data.lens / cam.data.sensor_width * max(1080, 1920)
    rms, mx = [], []
    for L in linhas:
        v = L @ M[:3, :3].T + M[:3, 3]
        t = np.stack([v[:, 0] / -v[:, 2] * s + 540, 960 - v[:, 1] / -v[:, 2] * s], 1)
        if ((t[:, 0] < 0) | (t[:, 0] > 1080) | (t[:, 1] < 0) | (t[:, 1] > 1920)).mean() > 0.5:
            continue
        c = t - t.mean(0)
        _, _, vt = np.linalg.svd(c, full_matrices=False)
        e = c @ vt[1]
        rms.append(float(np.sqrt((e ** 2).mean()))); mx.append(float(np.abs(e).max()))
    res[q] = dict(retas=len(rms), desvio_med_px=round(float(np.median(rms)), 2), pior_p90_px=round(float(np.percentile(mx, 90)), 1),
                  tortas_pct=round(float((np.array(mx) > 6).mean() * 100), 1))
print('RETAS', json.dumps(res), flush=True)
