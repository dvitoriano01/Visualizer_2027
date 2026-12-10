# TPL20 - helpers da familia CORREDOR (so geometria/material novos; todo o resto vem de tpl_core).
# Tecnica (refs 2 e 3, so mecanismo): barras de LED por baia que acendem em sequencia, trilhas ortogonais que correm
# em profundidade, portal no fundo como fonte de luz. Nada daqui carrega valor de cena: tudo vem do spec/params da familia.
import bpy, bmesh
from mathutils import Vector
import tpl_core as K


def cubo(bm, c, d):
    """Caixa fechada centrada em c com dimensoes d, dentro de um bmesh (varias caixas = 1 malha)."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = (c[0] + v.co.x * d[0], c[1] + v.co.y * d[1], c[2] + v.co.z * d[2])
    return r['verts']


def para_malha(nome, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    return me


def placas(nome, bm, x0, x1, y0, y1, z, passo, jit, rnd, esp=0.35, sobe=True, junta=0.035, pjit=0.4):
    """Grade de placas com juntas e alturas levemente diferentes (quebra espelho perfeito). sobe=True: face para +Z."""
    nx, ny = int((x1 - x0) / passo), int((y1 - y0) / passo)
    for ix in range(nx):
        for iy in range(ny):
            xa, ya = x0 + ix * passo, y0 + iy * passo
            h = rnd.uniform(-jit, jit) if rnd.random() < pjit else 0.0
            zt = z + h
            zb = zt - esp if sobe else zt + esp
            cubo(bm, (xa + passo / 2, ya + passo / 2, (zt + zb) / 2), (passo - junta, passo - junta, abs(zt - zb)))


def portal_mat(nome, cor, cor2, expr, ganho=7.0):
    """Portal luminoso: degrade vertical + fenda central (horizonte de luz) + fios verticais; forca = grupo do heroi."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    cr = nt.nodes.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*cor, 1)
    el[1].position, el[1].color = 1.0, (*cor2, 1)
    # fenda de luz: perfil gaussiano em torno de z=0.5
    fz = nt.nodes.new('ShaderNodeMath'); fz.operation = 'SUBTRACT'; fz.inputs[1].default_value = 0.5
    fz2 = nt.nodes.new('ShaderNodeMath'); fz2.operation = 'POWER'; fz2.inputs[1].default_value = 2.0
    fz3 = nt.nodes.new('ShaderNodeMath'); fz3.operation = 'MULTIPLY'; fz3.inputs[1].default_value = -60.0
    fz4 = nt.nodes.new('ShaderNodeMath'); fz4.operation = 'EXPONENT'
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 14.0; ns.inputs['Detail'].default_value = 3.0
    mx = nt.nodes.new('ShaderNodeMapping'); mx.inputs['Scale'].default_value = (30.0, 1.0, 0.4)
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    L = nt.links.new
    L(tc.outputs['Generated'], sp.inputs['Vector'])
    L(sp.outputs['Z'], cr.inputs['Fac'])
    L(sp.outputs['Z'], fz.inputs[0]); L(fz.outputs[0], fz2.inputs[0]); L(fz2.outputs[0], fz3.inputs[0]); L(fz3.outputs[0], fz4.inputs[0])
    L(tc.outputs['Generated'], mx.inputs['Vector']); L(mx.outputs['Vector'], ns.inputs['Vector'])
    L(ns.outputs['Fac'], mul.inputs[0]); mul.inputs[1].default_value = 0.8
    L(mul.outputs[0], add.inputs[0]); L(fz4.outputs[0], add.inputs[1])
    add2 = nt.nodes.new('ShaderNodeMath'); add2.operation = 'ADD'; add2.inputs[1].default_value = 0.35
    L(add.outputs[0], add2.inputs[0])
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = ganho
    L(add2.outputs[0], sc.inputs[0])
    gv = nt.nodes.new('ShaderNodeMath'); gv.operation = 'MULTIPLY'     # forca final = (perfil*ganho) * driver(heroi)
    L(sc.outputs[0], gv.inputs[0])
    L(cr.outputs['Color'], em.inputs['Color'])
    L(gv.outputs[0], em.inputs['Strength'])
    L(em.outputs['Emission'], out.inputs['Surface'])
    K.driver(gv.inputs[1], 'default_value', expr, 1.0, 0.0)
    return m
