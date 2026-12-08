# C5 / texto — duas linhas discretas presas a camera, na base do quadro 9:16 (TEXTOS e cores sao parametros).
# Ideia de ST/tpl_common/hud.py (texto preso a camera); layout novo para retrato. Um objeto e um material por linha.
import bpy

LAYOUT = ((-0.452, 0.022, 0.10), (-0.484, 0.0145, 0.16))   # (y a 1 m da camera, tamanho, espacamento entre letras) por linha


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
    if obs and BASE['opac'] > 0:   # iter05: faixa escura em degrade atras do texto (chao claro / faixas da rua apagavam as letras)
        import bmesh
        w, h, y = BASE['larg'], BASE['alt'], BASE['y']; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
        f = bm.faces.new([bm.verts.new(v) for v in ((-w / 2, y - h / 2, 0), (w / 2, y - h / 2, 0), (w / 2, y + h / 2, 0), (-w / 2, y + h / 2, 0))])
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uv
        me = bpy.data.meshes.new('C5_Texto_Base'); bm.to_mesh(me); bm.free(); pb = bpy.data.objects.new('C5_Texto_Base', me); sc.collection.objects.link(pb)
        pb.parent = cam; pb.location = (0, 0, -1.002); pb.visible_shadow = False
        mb = bpy.data.materials.new('C5_M_Texto_Base'); mb.use_nodes = True; nt = mb.node_tree; nt.nodes.clear(); Lk = nt.links.new
        uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); Lk(uv.outputs[0], sp.inputs[0])
        sx = nt.nodes.new('ShaderNodeMath'); sx.operation = 'PINGPONG'; sx.inputs[1].default_value = 0.5; Lk(sp.outputs['X'], sx.inputs[0])   # 0 nas bordas laterais, 0,5 no meio
        mx = nt.nodes.new('ShaderNodeMapRange'); mx.interpolation_type = 'SMOOTHSTEP'; mx.inputs['From Max'].default_value = 0.35; Lk(sx.outputs[0], mx.inputs['Value'])
        my = nt.nodes.new('ShaderNodeMapRange'); my.interpolation_type = 'SMOOTHSTEP'; my.inputs['From Min'].default_value = 1.0; my.inputs['From Max'].default_value = 0.35; Lk(sp.outputs['Y'], my.inputs['Value'])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; Lk(mx.outputs[0], mu.inputs[0]); Lk(my.outputs[0], mu.inputs[1])
        op = nt.nodes.new('ShaderNodeMath'); op.operation = 'MULTIPLY'; op.inputs[1].default_value = BASE['opac']; Lk(mu.outputs[0], op.inputs[0])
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
    obs.append(_chapa(sc, cam, 'C5_Cabecalho_Estrela', ((meia, y + r), (meia + k, y + k), (meia + r, y), (meia + k, y - k), (meia, y - r), (meia - k, y - k), (meia - r, y), (meia - k, y + k)), m))
    return obs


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
BASE = dict(larg=0.62, alt=0.16, y=-0.47, opac=0.7)   # faixa atras do texto (a 1 m da camera)
