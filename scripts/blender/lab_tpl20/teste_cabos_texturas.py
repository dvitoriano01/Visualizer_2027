# TPL20 - provas de cabos e texturas. Headless:
#  conjuntos: blender -b --factory-startup --python teste_cabos_texturas.py -- modo=conjuntos [nomes=a,b] [gerar=1] [pct=50] [amostras=32]
#       monta cada conjunto de cabos num mini-estudio (piso molhado + parede) e grava renders/iterations/tpl20_cabos_<nome>.png
#       gerar=1 -> grava antes os ativos assets/tpl20/cabos/<nome>.blend (autoria) e prova o caminho 'ativo'
#  um:        ... -- modo=um id=aneis_ciano cabos=1 textura_rocha=1 estado=6_drop png=<ABS.png> [pct=50] [amostras=32] [formato=16x9]
#       monta UM template do catalogo com flags ligadas por override do spec (o catalogo NAO e editado)
#  Antes x depois: rodar 'um' duas vezes (flags 0/1) e juntar com modo=folha (ver fim do arquivo).
import bpy, sys, os, math, time, importlib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import tpl_params as C
import tpl_core as K

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
kv = dict(x.split('=', 1) for x in a if '=' in x)
SAIDA = C.ROOT + '/renders/iterations/'


def _flag(v):
    return v not in (None, '', '0', 'false', 'False')


def conjuntos():
    import core_cabos as CB
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if 'amostras' in kv:
        C.P['amostras'] = int(kv['amostras'])
    nomes = kv['nomes'].split(',') if kv.get('nomes') else CB.conjuntos()
    # (loc, rot, comp, camera(dx,dy,dz,dist), led)
    CFG = {
        'feixe_teto': ((0, 0, 3.2), (0, 0, 0), 14.0, (1.5, -1.0, -0.15, 9.0), True),
        'parede_corredor': ((0, 0, 1.4), (0, 0, 0), 12.0, (1.3, -1.1, 0.0, 7.0), False),
        'bandeja': ((0, 0, 1.4), (0, 0, 0), 9.0, (1.6, -1.0, 0.35, 5.5), False),
        'ponte_torres': ((0, 0, 3.0), (0, 0, 0), 12.0, (1.4, -1.1, -0.1, 10.0), True),
        'descida_plateia': ((0, 0, 0), (0, 0, 0), 6.0, (1.4, -1.6, 0.25, 8.0), False),
        'chicote_piso': ((0, 0, 0), (0, 0, 0), 10.0, (1.2, -1.3, 0.8, 6.5), False),
        'coluna': ((0, 0, 0), (0, 0, 0), 5.0, (1.2, -1.5, 0.15, 6.5), True),
    }
    for nome in nomes:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K.render_setup('16x9')
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.render.resolution_percentage = int(kv.get('pct', 50))
        pal = C.PALETAS['ciano']
        K.mundo((0.006, 0.008, 0.014), 1.0)
        piso = K.piso_molhado('piso', (0.012, 0.013, 0.017), poca=0.45)
        K.obj('piso', K.malha('piso', [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], piso), 'cenario')
        K.obj('fundo', K.malha('fundo', [(-30, 6, 0), (30, 6, 0), (30, 6, 12), (-30, 6, 12)], [(0, 3, 2, 1)],
                               K.painel_escuro('parede', (0.02, 0.022, 0.03))), 'cenario')
        if kv.get('gerar') == '1':                                     # so autoria: grava o ativo (sem render)
            p, n = CB.gera_cabos(nome, 1)
            print('ATIVO', nome, n, 'objetos', '%.0f KB' % (os.path.getsize(p) / 1024), flush=True)
            continue
        _um_conjunto(nome, CFG[nome], pal, sc, CB)


def _um_conjunto(nome, cfg, pal, sc, CB):
    loc, rot, comp, cam, led = cfg
    objs = CB.cabos(nome, loc, rot, (1, 1, 1), 0.0, comp=None if os.path.exists('%s/%s.blend' % (CB.DIR_ATIVOS, nome)) and kv.get('ativo') == '1' else comp,
                    led=(pal['alt'], 8) if led else None)
    bpy.context.view_layer.update()    # ponto de mira = centro dos objetos
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    cen = sum(pts, Vector()) / max(len(pts), 1)
    d = Vector(cam[:3]).normalized() * cam[3] * 1.5
    K.camera(cen + d, cen, '16x9', lente=26.0)
    K.luz('fill', 'AREA', cen + d * 0.6 + Vector((0, 0, 2.5)), cen, (0.75, 0.8, 1.0), '1', 350.0, (6, 6))
    K.luz('chave', 'AREA', cen + Vector((-3, -4, 5)), cen, (1.0, 0.9, 0.78), '1', 900.0, (4, 4))
    K.luz('rim', 'AREA', cen + Vector((4, 3, 2.5)), cen, pal['luz'], '1', 700.0, (3, 3))
    K.luz('rim2', 'AREA', cen + Vector((-4, 4, 1.5)), cen, pal['alt'], '1', 400.0, (3, 3))
    K.estado('6_drop')
    sc.render.filepath = SAIDA + 'tpl20_cabos_%s.png' % nome
    t = time.time(); bpy.ops.render.render(write_still=True)
    print('CABOS', nome, 'objs', len(objs), 'verts', sum(len(o.data.vertices) for o in objs if o.type == 'MESH'), '%.1fs' % (time.time() - t), flush=True)


def um():
    spec = dict(next(t for t in C.TEMPLATES if t['id'] == kv['id']))
    for chave in ('cabos', 'textura_rocha'):                           # override por spec: o catalogo nao e editado
        if chave in kv:
            spec[chave] = _flag(kv[chave])
    formato = kv.get('formato', '16x9')
    if 'amostras' in kv:
        C.P['amostras'] = int(kv['amostras'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K.render_setup(formato, 'EEVEE')
    fam = importlib.import_module('fam_' + spec['familia'])
    fam.build(spec, formato)
    K.estado(kv.get('estado', '6_drop'))
    sc = bpy.context.scene; sc.frame_set(1)
    sc.render.resolution_percentage = int(kv.get('pct', 50)); sc.render.filepath = kv['png']
    t = time.time(); bpy.ops.render.render(write_still=True)
    print('PROVA', spec['id'], 'cabos=%s rocha=%s' % (spec.get('cabos'), spec.get('textura_rocha')), '%.1fs' % (time.time() - t), flush=True)


def folha():
    """modo=folha pares=a_antes.png,a_depois.png,b_antes.png,... out=<ABS.png>: grade 2 colunas (antes | depois) por linha."""
    import numpy as np
    ps = kv['pares'].split(',')
    ims = []
    for p in ps:
        im = bpy.data.images.load(p); w, h = im.size
        x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); ims.append(x.reshape(h, w, 4))
    h, w, _ = ims[0].shape
    rows = len(ims) // 2
    S = np.zeros((h * rows, w * 2 + 8, 4), np.float32); S[:, :, 3] = 1
    for r in range(rows):
        y0 = (rows - 1 - r) * h
        S[y0:y0 + h, :w] = ims[2 * r]; S[y0:y0 + h, w + 8:] = ims[2 * r + 1]
    im = bpy.data.images.new('folha', S.shape[1], S.shape[0]); im.pixels.foreach_set(S.ravel())
    im.filepath_raw = kv['out']; im.file_format = 'PNG'; im.save()
    print('FOLHA', kv['out'], S.shape[1], 'x', S.shape[0], flush=True)


{'conjuntos': conjuntos, 'um': um, 'folha': folha}[kv.get('modo', 'conjuntos')]()
