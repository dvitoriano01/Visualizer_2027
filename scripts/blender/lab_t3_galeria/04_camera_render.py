# 04 - Camera por formato, motor, view transform e os estados gravados como keyframes no AUDIO_BANDS.
import bpy, math
import t3_params as C
from t3_lib import bands


def build():
    sc = bpy.context.scene
    F = C.FORMATOS[C.P['formato']]
    cam = bpy.data.cameras.new('cam')
    cam.lens, cam.shift_y, cam.sensor_width = F['lente'], F['shift_y'], 36.0
    o = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = F['cam'], (math.radians(90), 0, 0)
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = F['res']

    w = bpy.data.worlds.new('mundo')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    sc.world = w

    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = C.P['exposicao']

    if C.P['engine'] == 'CYCLES':
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = C.P['amostras']
        sc.cycles.use_denoising = True
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for tipo in ('OPTIX', 'CUDA', 'HIP'):
            try:
                prefs.compute_device_type = tipo
            except TypeError:
                continue
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == tipo
            sc.cycles.device = 'GPU'
            break
    else:
        sc.render.engine = 'BLENDER_EEVEE'
        e = sc.eevee
        e.taa_render_samples = C.P['amostras']
        e.use_raytracing = True
        e.ray_tracing_options.resolution_scale = '1'
        e.volumetric_start, e.volumetric_end = 1.0, 70.0
        e.volumetric_tile_size = '4'
        e.volumetric_samples = 128
        e.use_volumetric_shadows = False
        pr = bpy.data.lightprobes.new('reflexo_piso', 'PLANE')     # reflexo plano do piso
        po = bpy.data.objects.new('reflexo_piso', pr)
        sc.collection.objects.link(po)
        po.location, po.scale = (0, 24, 0.006), (6, 30, 1)

    B = C.P.get('bloom')
    if B:
        nt = bpy.data.node_groups.new('composicao', 'CompositorNodeTree')
        sc.compositing_node_group = nt
        nt.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = nt.nodes.new('CompositorNodeRLayers')
        gl = nt.nodes.new('CompositorNodeGlare')
        out = nt.nodes.new('NodeGroupOutput')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value = B['limiar']
        gl.inputs['Strength'].default_value = B['forca']
        gl.inputs['Size'].default_value = B['tamanho']
        nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
        nt.links.new(gl.outputs['Image'], out.inputs['Image'])

    e = bands()
    for i, (_, v) in enumerate(C.ESTADOS, 1):
        for c in C.CANAIS:
            e[c] = float(v[c])
            e.keyframe_insert('["%s"]' % c, frame=i)
    sc.frame_start, sc.frame_end = 1, len(C.ESTADOS)
