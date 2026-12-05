# T1 / 01 — Tunel de aneis poligonais (instancias de 2 pecas-base com bevel moderado + LED interno)
# Anel A: octogono pesado; anel B: hexagono leve. Cada anel = empty (onda do kick escala o anel) + segmentos (mesma malha
# por tipo = instancias). Material: metal PBR com desgaste procedural de borda (no Bevel do Cycles) + faixa LED interna
# (slot 1) cuja intensidade vem da propriedade de objeto 'glow' (keyframeada em 07_reacoes).
import bpy, bmesh, math
from mathutils import Vector
import t1_lib as L


def mat_metal(name, TH, base, wear, metallic=0.85, rough=0.38):
    m = L.new_mat(name); nb = L.NB(m)
    tc = nb.n('ShaderNodeTexCoord')
    bev = nb.n('ShaderNodeBevel', Radius=0.025); bev.samples = 4
    geo = nb.n('ShaderNodeNewGeometry')
    dot = nb.n('ShaderNodeVectorMath', _operation='DOT_PRODUCT'); nb.link(bev.outputs['Normal'], dot.inputs[0]); nb.link(geo.outputs['Normal'], dot.inputs[1])
    edge = L.math(nb, 'SUBTRACT', 1.0, dot.outputs['Value'])
    edge = L.math(nb, 'MULTIPLY', edge, 18.0, clamp=True)
    nz = nb.n('ShaderNodeTexNoise', Scale=9.0, Detail=6.0, Roughness=0.6); nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    wear_m = L.math(nb, 'MULTIPLY', edge, L.math(nb, 'GREATER_THAN', nz.outputs['Fac'], 0.47))
    grime = nb.n('ShaderNodeTexNoise', Scale=2.2, Detail=3.0); nb.link(tc.outputs['Object'], grime.inputs['Vector'])
    base_c = L.mix_rgb(nb, grime.outputs['Fac'], L.rgba(base), tuple(c * 0.55 for c in base), 'MIX')
    col = L.mix_rgb(nb, wear_m, base_c, L.rgba(wear))
    rn = nb.n('ShaderNodeTexNoise', Scale=14.0, Detail=4.0); nb.link(tc.outputs['Object'], rn.inputs['Vector'])
    rough_v = L.math(nb, 'ADD', L.math(nb, 'MULTIPLY', rn.outputs['Fac'], 0.35), rough - 0.12)
    rough_v = L.math(nb, 'SUBTRACT', rough_v, L.math(nb, 'MULTIPLY', wear_m, 0.15))
    bump = nb.n('ShaderNodeBump', Strength=0.12, Distance=0.02)
    fine = nb.n('ShaderNodeTexNoise', Scale=60.0, Detail=8.0); nb.link(tc.outputs['Object'], fine.inputs['Vector'])
    nb.link(fine.outputs['Fac'], bump.inputs['Height']); nb.link(bev.outputs['Normal'], bump.inputs['Normal'])
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Metallic=metallic)
    nb.link(col, bsdf.inputs['Base Color']); nb.link(rough_v, bsdf.inputs['Roughness']); nb.link(bump.outputs['Normal'], bsdf.inputs['Normal'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def mat_led(name, color, prop='glow'):
    m = L.new_mat(name); nb = L.NB(m)
    g = L.attr(nb, prop)
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Roughness=0.25, Metallic=0.0)
    bsdf.inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1)
    bsdf.inputs['Emission Color'].default_value = L.rgba(color)
    nb.link(g, bsdf.inputs['Emission Strength'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def segment_mesh(name, sides, apothem, thick, depth, bevel, led_inset, led_width, gap):
    """Trapezio extrudado: x = tangente, y = eixo do tunel, z = radial (para fora). Origem no centro do segmento."""
    t = math.tan(math.pi / sides) * (1.0 - gap)
    wi, wo = apothem * t, (apothem + thick) * t          # meias larguras interna/externa
    hz, hy = thick / 2, depth / 2
    bm = bmesh.new()
    pts = [(-wi, -hz), (wi, -hz), (wo, hz), (-wo, hz)]
    vs = [bm.verts.new((x, y, z)) for y in (-hy, hy) for (x, z) in pts]
    F = lambda *ii: bm.faces.new([vs[i] for i in ii])
    faces = [F(3, 2, 1, 0), F(4, 5, 6, 7), F(0, 1, 5, 4), F(1, 2, 6, 5), F(2, 3, 7, 6), F(3, 0, 4, 7)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    inner = max((f for f in bm.faces if f.normal.z < -0.99), key=lambda f: f.calc_area())
    r1 = bmesh.ops.inset_region(bm, faces=[inner], thickness=led_inset, depth=0.0)
    r2 = bmesh.ops.inset_region(bm, faces=[inner], thickness=led_width, depth=0.0)
    for f in r2['faces']:
        f.material_index = 1
    for v in inner.verts:                                  # painel central levemente rebaixado (le como sulco)
        v.co.z += 0.012
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    return me


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    col = L.coll('T1_Tunel')
    m_metal = mat_metal('T1_Metal_Anel', TH, TH['metal'], TH['metal_wear'])
    m_led = mat_led('T1_LED_Interno', TH['led'])
    meshes = {}
    for k in ('A', 'B'):
        R = P['ring' + k]
        me = segment_mesh('T1_Seg' + k, R['sides'], R['apothem'], R['thick'], R['depth'], R['bevel'], R['led_inset'], R['led_width'], P['seg_gap'])
        me.materials.append(m_metal); me.materials.append(m_led)
        meshes[k] = me
    rings = []
    pat = P['ring_pattern']
    for i in range(P['ring_count']):
        k = pat[i % len(pat)]; R = P['ring' + k]
        y = P['ring_y0'] + i * P['ring_step']
        emp = L.add_obj('T1_Anel_%02d' % i, None, col); emp.location = (0, y, 0); emp.empty_display_size = 0.5
        segs = []
        for s in range(R['sides']):
            th = -90.0 + s * 360.0 / R['sides']            # transferidor mundial: 0 = +X, 90 = topo
            if math.sin(math.radians(th)) < P['skip_below']:
                continue
            o = L.add_obj('T1_Anel_%02d_Seg%d' % (i, s), meshes[k], col)
            r = R['apothem'] + R['thick'] / 2
            o.location = (r * math.cos(math.radians(th)), 0, r * math.sin(math.radians(th)))
            o.rotation_euler = (0, math.radians(90 - th), 0)
            o.parent = emp
            o['glow'] = P['led_base']
            o['angle'] = th
            segs.append(o)
        rings.append(dict(empty=emp, y=y, kind=k, segs=segs, R=R))
    ctx['rings'] = rings
    ctx['mat_metal_fn'] = mat_metal
    return '%d aneis (%s), %d segmentos' % (len(rings), pat, sum(len(r['segs']) for r in rings))
