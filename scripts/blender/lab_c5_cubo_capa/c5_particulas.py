# C5 / particulas — lascas metalicas em varios planos de profundidade (na frente, dos lados e atras do cubo), girando devagar em
# volta do eixo do cubo. Ideia de ST/bust/04_audio_fx.py (build_particles: nuvem em espiral por GN com entradas de audio),
# reescrita para o Blender 5.2: os sinais entram por um Empty (C5_Sinais: x = baixo, y = hat, z = drop) lido com Object Info,
# entao trocar o audio so troca as chaves do Empty. Pecas = instancias de UMA malha (C5_Particula_Peca), um material.
import bpy, math, numpy as np


def _n(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _grupo(peca, sinais, X):
    ng = bpy.data.node_groups.new('C5_Particulas', 'GeometryNodeTree'); I = ng.interface; L = ng.links.new
    I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = _n(ng, 'NodeGroupInput', (-1400, 0)); go = _n(ng, 'NodeGroupOutput', (1000, 0))
    tm = _n(ng, 'GeometryNodeInputSceneTime', (-1400, -300))
    rn = _n(ng, 'GeometryNodeInputNamedAttribute', (-1400, -500), data_type='FLOAT'); rn.inputs['Name'].default_value = 'rnd'
    tz = _n(ng, 'GeometryNodeInputNamedAttribute', (-1400, -700), data_type='FLOAT'); tz.inputs['Name'].default_value = 'tam'
    si = _n(ng, 'GeometryNodeObjectInfo', (-1400, -900)); si.inputs['Object'].default_value = sinais
    sep = _n(ng, 'ShaderNodeSeparateXYZ', (-1200, -900)); L(si.outputs['Location'], sep.inputs[0])
    M = lambda op, loc, a=None, b=None: (lambda m: (m.inputs[0].__setattr__('default_value', a) if a is not None else None,
                                                     m.inputs[1].__setattr__('default_value', b) if b is not None else None, m)[2])(_n(ng, 'ShaderNodeMath', loc, operation=op))
    # angulo da orbita = t * 2pi * giro_hz * (0,4 + rnd)
    k1 = M('ADD', (-1200, -500), b=0.4); L(rn.outputs['Attribute'], k1.inputs[0])
    k2 = M('MULTIPLY', (-1000, -400), b=2 * math.pi * X['giro_hz']); L(tm.outputs['Seconds'], k2.inputs[0])
    ang = M('MULTIPLY', (-800, -400)); L(k2.outputs[0], ang.inputs[0]); L(k1.outputs[0], ang.inputs[1])
    pos = _n(ng, 'GeometryNodeInputPosition', (-1000, 100))
    rot = _n(ng, 'ShaderNodeVectorRotate', (-600, 100), rotation_type='Z_AXIS'); L(pos.outputs[0], rot.inputs['Vector']); L(ang.outputs[0], rot.inputs['Angle'])
    # empurrao radial: (1 + baixo_empurra*baixo + drop_empurra*drop)
    e1 = M('MULTIPLY', (-1000, -900), b=X['baixo_empurra']); L(sep.outputs['X'], e1.inputs[0])
    e2 = M('MULTIPLY', (-1000, -1050), b=X['drop_empurra']); L(sep.outputs['Z'], e2.inputs[0])
    e3 = M('ADD', (-800, -950)); L(e1.outputs[0], e3.inputs[0]); L(e2.outputs[0], e3.inputs[1]); e4 = M('ADD', (-650, -950), a=1.0); L(e3.outputs[0], e4.inputs[1])
    sc_ = _n(ng, 'ShaderNodeVectorMath', (-400, 100), operation='SCALE'); L(rot.outputs[0], sc_.inputs[0]); L(e4.outputs[0], sc_.inputs['Scale'])
    # subida lenta: z += sobe * t * (0,5 + rnd)
    u1 = M('ADD', (-800, -650), b=0.5); L(rn.outputs['Attribute'], u1.inputs[0])
    u2 = M('MULTIPLY', (-650, -600), b=X['sobe']); L(tm.outputs['Seconds'], u2.inputs[0]); u3 = M('MULTIPLY', (-500, -600)); L(u2.outputs[0], u3.inputs[0]); L(u1.outputs[0], u3.inputs[1])
    cz = _n(ng, 'ShaderNodeCombineXYZ', (-350, -300)); L(u3.outputs[0], cz.inputs['Z'])
    ad = _n(ng, 'ShaderNodeVectorMath', (-200, 100), operation='ADD'); L(sc_.outputs[0], ad.inputs[0]); L(cz.outputs[0], ad.inputs[1])
    sp = _n(ng, 'GeometryNodeSetPosition', (0, 0)); L(gi.outputs[0], sp.inputs['Geometry']); L(ad.outputs[0], sp.inputs['Position'])
    # instancias: escala = tam; giro proprio = rnd*(7, 5, 3) + t*gira_peca*rnd
    oi = _n(ng, 'GeometryNodeObjectInfo', (0, -300)); oi.inputs['Object'].default_value = peca; oi.inputs['As Instance'].default_value = True
    g1 = M('MULTIPLY', (-200, -800), b=X['gira_peca']); L(tm.outputs['Seconds'], g1.inputs[0]); g2 = M('MULTIPLY', (-50, -800)); L(g1.outputs[0], g2.inputs[0]); L(rn.outputs['Attribute'], g2.inputs[1])
    rv = _n(ng, 'ShaderNodeVectorMath', (-50, -650), operation='SCALE'); rv.inputs[0].default_value = (7.0, 5.0, 3.0); L(rn.outputs['Attribute'], rv.inputs['Scale'])
    rv2 = _n(ng, 'ShaderNodeVectorMath', (100, -650), operation='ADD'); L(rv.outputs[0], rv2.inputs[0]); L(g2.outputs[0], rv2.inputs[1])
    eu = _n(ng, 'FunctionNodeEulerToRotation', (250, -650)); L(rv2.outputs[0], eu.inputs[0])
    ip = _n(ng, 'GeometryNodeInstanceOnPoints', (400, 0)); L(sp.outputs[0], ip.inputs['Points']); L(oi.outputs['Geometry'], ip.inputs['Instance'])
    L(eu.outputs[0], ip.inputs['Rotation']); L(tz.outputs['Attribute'], ip.inputs['Scale'])
    L(ip.outputs[0], go.inputs[0])
    return ng


def constroi(sc, P, centro, luz_cor):
    X, T = P.PART, P.TEMA; rng = np.random.default_rng(X['seed']); n = X['n']
    col = bpy.data.collections.new('C5_Particulas'); sc.collection.children.link(col)
    sinais = bpy.data.objects.new('C5_Sinais', None); col.objects.link(sinais)
    # peca-base: lasca chata hard-surface (escondida; so instanciada)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(1.0, 0.62, X['esp'] / 0.1), verts=bm.verts)
    me = bpy.data.meshes.new('C5_Particula_Peca'); bm.to_mesh(me); bm.free(); peca = bpy.data.objects.new('C5_Particula_Peca', me); col.objects.link(peca)
    peca.hide_render = peca.hide_viewport = True
    m = bpy.data.materials.new('C5_M_Particula'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = tuple(T['particula']) + (1,); bs.inputs['Metallic'].default_value = 1.0; bs.inputs['Roughness'].default_value = T['particula_rough']
    ec = T['particula_emit_cor'] or luz_cor; bs.inputs['Emission Color'].default_value = tuple(ec) + (1,); bs.inputs['Emission Strength'].default_value = X['emit']
    me.materials.append(m)
    # nuvem: raio e altura em volta do eixo do cubo; "prof" corta para ficar no campo de visao (y < 0 = entre camera e cubo)
    pts = []
    while len(pts) < n:
        r = math.sqrt(rng.uniform(X['raio'][0] ** 2, X['raio'][1] ** 2)); a = rng.uniform(0, 2 * math.pi)
        x, y, z = r * math.cos(a), r * math.sin(a), rng.uniform(*X['altura'])
        if X['prof'][0] <= y <= X['prof'][1]: pts.append((x, y, z))
    mp = bpy.data.meshes.new('C5_Particulas'); mp.from_pydata(pts, [], [])
    ra = mp.attributes.new('rnd', 'FLOAT', 'POINT'); ra.data.foreach_set('value', rng.uniform(0, 1, n).astype(np.float32))
    ta = mp.attributes.new('tam', 'FLOAT', 'POINT'); ta.data.foreach_set('value', rng.uniform(*X['tam'], n).astype(np.float32))
    nuvem = bpy.data.objects.new('C5_Particulas', mp); col.objects.link(nuvem); nuvem.location = centro
    md = nuvem.modifiers.new('C5_Particulas', 'NODES'); md.node_group = _grupo(peca, sinais, X)
    return dict(nuvem=nuvem, sinais=sinais, em=bs.inputs['Emission Strength'])
