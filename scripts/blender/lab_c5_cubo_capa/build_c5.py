# C5 — BUILD: reconstroi do zero a cena "cubo aceso com a capa dentro da foto 3D" (EXPERIMENT 2026-12-07) e renderiza a folha.
# "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python build_c5.py -- iter=1 [tag=beco]
#     [foto=<img>] [capa=<img>] [texto1=...] [texto2=...] [quadros=12,60,...] [pct=50] [spp=24] [t0=40] [modo=folha|blend|ambos]
# Saidas: renders/iterations/c5_iterNN_<tag>.png (folha 3x2, linha 0 = 1o quadro) + lab/c5/c5_<tag>.blend (para o video).
# Ordem: audio -> camera -> cubo/luzes -> particulas -> foto 3D (precisa da camera do quadro 1) -> texto -> seguidor -> chaves de audio.
import bpy, sys, os, time, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c5_params as P, c5_audio, c5_camera, c5_cubo, c5_particulas, c5_cenario, c5_texto, c5_fontes

a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x) if '--' in sys.argv else {}
it = int(a.get('iter', 1)); tag = a.get('tag', 'beco'); modo = a.get('modo', 'ambos')
if 'foto' in a: P.FOTO = a['foto']
if 'capa' in a: P.CAPA = a['capa']
if 'posicao' in a: P.POSICAO = a['posicao']
if 'desfoque' in a: P.LENTE['forca'] = float(a['desfoque'])
if 'giro' in a: P.PLANOS['nivel'] = int(a['giro'])
if 'close' in a: P.PLANOS['close'] = (float(a['close']),) * 2
if 'artista' in a or 'titulo' in a: P.CABECALHO = (a.get('artista', P.CABECALHO[0]), a.get('titulo', P.CABECALHO[1]))
if 'texto1' in a or 'texto2' in a: P.TEXTOS = (a.get('texto1', P.TEXTOS[0]), a.get('texto2', P.TEXTOS[1]))
if 't0' in a: P.AUDIO['t0'] = float(a['t0'])
if 'musica' in a: P.AUDIO['slug'] = a['musica']
if 'wav' in a: P.AUDIO['wav'] = a['wav']
if 'seg' in a: P.AUDIO['seg'] = float(a['seg'])
ROT = a.get('roteiro') == '1'
if ROT:
    import c5_roteiro
    P.CAM['dolly'], P.CAM['orbita'] = 0.9, (-4.0, 4.0)   # no roteiro o movimento e do cubo
    P.TEMA['capa_emit'] *= c5_roteiro.R['brilho_faces']
for k, v in a.items():   # cena_x=, cam_x=, foto_x= sobrepoem parametros (testes)
    pre, _, nome = k.partition('_')
    alvo = dict(cena=P.CENA, cam=P.CAM, foto=P.TEMA['foto']).get(pre)
    if alvo is not None and nome: alvo[nome] = int(float(v)) if isinstance(alvo.get(nome), int) else float(v)
import copy, types, c5_planos, c5_receita, c5_assunto, c5_cinema, c5_sombra, c5_cameras, c5_lente
FORMATOS = dict(v=('9x16_Reels', (1080, 1920)), h=('16x9_YouTube', (1920, 1080)))
pedidos = a.get('formatos', a.get('formato', '9x16,16x9')).replace(':', 'x').split(',')
pedidos = [k for k, (_, res) in FORMATOS.items() if '%dx%d' % ((9, 16) if k == 'v' else (16, 9)) in pedidos]


def prepara(chave):
    """Parametros proprios do formato (a foto, a camera e as legendas mudam; o cubo e o mesmo)."""
    Q = types.SimpleNamespace(**{k: copy.deepcopy(v) for k, v in vars(P).items() if k.isupper()})
    Q.RENDER['res'] = FORMATOS[chave][1]
    if chave == 'h' and 'foto_h' in a: Q.FOTO = a['foto_h']
    c5_planos.exposicao(Q); c5_receita.aplica(Q, c5_fontes.plano_de(Q)); c5_assunto.aplica(Q)
    return Q


F = [dict(chave=k, nome=FORMATOS[k][0], P=prepara(k)) for k in pedidos]
P0 = F[0]['P']                       # o primeiro formato manda no que e compartilhado (cubo, particulas, luzes)
R = dict(P.RENDER); R['pct'] = int(a.get('pct', R['pct'])); R['spp'] = int(a.get('spp', R['spp']))
if 'quadros' in a: R['quadros'] = tuple(int(q) for q in a['quadros'].split(','))
t_ini = time.time()

# ---- cena limpa
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; ch = c5_audio.canais(P0); nf = ch['nf']; print('C5 audio', ch['resumo']['picos'], 'drops', ch['resumo']['drops_no_trecho'], flush=True)
if ROT:
    A_ = c5_roteiro.plano(P0); c5_roteiro.canais(P0, ch, A_)
if sc.world is None: sc.world = bpy.data.worlds.new('C5_Mundo')
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0   # a luz vem do cubo e da foto

# ---- compartilhado: cubo, luzes do cubo e particulas
centro = Vector((0.0, P0.CENA['dist_cubo'], P0.CENA['cubo_z']))
luz_cor = tuple(P0.TEMA['luz_cor'] or c5_cubo.cor_viva(P0.CAPA)); print('C5 cor da luz (capa)', tuple(round(c, 2) for c in luz_cor), flush=True)
cubo = c5_cubo.constroi(sc, P0, luz_cor); raiz = cubo['raiz']; raiz.location = centro
cubo['contorno'].location = centro + Vector((0.0, 3.2, 3.0)); cubo['contorno'].rotation_euler = (Vector((0, -3.2, -3.0))).to_track_quat('-Z', 'Y').to_euler()
part = c5_particulas.constroi(sc, P0, centro, luz_cor)
cubo['luz'].data.color = c5_assunto.cor_da_luz(P0, luz_cor)   # so a luz sobre a foto se adapta; moldura e particulas seguem a capa
comuns_col, comuns_obj = list(sc.collection.children), list(sc.collection.objects)


def ativa(x):
    return bpy.context.temp_override(scene=x['sc'], view_layer=x['sc'].view_layers[0])


# ---- por formato (1): camera, foto 3D, legendas, luzes da foto e movimento
for n, x in enumerate(F):
    Q = x['P']
    s = sc if n == 0 else bpy.data.scenes.new(x['nome'])
    s.name = x['nome']; x['sc'] = s
    if n:
        for c in comuns_col: s.collection.children.link(c)
        for o in comuns_obj: s.collection.objects.link(o)
        s.world = sc.world
    s.render.fps = P0.AUDIO['fps']; s.frame_start, s.frame_end = 1, nf
    s.render.engine = 'CYCLES'; s.render.resolution_x, s.render.resolution_y = Q.RENDER['res']; s.render.resolution_percentage = R['pct']
    s.cycles.samples = R['spp']; s.cycles.use_denoising = R['denoise']; s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = Q.TEMA['view']; s.view_settings.look = Q.TEMA['look']; s.view_settings.exposure = Q.TEMA['exposicao']
    with ativa(x):
        cam = c5_camera.constroi(s, Q, centro, ch); x['cam'] = cam
        s.frame_set(1); fotos, info = c5_cenario.foto3d(s, Q, cam.matrix_world.copy(), cam, centro, tag + '_' + x['chave']); print('C5 foto', x['nome'], info, flush=True)
        c5_texto.constroi(s, Q, cam)
        x['cartoes'] = c5_roteiro.cria(s, Q, cam) if ROT else None
        c5_texto.anima_hud(s, Q, cam, luz_cor)
        c5_texto.formato(s, Q, cam)
        s.camera = cam; fontes = c5_fontes.constroi(s, Q, fotos, info); c5_fontes.anima(Q, fontes, ch, nf)
        alvos = fotos + [f['obj'] for f in fontes]
        emp = c5_cenario.seguidor(s, Q, cam, alvos, nf)
        passou = False
        if Q.CENA.get('multiplano'):   # o maior movimento em que o fundo nao deforma e o refeito nao aparece demais
            S = Q.CENA['_camadas']
            nos, lado = Q.CENA['_nos'], Q.CENA['_nos_lado']
            q0, q1 = nos[lado.index(min(lado))], nos[lado.index(max(lado))]      # os dois extremos do movimento
            for Q.CENA['fol'], Q.CENA['fol_frente'] in Q.CENA['multi_fol']:
                Q.CENA['fol_giro'] = 0.9
                bpy.data.objects.remove(emp)
                emp = c5_cenario.seguidor(s, Q, cam, alvos, nf)
                par = S['mod'].paralaxe(s, cam, fotos[0], S, q0, q1)
                passou = c5_receita.porta(Q, s, fotos[0], nos, Q.CENA['multi_p90'], Q.CENA['multi_acima']) and par[1] <= Q.CENA['multi_paralaxe_max']
                print('C6 seguidor fol %.2f/%.2f: paralaxe %.0f px (cartoes %.0f px) -> %s' % (Q.CENA['fol'], Q.CENA['fol_frente'], par[0], par[1], 'ok' if passou else 'demais'), flush=True)
                if passou: break
        else:
            passou = c5_receita.porta(Q, s, fotos[1], (int(nf * 0.66), nf))
        if not passou:   # regra: a foto nunca deforma
            Q.CENA['fol'], Q.CENA['fol_frente'], Q.CENA['fol_giro'] = 1.0, 1.0, 0.85
            Q.CENA['zoom'] = Q.CENA['zoom_fiel'][Q.CENA['nivel']]; Q.CENA['zoom_ini'] = Q.CENA['zoom_fiel']['ini']
            bpy.data.objects.remove(emp)
            emp = c5_cenario.seguidor(s, Q, cam, alvos, nf)
        s.frame_set(1); x['C0'] = cam.matrix_world.copy()
        x['presos'] = [(o, o.location.copy(), o.scale.copy()) for o in cam.children]   # legendas e cartoes
        x['L0'] = cam.data.lens
        x['L_hud'] = P.CAM['lens']      # as legendas foram desenhadas para a lente base; outra lente e compensada
        if Q.CENA.get('zoom'):   # zoom de lente: avanca na imagem sem deformar nada; soco no drop
            for i in range(nf):
                u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
                cam.data.lens = x['L0'] * (Q.CENA.get('zoom_ini', 1.0) + Q.CENA['zoom'] * u + 0.05 * float(ch['drop'][i])); cam.data.keyframe_insert('lens', frame=i + 1)
        x.update(fotos=fotos, fontes=fontes, alvos=alvos, emp=emp)

# ---- chaves de audio do cubo e das particulas (uma vez so, valem para os dois formatos)
C, Lz, X = P0.CUBO, P0.LUZ, P0.PART
apos = np.maximum.accumulate((ch['drop'] > 0.01).astype(np.float32)); giro_drop = C['drop_giro'] * apos * (1 - ch['drop'])
fl_a, fl_f = C['flutua']; luz = cubo['luz'].data
for i in range(nf):
    f = i + 1; e = i / max(nf - 1, 1); e = e * e * (3 - 2 * e); t = i / P0.AUDIO['fps']
    k, s_, h, b, d = (float(ch[n][i]) for n in ('kick', 'snare', 'hat', 'bass', 'drop'))
    raiz.location = centro + Vector((0, 0, fl_a * np.sin(2 * np.pi * fl_f * t)))
    raiz.rotation_euler = (np.radians(C['incl'][0] + (C['incl'][1] - C['incl'][0]) * e), 0.0,
                           np.radians(C['giro'][0] + (C['giro'][1] - C['giro'][0]) * e + giro_drop[i]))
    raiz.scale = (1 + C['kick_punch'] * k,) * 3
    for p in ('location', 'rotation_euler', 'scale'): raiz.keyframe_insert(p, frame=f)
    dj = d if d < Lz['drop_joelho'] else Lz['drop_joelho'] + 0.35 * (d - Lz['drop_joelho'])   # joelho: o drop nao lava a foto (c3)
    luz.energy = Lz['cubo'] + Lz['baixo'] * b + Lz['kick'] * k + Lz['drop'] * dj; luz.keyframe_insert('energy', frame=f)
    cubo['em_filete'].default_value = Lz['borda'] * (1 + C['snare_borda'] / Lz['borda'] * s_ + 1.5 * d); cubo['em_filete'].keyframe_insert('default_value', frame=f)
    cubo['em_fio'].default_value = 0.6 * Lz['borda'] * (1 + 0.8 * b + 1.5 * d); cubo['em_fio'].keyframe_insert('default_value', frame=f)
    cubo['em_capa'].default_value = P0.TEMA['capa_emit'] * (1 + 0.25 * k + 0.3 * d); cubo['em_capa'].keyframe_insert('default_value', frame=f)
    part['em'].default_value = X['emit'] + X['hat_emit'] * h; part['em'].keyframe_insert('default_value', frame=f)
    part['sinais'].location = (b, h, d + 0.4 * apos[i] * (1 - d)); part['sinais'].keyframe_insert('location', frame=f)

fps = P0.AUDIO['fps']
chegada = A_['cubo'] if ROT else P0.CUBO['entrada_s']
principal = int(chegada * fps) + 1
for n, x in enumerate(F):
    if ROT:
        c5_roteiro.aplica(x['sc'], x['P'], x['cartoes'], raiz, cubo, luz_cor, ch, A_, so_cartoes=n > 0)
with ativa(F[0]):
    c5_cinema.entrada(F[0]['sc'], P0, F[0]['cam'], raiz, F[0]['fotos'][0 if P0.CENA.get('multiplano') else 1], centro, nf, *((A_['nasce'], A_['cubo']) if ROT else (0.0, P0.CUBO['entrada_s'])))


# ---- brilho em volta do que e aceso (glare no compositor; iter03: o cubo parecia "colado" sem halo)
def bloom(s, G):
    try:
        ng = bpy.data.node_groups.new('C5_Comp_' + s.name, 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); rl.scene = s; gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
        for k, v in (('glare_type', G['tipo']), ('quality', 'HIGH')):
            if hasattr(gl, k): setattr(gl, k, v)
        for k, v in (('Type', G['tipo'].title()), ('Threshold', G['limiar']), ('Strength', G['forca']), ('Size', G['tamanho']), ('Saturation', G.get('sat', 1.0))):
            q = gl.inputs.get(k)
            if q is not None:
                try: q.default_value = v
                except Exception: pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], go.inputs[0])
        s.compositing_node_group = ng; s.render.use_compositing = True; return 'ok'
    except Exception as ex: return 'falhou: %r' % ex


# ---- por formato (2): camera de mao, profundidade de campo, sombra, brilho, som
visivel = (lambda f: A_['chamada'] <= (f - 1) / fps < A_['final']) if ROT else (lambda f: True)
em_foco = (lambda f: chegada <= (f - 1) / fps < A_['final']) if ROT else (lambda f: (f - 1) / fps >= chegada)
for n, x in enumerate(F):
    s, Q = x['sc'], x['P']
    with ativa(x):
        c5_cinema.tremor(s, Q, x['cam'], ch, nf)
        s.render.use_motion_blur = True; s.render.motion_blur_shutter = Q.MAO['obturador']
        if n == 0:
            c5_assunto.cabe(Q, s, x['cam'], raiz, range(int(A_['cubo'] * fps) + 1, int(A_['final'] * fps), 7) if ROT else range(int(chegada * fps), nf + 1, 5))
        ini, fim = (A_['cubo'], A_['final']) if ROT else (chegada, nf / fps)
        x['planos'] = c5_cameras.plano_de_cortes(Q, ch, nf, ini, fim) if Q.PLANOS['ligado'] else None
        c5_lente.aplica(s, Q, x, raiz, cubo['luz'], ch, nf, em_foco, principal)
        if Q.CENA['modo'] == 'paralaxe':   # a lente afastou a foto: refaz o seguimento para a paralaxe nao encolher
            c5_cenario.seguidor(s, Q, x['cam'], None, nf, emp=x['emp'], ganho=x['foto_esc'])
        if Q.CENA.get('multiplano'):
            par = Q.CENA['_camadas']['mod'].paralaxe(s, x['cam'], x['fotos'][0], Q.CENA['_camadas'], *(Q.CENA['_nos'][Q.CENA['_nos_lado'].index(f(Q.CENA['_nos_lado']))] for f in (min, max)))
            print('C6 FINAL %s: paralaxe %.0f px, cartoes %.0f px (tela 1080), modo %s' % (x['nome'], par[0], par[1], Q.CENA['modo']), flush=True)
        c5_sombra.constroi(s, Q, x['cam'], raiz, x['fotos'], cubo['luz'].data, ch, nf, principal, visivel)
        if Q.PLANOS['ligado']:
            cortes = x['planos']
            if n == 0:
                c5_cameras.segura_cubo(s, Q, raiz, cortes, nf)
            c5_cameras.constroi(s, Q, x, raiz, cortes, nf)
        if Q.RENDER.get('glare'): print('C5 glare', bloom(s, Q.RENDER['glare']), flush=True)

# ---- GPU (mesmo trecho do c3_dentro)
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(d_, 'use', d_.type == tp) for d_ in pr.devices]
        if any(d_.type == tp for d_ in pr.devices):
            for x in F: x['sc'].cycles.device = 'GPU'
            break
    except Exception: pass
print('C5 montado em %.1f s' % (time.time() - t_ini), flush=True)
os.makedirs(P.LAB, exist_ok=True)
for x in F:
    c5_texto.para_abrir(x['sc'], x['P'])   # camera, previa e som prontos para quem abrir o .blend
    x['sc'].frame_set(principal)
if modo in ('blend', 'ambos'):
    for x in F:   # o projeto entregue sai SEMPRE em tamanho cheio; pct= e spp= valem so para as folhas de conferencia
        x['sc'].render.resolution_percentage = 100; x['sc'].cycles.samples = 32
    bpy.ops.wm.save_as_mainfile(filepath=P.LAB + '/c5_%s.blend' % tag); print('C5 SALVO', P.LAB + '/c5_%s.blend' % tag, flush=True)
    if 'salvar' in a: bpy.ops.wm.save_as_mainfile(filepath=a['salvar'], copy=True); print('C5 COPIA', a['salvar'], flush=True)
if modo in ('folha', 'ambos'):
    for x in F:
        s = x['sc']; tiles = []
        s.render.resolution_percentage, s.cycles.samples = R['pct'], R['spp']
        for q in R['quadros']:
            fp = P.LAB + '/c5_%s_%s_q%04d.png' % (tag, x['chave'], q)
            with ativa(x):
                s.frame_set(q); s.render.filepath = fp; bpy.ops.render.render(write_still=True, scene=s.name)
            img = bpy.data.images.load(fp); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); tiles.append(px.reshape(h, w, 4)); bpy.data.images.remove(img)
        h, w = tiles[0].shape[:2]; g = 6; nc = min(3 if x['chave'] == 'v' else 2, len(tiles)); nl = (len(tiles) + nc - 1) // nc
        out = np.zeros((nl * h + (nl - 1) * g, nc * w + (nc - 1) * g, 4), np.float32); out[..., 3] = 1
        for i, tl in enumerate(tiles):
            y = (nl - 1 - i // nc) * (h + g); xx = (i % nc) * (w + g); out[y:y + h, xx:xx + w] = tl
        o = bpy.data.images.new('c5', out.shape[1], out.shape[0]); o.pixels.foreach_set(out.ravel())
        o.filepath_raw = P.ITER + '/c5_iter%02d_%s_%s.png' % (it, tag, x['chave']); o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
        print('C5 FOLHA', P.ITER + '/c5_iter%02d_%s_%s.png' % (it, tag, x['chave']), flush=True)
print('C5 FIM em %.0f s' % (time.time() - t_ini), flush=True)
