# Monta UM template do catalogo (tpl_params.TEMPLATES) e grava .blend e/ou quadros de prova. Headless:
# blender -b --factory-startup --python build_tpl.py -- id=aneis_ciano formato=16x9 estado=6_drop png=<ABS.png> [salvar=<ABS.blend>] [pct=50]
#   estados: 1_calma 2_kick 3_caixa 4_hat 5_baixo 6_drop ; amostras=N ; motor=EEVEE|CYCLES
import bpy, sys, os, time, importlib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import tpl_params as C
import tpl_core as K

a = sys.argv[sys.argv.index('--') + 1:]
kv = dict(x.split('=', 1) for x in a if '=' in x)
spec = next(t for t in C.TEMPLATES if t['id'] == kv['id'])
formato = kv.get('formato', C.P['formato'])
if 'fog' in kv:
    C.P['fog_mult'] = float(kv['fog'])
if 'amostras' in kv:
    C.P['amostras'] = int(kv['amostras'])

bpy.ops.wm.read_factory_settings(use_empty=True)
K.render_setup(formato, kv.get('motor', C.P['motor']))
fam = importlib.import_module('fam_' + spec['familia'])
t = time.time()
_cam = fam.build(spec, formato)
try:
    import core_realismo
    core_realismo.aplicar(spec, _cam)         # camada de materiais/luz realista (HDRI, sujeira, emissao dessaturada)
except ImportError:
    pass
if kv.get('cinema', '1') != '0' and C.P.get('cinema', True):
    K.cinema(_cam, spec=spec)
print('TPL montado', spec['id'], '%.1fs' % (time.time() - t), flush=True)

est = kv.get('estado', '6_drop')
K.estado(est)
sc = bpy.context.scene
sc.frame_set(1)
if kv.get('salvar'):
    bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True)
    print('TPL salvo', kv['salvar'], flush=True)
if kv.get('png'):
    sc.render.resolution_percentage = int(kv.get('pct', 50))
    sc.render.filepath = kv['png']
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('TPL render %.1fs' % (time.time() - t), kv['png'], flush=True)
