# Mede o ritmo continuo: 60 quadros 1080x1920 no ico_tunel com texto, pelo rodar_job.py. render/quadro INCLUI o preparo dos efeitos em numpy (grao, raios).
#   blender -b --factory-startup --python medir_ritmo.py -- [casos=eevee,cycles,eevee_todos] [quadros=60]
import bpy, sys, os, json, subprocess, time, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
R = 'F:/Projetos_2/Visualizer_2027'
kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a) if '--' in sys.argv else {}
N = int(kv.get('quadros', 60))
OUT = R + '/lab/jobs_teste/ritmo'
os.makedirs(OUT, exist_ok=True)
BASE = json.load(open(R + '/lab/jobs_teste/medidas_v02/c916_100/spec.json', encoding='utf-8'))        # mesma configuracao das medidas de 1 quadro (12 amostras, texto + grade)
TODOS = dict(v=1, text=dict(value='MIDNIGHT\nCITY', color='#ffebbf'), seed=7, warp=dict(type='arch', bend=0.3, liquid=dict(amp=0.6, freq=2.5, speed=0.6)),
             glow=dict(on=True, color='#00f2ff', size=30, gain=1.4, pulse=0.5, speed=1.5), shadow=dict(on=True), bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12),
             fx=dict(pixelate=dict(on=True, size=0.1), glitch=dict(on=True, amount=0.3, rate=10), chromatic=dict(on=True, amount=0.3), scanlines=dict(on=True, amount=0.3, period=6), grain=dict(on=True, amount=0.4)))
rel = {}
for caso in kv.get('casos', 'eevee,cycles,eevee_todos').split(','):
    sp = json.loads(json.dumps(BASE))
    sp.update(job_id='ritmo_' + caso, kind='preview_clip', motor='CYCLES' if caso.startswith('cycles') else 'EEVEE', janela=dict(t0_s=42.733, dur_s=round(N / 30.0, 4)))
    sp['saida'] = dict(pasta=OUT + '/' + caso, mux_audio=True, marca_dagua=False)
    if caso.endswith('todos'):
        sp['texto']['receita'] = TODOS
        sp['texto'].pop('trechos', None)
        sp['texto']['reacao'] = dict(liquid=dict(sinal='kick', ganho=2.5), glow=dict(sinal='kick', ganho=0.7))
    shutil.rmtree(OUT + '/' + caso, ignore_errors=True); os.makedirs(OUT + '/' + caso)
    f = OUT + '/%s_spec.json' % caso
    open(f, 'w').write(json.dumps(sp, indent=1))
    t = time.time()
    p = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python', AQUI + '/rodar_job.py', '--', 'spec=' + f], capture_output=True, text=True)
    wall = time.time() - t
    if p.returncode:
        print('RITMO_ERRO', caso, p.returncode, p.stdout[-600:], flush=True); continue
    rs = json.load(open(OUT + '/%s/result.json' % caso))
    det = json.load(open(OUT + '/%s/timings.json' % caso))['detalhe']
    rel[caso] = dict(motor=sp['motor'], quadros=rs['frames']['count'], w=rs['frames']['width'], h=rs['frames']['height'], amostras=sp['amostras'], timings_s=rs['timings_s'],
                     render_continuo_s_por_quadro=rs['timings_s']['per_frame_avg'], so_render_blender=dict(primeiro=det['por_quadro_s_primeiro'], mediana=det.get('quadro_mediana_s'), max=det.get('quadro_max_s')),
                     wall_total_s=round(wall, 1), video_bytes=os.path.getsize(rs['outputs']['video']))
    print('RITMO', caso, json.dumps(rel[caso]), flush=True)
    json.dump(rel, open(R + '/renders/iterations/ritmo_1080x1920.json', 'w'), indent=1)
print('RITMO_FIM', flush=True)
os._exit(0)
