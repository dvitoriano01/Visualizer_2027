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
if a.get('formato') in ('16x9', '16:9'): P.RENDER['res'], P.PART['n'] = (1920, 1080), int(P.PART['n'] * 0.65)   # quadro largo mostra mais particulas
if 'desfoque' in a: P.LENTE['forca'] = float(a['desfoque'])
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
import c5_planos; c5_planos.exposicao(P)
import c5_receita; c5_receita.aplica(P, c5_fontes.plano_de(P))
import c5_assunto; c5_assunto.aplica(P)   # cubo fora do assunto da foto
R = dict(P.RENDER); R['pct'] = int(a.get('pct', R['pct'])); R['spp'] = int(a.get('spp', R['spp']))
if 'quadros' in a: R['quadros'] = tuple(int(q) for q in a['quadros'].split(','))
t_ini = time.time()

# ---- cena limpa
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; ch = c5_audio.canais(P); nf = ch['nf']; print('C5 audio', ch['resumo']['picos'], 'drops', ch['resumo']['drops_no_trecho'], flush=True)
if ROT:
    import c5_roteiro; A_ = c5_roteiro.plano(P); c5_roteiro.canais(P, ch, A_)
sc.render.fps = P.AUDIO['fps']; sc.frame_start, sc.frame_end = 1, nf
sc.render.engine = 'CYCLES'; sc.render.resolution_x, sc.render.resolution_y = R['res']; sc.render.resolution_percentage = R['pct']
sc.cycles.samples = R['spp']; sc.cycles.use_denoising = R['denoise']; sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = P.TEMA['view']; sc.view_settings.look = P.TEMA['look']; sc.view_settings.exposure = P.TEMA['exposicao']
if sc.world is None: sc.world = bpy.data.worlds.new('C5_Mundo')
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0   # a luz vem do cubo e da foto

# ---- elementos
centro = Vector((0.0, P.CENA['dist_cubo'], P.CENA['cubo_z']))
cam = c5_camera.constroi(sc, P, centro, ch)
luz_cor = tuple(P.TEMA['luz_cor'] or c5_cubo.cor_viva(P.CAPA)); print('C5 cor da luz (capa)', tuple(round(c, 2) for c in luz_cor), flush=True)
cubo = c5_cubo.constroi(sc, P, luz_cor); raiz = cubo['raiz']; raiz.location = centro
cubo['contorno'].location = centro + Vector((0.0, 3.2, 3.0)); cubo['contorno'].rotation_euler = (Vector((0, -3.2, -3.0))).to_track_quat('-Z', 'Y').to_euler()
part = c5_particulas.constroi(sc, P, centro, luz_cor)
cubo['luz'].data.color = c5_assunto.cor_da_luz(P, luz_cor)   # so a luz sobre a foto se adapta; moldura e particulas seguem a capa
sc.frame_set(1); fotos, info = c5_cenario.foto3d(sc, P, cam.matrix_world.copy(), cam, centro, tag); print('C5 foto', info, flush=True)
c5_texto.constroi(sc, P, cam)
cartoes = c5_roteiro.cria(sc, P, cam) if ROT else None
c5_texto.anima_hud(sc, P, cam, luz_cor)   # estrela e globo (antes do zoom, para a compensacao de lente valer)
c5_texto.formato(sc, P, cam)
sc.camera = cam; fontes = c5_fontes.constroi(sc, P, fotos, info); c5_fontes.anima(P, fontes, ch, nf)
alvos = fotos + [f['obj'] for f in fontes]
c5_cenario.seguidor(sc, P, cam, alvos, nf)
if not c5_receita.porta(P, sc, fotos[1], (int(nf * 0.66), nf)):   # regra: a foto nunca deforma
    P.CENA['fol'], P.CENA['fol_frente'], P.CENA['fol_giro'] = 1.0, 1.0, 0.85
    P.CENA['zoom'] = P.CENA['zoom_fiel'][P.CENA['nivel']]; P.CENA['zoom_ini'] = P.CENA['zoom_fiel']['ini']
    c5_cenario.seguidor(sc, P, cam, alvos, nf)

if P.CENA.get('zoom'):   # zoom de lente: avanca na imagem sem deformar nada; soco no drop
    L0 = cam.data.lens
    presos = [(o, o.location.copy(), o.scale.copy()) for o in cam.children]
    for i in range(nf):
        u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
        cam.data.lens = L0 * (P.CENA.get('zoom_ini', 1.0) + P.CENA['zoom'] * u + 0.05 * float(ch['drop'][i])); cam.data.keyframe_insert('lens', frame=i + 1)
        k = L0 / cam.data.lens                      # texto preso a tela: compensa o zoom
        for o, p0, s0 in presos:
            o.location = (p0.x * k, p0.y * k, p0.z); o.scale = (s0.x * k, s0.y * k, s0.z)
            o.keyframe_insert('location', frame=i + 1); o.keyframe_insert('scale', frame=i + 1)

# ---- chaves de audio (kick, caixa, hat, baixo, drop) -> verbos
C, Lz, X = P.CUBO, P.LUZ, P.PART
apos = np.maximum.accumulate((ch['drop'] > 0.01).astype(np.float32)); giro_drop = C['drop_giro'] * apos * (1 - ch['drop'])
fl_a, fl_f = C['flutua']; luz = cubo['luz'].data
for i in range(nf):
    f = i + 1; e = i / max(nf - 1, 1); e = e * e * (3 - 2 * e); t = i / P.AUDIO['fps']
    k, s, h, b, d = (float(ch[n][i]) for n in ('kick', 'snare', 'hat', 'bass', 'drop'))
    raiz.location = centro + Vector((0, 0, fl_a * np.sin(2 * np.pi * fl_f * t)))
    raiz.rotation_euler = (np.radians(C['incl'][0] + (C['incl'][1] - C['incl'][0]) * e), 0.0,
                           np.radians(C['giro'][0] + (C['giro'][1] - C['giro'][0]) * e + giro_drop[i]))
    raiz.scale = (1 + C['kick_punch'] * k,) * 3
    for p in ('location', 'rotation_euler', 'scale'): raiz.keyframe_insert(p, frame=f)
    dj = d if d < Lz['drop_joelho'] else Lz['drop_joelho'] + 0.35 * (d - Lz['drop_joelho'])   # joelho: o drop nao lava a foto (c3)
    luz.energy = Lz['cubo'] + Lz['baixo'] * b + Lz['kick'] * k + Lz['drop'] * dj; luz.keyframe_insert('energy', frame=f)
    cubo['em_filete'].default_value = Lz['borda'] * (1 + C['snare_borda'] / Lz['borda'] * s + 1.5 * d); cubo['em_filete'].keyframe_insert('default_value', frame=f)
    cubo['em_fio'].default_value = 0.6 * Lz['borda'] * (1 + 0.8 * b + 1.5 * d); cubo['em_fio'].keyframe_insert('default_value', frame=f)
    cubo['em_capa'].default_value = P.TEMA['capa_emit'] * (1 + 0.25 * k + 0.3 * d); cubo['em_capa'].keyframe_insert('default_value', frame=f)
    part['em'].default_value = X['emit'] + X['hat_emit'] * h; part['em'].keyframe_insert('default_value', frame=f)
    part['sinais'].location = (b, h, d + 0.4 * apos[i] * (1 - d)); part['sinais'].keyframe_insert('location', frame=f)

if ROT: c5_roteiro.aplica(sc, P, cartoes, raiz, cubo, luz_cor, ch, A_)
import c5_cinema
c5_cinema.entrada(sc, P, cam, raiz, fotos[1], centro, nf, *((A_['nasce'], A_['cubo']) if ROT else (0.0, P.CUBO['entrada_s'])))
c5_cinema.tremor(sc, P, cam, ch, nf)
import c5_sombra
c5_sombra.constroi(sc, P, cam, raiz, fotos, cubo['luz'].data, ch, nf, int((A_['cubo'] if ROT else P.CUBO['entrada_s']) * P.AUDIO['fps']) + 1,
                   (lambda f: A_['chamada'] <= (f - 1) / P.AUDIO['fps'] < A_['final']) if ROT else (lambda f: True))
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = P.MAO['obturador']
c5_assunto.cabe(P, sc, cam, raiz, range(int(A_['cubo'] * P.AUDIO['fps']) + 1, int(A_['final'] * P.AUDIO['fps']), 7) if ROT else range(int(P.CUBO['entrada_s'] * P.AUDIO['fps']), nf + 1, 5))   # projecao medida: o cubo nunca sai da area util

# ---- brilho em volta do que e aceso (glare no compositor; iter03: o cubo parecia "colado" sem halo)
def bloom(sc, G):
    try:
        ng = bpy.data.node_groups.new('C5_Comp', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
        for k, v in (('glare_type', G['tipo']), ('quality', 'HIGH')):
            if hasattr(gl, k): setattr(gl, k, v)
        for k, v in (('Type', G['tipo'].title()), ('Threshold', G['limiar']), ('Strength', G['forca']), ('Size', G['tamanho']), ('Saturation', G.get('sat', 1.0))):
            s = gl.inputs.get(k)
            if s is not None:
                try: s.default_value = v
                except Exception: pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], go.inputs[0])
        sc.compositing_node_group = ng; sc.render.use_compositing = True; return 'ok'
    except Exception as ex: return 'falhou: %r' % ex


if P.RENDER.get('glare'): print('C5 glare', bloom(sc, P.RENDER['glare']), flush=True)

# ---- GPU (mesmo trecho do c3_dentro)
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
print('C5 montado em %.1f s; dispositivo %s' % (time.time() - t_ini, sc.cycles.device), flush=True)
os.makedirs(P.LAB, exist_ok=True)
import c5_lente
c5_lente.aplica(P, tag, ch, nf, A_['cubo'] if ROT else float(np.argmax(ch['drop'])) / P.AUDIO['fps'])
c5_texto.para_abrir(sc, P)   # camera, previa e som prontos para quem abrir o .blend
if modo in ('blend', 'ambos'):
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=P.LAB + '/c5_%s.blend' % tag); print('C5 SALVO', P.LAB + '/c5_%s.blend' % tag, flush=True)
    if 'salvar' in a: bpy.ops.wm.save_as_mainfile(filepath=a['salvar'], copy=True); print('C5 COPIA', a['salvar'], flush=True)
if modo in ('folha', 'ambos'):
    tiles = []; tq = []
    for q in R['quadros']:
        t1 = time.time(); sc.frame_set(q); fp = P.LAB + '/c5_%s_q%04d.png' % (tag, q); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tq.append(time.time() - t1)
        img = bpy.data.images.load(fp); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); tiles.append(px.reshape(h, w, 4)); bpy.data.images.remove(img)
    h, w = tiles[0].shape[:2]; g = 6; nc = min(3, len(tiles)); nl = (len(tiles) + nc - 1) // nc
    out = np.zeros((nl * h + (nl - 1) * g, nc * w + (nc - 1) * g, 4), np.float32); out[..., 3] = 1
    for i, tl in enumerate(tiles):
        y = (nl - 1 - i // nc) * (h + g); x = (i % nc) * (w + g); out[y:y + h, x:x + w] = tl
    o = bpy.data.images.new('c5', out.shape[1], out.shape[0]); o.pixels.foreach_set(out.ravel())
    o.filepath_raw = P.ITER + '/c5_iter%02d_%s.png' % (it, tag); o.file_format = 'PNG'; o.save()
    o.scale(out.shape[1] // 3, out.shape[0] // 3); o.filepath_raw = P.LAB + '/c5_iter%02d_%s_mini.png' % (it, tag); o.save()   # so para conferir (economia)
    print('C5 FOLHA', P.ITER + '/c5_iter%02d_%s.png' % (it, tag), 'quadros', R['quadros'], 's/quadro', [round(x, 1) for x in tq], flush=True)
print('C5 FIM em %.0f s' % (time.time() - t_ini), flush=True)
