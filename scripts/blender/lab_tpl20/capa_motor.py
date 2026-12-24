# Porta das familias capa_* (templates de capa da Zentraw) no servico de video. EXPERIMENT, 2026-12-22 (Zentraw E114/E118, opcao A autorizada pelo dono em 22/12).
# rodar_job.py chama so isto. Os templates TPL20 e o ico_tunel nao passam por aqui.
#   1 CATALOGO    template novo = uma linha aqui + um arquivo fam_capa_<id>.py
#   2 dados()     o que veio do lancamento: foto recortada (midia.foto) e kit visual da capa (midia.kit = pasta com manifesto.json e PNGs)
#   3 sinais      capa_lib.sinais: Audio Analyser, batida pelo bumbo, snare pela regra do dono
#   4 cortes      capa_cortes.plano: 3 cameras
# Contrato da familia: monta(ctx) -> filme com .resumo() (texto), .estados() {estado: quadro} e .cortes [(quadro, camera)].
import json, os, random, struct, zlib
import numpy as np
import job_params as J

# batida_fraca: forca das batidas que nao sao tempo 1 (no T1, 0,55; 0,8 e o valor aprovado na prova de 21/12). bloom: o brilho de K.render_setup
CATALOGO = [
    dict(id='capa_espiral', familia='capa_espiral', paleta=None, semente=9, so_cycles=True, batida_fraca=0.8, bloom=dict(limiar=1.8, forca=0.20, tamanho=0.45), por_cima=('filme_emulsao', 'overlay_1', 'overlay_2', 'imperfeicoes', 'grao')),
    dict(id='capa_lacre', familia='capa_lacre', paleta=None, semente=30, so_cycles=True, batida_fraca=0.8, bloom=dict(limiar=1.6, forca=0.22, tamanho=0.45), por_cima=('filme_emulsao', 'overlay_1', 'overlay_2', 'imperfeicoes', 'grao')),      # kit: a capa ainda lacrada (KIT={"lacrado":true,"lente":0}, LADO=2160)
    dict(id='capa_iris', familia='capa_iris', paleta=None, semente=5, so_cycles=True, batida_fraca=0.8, bloom=dict(limiar=1.6, forca=0.22, tamanho=0.45), por_cima=('filme_emulsao', 'overlay_1', 'overlay_2', 'imperfeicoes', 'grao')),
    dict(id='capa_eclipse', familia='capa_eclipse', paleta=None, semente=3, so_cycles=True, batida_fraca=0.8, bloom=dict(limiar=2.0, forca=0.22, tamanho=0.5), por_cima=('filme_emulsao', 'overlay_1', 'overlay_2', 'imperfeicoes', 'grao')),
    dict(id='capa_ambar', familia='capa_ambar', paleta=None, semente=33, so_cycles=True, sem_foto=True, forma=True, batida_fraca=0.8, bloom=dict(limiar=1.6, forca=0.22, tamanho=0.45), por_cima=('filme_emulsao', 'overlay_1', 'overlay_2', 'imperfeicoes', 'grao')),
]                                                    # sem_foto: nao pede midia.foto. forma: o kit traz forma.json, a geometria que a arte usou
FLAGS = ('modo',)                                    # template.flags.modo = calmo | padrao | intenso
MODOS = ('calmo', 'padrao', 'intenso')
PECAS = J.ROOT + '/assets/capas/pecas'               # .blend das pecas (so local)


class CapaErro(Exception):
    def __init__(self, codigo, msg):
        super().__init__(msg); self.codigo, self.msg = codigo, msg


def acha(tid):
    return next((dict(t) for t in CATALOGO if t['id'] == tid), None)


def eh_capa(tpl):
    return str(tpl.get('familia', '')).startswith('capa_')


def dados(sp, tpl={}):
    """Confere e le o que veio do lancamento. Falta de arquivo = E_MIDIA; kit de outro formato = E_SPEC."""
    m = sp['midia']; kit, foto = m.get('kit'), None if tpl.get('sem_foto') else m.get('foto')
    if not kit: raise CapaErro('E_SPEC', 'template de capa pede midia.kit (pasta do kit visual da capa)')
    if not foto and not tpl.get('sem_foto'): raise CapaErro('E_SPEC', 'template de capa pede midia.foto (PNG recortado, com alfa)')
    man = os.path.join(kit, 'manifesto.json')
    if not os.path.isfile(man): raise CapaErro('E_MIDIA', 'kit sem manifesto.json: %s' % kit)
    if tpl.get('forma') and not os.path.isfile(os.path.join(kit, 'forma.json')): raise CapaErro('E_MIDIA', 'kit sem forma.json: %s' % kit)
    if foto and not os.path.isfile(foto): raise CapaErro('E_MIDIA', 'foto nao encontrada: %s' % foto)
    try:
        M = json.load(open(man, encoding='utf-8')); camadas = {c['id']: c for c in M['camadas']}; larg, alt = int(M['largura']), int(M['altura'])
        for k in ('acento', 'fundo', 'contra'): M['luz'][k]
    except Exception as e:
        raise CapaErro('E_SPEC', 'manifesto do kit ilegivel: %s' % str(e)[:80])
    if (larg > alt) != (sp['formato'] == '16x9'): raise CapaErro('E_SPEC', 'o kit e %dx%d e o pedido e %s' % (larg, alt, sp['formato']))
    for c in M['camadas']:
        if os.path.basename(c['arquivo']) != c['arquivo']: raise CapaErro('E_SPEC', 'camada do kit fora da pasta: %s' % c['arquivo'])
        if not os.path.isfile(os.path.join(kit, c['arquivo'])): raise CapaErro('E_MIDIA', 'camada do kit ausente: %s' % c['arquivo'])
    return dict(foto=foto and foto.replace('\\', '/'), kit=kit.replace('\\', '/'), man=M, camadas=camadas)


class Ctx:
    """O que a familia recebe. Nada de audio cru: so sinais."""
    def __init__(self, **k): self.__dict__.update(k)
    def camada(self, nome):
        c = self.lanc['camadas'].get(nome)
        return os.path.join(self.lanc['kit'], c['arquivo']).replace('\\', '/') if c else None


def montar(sp, tpl, audio, analise, t0, nf, fps, pasta):
    import bpy, importlib
    import tpl_params as C, tpl_core as K, capa_lib as CL, capa_pecas as E
    lanc = dados(sp, tpl); fl = sp['template'].get('flags') or {}; modo = fl.get('modo', 'padrao')
    if modo not in MODOS: raise CapaErro('E_SPEC', 'template.flags.modo deve ser %s' % ', '.join(MODOS))
    CL.TP.PARAMS['beat_weak'] = tpl['batida_fraca']
    ch, S, trechos = CL.sinais(analise, pasta, fps, t0, nf, audio=audio)
    C.P['amostras'], C.P['fps'], C.P['bloom'] = sp['amostras'], fps, tpl['bloom']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K.render_setup(sp['formato'], 'CYCLES')
    sc = bpy.context.scene; sc.render.resolution_percentage = sp['resolucao_pct']; sc.frame_start, sc.frame_end = 1, nf
    E.ciclos()
    filme = importlib.import_module('fam_' + tpl['familia']).monta(Ctx(
        formato=sp['formato'], fps=fps, nf=nf, t0=t0, lanc=lanc, S=S, ch=ch, pasta=pasta, pecas=PECAS, semente=int(sp['template'].get('semente', tpl['semente'])), nivel=E.MODOS[modo]))
    W, H = (int(x * sp['resolucao_pct'] / 100) for x in (sc.render.resolution_x, sc.render.resolution_y))
    filme.S, filme.pos = S, PorCima(lanc, tpl['por_cima'], W, H)
    return filme


# ---------------- o acabamento da capa por cima do quadro pronto, em sRGB, com a mistura e a opacidade do kit ----------------
def _le(caminho, w, h):
    import bpy
    im = bpy.data.images.load(caminho.replace('\\', '/')); im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    if tuple(im.size) != (w, h): im.scale(w, h)
    p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); bpy.data.images.remove(im)
    return p.reshape(h, w, 4)[::-1].copy()


def grava_png(caminho, rgb):
    """RGB 0..1 -> PNG de 8 bits, sem depender do Blender."""
    h, w = rgb.shape[:2]; b = np.zeros((h, w * 3 + 1), np.uint8); b[:, 1:] = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8).reshape(h, -1)
    pc = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(caminho, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + pc(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + pc(b'IDAT', zlib.compress(b.tobytes(), 3)) + pc(b'IEND', b''))


def mistura(a, b, fa, tipo):
    """a = quadro, b = camada (cor sem pre-multiplicar), fa = alfa x opacidade. Contas do Pixi/Blender, as da passada 2 dos filmes aprovados."""
    if tipo in ('soft-light', 'overlay'): b = b * fa           # o Pixi multiplica a cor da frente pela opacidade antes de mesclar
    if tipo == 'normal': r = b
    elif tipo == 'multiply': r = a * b
    elif tipo == 'screen': r = 1 - (1 - a) * (1 - b)
    elif tipo == 'add': r = a + b
    elif tipo == 'overlay': r = np.where(a < 0.5, 2 * a * b, 1 - 2 * (1 - a) * (1 - b))
    elif tipo == 'soft-light': r = (1 - a) * b * a + a * (1 - (1 - b) * (1 - a))
    else: raise CapaErro('E_SPEC', 'mistura desconhecida no kit: %s' % tipo)
    return a + (r - a) * fa


class PorCima:
    """Overlays com folga de 30% que mudam de lugar a cada quadro (grao vivo); o sorteio depende so do numero do quadro: partes e retomadas dao igual."""
    FOLGA = 1.3

    def __init__(self, lanc, nomes, w, h):
        self.w, self.h, self.cam = w, h, []
        for n in nomes:
            c = lanc['camadas'].get(n)
            if not c: continue
            anda = c['papel'] == 'overlay'; k = self.FOLGA if anda else 1.0
            self.cam.append((_le(os.path.join(lanc['kit'], c['arquivo']), int(round(w * k)), int(round(h * k))), c['mistura'], float(c['opacidade']), anda))

    def __call__(self, caminho, q):
        a = _le(caminho, self.w, self.h)[..., :3]; rnd = random.Random(70001 + q)
        for p, tipo, op, anda in self.cam:
            if anda:
                y, x = rnd.randint(0, p.shape[0] - self.h), rnd.randint(0, p.shape[1] - self.w); p = p[y:y + self.h, x:x + self.w]
            a = np.clip(mistura(a, p[..., :3], p[..., 3:] * op, tipo), 0, 1)
        grava_png(caminho, a)
