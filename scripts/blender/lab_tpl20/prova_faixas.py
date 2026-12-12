# Prova do render por faixa: job inteiro x duas faixas (processos separados; a 2a FALHA no meio e e retomada) x juncao. Compara os PNGs quadro a quadro.
#   blender -b --factory-startup --python prova_faixas.py -- [motor=EEVEE|CYCLES] [quadros=45] [corte=22]
import bpy, sys, os, json, subprocess, time, shutil, hashlib
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
R = 'F:/Projetos_2/Visualizer_2027'
kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a) if '--' in sys.argv else {}
MOTOR = kv.get('motor', 'EEVEE'); N = int(kv.get('quadros', 45)); CORTE = int(kv.get('corte', N // 2))
OUT = R + '/lab/jobs_teste/prova_faixas/' + MOTOR.lower()
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
BIN = bpy.app.binary_path
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import faixas_lib as FX
QUEBRA = CORTE + 1 + (N - CORTE) // 2      # quadro em que a 2a parte falha de proposito na primeira tentativa
# todos os efeitos dependentes de tempo ligados de uma vez: liquido com velocidade reagindo ao kick, glow no kick, raios, grao, glitch, chromatic, scanlines
RECEITA = dict(v=1, text=dict(value='MIDNIGHT\nCITY', color='#ffebbf'), seed=7, warp=dict(type='arch', bend=0.3, liquid=dict(amp=0.6, freq=2.5, speed=0.6)),
               glow=dict(on=True, color='#00f2ff', size=30, gain=1.4, pulse=0.5, speed=1.5), bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12),
               fx=dict(glitch=dict(on=True, amount=0.3, rate=10), chromatic=dict(on=True, amount=0.3), scanlines=dict(on=True, amount=0.3, period=6), grain=dict(on=True, amount=0.4)))


def spec(nome):
    return dict(schema='3dv.render_spec.v0.2', job_id='faixas', kind='preview_clip', template=dict(id='ico_tunel'), formato='9x16', fps=30, resolucao_pct=50, amostras=8, motor=MOTOR,
                janela=dict(t0_s=42.733, dur_s=round(N / 30.0, 4)), midia=dict(audio=R + '/lab/jobs_teste/audio/sweet.wav'),
                analise=dict(path=R + '/lab/export/SWEET_DISPOSITION__AUDIO_TEST__EDIT.full.v02.json'),
                saida=dict(pasta=OUT + '/' + nome, mux_audio=True, marca_dagua=False),
                texto=dict(receita=RECEITA, fonte=dict(arquivo='C:/Windows/Fonts/impact.ttf'), layout=dict(centro_x=0, centro_y=-0.3, largura_rel=0.62, espaco_linha=0.85, intensidade=2.2),
                           reacao=dict(liquid=dict(sinal='kick', ganho=2.5), glow=dict(sinal='kick', ganho=0.7))), grade=None)


def roda(nome, faixa=None, falha=None, esperado=0):
    os.makedirs(OUT + '/' + nome, exist_ok=True)
    f = OUT + '/%s_spec.json' % nome
    open(f, 'w').write(json.dumps(spec(nome)))
    env = dict(os.environ, ZENTRAW_KEEP_FRAMES='1')
    env.pop('ZENTRAW_FAIXA', None); env.pop('ZENTRAW_FALHA_SIMULADA', None)
    if faixa:
        env['ZENTRAW_FAIXA'] = faixa
    if falha:
        env['ZENTRAW_FALHA_SIMULADA'] = falha
    t = time.time()
    p = subprocess.run([BIN, '-b', '--factory-startup', '--python', AQUI + '/rodar_job.py', '--', 'spec=' + f], capture_output=True, text=True, env=env)
    print('RODOU', nome, faixa or 'inteiro', 'exit', p.returncode, 'wall %.1fs' % (time.time() - t), flush=True)
    if p.returncode != esperado:
        print(p.stdout[-800:]); os._exit(1)
    return FX.pasta_parte(OUT + '/' + nome, *FX.faixa_texto(faixa)) if faixa else OUT + '/' + nome + '/frames'


def carrega(p):
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a


inteiro = roda('inteiro')
p1 = roda('parte1', '1:%d' % CORTE)
p2 = roda('parte2', '%d:%d' % (CORTE + 1, N), falha='quadro:%d' % QUEBRA, esperado=4)
falhou = FX.le_estado(p2)
roda('parte2', '%d:%d' % (CORTE + 1, N))                       # retomada: o mesmo comando, so os quadros que faltam
retomou = FX.le_estado(p2)
inteiro2 = roda('inteiro2')             # controle: o MESMO job inteiro de novo (mede o ruido entre execucoes, ex.: dither do PNG)
iguais, pior, media = 0, 0.0, 0.0
difs = []
for q in range(1, N + 1):
    n = 'f_%05d.png' % q
    d = np.abs(carrega(inteiro + '/' + n) - carrega((p1 if q <= CORTE else p2) + '/' + n)) * 255
    m = float(d.max()); iguais += m == 0; pior = max(pior, m); media += float(d.mean()) / N
    if m > 0:
        difs.append((q, round(m, 1), round(float(d.mean()), 4)))
rr = [np.abs(carrega(inteiro + '/f_%05d.png' % q) - carrega(inteiro2 + '/f_%05d.png' % q)) * 255 for q in range(1, N + 1)]
ruido = dict(pior=round(float(max(d.max() for d in rr)), 2), media=round(float(sum(d.mean() for d in rr) / N), 5))
# controle: a metrica enxerga mudanca de um quadro para o seguinte
ctrl = float((np.abs(carrega(inteiro + '/f_%05d.png' % CORTE) - carrega(inteiro + '/f_%05d.png' % (CORTE + 1))) * 255).mean())
video = OUT + '/juntado.mp4'
j = subprocess.run([BIN, '-b', '--factory-startup', '--python', AQUI + '/junta_faixas.py', '--', 'pasta=' + OUT + '/juntado', 'saida=' + video, 'partes=%s,%s' % (p2, p1)], capture_output=True, text=True)
res = json.load(open(OUT + '/juntado/result.json', encoding='utf-8'))
print([l for l in j.stdout.splitlines() if l.startswith('JUNTA_')], flush=True)
rel = dict(motor=MOTOR, quadros=N, corte=CORTE, quadros_identicos=int(iguais), pior_dif_255=round(pior, 2), dif_media_255=round(media, 5),
           controle_quadros_vizinhos_255=round(ctrl, 2), ruido_inteiro_x_inteiro_255=ruido, diferentes=difs[:12], junta_exit=j.returncode,
           retomada=dict(quebrou_no_quadro=QUEBRA, antes=dict(status=falhou['status'], feitos=falhou['feitos'], total=falhou['total']),
                         depois=dict(status=retomou['status'], reaproveitados=retomou['reaproveitados'], tentativas=retomou['tentativas'])),
           result_json=dict(status=res['status'], frames=res['frames'], timings_s=res['timings_s'], texto_glitch_quadros=(res.get('texto') or {}).get('glitch_quadros_ativos'),
                            grade=res.get('grade'), chaves=sorted(res)),
           mp4_inteiro_bytes=os.path.getsize(OUT + '/inteiro/faixas.mp4'), mp4_juntado_bytes=os.path.getsize(video) if os.path.isfile(video) else None)
json.dump(rel, open(R + '/renders/iterations/faixas_prova_%s.json' % MOTOR.lower(), 'w'), indent=1)
print('PROVA ' + json.dumps(rel), flush=True)
for d in (inteiro, p1, p2, inteiro2, OUT + '/inteiro/partes'):      # quadros temporarios fora (disco)
    shutil.rmtree(d, ignore_errors=True)
os._exit(0)
