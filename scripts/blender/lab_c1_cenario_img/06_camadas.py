# C2 / 06 — monta a FOTO EM CAMADAS (extrusor 05) numa cena existente, na escala e na camera dela, e troca o material da
# foto por EMISSAO + DIFUSO: a foto continua com a sua propria luz, mas a luz dos elementos 3D (nucleo) cai sobre o relevo.
import bpy, os, importlib.util, numpy as np
import c1_params as P
HERE = os.path.dirname(os.path.abspath(__file__))


def _mod(fn):
    sp = importlib.util.spec_from_file_location(fn[:-3], os.path.join(HERE, fn)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F01, F02, F05 = _mod('01_fonte_teste.py'), _mod('02_cenario.py'), _mod('05_extrusor.py')


def lit_material(m, emit=0.65, diffuse=0.8, rough=0.85):
    """Emissao (cor da foto) + Principled difuso (mesma cor) somados: recebe a luz do nucleo sem perder a foto."""
    nt = m.node_tree; tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in [n for n in nt.nodes if n not in (tx, out)]: nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = emit
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = rough
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    mul.inputs[7].default_value = (diffuse, diffuse, diffuse, 1)   # B da mistura RGBA
    ad = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(tx.outputs['Color'], mul.inputs[6]); nt.links.new(mul.outputs[2], bs.inputs['Base Color'])
    nt.links.new(em.outputs['Emission'], ad.inputs[0]); nt.links.new(bs.outputs['BSDF'], ad.inputs[1]); nt.links.new(ad.outputs['Shader'], out.inputs['Surface'])


def build_photo_layers(sc, cam, foto, scale, tag, emit=0.65, diffuse=0.8):
    """Foto em 2 camadas na camera 'cam' (matriz atual), em metros = unidades da foto * scale. Devolve ([colecoes], info)."""
    d, db, rb, info = F05.layers(foto); os.makedirs(P.LAB, exist_ok=True)
    dp, dbp, tbp = P.LAB + '/c2d_%s.exr' % tag, P.LAB + '/c2d_%s_fundo.exr' % tag, P.LAB + '/c2d_%s_fundo.png' % tag
    F01.save_gray(d, dp, True); F01.save_gray(db, dbp, True)
    ti = bpy.data.images.new('tb', rb.shape[1], rb.shape[0]); px = np.ones(rb.shape[:2] + (4,), np.float32); px[..., :3] = rb
    ti.pixels.foreach_set(px.ravel()); ti.filepath_raw = tbp; ti.file_format = 'PNG'; ti.save(); bpy.data.images.remove(ti)
    F02.disp_to_z.__defaults__ = (info['near'] * scale, info['far'] * scale); P.SENSOR_MM = cam.data.sensor_width
    before = set(bpy.data.materials)
    cf, mf = F02.build_mesh(sc, cam, foto, dp, col_name='C2_FOTO_frente', fill='cortar', back_card=False)
    cb, _ = F02.build_mesh(sc, cam, tbp, dbp, col_name='C2_FOTO_fundo', fill='esticar_fundo')
    for m in set(bpy.data.materials) - before: lit_material(m, emit, diffuse)
    info.update(malha=mf, scale=round(scale, 3)); return [cf, cb], info
