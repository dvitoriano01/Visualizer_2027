# T1 / 03 — NUCLEO central emissivo (a luz principal da cena nasce aqui)
# Coracao (icosfera emissiva, nao bloqueia as luzes) + gaiola geodesica + moldura octaedrica (hard-surface, metal escuro)
# + 2 luzes pontuais no centro: T1_Nucleo_Luz (kick/drop) e T1_Nucleo_LuzGrave (baixo). A gaiola recorta a luz na nevoa.
# Propriedades de objeto keyframeadas em 07_reacoes: heart['heat'] (intensidade), heart['note'] (cor pela nota do baixo).
import bpy, bmesh, math
from mathutils import Vector
import t1_lib as L


def mat_heart(TH):
    m = L.new_mat('T1_Nucleo_Coracao'); nb = L.NB(m)
    heat = L.attr(nb, 'heat'); note = L.attr(nb, 'note')
    col = L.mix_rgb(nb, note, L.rgba(TH['core']), L.rgba(TH['core_alt']))
    lw = nb.n('ShaderNodeLayerWeight', Blend=0.35)                 # centro mais quente (quase branco), borda saturada
    hot = L.mix_rgb(nb, lw.outputs['Facing'], (1.0, 0.85, 0.6), col)
    em = nb.n('ShaderNodeEmission'); nb.link(hot, em.inputs['Color']); nb.link(heat, em.inputs['Strength'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(em.outputs[0], out.inputs['Surface'])
    return m


def wire_mesh(name, bm, thick):
    bmesh.ops.wireframe(bm, faces=list(bm.faces), thickness=thick, offset=0.0, use_replace=True, use_boundary=True, use_even_offset=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    col = L.coll('T1_Nucleo')
    core = L.add_obj('T1_Nucleo', None, col); core.location = (0, P['core_y'], P['core_z']); core.empty_display_size = 1.5
    # coracao
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=P['core_heart_r'])
    me = bpy.data.meshes.new('T1_Nucleo_Coracao'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat_heart(TH))
    heart = L.add_obj('T1_Nucleo_Coracao', me, col); heart.parent = core
    heart.visible_shadow = False                                   # as luzes no centro atravessam o coracao
    heart['heat'] = P['heart_base']; heart['note'] = 0.0
    # gaiola geodesica (icosfera 1 -> arame) e moldura octaedrica
    mfn = ctx['mat_metal_fn']
    m_cage = mfn('T1_Nucleo_Metal', TH, TH['metal'], TH['metal_wear'], metallic=0.9, rough=0.3)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=P['core_shell_r'])
    me = wire_mesh('T1_Nucleo_Gaiola', bm, P['core_shell_wire']); me.materials.append(m_cage)
    cage = L.add_obj('T1_Nucleo_Gaiola', me, col); cage.parent = core
    bm = bmesh.new(); r = P['core_shell_r'] * 1.55
    vs = [bm.verts.new(v) for v in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r))]
    for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
        bm.faces.new((vs[a], vs[b], vs[c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = wire_mesh('T1_Nucleo_Moldura', bm, P['core_shell_wire'] * 1.6); me.materials.append(m_cage)
    frame = L.add_obj('T1_Nucleo_Moldura', me, col); frame.parent = core
    # luzes no centro
    ld = bpy.data.lights.new('T1_Nucleo_Luz', 'POINT'); ld.shadow_soft_size = P['light_radius']; ld.color = TH['core']; ld.energy = P['light_base']
    lo = L.add_obj('T1_Nucleo_Luz', ld, col); lo.parent = core
    lb = bpy.data.lights.new('T1_Nucleo_LuzGrave', 'POINT'); lb.shadow_soft_size = P['light_radius'] * 2.5; lb.color = TH['core_bass']; lb.energy = P['bass_light_base']
    lbo = L.add_obj('T1_Nucleo_LuzGrave', lb, col); lbo.parent = core
    ctx.update(core=core, heart=heart, cage=cage, frame=frame, light=ld, light_bass=lb)
    return 'nucleo em y=%.1f' % P['core_y']
