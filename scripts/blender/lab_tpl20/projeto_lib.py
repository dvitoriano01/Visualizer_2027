# REGRA do dono (21/12 e 23/12): "todo projeto de video montado no Blender, tem que ter o arquivo .blend para eu conferir ou editar".
# "Nao crie varios arquivos de um mesmo projeto. Atualize o original ou versione quando necessario" (23/12).
#   UM .blend por projeto. Cada formato e uma cena dentro dele (9x16, 16x9): refazer um formato troca so a cena dele.
#   Versao nova (_v2, _v3...) so quando atualizar apagaria trabalho: o arquivo foi salvo por outra pessoa ou programa depois da nossa ultima gravacao.
# Imagens, fontes e musica vao dentro; animacao em cache e sequencias, na pasta <nome>_arquivos ao lado, por caminho relativo (mover os dois juntos).
# ZENTRAW_PROJETO = caminho do .blend do projeto. Sem ela: video salva em <pasta do job>/projeto/<template>.blend; quadro solto de teste nao salva. "0" desliga.
# O arquivo leva a musica e a foto dentro: em job de cliente vale a regra do audio efemero (some com a pasta do job).
# FICA DE FORA, porque entra depois do render: o acabamento da capa (overlays, grao), a marca "feito com Zentraw", o texto que reage do ico_tunel e a LUT do pedido.
# ORIGEM: Zentraw_2027/labs/artstudio-spike/scripts/ponte/projeto.py (21/12), portado; serve a todas as familias do rodar_job.py.
import json, os, re, shutil, subprocess, sys
import bpy


def destino(pasta_job, template, video):
    """Caminho do .blend do projeto, ou None se nao e para salvar."""
    v = os.environ.get('ZENTRAW_PROJETO', '')
    if v == '0' or (not v and not video): return None
    if v and not (os.path.isabs(v) and v.lower().endswith('.blend')): raise ValueError('ZENTRAW_PROJETO deve ser um caminho absoluto .blend')
    return (v or os.path.join(pasta_job, 'projeto', template + '.blend')).replace('\\', '/')


_marca = lambda arq: [os.path.getsize(arq), os.stat(arq).st_mtime_ns]
_solta = lambda arq: arq[:-6] + '_arquivos'


def _nosso(arq):
    """O arquivo esta como o motor deixou?"""
    try: return json.load(open(_solta(arq) + '/motor.json', encoding='utf-8'))['marca'] == _marca(arq)
    except Exception: return False


def versao(arq):
    """(arquivo a gravar, arquivo de onde vem os outros formatos ou None). Atualiza a versao mais nova se ninguem mexeu nela; senao, abre a seguinte."""
    pasta, base = os.path.dirname(arq), os.path.basename(arq)[:-6]; n = {}
    for f in (os.listdir(pasta) if os.path.isdir(pasta) else ()):
        m = re.fullmatch(re.escape(base) + r'(?:_v(\d+))?\.blend', f)
        if m: n[int(m.group(1) or 1)] = '%s/%s' % (pasta, f)
    if not n: return arq, None
    u = max(n)
    return (n[u], n[u]) if _nosso(n[u]) else ('%s/%s_v%d.blend' % (pasta, base, u + 1), None)


def _musica(sc, audio, t0, nf):
    ed = sc.sequence_editor or sc.sequence_editor_create()
    ja = [x for x in ed.strips if x.type == 'SOUND']                   # o ico_tunel ja nasce com a musica: so vai para dentro do arquivo
    if ja: ja[0].sound.pack(); return None
    fora = int(round(t0 * sc.render.fps)); s = ed.strips.new_sound('MUSICA', audio, 1, 1 - fora)
    s.frame_offset_start, s.frame_final_end = fora, nf + 1
    s.sound.pack()
    return s


def salva(arq, formato, audio, t0, nf):
    """Grava a cena montada como a cena `formato` do projeto e devolve a sessao como estava. Devolve o caminho do .blend gravado."""
    arq, antigo = versao(arq); sc = bpy.context.scene; pasta = os.path.dirname(arq); novo = arq[:-6] + '.gravando.blend'
    solta = os.path.basename(_solta(arq)) + '/' + formato; os.makedirs(pasta, exist_ok=True)
    volta, faixa, quadro, cam = [], None, sc.frame_current, sc.camera

    def troca(dono, campo, valor):
        volta.append((dono, campo, getattr(dono, campo))); setattr(dono, campo, valor)

    def leva(origem, sub=''):
        para = os.path.join(pasta, solta, sub); os.makedirs(para, exist_ok=True); shutil.copy2(origem, para)
        return '//' + '/'.join(x for x in (solta, sub, os.path.basename(origem)) if x)

    try:
        troca(sc, 'name', formato)
        for o in bpy.data.objects:
            for m in o.modifiers:
                if m.type == 'MESH_CACHE' and m.filepath: troca(m, 'filepath', leva(bpy.path.abspath(m.filepath)))
        for im in bpy.data.images:
            orig = bpy.path.abspath(im.filepath) if im.filepath else ''
            if im.source == 'SEQUENCE':
                dir_, sub = os.path.dirname(orig), bpy.path.clean_name(im.name) + '_' + os.path.basename(os.path.dirname(orig))
                for f in sorted(os.listdir(dir_)):
                    if f.endswith('.png'): leva(os.path.join(dir_, f), sub)
                troca(im, 'filepath', '//%s/%s/%s' % (solta, sub, os.path.basename(orig)))
            elif im.source == 'FILE' and not im.packed_file and os.path.isfile(orig): im.pack()
        for f in bpy.data.fonts:
            if f.filepath and f.filepath != '<builtin>' and not f.packed_file: f.pack()
        for c, v in (('resolution_percentage', 100), ('filepath', '//render/')): troca(sc.render, c, v)
        if sc.render.engine == 'CYCLES': troca(sc.cycles, 'samples', max(64, sc.cycles.samples))
        for c, v in (('frame_start', 1), ('frame_end', nf), ('sync_mode', 'AUDIO_SYNC')): troca(sc, c, v)
        sc.frame_set(1)
        marcas = sorted((m for m in sc.timeline_markers if m.camera), key=lambda m: m.frame)
        if marcas: sc.camera = marcas[0].camera
        faixa = _musica(sc, audio, t0, nf)
        for w in bpy.data.screens:                                    # abre ja pela camera, com os materiais
            for area in w.areas:
                if area.type == 'VIEW_3D':
                    area.spaces[0].region_3d.view_perspective = 'CAMERA'; area.spaces[0].shading.type = 'MATERIAL'
        bpy.ops.wm.save_as_mainfile(filepath=novo, copy=True, compress=True, relative_remap=False)
    finally:
        if faixa:
            som = faixa.sound; sc.sequence_editor.strips.remove(faixa); bpy.data.sounds.remove(som)
        for dono, campo, valor in reversed(volta): setattr(dono, campo, valor)
        sc.frame_set(quadro); sc.camera = cam                          # nesta ordem: frame_set troca a camera pelo marcador
    if antigo:                                                        # traz do projeto as cenas dos outros formatos
        r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python', os.path.abspath(__file__), '--', 'junta', novo, antigo, formato], capture_output=True, text=True, timeout=300)
        if 'JUNTOU' not in r.stdout: raise RuntimeError('nao juntei os formatos (o projeto anterior ficou como estava; o novo esta em %s): %s' % (novo, (r.stdout + r.stderr)[-300:]))
    if os.path.exists(novo + '1'): os.remove(novo + '1')               # copia de seguranca que o proprio Blender deixa
    os.replace(novo, arq); os.makedirs(_solta(arq), exist_ok=True)
    json.dump(dict(marca=_marca(arq)), open(_solta(arq) + '/motor.json', 'w', encoding='utf-8'))
    return arq


def junta(novo, antigo, formato):
    bpy.ops.wm.open_mainfile(filepath=novo); principal = bpy.context.scene.name
    with bpy.data.libraries.load(antigo, link=False) as (tem, quer): quer.scenes = [c for c in tem.scenes if c != formato]
    for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
    bpy.context.window.scene = bpy.data.scenes[principal]
    bpy.ops.wm.save_as_mainfile(filepath=novo, compress=True, relative_remap=False); print('JUNTOU', [c.name for c in bpy.data.scenes], flush=True)


def confere(arq):
    """Abre o .blend e devolve (cenas, defeitos). Sem defeito = abre, toca e edita. Descarta a cena atual."""
    bpy.ops.wm.open_mainfile(filepath=arq); ruim, raiz = [], os.path.dirname(arq)
    for sc in bpy.data.scenes:
        sons = [s for s in (sc.sequence_editor.strips if sc.sequence_editor else []) if s.type == 'SOUND']
        if len(sons) != 1 or not sons[0].sound.packed_file: ruim.append(sc.name + ': sem a musica dentro do arquivo')
        cams = [m.camera for m in sc.timeline_markers if m.camera] or [sc.camera]
        if not all(c and c.name in sc.objects for c in cams): ruim.append(sc.name + ': corte sem camera da propria cena')
    for im in bpy.data.images:
        if im.source == 'FILE' and im.filepath and not im.packed_file and im.users: ruim.append('imagem fora do arquivo: ' + im.name)
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'MESH_CACHE' and not (m.filepath.startswith('//') and os.path.isfile(os.path.join(raiz, m.filepath[2:]))): ruim.append('cache fora da pasta: %s %s' % (o.name, m.filepath))
    if bpy.data.libraries: ruim.append('depende de outro .blend: %s' % [x.filepath for x in bpy.data.libraries])
    for col in (bpy.data.objects, bpy.data.lights, bpy.data.cameras, bpy.data.node_groups, bpy.data.materials, bpy.data.worlds):
        for x in col:
            for y in (x, getattr(x, 'node_tree', None)):
                for d in (y.animation_data.drivers if y and y.animation_data else ()):
                    if not d.driver.is_valid: ruim.append('ligacao quebrada: %s %s' % (x.name, d.data_path))
    return [c.name for c in bpy.data.scenes], ruim


if __name__ == '__main__' and 'junta' in sys.argv: junta(*sys.argv[sys.argv.index('junta') + 1:][:3])
