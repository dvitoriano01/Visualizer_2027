# Junta os quadros renderizados por faixa (rodar_job.py com ZENTRAW_FAIXA) e codifica o mp4 com o MESMO encode do motor.
#   blender -b --factory-startup --python junta_faixas.py -- saida=<video.mp4> partes=<pasta_frames_1>,<pasta_frames_2>,...
import bpy, sys, os, json, shutil, tempfile, importlib.util
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import mp4_util
sp_ = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
RJ = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(RJ)
kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a)


def falha(msg):
    print('JUNTA_ERRO ' + msg, flush=True); os._exit(2)


partes = []
for p in kv['partes'].split(','):
    f = os.path.join(p, 'faixa.json')
    if not os.path.isfile(f):
        falha('sem faixa.json em ' + p)
    partes.append((json.load(open(f, encoding='utf-8')), p))
partes.sort(key=lambda x: x[0]['ini'])
ref = partes[0][0]; prox = 1
for info, p in partes:
    if any(info[k] != ref[k] for k in ('nf', 'fps', 'w', 'h', 'audio', 't0', 'mux_audio', 'marca', 'job_id')):
        falha('partes de jobs diferentes: ' + p)
    if info['ini'] != prox:
        falha('faixas com buraco ou sobreposicao no quadro %d' % prox)
    prox = info['fim'] + 1
if prox != ref['nf'] + 1:
    falha('faltam quadros a partir do %d' % prox)
saida = os.path.abspath(kv['saida']).replace('\\', '/')
tmp = tempfile.mkdtemp(prefix='junta_', dir=os.path.dirname(saida))
try:
    for info, p in partes:
        for q in range(info['ini'], info['fim'] + 1):
            n = 'f_%05d.png' % q
            if not os.path.isfile(os.path.join(p, n)):
                falha('quadro ausente: ' + os.path.join(p, n))
            os.link(os.path.join(p, n), os.path.join(tmp, n))        # hardlink: nao duplica os quadros no disco
    RJ.encode(tmp.replace('\\', '/'), ref['nf'], ref['fps'], ref['w'], ref['h'], ref['audio'], ref['t0'], saida, ref['mux_audio'], ref['marca'])
    mp4_util.faststart(saida)
    print('JUNTA_OK ' + json.dumps(dict(video=saida, quadros=ref['nf'], partes=len(partes), bytes=os.path.getsize(saida))), flush=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
os._exit(0)
