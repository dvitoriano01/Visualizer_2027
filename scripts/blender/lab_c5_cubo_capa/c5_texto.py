# C5 / texto — duas linhas discretas presas a camera, na base do quadro 9:16 (TEXTOS e cores sao parametros).
# Ideia de ST/tpl_common/hud.py (texto preso a camera); layout novo para retrato. Um objeto e um material por linha.
import bpy, math

LAYOUT = ((-0.399, 0.022, 0.10), (-0.430, 0.0145, 0.16))   # (y a 1 m da camera, tamanho, espacamento entre letras) por linha


def constroi(sc, P, cam):
    T = P.TEMA; obs = []
    m = bpy.data.materials.new('C5_M_Texto'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = tuple(T['texto']) + (1,); em.inputs['Strength'].default_value = T['texto_emit']
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    for i, (txt, (y, tam, esp)) in enumerate(zip(P.TEXTOS, LAYOUT)):
        if not txt: continue
        cu = bpy.data.curves.new('C5_Texto_%d' % (i + 1), 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = tam; cu.space_character = 1 + esp
        ob = bpy.data.objects.new('C5_Texto_%d' % (i + 1), cu); sc.collection.objects.link(ob); ob.parent = cam; ob.location = (0, y, -1.0)
        if i > 0:   # 2a linha com material proprio (mais apagado)
            m2 = m.copy(); m2.name = 'C5_M_Texto_%d' % (i + 1); m2.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.7 * T['texto_emit']; cu.materials.append(m2)
        else: cu.materials.append(m)
        ob.visible_shadow = False; obs.append(ob)
    for nome, yc, opac, de_cima in (('C5_Texto_Base', BASE['y'], BASE['opac'], False), ('C5_Cabecalho_Base', BASE['topo_y'], BASE['topo_opac'], True)):
        if opac <= 0 or P.RENDER['res'][0] > P.RENDER['res'][1]: continue   # 16:9 sem faixa (pedido do usuario)
        #   # faixa escura em degrade atras dos textos (foto clara apagava as letras)
        import bmesh
        B_ = dict(BASE, **(BASE_RETRATO if P.RENDER['res'][1] >= P.RENDER['res'][0] else {}))
        if not de_cima: yc, opac = B_['y'], B_['opac']
        w, h, y = B_['larg'], B_['alt'] if not de_cima else BASE['alt'], yc; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
        f = bm.faces.new([bm.verts.new(v) for v in ((-w / 2, y - h / 2, 0), (w / 2, y - h / 2, 0), (w / 2, y + h / 2, 0), (-w / 2, y + h / 2, 0))])
        for lp, uv in zip(f.loops, ((0, 1), (1, 1), (1, 0), (0, 0)) if de_cima else ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uv
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); pb = bpy.data.objects.new(nome, me); sc.collection.objects.link(pb)
        pb.parent = cam; pb.location = (0, 0, -1.002); pb.visible_shadow = False
        mb = bpy.data.materials.new('C5_M_' + nome); mb.use_nodes = True; nt = mb.node_tree; nt.nodes.clear(); Lk = nt.links.new
        uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); Lk(uv.outputs[0], sp.inputs[0])
        sx = nt.nodes.new('ShaderNodeMath'); sx.operation = 'PINGPONG'; sx.inputs[1].default_value = 0.5; Lk(sp.outputs['X'], sx.inputs[0])   # 0 nas bordas laterais, 0,5 no meio
        mx = nt.nodes.new('ShaderNodeMapRange'); mx.interpolation_type = 'SMOOTHSTEP'; mx.inputs['From Max'].default_value = 0.35; Lk(sx.outputs[0], mx.inputs['Value'])
        my = nt.nodes.new('ShaderNodeMapRange'); my.interpolation_type = 'SMOOTHSTEP'; my.inputs['From Min'].default_value = 1.0; my.inputs['From Max'].default_value = B_['cheia']; Lk(sp.outputs['Y'], my.inputs['Value'])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; Lk(mx.outputs[0], mu.inputs[0]); Lk(my.outputs[0], mu.inputs[1])
        op = nt.nodes.new('ShaderNodeMath'); op.operation = 'MULTIPLY'; op.inputs[1].default_value = opac; Lk(mu.outputs[0], op.inputs[0])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0, 0, 0, 1)
        ms = nt.nodes.new('ShaderNodeMixShader'); Lk(op.outputs[0], ms.inputs['Fac']); Lk(tr.outputs[0], ms.inputs[1]); Lk(em.outputs[0], ms.inputs[2])
        out = nt.nodes.new('ShaderNodeOutputMaterial'); Lk(ms.outputs[0], out.inputs[0]); me.materials.append(mb)
    return obs + cabecalho(sc, P, cam, m)


def _chapa(sc, cam, nome, pontos, mat, z=-1.0):
    me = bpy.data.meshes.new(nome); me.from_pydata([(x, y, 0) for x, y in pontos], [], [list(range(len(pontos)))]); me.materials.append(mat)
    ob = bpy.data.objects.new(nome, me); sc.collection.objects.link(ob); ob.parent = cam; ob.location = (0, 0, z); ob.visible_shadow = False
    return ob


def cabecalho(sc, P, cam, m):
    """Filete com estrela, artistas e titulo no alto (layout do Reel de referencia, elementos nossos)."""
    if not any(P.CABECALHO):
        return []
    C = CAB; obs = []
    for i, (txt, (y, tam, forte)) in enumerate(zip(P.CABECALHO, C['linhas'])):
        if not txt: continue
        cu = bpy.data.curves.new('C5_Cabecalho_%d' % (i + 1), 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = tam
        cu.offset = forte * tam; cu.materials.append(m)
        ob = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(ob); ob.parent = cam; ob.location = (0, y, -1.0); ob.visible_shadow = False
        obs.append(ob)
    y, meia, e, r = C['filete']
    obs.append(_chapa(sc, cam, 'C5_Cabecalho_Filete', ((-meia, y - e), (meia - 1.6 * r, y - e), (meia - 1.6 * r, y + e), (-meia, y + e)), m))
    k = 0.22 * r
    estrela = _chapa(sc, cam, 'C5_Cabecalho_Estrela', ((0, r), (k, k), (r, 0), (k, -k), (0, -r), (-k, -k), (-r, 0), (-k, k)), m)
    estrela.location = (meia, y, -1.0)   # origem no centro da estrela, para girar no lugar
    obs.append(estrela)
    return obs


def globo(sc, P, cam, cor):
    """Globo em arame (icosfera nossa: arestas e nos) no rodape."""
    import bmesh
    from mathutils import Matrix
    G = GLOBO
    pai = bpy.data.objects.new('C5_Globo', None); sc.collection.objects.link(pai); pai.parent = cam; pai.location = (0, G['y'], -1.0)
    giro = bpy.data.objects.new('C5_Globo_Giro', None); sc.collection.objects.link(giro); giro.parent = pai
    m = bpy.data.materials.new('C5_M_Globo'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = tuple(0.55 * c + 0.45 for c in cor) + (1,); em.inputs['Strength'].default_value = G['brilho']
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=G['subdiv'], radius=G['raio'])
    cu = bpy.data.curves.new('C5_Globo_Arestas', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = G['linha']; cu.bevel_resolution = 0
    for e in bm.edges:
        s = cu.splines.new('POLY'); s.points.add(1)
        for p, v in zip(s.points, e.verts):
            p.co = (*v.co, 1.0)
    cu.materials.append(m)
    nos = bmesh.new()
    for v in bm.verts:
        bmesh.ops.create_icosphere(nos, subdivisions=1, radius=G['no'], matrix=Matrix.Translation(v.co))
    me = bpy.data.meshes.new('C5_Globo_Nos'); nos.to_mesh(me); nos.free(); bm.free(); me.materials.append(m)
    for nome, dado in (('C5_Globo_Arestas', cu), ('C5_Globo_Nos', me)):
        o = bpy.data.objects.new(nome, dado); sc.collection.objects.link(o); o.parent = giro; o.visible_shadow = False
    return giro


def anima_hud(sc, P, cam, cor):
    """Estrela do cabecalho girando devagar (horario) e globo do rodape em 360 graus."""
    giro = globo(sc, P, cam, cor)
    estrela = next((o for o in sc.collection.objects if o.name.startswith('C5_Cabecalho_Estrela')), None)
    for f in range(sc.frame_start, sc.frame_end + 1):
        t = (f - 1) / P.AUDIO['fps']
        giro.rotation_euler = (math.radians(GLOBO['inclina']), 0.0, 0.0)
        giro.rotation_euler.rotate_axis('Y', 2 * math.pi * t / GLOBO['volta_s'])
        giro.keyframe_insert('rotation_euler', frame=f)
        if estrela:
            estrela.rotation_euler = (0.0, 0.0, -math.radians(ESTRELA_GRAUS_S * t))   # negativo = horario na tela
            estrela.keyframe_insert('rotation_euler', frame=f)


ESTRELA_GRAUS_S = 30.0
GLOBO = dict(y=-0.482, raio=0.0224, subdiv=2, linha=0.00036, no=0.00136, volta_s=7.0, inclina=18.0, brilho=0.85)


def formato(sc, P, cam):
    """16:9: textos menores, colados no alto e no pe do quadro (mais area livre); sem o globo; capa menor."""
    w, h = P.RENDER['res']
    if h >= w:
        return
    D = DEITADO
    meia = 0.5625 * h / w
    no_grupo = D['globo'] / D['hud']                       # o globo tem a sua propria escala (0 = sem globo)
    if not D['globo']:
        for g in [o for o in cam.children if o.name.startswith('C5_Globo')]:
            for o in list(g.children_recursive) + [g]:
                bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()                        # para medir a altura real do texto do rodape
    pe = [o.location.y + min(c[1] for c in o.bound_box) for o in cam.children if o.type == 'FONT' and o.location.y < 0]
    if D['globo']:
        pe.append(GLOBO['y'] - GLOBO['raio'] * no_grupo)
    extremos = {1: CAB['filete'][0] + CAB['filete'][3], -1: min(pe, default=0.0)}
    grupos = {}
    for lado in (1, -1):
        g = bpy.data.objects.new('C5_HUD_%s' % ('topo' if lado > 0 else 'base'), None); sc.collection.objects.link(g)
        g.parent = cam; g.location = (0, lado * (meia - D['margem']) - D['hud'] * extremos[lado], -1.0); g.scale = (D['hud'],) * 3; grupos[lado] = g
    for o in list(cam.children):
        if o in grupos.values() or o.name.startswith('C5_Cartoes'):
            continue
        y = o.location.y + (sum(v.co.y for v in o.data.vertices) / len(o.data.vertices) if o.type == 'MESH' else 0.0)
        o.parent = grupos[1 if y > 0 else -1]; o.location = (o.location.x, o.location.y, o.location.z + 1.0)
        if o.name.startswith('C5_Globo'):
            o.scale = (no_grupo,) * 3
    cartoes = next((o for o in cam.children if o.name.startswith('C5_Cartoes')), None)
    if cartoes:
        cartoes.scale = (D['cartoes'],) * 3
    if D.get('sombra'):                                    # aprovada pelo usuario (12-08: "pode deixar, ficou bom")
        sombra_das_letras(sc, [o for g in grupos.values() for o in g.children if o.type == 'FONT'])


def sombra_das_letras(sc, textos):
    """Sombra suave no formato das letras (sem faixa): copias um pouco mais gordas, escuras e quase transparentes atras."""
    mats = []
    for k, (_, opac) in enumerate(SOMBRA_TXT):
        m = bpy.data.materials.new('C5_M_SombraTxt_%d' % (k + 1)); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0, 0, 0, 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = opac
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        mats.append(m)
    for o in textos:
        for k, (gordo, _) in enumerate(SOMBRA_TXT):
            cu = o.data.copy(); cu.name = o.data.name + '_sombra%d' % (k + 1)
            cu.offset = o.data.offset + gordo * cu.size; cu.materials.clear(); cu.materials.append(mats[k])
            s = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(s); s.parent = o
            s.location = (0.04 * cu.size, -0.05 * cu.size, -0.0002 * (k + 1)); s.visible_shadow = False


# (quanto engorda, em fracao do corpo da letra; opacidade)
SOMBRA_TXT = ((0.05, 0.40), (0.12, 0.24), (0.22, 0.13))


# 16:9: escala dos textos e do globo (0 = sem globo; usuario 12-08), margem ate a borda (a 1 m; 0,015 ~ 2,4% da altura)
# e escala da capa/cartoes
DEITADO = dict(hud=0.704, globo=0, margem=0.015, cartoes=0.48, sombra=1)


def som(sc, P):
    """Trilha na linha do tempo, para ouvir ao tocar no Blender."""
    ed = sc.sequence_editor_create()
    tiras = ed.strips if hasattr(ed, 'strips') else ed.sequences
    tiras.new_sound('C5_Som', P.AUDIO['wav'], 1, 1 - int(round(P.AUDIO['t0'] * P.AUDIO['fps'])))
    sc.sync_mode = 'AUDIO_SYNC'


def para_abrir(sc, P):
    """Ao abrir o .blend: vista pela camera, previa de material com as luzes da cena e Espaco toca com som."""
    som(sc, P)
    for tela in bpy.data.screens:
        for area in tela.areas:
            if area.type != 'VIEW_3D': continue
            e = area.spaces.active; e.region_3d.view_perspective = 'CAMERA'
            e.shading.type = 'MATERIAL'; e.shading.use_scene_lights = True; e.shading.use_scene_world = True
            e.overlay.show_overlays = False


CAB = dict(linhas=((0.418, 0.0165, 0.0), (0.389, 0.024, 0.018)),   # (y a 1 m, tamanho, engrossar) artistas e titulo
           filete=(0.447, 0.19, 0.0007, 0.008))                    # y, meia largura, meia espessura, raio da estrela
BASE = dict(larg=0.74, alt=0.25, y=-0.43, opac=0.88, topo_y=0.445, topo_opac=0.75, cheia=0.8)
BASE_RETRATO = dict(larg=2.2, alt=0.22, y=-0.47, opac=0.82, cheia=0.78)   # 9:16: cobre todo o rodape, de lado a lado
