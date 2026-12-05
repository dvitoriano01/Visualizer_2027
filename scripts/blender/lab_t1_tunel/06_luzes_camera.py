# T1 / 06 — Camera de cinema, contraluz fria, mundo com nevoa volumetrica leve e poeira (Geometry Nodes)
# Camera: lente 40 mm (sensor 36 mm), profundidade de campo focada no nucleo. A pose por quadro (planos, cortes,
# empurrao no tempo 1, micro-tremor do kick) e keyframeada em 07_reacoes. A luz principal continua vindo do nucleo:
# a contraluz no fim do tunel e fraca (so recorta silhuetas).
import bpy, math, random
from mathutils import Vector
import t1_lib as L


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    sc = bpy.context.scene
    col = L.coll('T1_Camera_Luzes')
    cd = bpy.data.cameras.new('T1_Camera'); cd.lens = P['lens']; cd.sensor_width = P['sensor']; cd.clip_end = 400; cd.clip_start = 0.05
    cd.dof.use_dof = True; cd.dof.focus_object = ctx['core']; cd.dof.aperture_fstop = P['fstop']; cd.dof.aperture_blades = 7
    cam = L.add_obj('T1_Camera', cd, col); sc.camera = cam
    cam.location = P['shots'][0]['loc']
    # contraluz fria (area) atras do nucleo, apontando para a camera
    end_y = P['ring_y0'] + P['ring_step'] * (P['ring_count'] - 1)
    ad = bpy.data.lights.new('T1_Contraluz', 'AREA'); ad.shape = 'DISK'; ad.size = 9.0; ad.color = TH['rim']; ad.energy = P['rim_power']
    rim = L.add_obj('T1_Contraluz', ad, col); rim.location = (0, end_y + 10, 2.5); rim.rotation_euler = (math.radians(-90 + 8), 0, 0)   # emite para -Y (camera), levemente para baixo
    # mundo: fundo escuro + nevoa volumetrica (Principled Volume no mundo: camera dentro dela sem truques)
    w = bpy.data.worlds.new('T1_Mundo'); sc.world = w
    nb = L.NB(w)
    bg = nb.n('ShaderNodeBackground', Strength=1.0); bg.inputs['Color'].default_value = L.rgba(TH['world'])
    vol = nb.n('ShaderNodeVolumePrincipled', Density=P['fog_density'], Anisotropy=P['fog_aniso'])
    vol.inputs['Color'].default_value = L.rgba(TH['fog'])
    out = nb.n('ShaderNodeOutputWorld'); nb.link(bg.outputs[0], out.inputs['Surface']); nb.link(vol.outputs[0], out.inputs['Volume'])
    # poeira: pontos aleatorios (semente fixa) + GN: deriva por ruido no tempo + instancias minusculas
    rnd = random.Random(5)
    me = bpy.data.meshes.new('T1_Poeira')
    pts = [(rnd.uniform(-3.4, 3.4), rnd.uniform(1.5, P['core_y'] + 4), rnd.uniform(-2.6, 3.6)) for _ in range(P['dust_count'])]
    me.from_pydata(pts, [], [])
    dust = L.add_obj('T1_Poeira', me, col)
    ng = bpy.data.node_groups.new('T1_PoeiraGN', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    tm = N.new('GeometryNodeInputSceneTime'); pos = N.new('GeometryNodeInputPosition')
    tv = N.new('ShaderNodeCombineXYZ'); Lk.new(tm.outputs['Seconds'], tv.inputs['X']); Lk.new(tm.outputs['Seconds'], tv.inputs['Z'])
    sc4 = N.new('ShaderNodeVectorMath'); sc4.operation = 'SCALE'; sc4.inputs['Scale'].default_value = 0.08; Lk.new(tv.outputs[0], sc4.inputs[0])
    add = N.new('ShaderNodeVectorMath'); add.operation = 'ADD'; Lk.new(pos.outputs[0], add.inputs[0]); Lk.new(sc4.outputs[0], add.inputs[1])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; Lk.new(add.outputs[0], nz.inputs['Vector'])
    ce = N.new('ShaderNodeVectorMath'); ce.operation = 'SUBTRACT'; ce.inputs[1].default_value = (0.5, 0.5, 0.5); Lk.new(nz.outputs['Color'], ce.inputs[0])
    am = N.new('ShaderNodeVectorMath'); am.operation = 'SCALE'; am.inputs['Scale'].default_value = 1.6; Lk.new(ce.outputs[0], am.inputs[0])
    sp = N.new('GeometryNodeSetPosition'); Lk.new(gi.outputs[0], sp.inputs['Geometry']); Lk.new(am.outputs[0], sp.inputs['Offset'])
    ico = N.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = P['dust_r']; ico.inputs['Subdivisions'].default_value = 1
    iop = N.new('GeometryNodeInstanceOnPoints'); Lk.new(sp.outputs[0], iop.inputs['Points']); Lk.new(ico.outputs['Mesh'], iop.inputs['Instance'])
    sm = N.new('GeometryNodeSetMaterial'); Lk.new(iop.outputs[0], sm.inputs['Geometry'])
    m = L.new_mat('T1_Poeira'); nbm = L.NB(m)
    b = nbm.n('ShaderNodeBsdfPrincipled', Roughness=0.6); b.inputs['Base Color'].default_value = L.rgba(TH['dust'])
    b.inputs['Emission Color'].default_value = L.rgba(TH['core']); b.inputs['Emission Strength'].default_value = 0.6
    o2 = nbm.n('ShaderNodeOutputMaterial'); nbm.link(b.outputs[0], o2.inputs['Surface'])
    sm.inputs['Material'].default_value = m
    Lk.new(sm.outputs[0], go.inputs[0])
    mod = dust.modifiers.new('T1_Poeira', 'NODES'); mod.node_group = ng
    ctx.update(cam=cam, cam_data=cd, rim=rim, dust=dust)
    return 'camera %.0f mm f/%.1f, nevoa %.3f, poeira %d' % (P['lens'], P['fstop'], P['fog_density'], P['dust_count'])
