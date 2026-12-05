# T1 / 04 — Portal octogonal FRATURADO diante do nucleo (fratura propria por bmesh; sem addon Cell Fracture)
# Algoritmo: anel octogonal -> 8 segmentos convexos (cortes radiais) -> cada segmento recebe cortes por planos aleatorios
# (aproximacao de Voronoi: plano perto do centroide, normal aleatoria, sempre partindo a maior peca) ate frac_per_seg pecas.
# Faces de corte = slot 1 (interior com energia, propriedade de objeto 'sep'); casca = slot 0 (ceramica com desgaste).
import bpy, bmesh, math, random
from mathutils import Vector
import t1_lib as L


def mat_interior(TH):
    m = L.new_mat('T1_Fratura_Interior'); nb = L.NB(m)
    sep = L.attr(nb, 'sep')
    tc = nb.n('ShaderNodeTexCoord')
    vor = nb.n('ShaderNodeTexVoronoi', Scale=13.0); vor.feature = 'DISTANCE_TO_EDGE'; nb.link(tc.outputs['Object'], vor.inputs['Vector'])
    veins = L.math(nb, 'LESS_THAN', vor.outputs['Distance'], 0.025)
    strength = L.math(nb, 'MULTIPLY', sep, L.math(nb, 'ADD', L.math(nb, 'MULTIPLY', veins, 1.6), 0.06))
    bsdf = nb.n('ShaderNodeBsdfPrincipled', Roughness=0.8, Metallic=0.0)
    bsdf.inputs['Base Color'].default_value = (0.03, 0.025, 0.022, 1)
    bsdf.inputs['Emission Color'].default_value = L.rgba(TH['fracture_hot'])
    nb.link(strength, bsdf.inputs['Emission Strength'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def bm_from_verts_faces(vs, fs):
    bm = bmesh.new(); V = [bm.verts.new(v) for v in vs]
    for f in fs: bm.faces.new([V[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cut(bm, co, no):
    """Divide `bm` (convexo e fechado) pelo plano; devolve (lado_negativo, lado_positivo), faces novas no slot 1."""
    out = []
    for clear_outer in (True, False):
        b = bm.copy()
        bmesh.ops.bisect_plane(b, geom=list(b.verts) + list(b.edges) + list(b.faces), dist=1e-5, plane_co=co, plane_no=no,
                               clear_outer=clear_outer, clear_inner=not clear_outer)
        bnd = [e for e in b.edges if e.is_boundary]
        if bnd:
            r = bmesh.ops.holes_fill(b, edges=bnd, sides=0)
            for f in r['faces']: f.material_index = 1
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out.append(b)
    return out


def centroid(bm):
    return sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))


def build(ctx):
    P, TH = ctx['P'], ctx['TH']
    rnd = random.Random(P['frac_seed'])
    col = L.coll('T1_Fraturas')
    y0 = P['core_y'] + P['portal_dy']
    n, ri, ro, hd = P['portal_sides'], P['portal_ri'], P['portal_ro'], P['portal_depth'] / 2
    mfn = ctx['mat_metal_fn']
    m_shell = mfn('T1_Ceramica_Portal', TH, TH['ceramic'], (0.75, 0.72, 0.66), metallic=0.0, rough=0.5)
    m_in = mat_interior(TH)
    pieces = []
    for s in range(n):
        a0 = math.radians(-90 + (s - 0.5) * 360 / n); a1 = math.radians(-90 + (s + 0.5) * 360 / n)
        ki, ko = ri / math.cos(math.pi / n), ro / math.cos(math.pi / n)   # raio dos vertices (apotema -> vertice)
        pts = [(ki * math.cos(a0), ki * math.sin(a0)), (ki * math.cos(a1), ki * math.sin(a1)), (ko * math.cos(a1), ko * math.sin(a1)), (ko * math.cos(a0), ko * math.sin(a0))]
        vs = [(x, y, z) for y in (-hd, hd) for (x, z) in pts]
        bm = bm_from_verts_faces(vs, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        for f in bm.faces: f.material_index = 0
        work = [bm]
        tries = 0
        while len(work) < P['frac_per_seg'] and tries < 60:
            tries += 1
            work.sort(key=lambda b: b.calc_volume(), reverse=True)
            big = work[0]; c = centroid(big)
            xs = [v.co for v in big.verts]; size = max((a - b).length for a in xs for b in xs)
            co = c + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * size * 0.12
            no = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6), rnd.uniform(-1, 1))).normalized()
            a, b = cut(big, co, no)
            if a.calc_volume() < P['frac_min_vol'] or b.calc_volume() < P['frac_min_vol'] or len(a.verts) < 4 or len(b.verts) < 4:
                a.free(); b.free(); continue
            work.pop(0); big.free(); work += [a, b]
        pieces += work
    objs = []
    for i, b in enumerate(pieces):
        c = centroid(b)
        bmesh.ops.translate(b, verts=list(b.verts), vec=-c)
        me = bpy.data.meshes.new('T1_Frag_%02d' % i); b.to_mesh(me); b.free()
        me.materials.append(m_shell); me.materials.append(m_in)
        o = L.add_obj('T1_Frag_%02d' % i, me, col)
        o.location = (c.x, y0 + c.y, c.z)
        o['sep'] = 0.0
        objs.append(o)
    ctx['frags'] = objs; ctx['portal_y'] = y0
    return '%d fragmentos no portal (y=%.1f)' % (len(objs), y0)
