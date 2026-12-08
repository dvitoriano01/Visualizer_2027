# C5 / cubo — CUBO ACESO com a capa real nas 6 faces. Receita adaptada de SpaceAndTime/scripts/blender/template_cube/02_cube_hero.py
# (aresta metalica por WIREFRAME + fio emissivo + luz pontual no centro + giro), reduzida a UM cubo e sem Rubik:
# - Capa em quads proprios (UV 0..1 por face, de pe nas laterais) recuados para a meia-espessura do tubo: a moldura fica
#   FORA da arte (nenhuma aresta cruza a imagem).
# - As capas e os filetes nao fazem sombra: a luz do centro sai pelas faces e ilumina o cenario; so a moldura projeta sombra.
# Um objeto e um material por elemento: C5_Cubo_Capas, C5_Cubo_Moldura, C5_Cubo_Filetes, C5_Cubo_Fio, C5_Luz_Cubo, C5_Luz_Contorno.
import bpy, bmesh, numpy as np
from mathutils import Vector

FACES = (((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
         ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (1, 0, 0), (0, -1, 0)))   # (normal, direita, cima)


def cor_viva(capa_path, n=160):
    """Cor dominante SATURADA da capa (media ponderada dos 10% mais vivos), normalizada ao canal maximo."""
    img = bpy.data.images.load(capa_path, check_existing=True); im2 = img.copy(); im2.scale(n, n)
    a = np.empty(n * n * 4, np.float32); im2.pixels.foreach_get(a); bpy.data.images.remove(im2); a = a.reshape(-1, 4)[:, :3]
    mx, mn = a.max(1), a.min(1); sat = (mx - mn) / (mx + 1e-6); sc = sat * mx; k = sc >= np.percentile(sc, 90)
    c = (a[k] * sc[k, None]).sum(0) / (sc[k].sum() + 1e-9); return tuple(float(x) for x in c / (c.max() + 1e-9))


def _mat(nome):
    m = bpy.data.materials.new(nome); m.use_nodes = True; return m, m.node_tree


def _emissivo(nome, cor, forca):
    m, nt = _mat(nome); nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    em.inputs['Color'].default_value = tuple(cor) + (1,); em.inputs['Strength'].default_value = forca; nt.links.new(em.outputs[0], out.inputs[0]); return m, em


def _quads(nome, quads, uvs=None):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    for i, q in enumerate(quads):
        f = bm.faces.new([bm.verts.new(v) for v in q])
        if uvs:
            for lp, uv in zip(f.loops, uvs[i]): lp[uvl].uv = uv
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); return me


def constroi(sc, P, luz_cor):
    C, T, Lz = P.CUBO, P.TEMA, P.LUZ; a = C['aresta']; h = a / 2; t = C['moldura'] * a; s = h + 0.5 * t - C['recuo'] * a
    col = bpy.data.collections.new('C5_Cubo'); sc.collection.children.link(col)
    raiz = bpy.data.objects.new('C5_Cubo', None); col.objects.link(raiz)
    V = lambda x: Vector(x)
    # --- capas (arte inteira por face, sem corte)
    qs, uvs = [], []
    for n, r, u in FACES:
        c = V(n) * s; qs.append([c - V(r) * h - V(u) * h, c + V(r) * h - V(u) * h, c + V(r) * h + V(u) * h, c - V(r) * h + V(u) * h])
        uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
    capas = bpy.data.objects.new('C5_Cubo_Capas', _quads('C5_Cubo_Capas', qs, uvs)); col.objects.link(capas); capas.parent = raiz
    m, nt = _mat('C5_M_Capa'); L = nt.links.new; bs = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(P.CAPA, check_existing=True); tx.interpolation = 'Cubic'; tx.extension = 'EXTEND'
    teto = nt.nodes.new('ShaderNodeMix'); teto.data_type = 'RGBA'; teto.blend_type = 'MULTIPLY'; teto.inputs['Factor'].default_value = 1.0
    teto.inputs[7].default_value = (T['capa_teto'],) * 3 + (1,); L(tx.outputs['Color'], teto.inputs[6])
    L(teto.outputs[2], bs.inputs['Base Color']); L(teto.outputs[2], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = T['capa_emit']; bs.inputs['Roughness'].default_value = T['capa_rough']
    bs.inputs['Specular IOR Level'].default_value = T.get('capa_spec', 0.5)
    try: bs.inputs['Coat Weight'].default_value = T.get('capa_verniz', 0.6); bs.inputs['Coat Roughness'].default_value = 0.08
    except Exception: pass
    capas.data.materials.append(m); capas.visible_shadow = False
    # --- moldura metalica (tubos nas 12 arestas, fora da arte) + chanfro hard-surface
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2 * (h + 0.5 * t)); me = bpy.data.meshes.new('C5_Cubo_Moldura'); bm.to_mesh(me); bm.free()
    mold = bpy.data.objects.new('C5_Cubo_Moldura', me); col.objects.link(mold); mold.parent = raiz
    w = mold.modifiers.new('Tubos', 'WIREFRAME'); w.thickness = t; w.use_replace = True; w.use_even_offset = True; w.offset = 0.0
    bv = mold.modifiers.new('Chanfro', 'BEVEL'); bv.width = 0.08 * t; bv.segments = 2; bv.limit_method = 'ANGLE'
    mm, nt = _mat('C5_M_Moldura'); b2 = nt.nodes['Principled BSDF']; b2.inputs['Base Color'].default_value = tuple(T['metal']) + (1,)
    b2.inputs['Metallic'].default_value = 1.0; b2.inputs['Roughness'].default_value = T['metal_rough']; mold.data.materials.append(mm)
    # --- filetes acesos em volta de cada capa (sobre a face interna do tubo, nao sobre a arte)
    bd = C['borda'] * a; hi, ho = h - 0.25 * bd, h + 0.75 * bd; q2 = []
    for n, r, u in FACES:
        c = V(n) * (s + 0.004); R, U = V(r), V(u)
        cs = lambda k, x, y: c + R * x * k + U * y * k
        for (x0, y0), (x1, y1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            q2.append([cs(hi, x0, y0), cs(hi, x1, y1), cs(ho, x1, y1), cs(ho, x0, y0)])
    fil = bpy.data.objects.new('C5_Cubo_Filetes', _quads('C5_Cubo_Filetes', q2)); col.objects.link(fil); fil.parent = raiz; fil.visible_shadow = False
    mb = T['borda_mistura']; cb = [T['borda_cor'][i] * (1 - mb) + luz_cor[i] * mb for i in range(3)]
    mf, em_f = _emissivo('C5_M_Filete', cb, Lz['borda']); fil.data.materials.append(mf)
    # --- fio emissivo na quina externa dos tubos (silhueta acesa; 02_cube_hero: CubeletGlow)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2 * (h + t)); me = bpy.data.meshes.new('C5_Cubo_Fio'); bm.to_mesh(me); bm.free()
    fio = bpy.data.objects.new('C5_Cubo_Fio', me); col.objects.link(fio); fio.parent = raiz; fio.visible_shadow = False
    w = fio.modifiers.new('Fio', 'WIREFRAME'); w.thickness = 0.12 * t; w.use_replace = True; w.use_even_offset = True
    mw, em_w = _emissivo('C5_M_Fio', luz_cor, 0.6 * Lz['borda']); fio.data.materials.append(mw)
    # --- luz do centro (sai pelas capas) + contorno so no cubo (light linking)
    ld = bpy.data.lights.new('C5_Luz_Cubo', 'POINT'); ld.color = luz_cor; ld.energy = Lz['cubo']; ld.shadow_soft_size = Lz['cubo_raio']
    lc = bpy.data.objects.new('C5_Luz_Cubo', ld); col.objects.link(lc); lc.parent = raiz
    la = bpy.data.lights.new('C5_Luz_Contorno', 'AREA'); la.energy = Lz['contorno']; la.size = 2.5 * a; la.color = (1.0, 0.95, 0.9)
    lo = bpy.data.objects.new('C5_Luz_Contorno', la); sc.collection.objects.link(lo)
    rc = bpy.data.collections.new('C5_recebe_contorno'); [rc.objects.link(o) for o in (capas, mold, fio)]; lo.light_linking.receiver_collection = rc
    if not C.get('fio', False):   # usuario desligou o fio externo (12-07)
        bpy.data.objects.remove(fio, do_unlink=True); fio = None
    return dict(raiz=raiz, col=col, capas=capas, mold=mold, fil=fil, fio=fio, luz=lc, contorno=lo,
                em_capa=bs.inputs['Emission Strength'], em_filete=em_f.inputs['Strength'], em_fio=em_w.inputs['Strength'])
