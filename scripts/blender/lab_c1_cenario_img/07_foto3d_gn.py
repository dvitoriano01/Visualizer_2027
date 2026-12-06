# C3 / 07 — "Foto3D": node group NATIVO de Geometry Nodes (EXPERIMENT 2026-12-06). Mesma conta do C1 (aprovado), agora
# ao vivo no Blender: grade -> cada ponto vai ao longo do RAIO da camera da foto, na profundidade lida do mapa (branco = perto).
# Objeto com o modificador fica na posicao da camera da foto (coordenadas locais = espaco da camera, olhando para -Z).
# Entradas: Foto, Profundidade, Perto, Longe, Lente (mm), Sensor (mm), Aspecto (altura/largura), Resolucao, Corte de bordas,
# Sobra, Suavizar (passadas de media = o Smooth do zForm), Recorte do fundo (limiar de disparidade: abre o PORTAL para o nosso 3D).
import bpy


def _n(nt, t, loc, **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _math(nt, op, loc, a=None, b=None):
    m = _n(nt, 'ShaderNodeMath', loc, operation=op)
    if a is not None: m.inputs[0].default_value = a
    if b is not None: m.inputs[1].default_value = b
    return m


def build_group(name='Foto3D'):
    if name in bpy.data.node_groups: bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); I = ng.interface; L = ng.links.new
    I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    for nm, st, dv in (('Foto', 'NodeSocketImage', None), ('Profundidade', 'NodeSocketImage', None), ('Perto', 'NodeSocketFloat', 4.0),
                       ('Longe', 'NodeSocketFloat', 45.0), ('Lente', 'NodeSocketFloat', 35.0), ('Sensor', 'NodeSocketFloat', 36.0),
                       ('Aspecto', 'NodeSocketFloat', 0.5625), ('Resolucao', 'NodeSocketInt', 480), ('Corte de bordas', 'NodeSocketFloat', 100.0), ('Sobra', 'NodeSocketFloat', 1.5),
                       ('Suavizar', 'NodeSocketInt', 0), ('Recorte do fundo', 'NodeSocketFloat', -1.0),
                       ('Detalhe', 'NodeSocketImage', None), ('Relevo', 'NodeSocketFloat', 0.0),
                       ('Material', 'NodeSocketMaterial', None)):
        s = I.new_socket(nm, in_out='INPUT', socket_type=st)
        if dv is not None: s.default_value = dv
    gi = _n(ng, 'NodeGroupInput', (-1400, 0)); go = _n(ng, 'NodeGroupOutput', (1400, 0))
    # grade: Resolucao vertices na largura, Resolucao*Aspecto na altura
    vy = _math(ng, 'MULTIPLY', (-1200, -200)); L(gi.outputs['Resolucao'], vy.inputs[0]); L(gi.outputs['Aspecto'], vy.inputs[1])
    gr = _n(ng, 'GeometryNodeMeshGrid', (-1000, 200)); gr.inputs['Size X'].default_value = 1.0; gr.inputs['Size Y'].default_value = 1.0
    L(gi.outputs['Resolucao'], gr.inputs['Vertices X']); L(vy.outputs[0], gr.inputs['Vertices Y'])
    # SOBRA: a grade passa da borda da foto (UV alem de 0..1, textura em MIRROR espelha a borda, sem riscos esticados) -> a camera anda sem ver o vazio
    c0 = _n(ng, 'ShaderNodeVectorMath', (-1000, -50), operation='SUBTRACT'); c0.inputs[1].default_value = (0.5, 0.5, 0.0); L(gr.outputs['UV Map'], c0.inputs[0])
    c1 = _n(ng, 'ShaderNodeVectorMath', (-900, -50), operation='SCALE'); L(c0.outputs[0], c1.inputs[0]); L(gi.outputs['Sobra'], c1.inputs['Scale'])
    uvo = _n(ng, 'ShaderNodeVectorMath', (-800, -50), operation='ADD'); uvo.inputs[1].default_value = (0.5, 0.5, 0.0); L(c1.outputs[0], uvo.inputs[0])
    st = _n(ng, 'GeometryNodeStoreNamedAttribute', (-800, 200), data_type='FLOAT2', domain='CORNER'); st.inputs['Name'].default_value = 'UVMap'
    L(gr.outputs['Mesh'], st.inputs['Geometry']); L(uvo.outputs[0], st.inputs['Value'])
    # profundidade: disparidade d -> z = 1 / (d*(1/perto - 1/longe) + 1/longe)
    tx = _n(ng, 'GeometryNodeImageTexture', (-800, -150)); tx.interpolation = 'Linear'; tx.extension = 'MIRROR'
    L(gi.outputs['Profundidade'], tx.inputs['Image']); L(uvo.outputs[0], tx.inputs['Vector'])
    sep = _n(ng, 'FunctionNodeSeparateColor', (-600, -150)); L(tx.outputs['Color'], sep.inputs['Color'])
    # SUAVIZAR (como o Smooth do zForm): media da disparidade com os vizinhos, N passadas (0 = desligado) -> menos degraus/espinhos
    bl = _n(ng, 'GeometryNodeBlurAttribute', (-500, -150), data_type='FLOAT'); L(sep.outputs[0], bl.inputs['Value']); L(gi.outputs['Suavizar'], bl.inputs['Iterations'])
    sd = _n(ng, 'GeometryNodeStoreNamedAttribute', (-650, 200), data_type='FLOAT', domain='POINT'); sd.inputs['Name'].default_value = 'disp'
    L(st.outputs['Geometry'], sd.inputs['Geometry']); L(bl.outputs['Value'], sd.inputs['Value'])
    dn = _n(ng, 'GeometryNodeInputNamedAttribute', (-400, -150), data_type='FLOAT'); dn.inputs['Name'].default_value = 'disp'
    ip = _math(ng, 'DIVIDE', (-600, -350), a=1.0); L(gi.outputs['Perto'], ip.inputs[1])
    il = _math(ng, 'DIVIDE', (-600, -500), a=1.0); L(gi.outputs['Longe'], il.inputs[1])
    k = _math(ng, 'SUBTRACT', (-400, -400)); L(ip.outputs[0], k.inputs[0]); L(il.outputs[0], k.inputs[1])
    ma = _n(ng, 'ShaderNodeMath', (-200, -300), operation='MULTIPLY_ADD'); L(dn.outputs['Attribute'], ma.inputs[0]); L(k.outputs[0], ma.inputs[1]); L(il.outputs[0], ma.inputs[2])
    z = _math(ng, 'DIVIDE', (0, -300), a=1.0); L(ma.outputs[0], z.inputs[1])
    # RELEVO: deslocamento FINO pelo mapa de detalhe (passa-alta, 0,5 = plano): z *= 1 - Relevo*(2h-1) (claro = sobressai)
    tdx = _n(ng, 'GeometryNodeImageTexture', (-800, -650)); tdx.interpolation = 'Linear'; tdx.extension = 'MIRROR'
    L(gi.outputs['Detalhe'], tdx.inputs['Image']); L(uvo.outputs[0], tdx.inputs['Vector'])
    sdx = _n(ng, 'FunctionNodeSeparateColor', (-600, -650)); L(tdx.outputs['Color'], sdx.inputs['Color'])
    h2 = _n(ng, 'ShaderNodeMath', (-400, -650), operation='MULTIPLY_ADD'); h2.inputs[1].default_value = 2.0; h2.inputs[2].default_value = -1.0; L(sdx.outputs[0], h2.inputs[0])
    hr = _math(ng, 'MULTIPLY', (-200, -650)); L(h2.outputs[0], hr.inputs[0]); L(gi.outputs['Relevo'], hr.inputs[1])
    hf = _math(ng, 'SUBTRACT', (0, -650), a=1.0); L(hr.outputs[0], hf.inputs[1])
    zr = _math(ng, 'MULTIPLY', (150, -400)); L(z.outputs[0], zr.inputs[0]); L(hf.outputs[0], zr.inputs[1]); z = zr
    # raio da camera: x = (u-0,5)*sensor/lente*z ; y = (v-0,5)*sensor*aspecto/lente*z ; posicao = (x, y, -z)
    uv = _n(ng, 'ShaderNodeSeparateXYZ', (-600, 450)); L(uvo.outputs[0], uv.inputs[0])
    sl = _math(ng, 'DIVIDE', (-600, 650)); L(gi.outputs['Sensor'], sl.inputs[0]); L(gi.outputs['Lente'], sl.inputs[1])
    sla = _math(ng, 'MULTIPLY', (-400, 650)); L(sl.outputs[0], sla.inputs[0]); L(gi.outputs['Aspecto'], sla.inputs[1])
    ux = _math(ng, 'SUBTRACT', (-400, 500), b=0.5); L(uv.outputs['X'], ux.inputs[0])
    uy = _math(ng, 'SUBTRACT', (-400, 400), b=0.5); L(uv.outputs['Y'], uy.inputs[0])
    xr = _math(ng, 'MULTIPLY', (-200, 550)); L(ux.outputs[0], xr.inputs[0]); L(sl.outputs[0], xr.inputs[1])
    yr = _math(ng, 'MULTIPLY', (-200, 420)); L(uy.outputs[0], yr.inputs[0]); L(sla.outputs[0], yr.inputs[1])
    xz = _math(ng, 'MULTIPLY', (200, 550)); L(xr.outputs[0], xz.inputs[0]); L(z.outputs[0], xz.inputs[1])
    yz = _math(ng, 'MULTIPLY', (200, 420)); L(yr.outputs[0], yz.inputs[0]); L(z.outputs[0], yz.inputs[1])
    nz = _math(ng, 'MULTIPLY', (200, 280), b=-1.0); L(z.outputs[0], nz.inputs[0])
    cmb = _n(ng, 'ShaderNodeCombineXYZ', (400, 420)); L(xz.outputs[0], cmb.inputs['X']); L(yz.outputs[0], cmb.inputs['Y']); L(nz.outputs[0], cmb.inputs['Z'])
    sp = _n(ng, 'GeometryNodeSetPosition', (600, 200)); L(sd.outputs['Geometry'], sp.inputs['Geometry']); L(cmb.outputs[0], sp.inputs['Position'])
    # corte de bordas: apaga arestas cujo salto de profundidade (razao) passa do limite (100 = desligado, estica como o C1)
    ev = _n(ng, 'GeometryNodeInputMeshEdgeVertices', (600, -100))
    s1 = _n(ng, 'ShaderNodeSeparateXYZ', (800, -50)); s2 = _n(ng, 'ShaderNodeSeparateXYZ', (800, -200))
    L(ev.outputs['Position 1'], s1.inputs[0]); L(ev.outputs['Position 2'], s2.inputs[0])
    mx = _math(ng, 'MINIMUM', (950, -50)); mn = _math(ng, 'MAXIMUM', (950, -200))   # z e negativo: o MIN e o mais longe
    L(s1.outputs['Z'], mx.inputs[0]); L(s2.outputs['Z'], mx.inputs[1]); L(s1.outputs['Z'], mn.inputs[0]); L(s2.outputs['Z'], mn.inputs[1])
    rt = _math(ng, 'DIVIDE', (1100, -100)); L(mx.outputs[0], rt.inputs[0]); L(mn.outputs[0], rt.inputs[1])
    gt = _math(ng, 'GREATER_THAN', (1250, -100)); L(rt.outputs[0], gt.inputs[0]); L(gi.outputs['Corte de bordas'], gt.inputs[1])
    # ESTICA (face): media da razao longe/perto das arestas da face. O material usa para o CORTE SUAVE (face esticada -> transparente,
    # aparece a camada de fundo) sem apagar geometria: sem buracos serrilhados nem "ilhas" de chao soltas.
    sf = _n(ng, 'GeometryNodeStoreNamedAttribute', (750, 350), data_type='FLOAT', domain='FACE'); sf.inputs['Name'].default_value = 'estica'
    L(sp.outputs['Geometry'], sf.inputs['Geometry']); L(rt.outputs[0], sf.inputs['Value'])
    dg = _n(ng, 'GeometryNodeDeleteGeometry', (900, 200), domain='EDGE'); L(sf.outputs['Geometry'], dg.inputs['Geometry']); L(gt.outputs[0], dg.inputs['Selection'])
    # RECORTE DO FUNDO (a mascara do zForm): apaga o que e mais longe que o limiar de disparidade (-1 = desligado).
    # Abre um PORTAL na foto: atras dele entra o NOSSO cenario 3D (tunel, elementos), a foto vira a moldura de perto.
    ma2 = _n(ng, 'GeometryNodeInputNamedAttribute', (900, -300), data_type='FLOAT'); ma2.inputs['Name'].default_value = 'disp'
    lt = _math(ng, 'LESS_THAN', (1050, -300)); L(ma2.outputs['Attribute'], lt.inputs[0]); L(gi.outputs['Recorte do fundo'], lt.inputs[1])
    dp = _n(ng, 'GeometryNodeDeleteGeometry', (1050, 200), domain='POINT'); L(dg.outputs['Geometry'], dp.inputs['Geometry']); L(lt.outputs[0], dp.inputs['Selection'])
    sm = _n(ng, 'GeometryNodeSetMaterial', (1150, 200)); L(dp.outputs['Geometry'], sm.inputs['Geometry']); L(gi.outputs['Material'], sm.inputs['Material'])
    L(sm.outputs['Geometry'], go.inputs['Geometry'])
    return ng


def photo_material(img, name='Foto3D_mat', detail=None, emit=1.0, diffuse=0.0, bump=0.0, rough=0.85, suave=None):
    """Emissao com a foto (como no C1), lida pelo atributo UVMap gravado no node group.
    diffuse > 0: soma um Principled difuso com a cor da foto (a luz dos nossos elementos cai no relevo);
    detail + bump > 0: Bump pelo mapa de relevo (passa-alta) -> a luz pega na textura fina da foto."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); Lk = nt.links.new
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'MIRROR'; tx.interpolation = 'Cubic'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = emit; out = nt.nodes.new('ShaderNodeOutputMaterial')
    Lk(uvn.outputs['UV'], tx.inputs['Vector']); Lk(tx.outputs['Color'], em.inputs['Color'])
    if diffuse <= 0:
        Lk(em.outputs['Emission'], out.inputs['Surface']); return m
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = rough
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    mul.inputs[7].default_value = (diffuse, diffuse, diffuse, 1); Lk(tx.outputs['Color'], mul.inputs[6]); Lk(mul.outputs[2], bs.inputs['Base Color'])
    if detail is not None and bump > 0:
        td = nt.nodes.new('ShaderNodeTexImage'); td.image = detail; td.extension = 'MIRROR'; Lk(uvn.outputs['UV'], td.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; Lk(td.outputs['Color'], bp.inputs['Height']); Lk(bp.outputs['Normal'], bs.inputs['Normal'])
    ad = nt.nodes.new('ShaderNodeAddShader'); Lk(em.outputs['Emission'], ad.inputs[0]); Lk(bs.outputs['BSDF'], ad.inputs[1]); sh = ad.outputs['Shader']
    if suave is not None and not isinstance(suave, tuple):   # CORTE SUAVE por MASCARA de imagem (09.mascara_borda): 1 = transparente
        tm = nt.nodes.new('ShaderNodeTexImage'); tm.image = suave; tm.extension = 'EXTEND'; Lk(uvn.outputs['UV'], tm.inputs['Vector'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); Lk(tm.outputs['Color'], mx.inputs['Fac'])
        Lk(sh, mx.inputs[1]); Lk(tr.outputs['BSDF'], mx.inputs[2]); sh = mx.outputs['Shader']
    elif suave:   # CORTE SUAVE: (a, b) = razao 'estica' em que a face comeca a sumir e some de todo (transparente -> camada de fundo)
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'estica'; mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = suave; Lk(at.outputs['Fac'], mr.inputs['Value'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); Lk(mr.outputs['Result'], mx.inputs['Fac'])
        Lk(sh, mx.inputs[1]); Lk(tr.outputs['BSDF'], mx.inputs[2]); sh = mx.outputs['Shader']
    Lk(sh, out.inputs['Surface'])
    return m


def add_foto3d(sc, cam_matrix, foto_path, depth_path, near, far, lens, sensor, res=480, cut=100.0, name='Foto3D', detail_path=None, mat=None, **extra):
    """Cria o objeto com o modificador Foto3D na posicao da camera da foto. Devolve o objeto."""
    ng = bpy.data.node_groups.get('Foto3D') or build_group()
    img = bpy.data.images.load(foto_path, check_existing=True); dep = bpy.data.images.load(depth_path, check_existing=False)
    dep.colorspace_settings.name = 'Non-Color'; W, H = img.size
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.matrix_world = cam_matrix
    vals = {'Foto': img, 'Profundidade': dep, 'Perto': near, 'Longe': far, 'Lente': lens, 'Sensor': sensor, 'Aspecto': H / W,
            'Resolucao': res, 'Corte de bordas': cut}
    det = None
    if detail_path:   # mapa de relevo (passa-alta, 08): deslocamento fino + Bump no material
        det = bpy.data.images.load(detail_path, check_existing=False); det.colorspace_settings.name = 'Non-Color'; vals['Detalhe'] = det
    vals['Material'] = photo_material(img, 'Foto3D_mat_' + name, detail=det, **(mat or {}))   # mat: emit, diffuse, bump, rough
    vals.update(extra)   # ex.: {'Suavizar': 5, 'Recorte do fundo': 0.05, 'Sobra': 1.5}
    ng = ng.copy(); ng.name = 'Foto3D_' + name   # Blender 5.2: valores do modificador nao aceitam id-props -> cada foto ganha uma copia do grupo com os PADROES ajustados
    for it in ng.interface.items_tree:
        if getattr(it, 'in_out', '') == 'INPUT' and it.name in vals: it.default_value = vals[it.name]
    md = ob.modifiers.new('Foto3D', 'NODES'); md.node_group = ng
    return ob
