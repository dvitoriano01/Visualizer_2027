# T1 / 02 — Terreno procedural deslocado (canal plano sob o tunel, morros fora) + onda do BAIXO por Geometry Nodes
# Relevo gerado por script (mathutils.noise, semente fixa). A ondulacao e um modificador GN (T1_OndaGrave) com entradas
# Amp/Fase/Lift keyframeadas em 07_reacoes: z += Amp*sin(K*d - Fase)*exp(-d/30) + Lift*exp(-d/25), d = distancia ao nucleo.
import bpy, bmesh, math
from mathutils import Vector, noise
import t1_lib as L


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def mat_rock(TH):
    m = L.new_mat('T1_Rocha_Terreno'); nb = L.NB(m)
    tc = nb.n('ShaderNodeTexCoord')
    n1 = nb.n('ShaderNodeTexNoise', Scale=0.35, Detail=8.0, Roughness=0.62); nb.link(tc.outputs['Object'], n1.inputs['Vector'])
    vor = nb.n('ShaderNodeTexVoronoi', Scale=1.4); vor.feature = 'DISTANCE_TO_EDGE'; nb.link(tc.outputs['Object'], vor.inputs['Vector'])
    crack = L.math(nb, 'LESS_THAN', vor.outputs['Distance'], 0.012)
    col = L.mix_rgb(nb, n1.outputs['Fac'], L.rgba(TH['rock']), L.rgba(TH['rock_var']))
    col = L.mix_rgb(nb, crack, col, (0.004, 0.004, 0.005))
    rough = L.math(nb, 'ADD', L.math(nb, 'MULTIPLY', n1.outputs['Fac'], 0.3), 0.55)
    fine = nb.n('ShaderNodeTexNoise', Scale=18.0, Detail=10.0, Roughness=0.7); nb.link(tc.outputs['Object'], fine.inputs['Vector'])
    h = L.math(nb, 'ADD', fine.outputs['Fac'], L.math(nb, 'MULTIPLY', crack, -0.6))
    bump = nb.n('ShaderNodeBump', Strength=0.45, Distance=0.05); nb.link(h, bump.inputs['Height'])
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Metallic=0.0)
    nb.link(col, bsdf.inputs['Base Color']); nb.link(rough, bsdf.inputs['Roughness']); nb.link(bump.outputs['Normal'], bsdf.inputs['Normal'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def wave_group(center):
    ng = bpy.data.node_groups.new('T1_OndaGrave', 'GeometryNodeTree')
    it = ng.interface
    it.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    socks = {}
    for nm, dv in (('Amp', 0.0), ('Fase', 0.0), ('Lift', 0.0), ('K', 0.55)):
        s = it.new_socket(nm, in_out='INPUT', socket_type='NodeSocketFloat'); s.default_value = dv; socks[nm] = s
    it.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    pos = N.new('GeometryNodeInputPosition')
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = center
    Lk.new(pos.outputs[0], sub.inputs[0])
    mul = N.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = (1, 1, 0)
    Lk.new(sub.outputs[0], mul.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; Lk.new(mul.outputs[0], ln.inputs[0])
    d = ln.outputs['Value']
    def M(op, a, b):
        m = N.new('ShaderNodeMath'); m.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: Lk.new(v, m.inputs[i])
        return m.outputs[0]
    arg = M('SUBTRACT', M('MULTIPLY', d, gi.outputs['K']), gi.outputs['Fase'])
    wave = M('MULTIPLY', M('MULTIPLY', M('SINE', arg, None), gi.outputs['Amp']), M('EXPONENT', M('DIVIDE', d, -30.0), None))
    lift = M('MULTIPLY', gi.outputs['Lift'], M('EXPONENT', M('DIVIDE', d, -25.0), None))
    z = M('ADD', wave, lift)
    cx = N.new('ShaderNodeCombineXYZ'); Lk.new(z, cx.inputs['Z'])
    sp = N.new('GeometryNodeSetPosition'); Lk.new(gi.outputs['Geometry'], sp.inputs['Geometry']); Lk.new(cx.outputs[0], sp.inputs['Offset'])
    Lk.new(sp.outputs[0], go.inputs[0])
    return ng, {k: s.identifier for k, s in socks.items()}


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    col = L.coll('T1_Terreno')
    sx, sy = P['terrain_size']; rx, ry = P['terrain_res']
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=rx, y_segments=ry, size=0.5)
    ext = max(abs(v.co.x) for v in bm.verts) * 2.0                  # normaliza a grade para [-0.5, 0.5]
    for v in bm.verts: v.co.x /= ext; v.co.y /= ext
    seed = Vector((P['terrain_seed'] * 13.1, P['terrain_seed'] * 7.3, 0))
    ych = P['core_y']; end_y = P['ring_y0'] + P['ring_step'] * (P['ring_count'] - 1)
    for v in bm.verts:
        x = v.co.x * sx; y = v.co.y * sy + ych                     # grade centrada no nucleo em Y
        p = Vector((x, y, 0)) * 0.06 + seed
        m = smoothstep(P['terrain_channel'], P['terrain_channel'] + 9.0, abs(x))
        m = max(m, smoothstep(end_y + 6, end_y + 26, y))            # morros de fundo depois do fim do tunel
        ridge = noise.ridged_multi_fractal(p, 0.9, 2.1, 5, 1.0, 2.0)
        hills = P['terrain_hill'] * m * (0.35 + 0.45 * ridge)
        fine = P['terrain_rough'] * noise.fractal(Vector((x, y, 0)) * 0.7 + seed, 0.6, 2.2, 5)
        rocks = 0.25 * max(0.0, noise.noise(Vector((x, y, 3.0)) * 0.45 + seed)) ** 2
        v.co = Vector((x, y, P['floor_z'] + hills + fine + rocks - 0.08))
    me = bpy.data.meshes.new('T1_Terreno'); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    me.materials.append(mat_rock(TH))
    ob = L.add_obj('T1_Terreno', me, col)
    ng, ids = wave_group((0.0, P['core_y'], 0.0))
    mod = ob.modifiers.new('T1_Onda', 'NODES'); mod.node_group = ng
    getattr(mod.properties.inputs, ids['K']).value = P['terr_k']      # Blender 5.2: entradas do GN em modifier.properties.inputs
    ctx['terrain'] = ob; ctx['terrain_ids'] = ids
    return 'terreno %dx%d verts' % (rx + 1, ry + 1)
