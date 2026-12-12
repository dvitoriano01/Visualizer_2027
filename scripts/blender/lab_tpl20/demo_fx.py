# Demonstracao dos efeitos novos do texto (Liquido, Glow+Sombra, Scanlines) no ico_tunel + folhas. Roda 3 jobs v0.2 (EEVEE rascunho, 540x960, 50 quadros cada) e monta:
#   - folha 4 instantes x 3 efeitos; - folha lado a lado FX Lab (Node) x Blender (+ diferenca x8) a partir da paridade (lab/fx_parity/out/cmp_*.npy).
#   blender -b --factory-startup --python demo_fx.py [-- conjunto=2]      (2: Grao, Raios, Pixelate)
import bpy, sys, os, json, subprocess, time
import numpy as np
R = 'F:/Projetos_2/Visualizer_2027'
OUT = R + '/lab/jobs_teste/demo_fx'
os.makedirs(OUT, exist_ok=True)
BIN = bpy.app.binary_path
T0, DUR = 42.733, 5.0 / 3
BASE_R = dict(v=1, text=dict(value='MIDNIGHT\nCITY', color='#ffebbf'), warp=dict(type='arc', bend=0.22), seed=7)
LAY = dict(centro_x=0, centro_y=-0.3, largura_rel=0.62, canvas_larg_rel=1.0, espaco_linha=0.85, intensidade=2.2)
EFEITOS = [
    ('A_liquido', dict(warp=dict(type='arc', bend=0.22, liquid=dict(amp=0.6, freq=2.5, speed=0.6))), dict(liquid=dict(sinal='kick', ganho=2.5))),
    ('B_glow_sombra', dict(glow=dict(on=True, color='#00f2ff', size=46, gain=2.4, pulse=0.0, speed=1.5), shadow=dict(on=True, color='#000000', x=0, y=14, blur=22, opacity=0.7)), dict(glow=dict(sinal='kick', ganho=0.9))),
    ('C_scanlines', dict(fx=dict(scanlines=dict(on=True, amount=0.55, period=6))), dict()),
]

CASOS_PARIDADE = ['liquido_arch', 'glow_sombra', 'scanlines', 'combo']
PREFIXO = 'fx_novos'
if 'conjunto=2' in sys.argv:
    PREFIXO = 'fx2'; CASOS_PARIDADE = ['grao', 'raios_warp_glow', 'pixelate', 'combo_novos']
    EFEITOS = [
        ('D_grao', dict(fx=dict(grain=dict(on=True, amount=0.6))), dict()),
        ('E_raios', dict(bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12), glow=dict(on=True, color='#00f2ff', size=30, gain=1.4, pulse=0.0, speed=1.0)), dict(glow=dict(sinal='kick', ganho=0.6))),
        ('F_pixelate', dict(fx=dict(pixelate=dict(on=True, size=0.2))), dict()),
    ]


def mescla(a, b):
    o = json.loads(json.dumps(a))
    for k, v in b.items():
        o[k] = mescla(o[k], v) if isinstance(v, dict) and isinstance(o.get(k), dict) else v
    return o


resumo = {}
for i, (nome, rec, rea) in enumerate(EFEITOS):
    sp = dict(schema='3dv.render_spec.v0.2', job_id='demo_' + nome, kind='preview_clip', template=dict(id='ico_tunel'), formato='9x16', fps=30, resolucao_pct=50, amostras=8, motor='EEVEE',
              janela=dict(t0_s=round(T0 + i * DUR, 3), dur_s=round(DUR, 3)), midia=dict(audio=R + '/lab/jobs_teste/audio/sweet.wav'),
              analise=dict(path=R + '/lab/export/SWEET_DISPOSITION__AUDIO_TEST__EDIT.full.v02.json'),
              saida=dict(pasta=OUT + '/' + nome, mux_audio=True, marca_dagua=False),
              texto=dict(receita=mescla(BASE_R, rec), fonte=dict(arquivo='C:/Windows/Fonts/impact.ttf'), layout=LAY, reacao=rea), grade=None)
    os.makedirs(OUT + '/' + nome, exist_ok=True)
    open(OUT + '/%s_spec.json' % nome, 'w').write(json.dumps(sp, indent=1))
    t = time.time()
    p = subprocess.run([BIN, '-b', '--factory-startup', '--python', R + '/scripts/blender/lab_tpl20/rodar_job.py', '--', 'spec=' + OUT + '/%s_spec.json' % nome],
                       capture_output=True, text=True, env=dict(os.environ, ZENTRAW_KEEP_FRAMES='1'))
    rs = json.load(open(OUT + '/%s/result.json' % nome)) if os.path.isfile(OUT + '/%s/result.json' % nome) else None
    resumo[nome] = dict(exit=p.returncode, wall_s=round(time.time() - t, 1), status=rs and rs['status'], erro=rs and rs.get('error'), timings=rs and rs['timings_s'], texto=rs and rs['texto'])
    print('DEMO', nome, json.dumps({k: v for k, v in resumo[nome].items() if k != 'texto'}), flush=True)
json.dump(resumo, open(OUT + '/demo_resumo_%s.json' % PREFIXO, 'w'), indent=1)


def carrega(p):
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]            # topo primeiro (sRGB codificado)


def salva(arr, p):
    h, w = arr.shape[:2]
    im = bpy.data.images.new('s', w, h, alpha=False)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(a[::-1].ravel()); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


# folha 4 instantes x 3 efeitos (linhas = efeitos)
linhas = []
for nome, _r, _e in EFEITOS:
    fdir = OUT + '/%s/frames' % nome
    fs = sorted(f for f in os.listdir(fdir) if f.startswith('f_')) if os.path.isdir(fdir) else []
    if not fs:
        continue
    idx = [int(len(fs) * q) for q in (0.08, 0.35, 0.6, 0.9)]
    linhas.append(np.concatenate([carrega(fdir + '/' + fs[i])[::2, ::2] for i in idx], 1))
if linhas:
    salva(np.concatenate(linhas, 0), R + '/renders/iterations/%s_folha_4x3.png' % PREFIXO)
# FX Lab x Blender (t = 1,13): colunas FX Lab | Blender | diferenca x8, sobre fundo cinza escuro (composicao premultiplicada)
casos = CASOS_PARIDADE
bg = np.array([0.13, 0.13, 0.15], np.float32)
rows = []
for c in casos:
    f = R + '/lab/fx_parity/out/cmp_%s_1.npy' % c
    if not os.path.isfile(f):
        continue
    ref, bl = np.load(f).astype(np.float32)
    comp = lambda x: (x[..., :3] / 255.0 + bg * (1 - x[..., 3:4] / 255.0))
    d = np.clip(np.abs(ref - bl)[..., :3] / 255.0 * 8, 0, 1)
    rows.append(np.concatenate([comp(ref), comp(bl), d], 1)[::2, ::2])
if rows:
    salva(np.concatenate(rows, 0), R + '/renders/iterations/%s_fxlab_x_blender.png' % PREFIXO)
print('DEMO_FIM')
os._exit(0)
