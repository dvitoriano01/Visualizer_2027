# ROTEIRO em atos (mecanismo do Reel de referencia do usuario, elementos nossos): capa -> chamada -> gravadora ->
# cubo nasce -> cubo girando nos 3 eixos -> capa. Os atos caem nos COMPASSOS da musica, entao servem para qualquer faixa.
import bpy, json, math, numpy as np

R = dict(
    chamada='OUT NOW', gravadora=('GROOVE PARADISE', 'R E C O R D S'), logo='',   # logo = caminho de PNG; vazio = nome escrito
    compassos=dict(chamada=1, gravadora=1, nasce=1, final=3),                    # o cubo ocupa o que sobra
    giro=(34.0, 21.0, 47.0), giro_kick=14.0,                                     # graus por segundo (x, y, z) e tranco no kick
    veu=0.5, brilho_faces=1.8,                                                    # escurece o cenario atras dos cartoes; faces mais acesas
    cubo_pequeno=0.65, capa_larg=0.50, cartao_pop=0.07,
    trecho=4,                                                                    # compassos entre mudancas de tom
    tons=(None, (1.0, 0.45, 0.12), (0.72, 0.82, 1.0)),                           # None = cor da capa
    impacto=dict(entrada=1.0, trecho=0.55, final=0.7), decai=0.45)


def plano(P):
    """Tempos (s do clipe) de cada ato, pelos compassos da analise."""
    J = json.load(open(P.ROOT + '/lab/export/%s.full.v02.json' % P.AUDIO['slug'], encoding='utf-8'))
    d = [t - P.AUDIO['t0'] for t in J['tempo']['downbeats_s'] if t >= P.AUDIO['t0']]
    dur = P.AUDIO['seg']
    d = [t for t in d if t < dur]
    C = R['compassos']
    a = d[0]; b = d[C['chamada']]; c = d[C['chamada'] + C['gravadora']]
    i = C['chamada'] + C['gravadora'] + C['nasce']
    e = d[i]
    f = d[max(len(d) - C['final'], i + 1)]
    trechos = [t for t in d[i + R['trecho']::R['trecho']] if t < f - 1.0]
    atos = dict(chamada=a, gravadora=b, nasce=c, cubo=e, final=f, trechos=trechos, dur=dur)
    print('C5 roteiro:', {k: ([round(x, 2) for x in v] if isinstance(v, list) else round(v, 2)) for k, v in atos.items()}, flush=True)
    return atos


def canais(P, ch, A):
    """O 'impacto' (clarao e empurrao de camera) passa a cair na entrada do cubo, nos trechos e na capa final."""
    t = np.arange(ch['nf']) / P.AUDIO['fps']
    imp = np.zeros(ch['nf'], np.float32)
    for q, forca in [(A['cubo'], R['impacto']['entrada']), (A['final'], R['impacto']['final'])] + [(x, R['impacto']['trecho']) for x in A['trechos']]:
        m = t >= q
        imp[m] = np.maximum(imp[m], forca * np.exp(-(t[m] - q) / R['decai']))
    ch['drop'] = imp
    ch['in_drop'] = ((t >= A['cubo']) & (t < A['final'])).astype(np.float32)


def _emissao(nome, cor=(0.9, 0.9, 0.92), forca=1.0, imagem=None):
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = tuple(cor) + (1,); em.inputs['Strength'].default_value = forca
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    if imagem:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(imagem, check_existing=True); nt.links.new(tx.outputs['Color'], em.inputs['Color'])
    return m


def _chapa(sc, pai, nome, larg, alt, mat):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([(-larg / 2, -alt / 2, 0), (larg / 2, -alt / 2, 0), (larg / 2, alt / 2, 0), (-larg / 2, alt / 2, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new()
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l.uv = c
    me.materials.append(mat)
    ob = bpy.data.objects.new(nome, me); sc.collection.objects.link(ob); ob.parent = pai; ob.visible_shadow = False
    return ob


def _texto(sc, pai, nome, txt, tam, y, mat, forte=0.02):
    cu = bpy.data.curves.new(nome, 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = tam; cu.offset = forte * tam
    cu.materials.append(mat)
    ob = bpy.data.objects.new(nome, cu); sc.collection.objects.link(ob); ob.parent = pai; ob.location = (0, y, 0); ob.visible_shadow = False
    return ob


def cria(sc, P, cam):
    """Cartoes presos a camera (criar ANTES do zoom, para a compensacao de lente valer)."""
    raiz = bpy.data.objects.new('C5_Cartoes', None); sc.collection.objects.link(raiz); raiz.parent = cam; raiz.location = (0, 0, -1.0)
    img = bpy.data.images.load(P.CAPA, check_existing=True)
    w = R['capa_larg']
    grupos = dict(capa=[_chapa(sc, raiz, 'C5_Cartao_Capa', w, w * img.size[1] / img.size[0], _emissao('C5_M_Cartao_Capa', forca=0.92, imagem=P.CAPA))],
                  chamada=[_texto(sc, raiz, 'C5_Cartao_Chamada', R['chamada'], 0.085, 0.0, _emissao('C5_M_Chamada', forca=1.4), 0.03)])
    if R['logo']:
        im = bpy.data.images.load(R['logo'], check_existing=True)
        grupos['gravadora'] = [_chapa(sc, raiz, 'C5_Cartao_Logo', 0.40, 0.40 * im.size[1] / im.size[0], _emissao('C5_M_Logo', imagem=R['logo']))]
    else:
        m = _emissao('C5_M_Gravadora', forca=1.2)
        grupos['gravadora'] = [_texto(sc, raiz, 'C5_Cartao_Grav%d' % i, t, tam, y, m, 0.025) for i, (t, tam, y) in
                               enumerate(zip(R['gravadora'], (0.058, 0.026), (0.016, -0.04)))]
    m = bpy.data.materials.new('C5_M_Veu'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0, 0, 0, 1)
    ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = R['veu']
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs[0])
    veu = _chapa(sc, raiz, 'C5_Cartao_Veu', 2.4, 2.4, m); veu.location = (0, 0, -0.004)
    grupos['veu'] = [veu]
    return grupos


def aplica(sc, P, grupos, raiz, cubo, luz_cor, ch, A, so_cartoes=False):
    """Visibilidade por ato, cubo nascendo e girando nos 3 eixos, tom por trecho. Chamar depois das chaves de audio."""
    fps, nf = P.AUDIO['fps'], ch['nf']
    pecas = [] if so_cartoes else list(raiz.children_recursive)
    luz = cubo['luz'].data
    cor0 = tuple(luz.color)
    tranco = 0.0
    for i in range(nf):
        f, t = i + 1, i / fps
        ve = dict(capa=t < A['chamada'] or t >= A['final'], chamada=A['chamada'] <= t < A['gravadora'],
                  gravadora=A['gravadora'] <= t < A['nasce'])
        ve['veu'] = ve['capa'] or ve['chamada'] or ve['gravadora']
        tem_cubo = A['chamada'] <= t < A['final']
        for o in pecas:
            o.hide_render = o.hide_viewport = not tem_cubo
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        u = float(np.clip((t - A['nasce']) / max(A['cubo'] - A['nasce'], 0.1), 0, 1)); u = u * u * (3 - 2 * u)
        esc = (R['cubo_pequeno'] + (1 - R['cubo_pequeno']) * u) * (1 + P.CUBO['kick_punch'] * float(ch['kick'][i]))
        if not so_cartoes: raiz.scale = (esc,) * 3; raiz.keyframe_insert('scale', frame=f)
        tranco += R['giro_kick'] * float(max(ch['kick'][i] - (ch['kick'][i - 1] if i else 0), 0))
        g = max(t - A['chamada'], 0.0)
        if not so_cartoes: raiz.rotation_euler = (math.radians(R['giro'][0] * g), math.radians(R['giro'][1] * g), math.radians(R['giro'][2] * g + tranco))
        if not so_cartoes: raiz.keyframe_insert('rotation_euler', frame=f)
        pop = 1 + R['cartao_pop'] * float(ch['kick'][i])
        for nome, obs in grupos.items():
            for o in obs:
                o.hide_render = o.hide_viewport = not ve[nome]
                o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
                if nome != 'veu': o.scale = (pop,) * 3; o.keyframe_insert('scale', frame=f)
        n = sum(t >= x for x in A['trechos']) if t < A['final'] else 0
        tom = R['tons'][n % len(R['tons'])]
        if not so_cartoes: luz.color = tom or cor0; luz.keyframe_insert('color', frame=f)
