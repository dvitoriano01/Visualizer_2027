# UM .blend por projeto (dono, 23/12): atualiza no lugar, dois formatos no mesmo arquivo, versao nova so se alguem mexeu.
#   blender -b --factory-startup --python teste_projeto.py        (sem render)
import os, sys, struct, tempfile, wave
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import bpy
import projeto_lib as PJ
n = [0, 0]


def ok(nome, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + nome, flush=True)


T = tempfile.mkdtemp(prefix='proj_').replace('\\', '/'); som = T + '/m.wav'
with wave.open(som, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\0\0' * 40000)


def cena(x):
    """Cena minima com o que complica: driver, cache ao lado, cortes de camera, imagem."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; pc = T + '/fio.pc2'
    open(pc, 'wb').write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, 3, 0.0, 1.0, 1) + struct.pack('<9f', *range(9)))
    ab = bpy.data.objects.new('AUDIO_BANDS', None); ab['kick'] = float(x); me = bpy.data.meshes.new('m'); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    o = bpy.data.objects.new('peca', me); c1, c2 = (bpy.data.objects.new(k, bpy.data.cameras.new(k)) for k in ('cam_principal', 'cam_macro'))
    for y in (ab, o, c1, c2): sc.collection.objects.link(y)
    d = o.driver_add('location', 2).driver; v = d.variables.new(); v.name, v.type = 'kick', 'SINGLE_PROP'; v.targets[0].id = ab; v.targets[0].data_path = '["kick"]'; d.expression = 'kick'
    m = o.modifiers.new('MOVE', 'MESH_CACHE'); m.cache_format, m.filepath = 'PC2', pc
    for q, c in ((1, c1), (20, c2)): sc.timeline_markers.new('corte', frame=q).camera = c
    im = bpy.data.images.new('gerada', 4, 4); im.filepath_raw, im.file_format = T + '/foto.png', 'PNG'; im.save(); bpy.data.images.remove(im)
    mt = bpy.data.materials.new('mt'); mt.use_nodes = True; me.materials.append(mt)
    for k in ('foto', 'gerada'): mt.node_tree.nodes.new('ShaderNodeTexImage').image = bpy.data.images.load(T + '/foto.png') if k == 'foto' else bpy.data.images.new(k, 4, 4)
    sc.camera = c2; return sc


arq = T + '/projetos/espiral.blend'; blends = lambda: sorted(f for f in os.listdir(T + '/projetos') if f.endswith('.blend'))
sc = cena(1); a = PJ.salva(arq, '9x16', som, 0.0, 48)
ok('grava no nome do projeto', a == arq and blends() == ['espiral.blend'])
ok('a sessao volta como estava', sc.name == 'Scene' and sc.camera.name == 'cam_macro' and sc.render.resolution_percentage == 100 and not len(sc.sequence_editor.strips) and bpy.data.objects['peca'].modifiers[0].filepath == T + '/fio.pc2')
cena(2); ok('segundo formato entra no mesmo arquivo', PJ.salva(arq, '16x9', som, 0.0, 48) == arq and blends() == ['espiral.blend'])
foto = open(T + '/foto.png', 'rb').read(); ok('a foto original fica intacta', foto[:4] == b'\x89PNG')
c, r = PJ.confere(arq); ok('duas cenas, sem defeito %s %s' % (c, r), sorted(c) == ['16x9', '9x16'] and not r)
kick = lambda f: next(o for o in bpy.data.scenes[f].objects if o.name.startswith('AUDIO_BANDS'))['kick']
alvo = lambda f: next(o for o in bpy.data.scenes[f].objects if o.name.startswith('peca')).animation_data.drivers[0].driver.variables[0].targets[0].id
ok('cada cena com os seus sinais', (kick('9x16'), kick('16x9')) == (1.0, 2.0) and all(alvo(f)['kick'] == kick(f) for f in ('9x16', '16x9')))
cena(3); PJ.salva(arq, '9x16', som, 0.0, 48); c, r = PJ.confere(arq)
ok('refazer um formato troca so a cena dele', blends() == ['espiral.blend'] and sorted(c) == ['16x9', '9x16'] and (kick('9x16'), kick('16x9')) == (3.0, 2.0) and not r)
bpy.data.scenes['9x16'].frame_end = 99; bpy.ops.wm.save_as_mainfile(filepath=arq)                       # o dono editou e salvou
antes = open(arq, 'rb').read(); cena(4); b = PJ.salva(arq, '9x16', som, 0.0, 48)
ok('arquivo editado pelo dono nao e tocado: abre _v2', b.endswith('/espiral_v2.blend') and open(arq, 'rb').read() == antes)
cena(5); ok('dai em diante atualiza a _v2', PJ.salva(arq, '16x9', som, 0.0, 48) == b and [x for x in blends() if x.endswith('.blend')] == ['espiral.blend', 'espiral_v2.blend'])
os.environ.pop('ZENTRAW_PROJETO', None)
ok('video sempre salva; quadro solto, so com o projeto dito', PJ.destino('F:/j', 't', True) == 'F:/j/projeto/t.blend' and PJ.destino('F:/j', 't', False) is None)
os.environ['ZENTRAW_PROJETO'] = arq; ok('projeto dito vale para tudo', PJ.destino('F:/j', 't', False) == arq)
ok('nao sobra arquivo de passagem', not [f for f in os.listdir(T + '/projetos') if 'gravando' in f])
print('RESUMO: %d ok, %d falhas' % tuple(n), flush=True); sys.stdout.flush(); os._exit(1 if n[1] else 0)
