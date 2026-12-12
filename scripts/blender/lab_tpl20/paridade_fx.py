# Paridade dos efeitos do texto: FX Lab (Node, renderCPU) x Blender (shader + compositor), mesmo bitmap de entrada, canvas inteiro NxN, view Raw (valores crus).
#   blender -b --factory-startup --python paridade_fx.py -- [saida=<pasta>] [N=512] [casos=a,b,c]
# Mede por caso e instante: erro medio/maximo por canal (0..255, em RGBA PRE-MULTIPLICADO) e IoU do alfa (limiar 0,5).
import bpy, sys, os, json, subprocess, hashlib, copy, time
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import texto_fx_lib as T
import texto_fx_efeitos as FE
kv = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a) if '--' in sys.argv else {}
SAIDA = kv.get('saida', 'F:/Projetos_2/Visualizer_2027/lab/fx_parity/out').replace('\\', '/')
N = int(kv.get('N', 512)); FILTRO = kv['casos'].split(',') if 'casos' in kv else None
os.makedirs(SAIDA, exist_ok=True)
COR_TXT = '#ffe6b3'
FONTE = 'C:/Windows/Fonts/impact.ttf'
TS = [0.37, 1.13, 2.9]
BASE = dict(v=1, text=dict(value='MIDNIGHT\nCITY', color=COR_TXT), warp=dict(type='arc', bend=0), seed=7)
CASOS = {
    'liquido': (dict(warp=dict(type='arc', bend=0, liquid=dict(amp=0.7, freq=2.5, speed=0.4))), TS),
    'liquido_arch': (dict(warp=dict(type='arch', bend=0.5, liquid=dict(amp=0.5, freq=3.0, speed=1.0))), TS),
    'chromatic': (dict(fx=dict(chromatic=dict(on=True, amount=0.5))), TS),
    'glitch': (dict(fx=dict(glitch=dict(on=True, amount=0.5, rate=10))), TS),
    'glow_sombra': (dict(glow=dict(on=True, color='#00f2ff', size=46, gain=2.4, pulse=0.6, speed=1.2), shadow=dict(on=True, color='#000000', x=0, y=14, blur=22, opacity=0.6)), TS),
    'scanlines': (dict(fx=dict(scanlines=dict(on=True, amount=0.45, period=6))), TS),
    'pixelate': (dict(fx=dict(pixelate=dict(on=True, size=0.4))), TS),
    'grao': (dict(fx=dict(grain=dict(on=True, amount=0.6))), TS),
    'raios': (dict(bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12)), TS),
    'raios_warp_glow': (dict(warp=dict(type='arch', bend=0.5), bolts=dict(on=True, color='#ff2bd6', count=4, intensity=0.5, rate=12), glow=dict(on=True, color='#ff2bd6', size=24, gain=1.4)), TS),
    'combo_novos': (dict(bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12), fx=dict(pixelate=dict(on=True, size=0.2), glitch=dict(on=True, amount=0.4, rate=10), chromatic=dict(on=True, amount=0.3), grain=dict(on=True, amount=0.4))), TS),
    'combo': (dict(glow=dict(on=True, color='#ff2bd6', size=30, gain=2.0, pulse=0.5, speed=2), fx=dict(glitch=dict(on=True, amount=0.4, rate=10), chromatic=dict(on=True, amount=0.4), scanlines=dict(on=True, amount=0.3, period=5))), TS),
}


def merge(a, b):
    o = copy.deepcopy(a)
    for k, v in b.items():
        o[k] = merge(o.get(k, {}), v) if isinstance(v, dict) and isinstance(o.get(k), dict) else v
    return o


# bitmap do texto (alfa em 8 bits, como o FX Lab) -> RGBA8 cru para o Node
tx = dict(conteudo='MIDNIGHT\nCITY', fonte=FONTE, largura_rel=0.80, espaco_linha=0.85)
alfa, info, img0 = T.renderiza_bitmap(tx, N, SAIDA + '/bitmap_tmp.png')
a8 = np.round(alfa * 255).astype(np.uint8)
cor8 = [int(COR_TXT[i:i + 2], 16) for i in (1, 3, 5)]
rgba = np.zeros((N, N, 4), np.uint8); rgba[..., :3] = cor8; rgba[..., 3] = a8
open(SAIDA + '/bitmap.rgba', 'wb').write(rgba.tobytes())
alfa8 = a8.astype(np.float32) / 255.0
nomes = [n for n in CASOS if (FILTRO is None or n in FILTRO)]
bx = info['bbox_norm']['x']
GEO = dict(cx=N / 2, cy=N / 2, tw=(bx[1] - bx[0]) / 2 * N, th=info['escala'] * N / 2)
casos_json = dict(N=N, geo=GEO, bitmap=SAIDA + '/bitmap.rgba', casos=[dict(nome=n, receita=merge(BASE, CASOS[n][0]), ts=CASOS[n][1]) for n in nomes])
open(SAIDA + '/casos.json', 'w').write(json.dumps(casos_json))
p = subprocess.run(['node', AQUI + '/gerar_referencia_fx.mjs', SAIDA + '/casos.json', SAIDA + '/ref'], capture_output=True, text=True)
print(p.stdout.strip()[:400], p.stderr.strip()[:400], flush=True)
if p.returncode:
    os._exit(2)
manif = json.load(open(SAIDA + '/ref/referencia_manifesto.json'))

# bitmap no Blender: alfa quantizada em 8 bits; RGB = cor do texto (aplicada no shader, intensidade 1)
im = bpy.data.images.new('bm8', N, N, alpha=True, float_buffer=True)
bmp = np.ones((N, N, 4), np.float32); bmp[..., 3] = alfa8
im.pixels.foreach_set(bmp[::-1].ravel()); im.alpha_mode = 'STRAIGHT'
cor = [c / 255.0 for c in cor8]
res = {}
FIX = dict(canvas_larg_rel=1.0, centro_x=0.0, centro_y=0.0, largura_rel=0.8)


def limpa():
    for sc in list(bpy.data.scenes):
        if sc.name.startswith(('pf_',)):
            bpy.data.scenes.remove(sc)
    for ng in list(bpy.data.node_groups):
        bpy.data.node_groups.remove(ng)


for nome in nomes:
    limpa()
    receita = merge(BASE, CASOS[nome][0])
    spec = dict(receita=receita, fonte=dict(arquivo=FONTE), layout=dict(centro_x=0, centro_y=0, largura_rel=0.8, canvas_larg_rel=1.0, intensidade=1.0, cor=cor))
    msgs = []
    cfg = T.normaliza_texto(spec, lambda m: (_ for _ in ()).throw(RuntimeError(m)), None)
    wd = cfg['warps'][0]
    if kv.get('conv', '1') == '1':
        wd['conv'] = dict(dest=N, src=N)
    blt = cfg.get('bolts')
    imr = T.imagem_pm('pm_' + nome, N) if blt else im
    scB, bend = T.cena_texto('pf_' + nome, (N, N), imr, wd, dict(cor=cor, intensidade=1.0), (0.0, 0.0), 1.0, 2.0, empacotado=blt is not None)
    scB.view_settings.view_transform = 'Raw'
    try:
        scB.eevee.taa_render_samples = 1
    except Exception:
        pass
    scB.render.film_transparent = True
    comp = FE.CompFX(None, scB, N, N, (0, N), T.cfg_compfx(cfg, N, linear=False), reusar_grupo=False)
    mat = bpy.data.objects['pf_' + nome + '_plano'].data.materials[0]
    erros = []
    for k, t in enumerate(CASOS[nome][1]):
        bend.outputs[0].default_value = wd['bend']
        if cfg.get('liquid'):
            mat.node_tree.nodes['liq_fase'].outputs[0].default_value = 2 * np.pi * cfg['liquid']['speed'] * t
        pr = T.params_fx(cfg, N, N, t, None)
        if blt:
            T.grava_pm(imr, FE.camada_raios(alfa8, cor, dict(blt, branco=[1.0] * 3), pr['raio_passo'], (GEO['cx'], GEO['cy'], GEO['tw'], GEO['th']), N / 1000.0))
        comp.quadro(pr.get('glow_sigma'), pr.get('glow_gain'), pr.get('glitch_dx'), pr.get('chroma_px'), pr.get('grao_passo'))
        scB.render.filepath = SAIDA + '/bl_%s_%d.exr' % (nome, k)
        scB.render.image_settings.file_format = 'OPEN_EXR'; scB.render.image_settings.color_mode = 'RGBA'; scB.render.image_settings.color_depth = '32'
        bpy.ops.render.render(write_still=True, scene=scB.name)
        r = bpy.data.images.load(scB.render.filepath, check_existing=False)
        q = np.empty(N * N * 4, np.float32); r.pixels.foreach_get(q); bpy.data.images.remove(r)
        bl = q.reshape(N, N, 4)[::-1] * 255.0                                   # topo primeiro, premultiplicado, 0..255
        ref = np.frombuffer(open(manif['arquivos'][[f['nome'] + str(f['k']) for f in manif['arquivos']].index(nome + str(k))]['arquivo'], 'rb').read(), np.uint8).reshape(N, N, 4).astype(np.float32)
        refpm = ref.copy(); refpm[..., :3] = ref[..., :3] * ref[..., 3:4] / 255.0         # FX Lab devolve NAO pre-multiplicado
        d = np.abs(bl - refpm)
        ativo = (refpm[..., 3] > 0) | (bl[..., 3] > 0)
        ia, ib = refpm[..., 3] > 127.5, bl[..., 3] > 127.5
        iou = float((ia & ib).sum() / max(1, (ia | ib).sum()))
        erros.append(dict(t=t, erro_medio_rgba=[round(float(d[..., c].mean()), 3) for c in range(4)], erro_medio_ativo=[round(float(d[..., c][ativo].mean()), 3) for c in range(4)],
                          erro_max_rgba=[round(float(d[..., c].max()), 1) for c in range(4)], iou_alfa=round(iou, 4), pixels_ativos=int(ativo.sum())))
        # PNGs lado a lado (referencia | blender) para a folha
        np.save(SAIDA + '/cmp_%s_%d.npy' % (nome, k), np.stack([refpm, bl]).astype(np.float16))
    res[nome] = erros
    print('PARIDADE', nome, json.dumps([dict(t=e['t'], med=e['erro_medio_ativo'], mx=e['erro_max_rgba'], iou=e['iou_alfa']) for e in erros]), flush=True)
open(SAIDA + '/paridade_fx.json', 'w').write(json.dumps(dict(nucleo=manif['nucleo'], N=N, casos=res), indent=1))
print('PARIDADE_FIM', len(res))
os._exit(0)
