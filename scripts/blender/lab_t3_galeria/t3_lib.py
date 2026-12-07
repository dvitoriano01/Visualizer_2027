# Utilitarios do T3: malhas hard-surface, materiais, AUDIO_BANDS e drivers.
import bpy, bmesh
from mathutils import Vector
import t3_params as C


def colecao(nome):
    c = bpy.data.collections.get(nome)
    if not c:
        c = bpy.data.collections.new(nome)
        bpy.context.scene.collection.children.link(c)
    return c


def obj(nome, mesh, col, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
    o = bpy.data.objects.new(nome, mesh)
    colecao(col).objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        m = o.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 2, 'ANGLE'
    return o


def malha(nome, verts, faces, mat=None):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    if mat:
        me.materials.append(mat)
    return me


def caixa(nome, dim, mat=None):
    x, y, z = (d / 2 for d in dim)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return malha(nome, v, f, mat)


def prisma(nome, pts, prof, mat=None):
    """Extruda um poligono do plano XZ ao longo de Y (centrado em y=0)."""
    n = len(pts)
    v = [(x, -prof / 2, z) for x, z in pts] + [(x, prof / 2, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = malha(nome, v, f, mat)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return me


def barra(nome, a, b, esp, col, mat):
    """Barra de secao quadrada entre os pontos a e b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = obj(nome, caixa(nome, (esp, esp, d.length), mat), col, loc=(a + b) / 2)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o


def pbr(nome, cor, metal=0.0, rug=0.5):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rug
    return m


def bands():
    e = bpy.data.objects.get('AUDIO_BANDS')
    if not e:
        e = bpy.data.objects.new('AUDIO_BANDS', None)
        bpy.context.scene.collection.objects.link(e)
        for c in C.CANAIS:
            e[c] = 0.0
            e.id_properties_ui(c).update(min=0.0, max=1.5, soft_min=0.0, soft_max=1.0)
    return e


def driver(alvo, caminho, grupo, ganho, piso=0.0):
    """alvo.caminho = piso + ganho * GRUPOS[grupo], lendo os canais do AUDIO_BANDS."""
    expr = C.GRUPOS[grupo]
    d = alvo.driver_add(caminho).driver
    for c in C.CANAIS:
        if c in expr:
            v = d.variables.new()
            v.name, v.type = c, 'SINGLE_PROP'
            v.targets[0].id = bands()
            v.targets[0].data_path = '["%s"]' % c
    d.expression = '%r + %r*(%s)' % (float(piso), float(ganho), expr)


def emissor(nome, cor, grupo, ganho, base=(0.02, 0.02, 0.022), piso=0.0):
    m = pbr(nome, base, 0.0, 0.35)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*cor, 1)
    driver(b.inputs['Emission Strength'], 'default_value', grupo, ganho, piso)
    return m


def area(nome, col, loc, alvo, tam, cor, grupo, watts, sombra=False):
    l = bpy.data.lights.new(nome, 'AREA')
    l.shape, l.size, l.size_y = 'RECTANGLE', tam[0], tam[1]
    l.color = cor
    l.use_shadow = sombra
    o = bpy.data.objects.new(nome, l)
    colecao(col).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    driver(l, 'energy', grupo, watts)
    return o
