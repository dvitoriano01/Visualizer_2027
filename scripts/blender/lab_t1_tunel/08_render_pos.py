# T1 / 08 — Render cinematografico e pos (Cycles GPU OptiX, denoiser, motion blur, DOF na camera, Khronos PBR Neutral)
# Compositor (API Blender 5.x: scene.compositing_node_group): Glare Type=Bloom -> Lens Distortion (aberracao cromatica
# leve) -> vinheta (mascara eliptica borrada multiplicando). Audio: tira de som no VSE alinhada ao trecho (fonte so leitura).
import bpy
import t1_lib as L


def setup_cycles(sc, P, samples):
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    dev = 'CPU'
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            for d in pr.devices: d.use = (d.type == t)
            if any(d.type == t for d in pr.devices): dev = t; break
        except Exception:
            pass
    cy = sc.cycles
    cy.device = 'GPU' if dev != 'CPU' else 'CPU'
    cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    cy.use_denoising = True
    try: cy.denoiser = 'OPTIX' if dev == 'OPTIX' else 'OPENIMAGEDENOISE'
    except Exception: pass
    try: cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception: pass
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 2; cy.volume_bounces = 1
    cy.sample_clamp_indirect = 6.0; cy.blur_glossy = 1.0
    for k, v in (('volume_step_rate', 2.0), ('volume_max_steps', 256), ('volume_biased', True)):
        try: setattr(cy, k, v)
        except Exception: pass
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = P['motion_blur_shutter']
    sc.render.use_persistent_data = True
    return dev


def setup_comp(sc, P):
    ng = bpy.data.node_groups.new('T1_Pos', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, Lk = ng.nodes, ng.links
    rl = N.new('CompositorNodeRLayers'); out = N.new('NodeGroupOutput')
    gl = N.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Bloom'
    B = P['bloom']
    for k, v in (('Threshold', B['threshold']), ('Strength', B['strength']), ('Size', B['size']), ('Smoothness', B['smooth'])):
        try: gl.inputs[k].default_value = v
        except Exception as e: print('glare', k, e)
    ld = N.new('CompositorNodeLensdist')
    ld.inputs['Distortion'].default_value = P['distortion']; ld.inputs['Dispersion'].default_value = P['aberration']
    try: ld.inputs['Fit'].default_value = True
    except Exception: pass
    el = N.new('CompositorNodeEllipseMask')
    el.inputs['Size'].default_value = (1.05, 0.95)
    bl = N.new('CompositorNodeBlur'); bl.inputs['Size'].default_value = (220, 220)
    try: bl.inputs['Type'].default_value = 'Gaussian'
    except Exception: pass
    # vinheta: fator = 1 - vignette*(1 - mascara_borrada)
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'; m1.inputs[1].default_value = P['vignette']; m1.inputs[2].default_value = 1 - P['vignette']
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    fac = [s for s in mx.inputs if s.name == 'Factor' and s.type == 'VALUE'][0]; fac.default_value = 1.0
    A = [s for s in mx.inputs if s.name == 'A' and s.type == 'RGBA'][0]; Bc = [s for s in mx.inputs if s.name == 'B' and s.type == 'RGBA'][0]
    Lk.new(rl.outputs['Image'], gl.inputs['Image']); Lk.new(gl.outputs['Image'], ld.inputs['Image'])
    Lk.new(el.outputs['Mask'], bl.inputs['Image']); Lk.new(bl.outputs['Image'], m1.inputs[0])
    Lk.new(ld.outputs['Image'], A); Lk.new(m1.outputs[0], Bc)
    Lk.new([s for s in mx.outputs if s.type == 'RGBA'][0], out.inputs[0])
    sc.compositing_node_group = ng
    return 'pos OK (glare=%s)' % gl.inputs['Type'].default_value


def add_audio(sc, wav, t0, fps):
    se = sc.sequence_editor or sc.sequence_editor_create()
    coll = se.strips if hasattr(se, 'strips') else se.sequences
    for s in list(coll):
        if s.type == 'SOUND': coll.remove(s)
    off = int(round(t0 * fps))
    st = coll.new_sound('Musica', wav, 1, 1 - off)
    st.frame_offset_start = off
    st.frame_final_end = sc.frame_end + 1
    sc.sync_mode = 'AUDIO_SYNC'
    return st


def build(ctx):
    P, S = ctx['P'], ctx['S']
    sc = bpy.context.scene
    sc.render.fps = S.fps; sc.frame_start = 1; sc.frame_end = S.nf
    sc.render.resolution_x, sc.render.resolution_y = P['res_final']
    sc.render.resolution_percentage = P['res_preview_pct']
    dev = setup_cycles(sc, P, P['samples_preview'])
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.look = 'None'; sc.view_settings.exposure = P['exposure']
    comp = setup_comp(sc, P)
    st = add_audio(sc, ctx['audio'], S.t0, S.fps)
    return 'Cycles %s, %d amostras, %s, audio %s a partir de %.2f s' % (dev, P['samples_preview'], comp, st.name, S.t0)
