# T2 — utilidades comuns (colecoes, nos de material, bake rapido de keyframes). EXPERIMENT
# Origem: copia de scripts/blender/lab_t1_tunel/t1_lib.py (frente S, 2026-12-05); daqui em diante evolui separado.
import bpy
import numpy as np
from bpy_extras import anim_utils


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in p.children]:
        p.children.link(c)
    return c


def add_obj(name, data, col):
    o = bpy.data.objects.new(name, data); col.objects.link(o); return o


# ------------------------------------------------------------------ nos de material
class NB:
    """Construtor curto de node tree de material."""
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree; self.N = self.nt.nodes; self.L = self.nt.links
        self.N.clear(); self.x = 0

    def n(self, kind, **inputs):
        nd = self.N.new(kind); nd.location = (self.x, 0); self.x += 220
        for k, v in inputs.items():
            if k.startswith('_'):
                setattr(nd, k[1:], v)
            else:
                nd.inputs[k].default_value = v
        return nd

    def link(self, a, b):
        self.L.new(a, b)


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    return bpy.data.materials.new(name)


def attr(nb, name):
    """Atributo de OBJETO (propriedade custom keyframeada por objeto) -> Fac."""
    a = nb.n('ShaderNodeAttribute'); a.attribute_type = 'OBJECT'; a.attribute_name = name
    return a.outputs['Fac']


def math(nb, op, a, b=None, clamp=False):
    m = nb.n('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: nb.link(v, m.inputs[i])
    return m.outputs[0]


def mix_rgb(nb, fac, a, b, blend='MIX'):
    m = nb.n('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend
    pick = lambda name, typ: [s for s in m.inputs if s.name == name and s.type == typ][0]
    for sock, v in ((pick('Factor', 'VALUE'), fac), (pick('A', 'RGBA'), a), (pick('B', 'RGBA'), b)):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = (*v[:3], 1.0)
        else: nb.link(v, sock)
    return [s for s in m.outputs if s.type == 'RGBA'][0]


def rgba(c): return (c[0], c[1], c[2], 1.0)


# ------------------------------------------------------------------ bake rapido de keyframes
def bake(idb, path, values, frames, index=-1, interp='LINEAR'):
    """Grava `values` (lista/array; 1 valor por quadro em `frames`) no canal `path`[index] do ID `idb`.
    Usa keyframe_insert 1x para criar a estrutura (acoes em camadas do Blender 5) e foreach_set no resto."""
    values = np.asarray(values, dtype=np.float32); frames = np.asarray(frames, dtype=np.float32)
    idx = 0 if index < 0 else index
    if index < 0:
        idb.keyframe_insert(path, frame=float(frames[0]))
    else:
        idb.keyframe_insert(path, index=index, frame=float(frames[0]))
    ad = idb.animation_data
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    fc = cb.fcurves.find(path, index=idx)
    kp = fc.keyframe_points
    n = len(frames)
    if len(kp) < n: kp.add(n - len(kp))
    co = np.empty(2 * n, dtype=np.float32); co[0::2] = frames; co[1::2] = values
    kp.foreach_set('co', co)
    code = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    kp.foreach_set('interpolation', np.full(n, code, dtype=np.int32))
    if interp == 'BEZIER':
        for k in kp:
            k.handle_left_type = 'AUTO_CLAMPED'; k.handle_right_type = 'AUTO_CLAMPED'
    fc.update()
    return fc


def bake_vec(idb, path, arr, frames, interp='LINEAR'):
    arr = np.asarray(arr)
    for i in range(arr.shape[1]):
        bake(idb, path, arr[:, i], frames, index=i, interp=interp)
