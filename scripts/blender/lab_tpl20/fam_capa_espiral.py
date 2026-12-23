# ESPIRAL: a agulha grava ao vivo. O disco comeca liso; na subida a agulha corta o sulco vermelho; no drop a espiral corre do centro para fora e o retrato
# nasce da propria linha, em relevo, com o sol acendendo atras. EXPERIMENT no motor, 2026-12-23 (Zentraw E114/E118/E125).
# AQUI SO FICA O QUE E DA ESPIRAL: disco, sulco, agulha, sol, titulo, papel, e onde cada camera olha. Do motor: luz, poeira, brilho, malha, material, canais e
# ligacao com a musica (tpl_core), sinais (capa_lib), cortes (capa_cortes) e as 3 cameras (capa_pecas.cameras).
# ORIGEM: filme aprovado pelo dono da Zentraw (labs/artstudio-spike/scripts/ponte/espiral_filme.py); as contas da foto, do sulco e dos materiais sao as mesmas.
#   O sulco e UMA fita so, com crista; Geometry Nodes sobe e desce a fita. Tudo anda sobre a linha ate a camera principal: de frente o relevo nao deforma.
import math, os, struct
import bpy
import numpy as np
from mathutils import Euler, Vector
import capa_cortes as CC, capa_lib as CL, capa_pecas as E, tpl_core as K

# plantas de labs/artstudio-spike/src/capa/templates/espiral.ts, em lados menores: disco (x, y, raio), topo da foto, altura maxima e largura da cabeca.
# E A UNICA coisa que o formato muda (dono, 23/12, E122): enquadramento. `lente` = abertura das cameras de perto no quadro deitado. Corte, plano, canal e movimento
# nunca olham o formato: teste_um_filme.py falha se olharem.
PLANTAS = {'9x16': dict(disco=(0.5, 0.795, 0.36), topo=0.525, alto=0.75, cabeca=0.328, lente=1.0), '16x9': dict(disco=(1.09, 0.5, 0.4), topo=0.2, alto=0.84, cabeca=0.365, lente=0.7)}
CLOSE_AGULHA = ('toque',)     # momento obrigatorio: a agulha pousa em close (dono, 23/12)
PASSO, AGULHA = 0.0192, 0.78
NFI, LAD, ANTES_FIO = 300, 6, 0.7
SEM_AGULHA = 1.0         # s, no maximo, de disco girando sem a agulha (REGRA do dono, 21/12)
PERTO = (1.5, 1.0)       # quanto a crista do baixo e o salto do bumbo crescem com a agulha em close (dono, 21/12: "mais impacto visual")
# posicao e rotacao (graus) da camera de 40 mm nos tres prints do dono (21/12, E110)
PRINTS = (((0.98872, -0.33882, -0.78533), (148.78, -44.103, 0.086596)), ((0.98872, -1.4288, -0.80533), (118.78, -44.103, 1.0866)), ((0.058717, -1.1888, -1.1853), (118.78, -1.1035, 1.0866)))
# os 7 canais do motor (kick, caixa, hat, baixo, drop) mais os da historia. drop_t: segundos desde a revelacao; golpe_t: desde o ultimo drop; bate_t: desde a ultima batida
CANAIS = ('kick', 'caixa', 'hat', 'baixo', 'voz', 'drop', 'secao', 'aceso', 'drop_t', 'golpe_t', 'bate_t', 'perto', 'calma', 'cheia', 'corte', 'braco', 'braco_sobe',
          'giro_disco', 'giro_vel', 'giro_imp', 'corre', 'pontos')
# a tabela do designer (filmes.json): que sinal move o que, com dose e teto
DOSE = {
    'giro': {'sinal': 'kick', 'familia': 'giro', 'dose': 0.075, 'teto': 0.17},
    'reflexo': {'sinal': 'kick', 'familia': 'batida', 'dose': 0.9, 'teto': 2},
    'faiscas': {'sinal': 'hat', 'familia': 'agudos', 'dose': 0.9, 'teto': 2.6},
    'pontos_luz': {'sinal': 'caixa', 'familia': 'caixa', 'dose': 4, 'teto': 8},
    'crista': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.45, 'teto': 1.2},
    'sulco_vermelho': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.5, 'teto': 1.1},
    'sol_tamanho': {'sinal': 'baixo', 'familia': 'baixo', 'dose': 0.022, 'teto': 0.05},
    'sol_luz': {'sinal': 'voz', 'familia': 'voz', 'dose': 0.07, 'teto': 0.14},
}


def suave(x):
    return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


_tab = np.random.default_rng(9).random((512, 512))


def ruido(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b, c, d = (_tab[(yi + j) % 512, (xi + i) % 512] for j, i in ((0, 0), (0, 1), (1, 0), (1, 1)))
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y):
    return sum(0.5 ** (k + 1) * ruido(x * 2.03 ** k + 17.3 * k, y * 2.03 ** k + 9.1 * k) for k in range(5))


def reage(nome):
    """Conta do driver para um elemento da tabela: sinal x dose x botao da familia, com teto."""
    e = DOSE[nome]
    return 'min(%s*%r*r_%s,%r)' % (e['sinal'], e['dose'], e['familia'], e['teto'])


def monta(ctx):
    sc, MAN = bpy.context.scene, ctx.lanc['man']
    E.painel(CANAIS, ctx.nivel)
    AC, PAPEL, CO = (E.lin(MAN['luz'][k]) for k in ('acento', 'fundo', 'contra'))
    TINTA = E.lin('#17161a')
    PROP, L = MAN['altura'] / MAN['largura'], max(1.0, MAN['largura'] / MAN['altura'])  # L: largura da arte em lados menores (a unidade da planta)
    PL = PLANTAS[ctx.formato]
    DX, DY, RD = PL['disco']
    P = E.Palco(PROP, (DX / L, DY / L), RD / L)  # 1 unidade = raio do disco; a face do disco fica em y = 0 e o papel atrás
    CAM = np.array(P.cam)
    PAP = 0.10

    # ---------------- a luz da foto, com as contas do template ----------------
    im = bpy.data.images.load(ctx.lanc['foto'])
    px = E.pixels(im).astype(np.float64)
    bpy.data.images.remove(im)
    b = E.tinta(px[..., 3], True)
    H0, W0 = px.shape[:2]
    razao = W0 / H0
    h_ = min(PL['alto'] / (b['y1'] - b['y0']), RD * 2.2 / (b['x1'] - b['x0']) / razao, PL['cabeca'] / b['cabeca'] / razao)
    RET = (DX - b['eixo'] * h_ * razao, PL['topo'] - b['y0'] * h_, h_ * razao, h_)
    lum = lambda c: c @ np.array([0.2126, 0.7152, 0.0722])
    alfa = px[..., 3]
    luz_ = lum(px[..., :3])
    v_ = np.sort(luz_[::6, ::6][alfa[::6, ::6] > 0.78])
    n0, n1, meio = v_[int(len(v_) * 0.05)], v_[int(len(v_) * 0.97)], v_[int(len(v_) * 0.5)]
    gama = float(np.clip(math.log(0.4) / math.log(np.clip((meio - n0) / max(0.12, n1 - n0), 0.02, 0.95)), 0.55, 1.5))


    def gauss(a, sigma):  # três médias em caixa com a mesma variância
        r = max(1, int(round((math.sqrt(4 * sigma ** 2 + 1) - 1) / 2)))
        return E.borra(a, r)


    perto = gauss(luz_ * alfa, 0.012 * W0) / np.maximum(gauss(alfa, 0.012 * W0), 0.02)
    k_ = np.clip((luz_ + (luz_ - perto) * 0.55 - n0) / max(n1 - n0, 0.12), 0, 1) ** gama
    k_ = k_ + (k_ * k_ * (3 - 2 * k_) - k_) * 0.6
    fu, degrau = 16 / 255, lambda x, p, r_: suave((x - p) / (r_ - p))
    tom = fu * 0.35 + ((fu + (1 - fu) * 0.42) * 0.85 - fu * 0.35) * degrau(k_, 0.0, 0.42)
    tom = tom + (1 - tom) * degrau(k_, 0.34, 1.0)
    longe = gauss(alfa, 0.03 * W0)
    e_ = int(0.012 * W0), int(0.012 * H0)
    nx = -(np.roll(longe, -e_[0], 1) - np.roll(longe, e_[0], 1)) * 6
    ny = -(np.roll(longe, -e_[1], 0) - np.roll(longe, e_[1], 0)) * 6
    borda = 1 - degrau(longe, 0.50, 0.93)
    det = 0.45 + 1.1 * degrau(luz_ - perto, -0.10, 0.16) + 0.5 * k_
    tom = tom + borda * det * (1.5 * np.maximum(0, (nx * 0.85 - ny * 0.55) / 1.0124) + 0.541 * 1.1 * np.maximum(0, (-nx * 0.95 + ny * 0.1) / 0.955))
    tom = np.minimum(tom, 0.62) + 0.38 * (1 - np.exp(-np.maximum(tom - 0.62, 0) / 0.55))
    macia = gauss(tom * alfa, 0.02 * W0 / RET[2]) / np.maximum(gauss(alfa, 0.02 * W0 / RET[2]), 0.02)
    LINHA = degrau(tom + 0.9 * (tom - macia), 0.03, 0.97)


    def le(campo, x, z):
        """Valor de um campo da foto num ponto do disco (unidades do mundo)."""
        u, v = ((x * RD + DX) - RET[0]) / RET[2] * W0 - 0.5, ((DY - z * RD) - RET[1]) / RET[3] * H0 - 0.5
        dentro = (u >= 0) & (u < W0 - 1) & (v >= 0) & (v < H0 - 1)
        u, v = np.clip(u, 0, W0 - 1.001), np.clip(v, 0, H0 - 1.001)
        i, j = u.astype(int), v.astype(int)
        f, g = u - i, v - j
        return ((campo[j, i] * (1 - f) + campo[j, i + 1] * f) * (1 - g) + (campo[j + 1, i] * (1 - f) + campo[j + 1, i + 1] * f) * g) * dentro


    # o rosto sai do disco: silhueta inflada, que se deita antes de chegar perto da agulha
    nvx = 150
    vol = E.volume(alfa, nvx, int(nvx * H0 / W0))
    vol = E.borra(vol / vol[int(b['y0'] * vol.shape[0]):int((b['y0'] + b['cabeca'] * razao * 1.3) * vol.shape[0])].max(), 2)
    yy, xx = np.mgrid[0:H0, 0:W0]
    VOL = np.array([np.interp(np.arange(W0) / W0 * nvx, np.arange(nvx) + 0.5, l) for l in vol])
    VOL = np.array([np.interp(np.arange(H0) / H0 * len(vol), np.arange(len(vol)) + 0.5, c) for c in VOL.T]).T
    RELEVO = 0.20
    sobe = lambda x, z: RELEVO * np.tanh(le(VOL, x, z) / 1.1) / math.tanh(1 / 1.1) * (1 - suave((np.hypot(x, z) - 0.46) / 0.26))
    rumo = lambda p: (CAM - p) / P.d  # cada ponto anda sobre a linha até a câmera principal

    # ---------------- o sulco ----------------
    volta_de = lambda th: th / (2 * math.pi) + 0.5  # th cresce no sentido do relógio, visto da câmera (y da tela para baixo)
    r_de = lambda rp: np.maximum(rp, 1e-3) * PASSO
    # pontos a cada 0,0032 de arco: o comprimento até o raio r é pi r² / passo
    comp = np.arange(0.02, math.pi * 0.972 ** 2 / PASSO, 0.0032)
    RP = np.sqrt(comp * PASSO / math.pi) / PASSO  # voltas contadas do centro: r / passo = n + 0,5 + volta
    ang_ = ((RP - 0.5) % 1.0 - 0.5) * 2 * math.pi
    r0 = r_de(RP)
    cx, cz = r0 * np.cos(ang_), -r0 * np.sin(ang_)
    al, li = le(np.clip(alfa, 0, 1), cx, cz), le(LINHA, cx, cz)
    toca = (r0 > AGULHA).astype(float)
    v1, n_ = volta_de(ang_), np.floor(RP - 0.5)
    treme_ = (ruido(v1 * 620, n_ * 3.7) - 0.5) * 2 * np.clip((fbm(v1 * 14 + n_ * 0.02, n_ * 0.06) - 0.35) / 0.40, 0, 1)
    rc = r0 - treme_ * 0.30 * PASSO * (1 - al)
    larg = ((0.17 + 0.10 * toca) * (1 - al) + (0.05 + 0.93 * li) * al) * PASSO
    alta = 0.012 * (1 - al) + (0.008 + 0.024 * li) * al + 0.013 * toca * (1 - al)
    PERFIL = ((-0.5, 0.0, 0.0), (-0.48, 0.70, 0.35), (-0.36, 1.0, 1.0), (0.36, 1.0, 1.0), (0.48, 0.70, 0.35), (0.5, 0.0, 0.0))
    pts, cheio, rel = [], [], []
    for lado, alto, _ in PERFIL:
        r_ = rc + lado * larg
        x, z = r_ * np.cos(ang_), -r_ * np.sin(ang_)
        p = np.stack([x, np.full_like(x, 0.004), z], -1)
        pts.append(p)
        cheio.append(rumo(p) * (0.004 * 1.2 + alta * alto)[:, None] * (alto > 0))
        rel.append(rumo(p) * sobe(x, z)[:, None])
    NS, NPF = len(RP), len(PERFIL)
    pts, cheio, rel = (np.stack(a, 1).reshape(-1, 3) for a in (pts, cheio, rel))
    i = np.arange(NS * NPF).reshape(NS, NPF)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


    def peca(nome, v, f, pai=None, liso=True):
        o = K.obj(nome, K.malha(nome, np.asarray(v, float).tolist(), [list(map(int, x)) for x in f]), 'heroi', suave=liso)
        o.parent = pai
        return o


    def atributo(o, nome, valores):
        v = np.asarray(valores, np.float32)
        a = o.data.attributes.new(nome, 'FLOAT' if v.ndim == 1 else 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('value' if v.ndim == 1 else 'vector', v.ravel())


    def de_frente(v, f):  # a frente olha para a câmera (-Y)
        n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1]
        return f[:, ::-1] if np.median(n) > 0 else f


    GIRO = K.obj('GIRO', None, 'heroi')
    sulco = peca('SULCO', pts, de_frente(pts + cheio, F), GIRO)
    rep = lambda a: np.repeat(a, NPF)
    for nome, v in (('cheio', cheio), ('rel', rel), ('rp', rep(RP)), ('toca', rep(toca)), ('dentro', rep(al)), ('claro', rep(li)), ('topo', np.tile([x[2] for x in PERFIL], NS))):
        atributo(sulco, nome, v)

    # o vinil por baixo: acompanha o relevo
    NR_, NT = 300, 900
    rr, th = np.linspace(0, 1, NR_) ** 0.9, np.arange(NT) / NT * 2 * math.pi
    PERF = np.concatenate([np.stack([rr * 0.988, np.zeros(NR_)], -1), [(0.994, 0.0015), (0.998, 0.006), (1.0, 0.014), (1.0, 0.034), (0.995, 0.040), (0.90, 0.042)]])
    PERF[(PERF[:, 0] > 0.976) & (PERF[:, 1] == 0), 1] = -0.004  # a beirada é um fio mais alta
    x, z = PERF[:, :1] * np.cos(th)[None], -PERF[:, :1] * np.sin(th)[None]
    v = np.stack([x, np.repeat(PERF[:, 1:], NT, 1), z], -1).reshape(-1, 3)
    i = np.arange(len(PERF) * NT).reshape(len(PERF), NT)
    j = np.roll(i, -1, 1)
    f = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    disco = peca('DISCO', v, de_frente(v, f), GIRO)
    atributo(disco, 'rel', rumo(v) * sobe(v[:, 0], v[:, 2])[:, None] * (v[:, 1:2] <= 0))

    # ---------------- o braço, do Blender da capa ----------------
    BRACO_ARQ = ctx.pecas + '/braco.blend'
    if not os.path.isfile(BRACO_ARQ):
        raise FileNotFoundError('peca do Blender ausente: %s (ver assets/capas/.gitignore)' % BRACO_ARQ)
    with bpy.data.libraries.load(BRACO_ARQ) as (de, para):
        para.objects = list(de.objects)
    raiz_de = lambda o: raiz_de(o.parent) if o.parent else o
    pecas = [o for o in para.objects if o and raiz_de(o).name.startswith('TAMPO')]
    for o in pecas:
        sc.collection.objects.link(o)
    for o in [o for o in para.objects if o and o not in pecas]:
        bpy.data.objects.remove(o)
    acha = lambda nome: next(o for o in pecas if o.name == nome)
    PINO, BRACO, CAPSULA = acha('PINO'), acha('BRACO'), acha('CAPSULA')
    BRACO.animation_data_clear()
    bpy.context.view_layer.update()


    def cone(nome, r0_, r1_, z0, z1, mat, pai, lados=24):
        bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=r0_, radius2=r1_, depth=abs(z1 - z0))
        o = bpy.context.object
        o.name, o.parent = nome, pai
        o.location.z = (z0 + z1) / 2
        o.data.shade_smooth_by_angle(angle=0.6) if hasattr(o.data, 'shade_smooth_by_angle') else None
        o.data.materials.append(mat)
        return o


    polido, negro = bpy.data.materials['aco_polido'], bpy.data.materials['aco_negro']
    for n in bpy.data.materials['fio_de_luz'].node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs[0].default_value, n.inputs[1].default_value = (*AC, 1), 2.2
    for n in polido.node_tree.nodes:  # o metal da capa é escuro
        if n.type == 'VALTORGB':
            for e in n.color_ramp.elements:
                e.color = (*(x * 0.42 for x in e.color[:3]), 1)
    cone('PE', 0.175, 0.175, -PAP, 0.01, negro, PINO, 64)
    m, n, l, bs = E.material('DIAMANTE', E.mistura(AC, (1, 1, 1), 0.5), 0.08)
    bs.inputs['Emission Color'].default_value, bs.inputs['Emission Strength'].default_value = (*AC, 1), 1.2
    PONTA_L = Vector((0, -0.118, -0.084))  # a ponta, na conta da cápsula: encosta no disco
    ag = cone('AGULHA', 0.0010, 0.0085, PONTA_L.z, PONTA_L.z + 0.030, m, CAPSULA)
    ag.location.x, ag.location.y = PONTA_L.x, PONTA_L.y
    hst = cone('HASTE', 0.0052, 0.0060, 0, 0.085, polido, CAPSULA)
    hst.location, hst.rotation_euler = (0, PONTA_L.y + 0.036, PONTA_L.z + 0.0445), (math.radians(-64), 0, 0)


    def ponta(beta):
        """Onde a agulha está com o braço girado de beta (mundo), em raio e ângulo do disco."""
        BRACO.rotation_euler = (0, 0, beta)
        bpy.context.view_layer.update()
        p = CAPSULA.matrix_world @ PONTA_L
        return p, math.hypot(p.x, p.z), math.atan2(-p.z, p.x)


    BETAS = np.radians(np.linspace(-4, 16, 81))
    TAB = np.array([ponta(x)[1:] for x in BETAS])
    r_ag, th_ag = lambda x: np.interp(x, BETAS, TAB[:, 0]), lambda x: np.interp(x, BETAS, TAB[:, 1])
    # no fim a agulha está em cima da linha, no raio da capa (0,78)
    fino = np.linspace(BETAS[0], BETAS[-1], 8001)
    certo = np.abs((r_ag(fino) / PASSO - 0.5 - volta_de(th_ag(fino)) + 0.5) % 1.0 - 0.5) < 0.01
    B1 = fino[certo][np.argmin(np.abs(r_ag(fino[certo]) - AGULHA))]
    B0 = fino[np.argmin(np.abs(r_ag(fino) - 0.974))]
    PONTA = [tuple(ponta(x)[0]) for x in BETAS]
    BRACO.rotation_euler = (0, 0, B0)
    K.driver(GIRO, 'rotation_euler', 'giro_disco', idx=1)
    K.driver(BRACO, 'rotation_euler', 'braco_sobe', idx=0)
    K.driver(BRACO, 'rotation_euler', 'braco', idx=2)

    # ---------------- o que sobe quando: geometry nodes ----------------
    def nos(nome, com_fita):
        ng = bpy.data.node_groups.new(nome, 'GeometryNodeTree')
        ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        n, l = ng.nodes, ng.links
        ent, sai, sp = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeSetPosition')

        def campo(nome_, tipo='FLOAT'):
            a = n.new('GeometryNodeInputNamedAttribute')
            a.data_type = tipo
            a.inputs['Name'].default_value = nome_
            return a.outputs['Attribute']

        def valor(nome_, expr):
            a = E.no(n, 'Value', name=nome_)
            K.driver(ng, 'nodes["%s"].outputs[0].default_value' % nome_, expr)
            return a.outputs[0]

        def vezes(vetor, f_):
            a = E.no(n, 'VectorMath', operation='SCALE')
            l.new(vetor, a.inputs[0])
            l.new(f_, a.inputs['Scale'])
            return a.outputs['Vector']
        C = lambda op, a, b=None, c=None, prende=False: E.conta(n, l, op, a, b, c, prende)
        onda = lambda rp, frente, w: C('EXPONENT', C('MULTIPLY', C('POWER', C('ABSOLUTE', C('DIVIDE', C('SUBTRACT', rp, frente), w)), 2.0), -1.0))
        r_ = vezes(campo('rel', 'FLOAT_VECTOR'), valor('RELEVO', '1-exp(-drop_t/0.11)*cos(15*drop_t)+0.05*kick*r_batida*aceso'))
        if com_fita:
            rp, to = campo('rp'), campo('toca')
            fr = valor('FRENTE', 'min(135.3*drop_t+1.5,400) if aceso else -5')
            rosto = C('DIVIDE', C('SUBTRACT', fr, rp), 1.6, prende=True)
            corta = C('DIVIDE', C('SUBTRACT', rp, valor('CORTE', 'corte')), 0.02, prende=True)
            rev = C('ADD', C('MULTIPLY', rosto, C('SUBTRACT', 1.0, to)), C('MULTIPLY', corta, to))
            solta = valor('SOLTA', '1.6*aceso*exp(-golpe_t/0.30)')  # a onda grande de cada drop
            mult = C('ADD', C('ADD', 1.0, C('MULTIPLY', onda(rp, valor('VARRE', '135.3*golpe_t+1.5'), 4.0), solta)),
                     C('MULTIPLY', onda(rp, valor('BUMBO', '95*bate_t'), 4.5), valor('FORCA', '0.9*r_batida*aceso*secao*exp(-bate_t/0.22)*(1+%r*perto)' % PERTO[1])))  # cada batida: uma onda do centro para fora
            mult = C('ADD', mult, valor('BAIXO', reage('crista') + '*aceso*(1+%r*perto)' % PERTO[0]))  # o baixo levanta a crista inteira
            soma = E.no(n, 'VectorMath', operation='ADD')
            l.new(r_, soma.inputs[0])
            l.new(vezes(campo('cheio', 'FLOAT_VECTOR'), C('MULTIPLY', rev, mult)), soma.inputs[1])
            r_ = soma.outputs['Vector']
        l.new(ent.outputs[0], sp.inputs['Geometry'])
        l.new(r_, sp.inputs['Offset'])
        l.new(sp.outputs[0], sai.inputs[0])
        return ng


    for o, fita in ((sulco, True), (disco, False)):
        o.modifiers.new('MOVE', 'NODES').node_group = nos('MOVE_' + o.name, fita)

    # ---------------- materiais do disco ----------------
    m, n, l, bs = E.material('VINIL', (0.0045, 0.0043, 0.005))
    bs.inputs['Anisotropic'].default_value, bs.inputs['Specular IOR Level'].default_value = 0.75, 0.42
    l.new(E.no(n, 'Tangent', direction_type='RADIAL', axis='Y').outputs[0], bs.inputs['Tangent'])
    sx, an = E.no(n, 'SeparateXYZ'), E.no(n, 'TexNoise', noise_dimensions='1D')
    l.new(E.no(n, 'TexCoord').outputs['Object'], sx.inputs[0])
    an.inputs['Scale'].default_value, an.inputs['Detail'].default_value = 42, 3
    l.new(E.conta(n, l, 'SQRT', E.conta(n, l, 'ADD', E.conta(n, l, 'MULTIPLY', sx.outputs[0], sx.outputs[0]), E.conta(n, l, 'MULTIPLY', sx.outputs[2], sx.outputs[2]))), an.inputs['W'])
    l.new(E.faixa(n, l, an.outputs[0], (0.3, 0.7), (0.20, 0.42)), bs.inputs['Roughness'])
    disco.data.materials.append(m)
    m, n, l, bs = E.material('LINHA')
    at = lambda nome: (lambda a: (setattr(a, 'attribute_name', nome), a.outputs['Fac'])[1])(E.no(n, 'Attribute'))


    def mescla(f_, a, b_):
        x = E.no(n, 'Mix', data_type='RGBA')
        for s, v in ((0, f_), (6, a), (7, b_)):
            if isinstance(v, tuple):
                x.inputs[s].default_value = (*v, 1)
            else:
                l.new(v, x.inputs[s])
        return x.outputs[2]


    creme = mescla(at('dentro'), tuple(c * 0.13 for c in PAPEL), tuple(min(1, c * 1.06) for c in PAPEL))
    cor = mescla(at('toca'), creme, tuple(min(1, c * 1.1) for c in AC))
    fa = E.faixa(n, l, at('topo'), (0.45, 0.75), (0.0, 1.0))
    cor = mescla(fa, mescla(at('toca'), (0.006, 0.006, 0.007), tuple(c * 0.16 for c in AC)), cor)  # dentro do sulco a parede também é vermelha
    l.new(cor, bs.inputs['Base Color'])
    # direção do dono (21/12): o que gira tem velocidade contínua, que muda com o modo, e um impulso em cada batida
    ROTA = 'giro_vel*r_velocidade+%r*r_giro*giro_imp' % DOSE['giro']['dose']
    # reflexos que giram sobre o disco (o olho segue o impulso por eles), faíscas dos agudos e o baixo no sulco vermelho
    ru, s_ = E.no(n, 'TexNoise', noise_dimensions='1D'), {}
    # dentro do sulco cada reflexo toma a tela: acima do padrão ele passaria de 3 clarões por segundo
    calma = lambda fam: '/pow(max(1,r_%s*calma),2)' % fam
    for nome, v in (('ROTA', ROTA), ('REFLEXO', '0.10+0.25*aceso+' + reage('reflexo') + calma('batida')), ('CORRE', 'corre*r_velocidade'), ('AGUDOS', reage('faiscas') + calma('agudos')), ('GRAVE', reage('sulco_vermelho'))):
        s_[nome] = E.no(n, 'Value', name=nome).outputs[0]
        K.driver(m.node_tree, 'nodes["%s"].outputs[0].default_value' % nome, v)
    # o ângulo do ponto no disco sai do número de voltas; três reflexos com cauda
    giro_ = E.conta(n, l, 'FRACT', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'SUBTRACT', at('rp'), E.conta(n, l, 'DIVIDE', s_['ROTA'], 2 * math.pi)), 3.0))
    ponta_ = E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'SUBTRACT', 1.0, giro_), 5.0, prende=True)  # a frente do reflexo também nasce macia
    faixa = E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'POWER', giro_, 4.0), ponta_), E.conta(n, l, 'MULTIPLY', s_['REFLEXO'], 1.9))
    ru.inputs['Scale'].default_value, ru.inputs['Detail'].default_value = 1.0, 1.0
    l.new(E.conta(n, l, 'SUBTRACT', E.conta(n, l, 'MULTIPLY', at('rp'), 7.0), s_['CORRE']), ru.inputs['W'])
    corre = E.faixa(n, l, ru.outputs[0], (0.55, 0.66), (0.0, 1.0), macio=True)
    fora_ = E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'SUBTRACT', 1.0, at('dentro')), fa)  # nunca no retrato
    luz_n = E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'ADD', faixa, E.conta(n, l, 'MULTIPLY', corre, s_['AGUDOS'])), fora_)
    acende = E.conta(n, l, 'ADD', 0.16, E.conta(n, l, 'MULTIPLY', at('toca'), s_['GRAVE']))
    e1, e2 = E.no(n, 'VectorMath', operation='SCALE'), E.no(n, 'VectorMath', operation='SCALE')
    l.new(cor, e1.inputs[0])
    l.new(acende, e1.inputs['Scale'])
    e2.inputs[0].default_value = E.mistura(PAPEL, (1, 0.55, 0.40), 0.35)  # quase branco: vermelho sobre vermelho não se lê
    l.new(luz_n, e2.inputs['Scale'])
    so = E.no(n, 'VectorMath', operation='ADD')
    l.new(e1.outputs['Vector'], so.inputs[0])
    l.new(e2.outputs['Vector'], so.inputs[1])
    l.new(so.outputs['Vector'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = 1.0
    bs.inputs['Roughness'].default_value = 0.5
    sulco.data.materials.append(m)

    # ---------------- papel, com a impressão, e o sol ----------------
    CAM_ = {c['id']: c for c in MAN['camadas']}


    def le_img(nome):
        im_ = bpy.data.images.load(os.path.join(ctx.lanc['kit'], nome).replace('\\', '/'))
        p = E.pixels(im_).copy()
        bpy.data.images.remove(im_)
        return p


    def vira_imagem(nome, p, dados=False):
        h, w = p.shape[:2]
        im_ = bpy.data.images.new(nome, w, h, alpha=True, is_data=dados)
        im_.alpha_mode = 'CHANNEL_PACKED'
        im_.pixels.foreach_set(np.clip(p[::-1], 0, 1).astype(np.float32).ravel())
        im_.pack()
        return im_


    imp = None
    EM_PECA = ('disco', 'braco_sombra', 'braco', 'titulo_material', 'pitch_botao')          # estas viram objeto 3D; o resto da arte e impresso no papel
    for nome in (c['id'] for c in MAN['camadas'] if c['papel'] in ('forma', 'texto_miudo') and c['id'] not in EM_PECA):  # le o kit: dado que falta ou sobra no lancamento se resolve sozinho
        p, op = le_img(CAM_[nome]['arquivo']), CAM_[nome]['opacidade']
        a_ = p[..., 3:] * op
        imp = np.concatenate([p[..., :3] * a_, a_], -1) if imp is None else np.concatenate([p[..., :3] * a_ + imp[..., :3] * (1 - a_), a_ + imp[..., 3:] * (1 - a_)], -1)
    imp[..., :3] /= np.maximum(imp[..., 3:], 1e-4)
    IMP = vira_imagem('IMPRESSO', imp)
    MARG = 12
    CANTOS = ((-MARG, PROP + MARG), (1 + MARG, PROP + MARG), (1 + MARG, -MARG), (-MARG, -MARG))
    papel = peca('PAPEL', [tuple(P.ponto(x, y, PAP)) for x, y in CANTOS], [(0, 1, 2, 3)], liso=False)
    uv = papel.data.uv_layers.new(name='uv')
    for k, (x, y) in enumerate(CANTOS):
        uv.data[k].uv = (x, 1 - y / PROP)
    m, n, l, bs = E.material('PAPEL', rug=0.85)
    tc, mp = E.no(n, 'TexCoord'), E.no(n, 'Mapping')
    mp.inputs['Scale'].default_value = (9, 1, 26)
    l.new(tc.outputs['Object'], mp.inputs[0])
    r1, r2 = E.mancha(n, l, mp.outputs[0], 3.0, 9, 0.68), E.mancha(n, l, tc.outputs['Object'], 1.3, 7, 0.68)
    som = E.conta(n, l, 'ADD', 0.72, E.conta(n, l, 'ADD', E.conta(n, l, 'MULTIPLY', r1, 0.26), E.conta(n, l, 'MULTIPLY', r2, 0.28)))
    esc, ds = E.no(n, 'VectorMath', operation='SCALE'), E.no(n, 'VectorMath', operation='DISTANCE')
    esc.inputs[0].default_value = tuple(c * k for c, k in zip(PAPEL, (1.0, 0.90, 0.64)))
    HX = P.cam.x  # 0 no 9x16; na arte deitada o meio do quadro fica a direita do disco
    ds.inputs[1].default_value = (HX * 0.6 - 0.25, PAP, 0.35)
    l.new(tc.outputs['Object'], ds.inputs[0])
    velho = E.faixa(n, l, ds.outputs['Value'], (0.7, 3.4 * (1.25 if HX else 1.0)), (1.0, 0.50), macio=True)  # papel velho: escurece para a beirada
    longe = E.faixa(n, l, ds.outputs['Value'], (3.2, 9.5), (1.0, 0.02), macio=True)  # longe, a mesa some no escuro
    l.new(E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'MULTIPLY', som, velho), longe), esc.inputs['Scale'])
    ti, mx, bp = E.no(n, 'TexImage', image=IMP, interpolation='Cubic', extension='CLIP'), E.no(n, 'Mix', data_type='RGBA'), E.no(n, 'Bump')
    l.new(tc.outputs['UV'], ti.inputs[0])
    l.new(E.conta(n, l, 'MULTIPLY', ti.outputs['Alpha'], E.faixa(n, l, r1, (0.28, 0.42), (0.72, 1.0))), mx.inputs[0])
    l.new(esc.outputs['Vector'], mx.inputs[6])
    l.new(ti.outputs['Color'], mx.inputs[7])
    l.new(mx.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Specular IOR Level'].default_value = 0.2
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.35, 0.02
    l.new(E.conta(n, l, 'SUBTRACT', r1, E.conta(n, l, 'MULTIPLY', ti.outputs['Alpha'], 0.5)), bp.inputs['Height'])
    l.new(bp.outputs[0], bs.inputs['Normal'])
    papel.data.materials.append(m)

    # o sol, com a retícula na borda de baixo (a conta de espiral.ts); acende no drop
    LS = 1600
    gy, gx = np.mgrid[0:LS, 0:LS]
    ex, ey = (gx + 0.5) / LS * 2.3 - 1.15, (gy + 0.5) / LS * 2.3 - 1.15
    rs = np.hypot(ex, ey)
    gx, gy = (ex * RD * 0.707 + ey * RD * 0.707) * 105, (-ex * RD * 0.707 + ey * RD * 0.707) * 105
    ponto = np.hypot(gx % 1 - 0.5, gy % 1 - 0.5)
    cheio_ = 1 - suave((rs - (1 - 0.16 * suave(((ey + ex) * 0.7 + 0.2) / 1.2))) / (1.04 - (1 - 0.16 * suave(((ey + ex) * 0.7 + 0.2) / 1.2))))
    sol_a = np.clip(suave((ponto + 0.06 - cheio_ * 0.78) / 0.12) * np.clip((1.12 - rs) / 0.002, 0, 1) * 1.3, 0, 1)
    SOL_IM = vira_imagem('SOL', np.repeat(sol_a[..., None], 4, 2), True)
    ce = np.array(P.alinha(Vector((0.052, 0, -0.015)), PAP - 0.006))
    s = 1.15 * P.escala(PAP - 0.006)
    sol = peca('SOL', [(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [(0, 1, 2, 3)], liso=False)
    uv = sol.data.uv_layers.new(name='uv')
    for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = c
    sol.location = ce
    m, n, l, bs = E.material('SOL', (0.62, 0.020, 0.008), 0.7)
    ti, ver = E.no(n, 'TexImage', image=SOL_IM, interpolation='Cubic', extension='CLIP'), E.no(n, 'Value', name='VER')
    bs.inputs['Specular IOR Level'].default_value = 0.1
    bs.inputs['Emission Color'].default_value = (1, 0.012, 0.002, 1)
    l.new(E.conta(n, l, 'MULTIPLY', ti.outputs['Color'], ver.outputs[0]), bs.inputs['Alpha'])
    em_ = E.no(n, 'Value', name='ACESO')
    l.new(em_.outputs[0], bs.inputs['Emission Strength'])
    K.driver(m.node_tree, 'nodes["VER"].outputs[0].default_value', 'aceso*smoothstep(-0.02,0.08,drop_t)')
    K.driver(m.node_tree, 'nodes["ACESO"].outputs[0].default_value', 'aceso*(0.02+0.10*kick*r_batida+0.30*drop*r_drop+%s)' % reage('sol_luz'))
    for k in (0, 2):  # o sol cresce com o baixo e tem inércia: passa do ponto e volta
        K.driver(sol, 'scale', '(1-0.14*exp(-drop_t/0.09)*cos(20*drop_t))*(1+aceso*%s)' % reage('sol_tamanho'), idx=k)
    sol.data.materials.append(m)

    # ---------------- pontos do prato, em duas voltas ----------------
    PONTOS = K.obj('PONTOS', None, 'heroi')
    v, f = [], []
    LADOS = 14
    for fr, cont, rp_, alt_ in ((1.050, 150, 0.0072, 0.020), (1.083, 120, 0.0050, 0.016)):
        for k in range(cont):
            a = 2 * math.pi * (k + 0.5) / cont
            c_ = np.array([fr * math.cos(a), 0, -fr * math.sin(a)]) * P.escala(PAP - 0.02)
            b0 = len(v)
            for y_, e_r in ((PAP, 1.0), (PAP - 0.006 - alt_ * 0.8, 1.0), (PAP - 0.006 - alt_, 0.72)):
                v += [tuple(c_ + np.array([math.cos(g) * rp_ * e_r, y_, math.sin(g) * rp_ * e_r])) for g in np.arange(LADOS) / LADOS * 2 * math.pi]
            for cam_ in range(2):
                f += [(b0 + cam_ * LADOS + g, b0 + cam_ * LADOS + (g + 1) % LADOS, b0 + (cam_ + 1) * LADOS + (g + 1) % LADOS, b0 + (cam_ + 1) * LADOS + g) for g in range(LADOS)]
            f += [(b0 + 2 * LADOS + g, b0 + 2 * LADOS + (g + 1) % LADOS, b0 + 2 * LADOS + (LADOS - 2 - g) % LADOS, b0 + 2 * LADOS + (LADOS - 1 - g)) for g in range(LADOS // 2 - 1)]
    po = K.obj('PONTOS_M', K.malha('PONTOS', v, f), 'heroi')
    po.parent = PONTOS
    po.data.shade_smooth()
    po.data.set_sharp_from_angle(angle=math.radians(40))
    m, n, l, bs = E.material('BORRACHA', TINTA, 0.38)
    bs.inputs['Coat Weight'].default_value = 0.4
    po.data.materials.append(m)
    LISO = m.copy()  # o botão do andamento usa a mesma borracha, sem luz
    # os pontos andam no máximo meio vão por quadro (mais que isso parecem voltar); a luz corre por eles com o giro do disco
    atributo(po, 'volta', np.concatenate([np.repeat((np.arange(c_) + 0.5) / c_, LADOS * 3) for c_ in (150, 120)]))
    ac, lz, rt = E.no(n, 'Attribute'), E.no(n, 'Value', name='LUZ'), E.no(n, 'Value', name='ROTA')
    ac.attribute_name = 'volta'
    cauda = E.conta(n, l, 'POWER', E.conta(n, l, 'FRACT', E.conta(n, l, 'MULTIPLY', E.conta(n, l, 'SUBTRACT', ac.outputs['Fac'], rt.outputs[0]), 3.0)), 3.0)
    bs.inputs['Emission Color'].default_value = (1, 0.86, 0.66, 1)
    l.new(E.conta(n, l, 'MULTIPLY', cauda, lz.outputs[0]), bs.inputs['Emission Strength'])
    K.driver(m.node_tree, 'nodes["ROTA"].outputs[0].default_value', '(%s-pontos)*%r' % (ROTA, 1 / (2 * math.pi)))
    K.driver(m.node_tree, 'nodes["LUZ"].outputs[0].default_value', 'aceso*(0.25+%s)' % reage('pontos_luz'))
    K.driver(PONTOS, 'rotation_euler', 'pontos', idx=1)

    # ---------------- título em vinil: sai de dentro do papel no drop ----------------
    m, n, l, bs = E.material('LETRA')
    tc = E.no(n, 'TexCoord').outputs['Object']
    l.new(E.faixa(n, l, E.mancha(n, l, tc, 9, 10, 0.7), (0.42, 0.62), (0.25, 0.6)), bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = 0.45
    # o desgaste da impressão da capa: falhas miúdas onde a cor do papel aparece
    gasto = E.conta(n, l, 'ADD', E.conta(n, l, 'MULTIPLY', E.mancha(n, l, tc, 26, 6, 0.62), 0.95), E.conta(n, l, 'MULTIPLY', E.mancha(n, l, tc, 3.2, 3, 0.62), 0.85))
    mx = E.no(n, 'Mix', data_type='RGBA')
    mx.inputs[6].default_value, mx.inputs[7].default_value = (0.0075, 0.007, 0.0085, 1), (*(c * 0.40 for c in PAPEL), 1)
    l.new(E.faixa(n, l, gasto, (1.065, 1.11), (0.0, 0.8)), mx.inputs[0])
    l.new(mx.outputs[2], bs.inputs['Base Color'])
    LETRAS = sorted(E.solido(P, ctx.camada('titulo_material'), 'X', PAP - 0.035, m, 0.07, 0.008), key=lambda o: (-round(o[0].location.z * 2), o[0].location.x))
    for k, (o, pv, li_) in enumerate(LETRAS):
        a = 0.035 * k  # cada letra sai um pouco depois da outra e balança até parar
        K.driver(o, 'location', '%.5f+0.12*exp(-max(drop_t-%.3f,0)/0.10)*cos(17*max(drop_t-%.3f,0))-0.018*kick*r_batida*(drop_t>%.3f)' % (o.location.y, a, a, a + 0.5), idx=1)

    # botão do andamento: sobe até os 124 BPM
    if 'pitch_botao' in CAM_:
        al_ = le_img(CAM_['pitch_botao']['arquivo'])[..., 3] > 0.5
        ys, xs = np.where(al_.any(1))[0][[0, -1]] / al_.shape[1], np.where(al_.any(0))[0][[0, -1]] / al_.shape[1]
        a_, z_ = P.ponto(xs[0], ys[1], PAP - 0.02), P.ponto(xs[1], ys[0], PAP - 0.02)
        bpy.ops.mesh.primitive_cube_add(size=1)
        bt = bpy.context.object
        bt.name, bt.scale = 'BOTAO', (z_.x - a_.x, 0.045, z_.z - a_.z)
        bt.data.materials.append(LISO)
        for q, desce in ((0.25, 0.30), (1.10, 0.0)):
            bt.location = (a_ + z_) / 2 - Vector((0, 0, desce))
            bt.keyframe_insert('location', frame=1 + q * ctx.fps)

    # ---------------- o fio de vinil que a agulha levanta ----------------
    i = np.arange(NFI * LAD).reshape(NFI, LAD)
    j = np.roll(i, -1, 1)
    fio_o = peca('FIO_DE_VINIL', np.zeros((NFI * LAD, 3)), np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4))
    arq_ = os.path.join(os.path.abspath(ctx.pasta), 'fio.pc2').replace('\\', '/')
    cache = fio_o.modifiers.new('MOVE', 'MESH_CACHE')
    cache.cache_format, cache.filepath, cache.frame_scale, cache.interpolation, cache.deform_mode = 'PC2', arq_, 1, 'LINEAR', 'OVERWRITE'
    m, n, l, bs = E.material('FIO', tuple(c_ * 0.8 for c_ in AC), 0.28)
    bs.inputs['Coat Weight'].default_value, bs.inputs['Emission Color'].default_value, bs.inputs['Emission Strength'].default_value = 0.8, (*AC, 1), 0.10
    fio_o.data.materials.append(m)

    # ---------------- luz: estúdio baixo na subida, capa acesa no drop ----------------
    CHEIA = '(cheia+aceso*(0.05*kick*r_batida+0.22*drop*r_drop))'
    # o -0.08 tira o piso de K.luz: aqui a subida e escura de proposito
    for nome, cor_, w, pos, tam, forca in (
            ('CHAVE', (1, 0.95, 0.86), 620, (-4.2, -5.6, 4.6), (2.0, 2.0), CHEIA),
            ('ENCHE', (1, 0.93, 0.85), 420, (1.8, -9.0, -1.0), (6.0, 6.0), 'pow(%s,1.6)' % CHEIA),
            ('CONTRA', (0.80, 0.88, 1.0), 130, (4.8, -2.0, 3.6), (0.5, 3.0), '(0.6+0.4*%s)' % CHEIA)):
        K.luz(nome, 'AREA', pos, (0, 0, -0.2), cor_, forca + '-0.08', w, tam).visible_glossy = nome != 'ENCHE'
    # o brilho do vinil: duas tiras que rodam em volta do eixo do disco
    RODA, so_disco = K.obj('RODA', None, 'luzes'), bpy.data.collections.new('SO_DISCO')
    for d_ in (disco, sulco):
        so_disco.objects.link(d_)
    for a, w in ((0.6, 95), (0.6 + math.pi, 60)):
        o = K.luz('BRILHO', 'AREA', (2.9 * math.cos(a), -3.2, 2.9 * math.sin(a)), (0, 0, 0), (1, 0.97, 0.92), '0.92', w, (0.25, 0.9))
        o.parent, o.light_linking.receiver_collection = RODA, so_disco
    K.driver(RODA, 'rotation_euler', '0.15+' + ROTA, idx=1)
    o = K.luz('CLARAO', 'POINT', (0.04, 0.055, -0.01), None, E.mistura(AC, (1, 0.1, 0.02), 0.3), 'aceso*(2+4*kick*r_batida+16*drop*r_drop)-0.08', 1, (0.02,))
    o.visible_glossy = False
    for o in K.colecao('luzes').objects:
        o.visible_camera = o.visible_volume_scatter = False
    w_ = K.mundo(E.mistura(PAPEL, (0.8, 0.85, 1), 0.3))
    K.driver(w_.node_tree, 'nodes["Background"].inputs[1].default_value', '0.02+0.20*' + CHEIA)
    n, l = w_.node_tree.nodes, w_.node_tree.links  # a câmera vê o estúdio apagado; a luz do ambiente continua
    lp, esc_, mxs = E.no(n, 'LightPath'), E.no(n, 'Background'), E.no(n, 'MixShader')
    esc_.inputs[0].default_value = (0.0045, 0.0032, 0.0028, 1)
    l.new(lp.outputs['Is Camera Ray'], mxs.inputs[0])
    l.new(n['Background'].outputs[0], mxs.inputs[1])
    l.new(esc_.outputs[0], mxs.inputs[2])
    l.new(mxs.outputs[0], next(x for x in n if x.type == 'OUTPUT_WORLD').inputs[0])
    # poeira do motor, uma nuvem de cada lado: nada flutua entre a camera e o rosto. O motor mede em metros; aqui 1 = raio do disco
    pai = K.obj('POEIRA', None, 'poeira')
    pai.scale = (0.1,) * 3
    for lado, cor_, forca in ((-1, (1, 0.85, 0.65), 0.5), (1, AC, 0.8)):
        K.poeira(Vector((HX + lado * (2.4 + abs(HX)), -2.2, 0)) * 10, 150, 11.0, cor_, forca, 7 + lado)
    for o in K.colecao('poeira').objects:
        o.parent = pai if o != pai else None

    # ---------------- a musica ----------------
    F_ = Filme(ctx, dict(cam=tuple(P.cam), d=P.d, lente=P.lente, B0=float(B0), B1=float(B1), BETAS=BETAS, R_AG=TAB[:, 0], TH_AG=TAB[:, 1], PONTA=PONTA, kk=PL['lente']))
    cache.frame_start = F_.fio(arq_)
    F_.cameras()
    E.grava(F_.C)
    for o in (GIRO, sulco, disco, PONTOS, po, RODA):
        o.cycles.use_motion_blur, o.cycles.motion_steps = True, 3
    sc.view_settings.look, sc.view_settings.exposure = 'AgX - Very High Contrast', 0.25
    return F_


# ================================================================ a musica: agulha, canais e onde cada camera olha ================================================================
class Filme:
    """Da musica (sinais do motor) aos canais, aos planos e ao fio. Os cortes sao os de capa_cortes."""

    def __init__(self, ctx, D):
        self.D, self.fps, self.NF = D, ctx.fps, ctx.nf
        self.t, self.q = np.arange(self.NF) / self.fps, np.arange(1, self.NF + 1)
        self.quadro = lambda x: int(np.clip(round(x * self.fps) + 1, 1, self.NF))
        self.m = m = CC.musica(ctx.S, ctx.t0, self.fps, self.NF)
        self.QD = self.quadro(CC.revelacoes(m)[0])
        self.td, self.depois = (self.QD - 1) / self.fps, (self.q >= self.QD).astype(float)
        self.ch = {k: np.asarray(x, float) for k, x in ctx.ch.items()}
        # REGRA do dono (21/12): disco sem agulha no maximo 1 s, em qualquer musica
        self.POUSA = next((x for x in m['batidas'] if 0.25 <= x <= SEM_AGULHA), 0.6)
        self._planos(CC.plano(m, abre=(CC.MACRO, self.POUSA)))
        self._corte()
        self._historia()

    # ------------------------------------------------ que plano a camera mostra em cada corte
    def _planos(self, cs):
        """planos = [(tipo, quadro inicial, quadro final, camera)]. A politica diz quando e principal ou nao; aqui se diz o que a camera ve na Espiral."""
        P, B, X = CC.PRINCIPAL, CC.BAIXA, CC.MACRO
        rotulo = lambda x: next((r for a, z, r in self.m['secoes'] if a <= x < z), 'main')
        pre, pos = [c for c in cs if c[0] < self.td - 1e-3], [c for c in cs if c[0] >= self.td - 1e-3]
        rap = [c for c in pre if c[2] == 'subida']; ab = [c for c in pre if c[2] != 'subida']
        fora, pr = [], 0
        for x, c, mot in ab:
            if mot == 'momento': tipo = 'toque'                               # abre em close: a agulha desce e pousa
            elif c == P: tipo = 'mesa' if pr % 2 == 0 else 'alto'; pr += 1
            else: tipo = 'pouso' if c == B else 'agulha'
            fora.append((tipo, self.quadro(x), c))
        fora += [(t, self.quadro(x), c) for (x, c, _), t in zip(rap, ('agulha', 'sulco', 'chega')[-len(rap):] if rap else ())]
        fora[0] = (fora[0][0], 1, fora[0][2])
        if not pos or pos[0][0] > self.td + 1e-3: pos = [(self.td, P, 'drop')] + pos
        vez = 0
        for k, (x, c, mot) in enumerate(pos):
            fim = pos[k + 1][0] if k + 1 < len(pos) else self.NF / self.fps
            if c == P: tipo = 'capa'
            elif mot == 'subida':
                if fora[-1][2] == c: c = X if c == B else B
                tipo = 'rosto' if c == B else 'agulha'
            else:
                calmo = CL.TP.PARAMS['section_gain'].get(rotulo(x + 0.5), 0.85) < 0.6
                tipo = 'rosto' if calmo or fim - x < 12 * CC.tempo(self.m) else ('volta', 'volta', 'rosto')[vez % 3]; vez += tipo != 'rosto' or not calmo
                c = X if tipo == 'volta' else B
            fora.append((tipo, self.quadro(x) + (k == 0), c))
        fins = [a for _, a, _ in fora[1:]] + [self.NF + 1]
        self.planos = [(t, a, z - 1, c) for (t, a, c), z in zip(fora, fins) if z - 1 >= a]
        for (_, _, _, a), (_, _, _, b) in zip(self.planos, self.planos[1:]):
            assert a != b or a == P, 'mesma camera dos dois lados de um corte'

    def _em(self, *tipos):
        v = np.zeros(self.NF, bool)
        for t, a, z, _ in self.planos:
            if t in tipos: v[a - 1:z] = True
        return v

    # ------------------------------------------------ a agulha corta o sulco
    def _corte(self):
        D, t, td = self.D, self.t, self.td
        sulco = self._em('sulco')
        self.no_sulco = sulco.astype(float)
        vel = np.where(t < self.POUSA, 0, 1.0) * np.where(sulco, 0.30, 1.0) * (0.8 + 0.5 * suave((t - td + 1.5) / 1.4)) * (1 - self.depois)
        feito = np.cumsum(vel * (1 + 0.4 * self.ch['caixa']))           # empurra no snare
        feito = np.clip(feito / max(feito[self.QD - 1], 1e-9), 0, 1)
        tb = lambda x, y: np.interp(x, D['BETAS'], y)
        self.BETA = D['B0'] + (D['B1'] - D['B0']) * feito
        self.RC = tb(self.BETA, D['R_AG']) / PASSO
        self.th_ag = lambda b: tb(b, D['TH_AG'])
        gira = self.th_ag(self.BETA) - self.RC * 2 * math.pi       # o sulco sai sempre debaixo da agulha
        espera = np.cumsum(np.where(t < self.POUSA, 1, 0)[::-1])[::-1] * 0.13 * 24 / self.fps
        self.gira = gira - gira[self.QD - 1] - espera
        lado, compasso = np.sign(gira[self.QD - 1] - gira[0]) or 1.0, _mediana_dif(self.m['tempos1'], 4 * self.m['passo'])
        for tipo, a, z, _ in self.planos:                          # no passeio o disco da voltas INTEIRAS, uma por compasso: na principal o rosto esta em pe
            if tipo == 'volta':
                self.gira = self.gira + lado * max(1, round((z - a + 1) / self.fps / compasso)) * 2 * math.pi * np.clip((self.q - a) / (z + 1 - a), 0, 1)
        P_ = np.array(D['PONTA'])
        self.PT = np.stack([tb(self.BETA, P_[:, k]) for k in range(3)], -1)

    # ------------------------------------------------ canais
    def _historia(self):
        t, td, on, dt24, ch = self.t, self.td, self.depois, 24 / self.fps, self.ch
        cheio = lambda x: np.clip(x / max(1e-6, np.percentile(x, 95)), 0, 1)
        secao = np.where(on > 0, 0.25 + 0.75 * ch['secao'], 1.0)      # na subida os sinais valem inteiros: a gravacao nao apaga
        c = self.C = dict(kick=ch['kick'] * secao, caixa=ch['caixa'] * secao, **{k: cheio(ch[k]) * secao for k in ('hat', 'baixo', 'voz')})
        ch['drop'][self.QD - 1] = 1.0                                 # o clarao comeca no quadro da revelacao, nao no seguinte
        c['drop'], c['secao'], c['aceso'], c['drop_t'] = ch['drop'], secao, on, np.maximum(t - td, 0)
        c['golpe_t'] = np.where(ch['drop'] > 1e-4, -0.7 * np.log(np.maximum(ch['drop'], 1e-4)), 99.0)     # o canal drop do motor cai em exp(-t/0,7)
        b = np.array([x for x in self.m['batidas'] if x > td + 0.3] or [1e9])
        k = np.searchsorted(b, t + 1e-6) - 1
        c['bate_t'] = np.where(k >= 0, t - b[np.maximum(k, 0)], 99.0)
        k_ = max(1, int(0.4 * self.fps))
        c['perto'] = np.convolve(np.pad(self._em('toque', 'agulha', 'sulco', 'volta').astype(float), (k_, k_), 'edge'), np.ones(2 * k_ + 1) / (2 * k_ + 1), 'same')[k_:-k_]
        c['calma'], c['corte'], c['braco'], c['giro_disco'] = self.no_sulco, self.RC, self.BETA, self.gira
        c['cheia'] = np.where(on > 0, 0.62 + 0.38 * np.clip(ch['secao'] / 0.85, 0, 1), 0.34 + 0.14 * suave((t - td + 1.4) / 1.3))
        c['braco_sobe'] = -0.085 * (1 - suave((t - self.POUSA + 0.75) / 0.75)) + 0.0012 * np.sin(t * 190) * ((t > self.POUSA) & (t < td))
        # o que gira so avanca: a batida da impulso, nunca puxa para tras (dono, 23/12)
        c['giro_vel'], c['giro_imp'] = np.cumsum(np.where(on > 0, 0.018, 0.012)) * dt24, np.cumsum(c['kick'] * on) * dt24
        c['corre'] = np.cumsum(np.full(self.NF, 0.16)) * dt24
        c['pontos'] = np.cumsum(np.where(on > 0, np.minimum(0.0035 + 0.012 * c['kick'], 0.019), 0.050)) * dt24

    # ------------------------------------------------ onde cada camera do motor olha
    def pose(self, tipo, a, z):
        D, PT, kk = self.D, self.PT, self.D['kk']
        p, casa, LC, FORA = lambda *x: np.array(x, float), np.array(D['cam'], float), D['lente'], np.array((0, -1.0, 0))
        hx, _, hz = casa
        qual = lambda u: int(round(a - 1 + (z - a) * u))
        ponta, perto = lambda u: PT[qual(u)], lambda u: PT[qual(u)] + (-0.02, -0.07, 0.03)

        def grua(f, lente, psi, az, dist, olha, foco=None, n=2, curva=lambda u: u):
            """psi: altura sobre o disco (90 = de frente); az: de que lado; olha: para onde."""
            def em(u):
                u = curva(u); vai = lambda x: x[0] + (x[1] - x[0]) * u
                ps, az_, al = math.radians(vai(psi)), math.radians(vai(az)), olha(u)
                lado = p(math.sin(az_), 0, -math.cos(az_))
                return al + vai(dist) * (math.cos(ps) * lado + math.sin(ps) * FORA), al, (foco or olha)(u), math.cos(ps) * FORA - math.sin(ps) * lado, lente[0] * (lente[1] / lente[0]) ** u, f
            return em, n, 'LINEAR'

        def reta(f, p0, p1, a0, a1, foco):
            return lambda u: (p0 + (p1 - p0) * u, a0 + (a1 - a0) * u, foco, p(0, 0, 1), LC, f), 2, 'SINE'

        def sulco(u):                                             # dentro do sulco: entre duas cristas, olhando a agulha que vem cortando
            k, abre = qual(u), 0.34 - 0.20 * u
            th, r = self.th_ag(self.BETA[k]) + abre, (self.RC[k] + abre / (2 * math.pi) + 0.5 + 2) * PASSO
            return p(r * math.cos(th), -0.044 - 0.010 * u, -r * math.sin(th)), PT[k] + (0, 0.024, 0), PT[k], FORA, 30.0 * kk, 22.0

        def passeio(u):
            """Pelas tres posicoes que o dono marcou no Blender (E110), sem parar em nenhuma: rente a agulha, sobe, e vem para a frente do disco."""
            s = 0.75 * u + 0.25 * float(suave(u))
            if sum(t == 'volta' for t, x, _, _ in self.planos if x < a) % 2: s = 1 - s
            giros = [Euler([math.radians(x) for x in r]).to_matrix() for _, r in PRINTS]
            passa = lambda v: v[0] * (1 - s) ** 2 + (2 * v[1] - 0.5 * (v[0] + v[2])) * 2 * s * (1 - s) + v[2] * s ** 2
            pos, k = passa([p(*x) for x, _ in PRINTS]), float(suave(s / 0.8))
            return pos, pos - passa([p(*g.col[2]) for g in giros]), PT[self.QD - 1] * (1 - k) + p(0, -0.10, 0) * k, passa([p(*g.col[1]) for g in giros]), 40.0 * kk, 6.3

        entre = lambda x, y: lambda u: p(*x) + (p(*y) - p(*x)) * u
        if tipo == 'toque': return grua(7.0, (46 * kk,) * 2, (25, 36), (84, 62), (0.56, 0.44), perto, ponta)
        if tipo == 'pouso': return grua(4.0, (46 * kk,) * 2, (13, 20), (104, 76), (1.45, 1.05), perto, ponta)
        if tipo == 'agulha': return grua(7.0, (40 * kk,) * 2, (24, 31), (70, 44), (0.70, 0.52), perto, ponta)
        if tipo == 'mesa': return grua(2.2, (44 * kk,) * 2, (36, 46), (-26, -10), (3.9, 3.5), entre((0.10, 0, 0.16), (0.12, 0, 0.02)), lambda u: p(0.60, 0, -0.40))
        if tipo == 'alto': return grua(2.8, (46 * kk,) * 2, (66, 56), (24, -14), (3.3, 2.7), entre((0.22, 0, -0.10), (0.30, 0, -0.16)))
        if tipo == 'chega': return grua(2.8, (30 * kk, LC), (11, 90), (46, 0), (1.5, D['d']), entre((0.62, 0, -0.50), (hx, 0, hz)), n=9, curva=lambda u: u * u)
        if tipo == 'sulco': return sulco, 5, 'LINEAR'
        if tipo == 'volta': return passeio, 13, 'LINEAR'
        # a principal anda devagar (dono, 22/12): de lado, para o relevo mostrar a profundidade, e quase nada para a frente: a moldura fica no quadro
        if tipo == 'capa': return reta(4.0, casa, casa + (-min(0.55, 0.055 * (z - a) / self.fps), 0.03 * D['d'], 0.03), p(hx, 0, hz), p(hx, 0, hz + 0.02), p(0, -0.08, 0))
        return reta(3.2, p(hx * 0.45 - 0.16, -5.2, hz * 0.45), p(0.10, -4.2, 0.03), p(hx * 0.45, 0, hz * 0.45), p(0, 0, 0.05), p(0, -0.12, 0))

    def cameras(self):
        """REGRA do rosto (dono, 19/12), no nosso limite mais duro: na principal e no rosto, ate 6 graus da frente dele. Excecao dele (21/12): os planos da agulha."""
        face, casa = np.array((0, -0.1, 0)), np.array(self.D['cam'], float) - (0, -0.1, 0)
        angulo = lambda v: math.degrees(math.acos(min(1.0, v @ casa / np.linalg.norm(v) / np.linalg.norm(casa))))
        self.graus = max([angulo(self.pose(t, a, z)[0](u)[0] - face) for t, a, z, _ in self.planos if t in ('capa', 'rosto') for u in (0, 0.5, 1)] or [0.0])
        if self.graus > 6.0: raise ValueError('camera a %.1f graus do rosto (limite 6)' % self.graus)
        self.cortes = E.cameras(self.planos, self.pose)

    # ------------------------------------------------ o fio de vinil que a agulha levanta
    def _fio(self, k):
        t, PT = self.t, self.PT
        vivo = float(np.clip((t[k] - self.POUSA) / 1.1, 0, 1)) ** 0.8
        tau, comp = max(0.0, t[k] - self.td), 0.02 + 0.98 * vivo
        s = np.linspace(0, comp, NFI); p0 = PT[min(k, self.QD - 1)]
        fora = np.array([p0[0], 0, p0[2]]) / math.hypot(p0[0], p0[2])
        ao, cima = np.array([fora[2], 0, -fora[0]]), np.array([0, -1.0, 0])
        eixo = np.outer(0.10 * s ** 0.6, ao) + np.outer(0.30 * s ** 1.15, cima) + np.outer(0.20 * s ** 1.6, fora)
        rr = 0.050 * suave(s / 0.30) * (0.45 + 1.1 * ruido(s * 5 - t[k] * 2, 4))
        fase = s * 46 - t[k] * 20 + 5 * ruido(s * 4 - t[k] * 1.5, 9)
        eixo = eixo + np.outer(0.12 * s * (ruido(s * 4 - t[k] * 1.3, 21) - 0.5), ao) + np.outer(0.12 * s * (ruido(s * 4 - t[k] * 1.3, 33) - 0.5), fora)
        c = p0 + eixo + np.outer(rr * np.cos(fase), ao) + np.outer(rr * np.sin(fase), fora * 0.8 + cima * 0.35) + cima * 0.004
        if tau > 0: c = c + np.outer(np.full(NFI, 1), cima * (tau * 14) + fora * (tau * 5))      # no drop o fio se solta e some para cima
        tg = np.gradient(c, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1), 1e-9)[:, None]
        n1 = np.cross(tg, cima + 0.01); n1 /= np.maximum(np.linalg.norm(n1, axis=1), 1e-9)[:, None]; n2 = np.cross(tg, n1)
        gr = 0.0030 * np.minimum(1, (comp - s) / 0.05 + 0.15) * (1 if t[k] > self.POUSA and tau < 0.6 else 0)
        an = np.arange(LAD) / LAD * 2 * math.pi
        return (c[:, None] + (n1[:, None] * np.cos(an)[None, :, None] * 1.5 + n2[:, None] * np.sin(an)[None, :, None] * 0.6) * gr[:, None, None]).reshape(-1, 3)

    def fio(self, arquivo):
        a, z = max(0, self.quadro(self.POUSA) - 2), min(self.NF - 1, self.quadro(self.td + ANTES_FIO))
        with open(arquivo, 'wb') as g:
            g.write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, NFI * LAD, 0.0, 1.0, z - a + 1))
            for k in range(a, z + 1): g.write(np.asarray(self._fio(k), dtype='<f4').tobytes())
        return a + 1

    # ------------------------------------------------ para o servico
    def estados(self):
        """Seis quadros que contam o filme (preview_stills): a agulha pousando, agulha, sulco, revelacao, capa inteira, outra camera."""
        meio = lambda tipos: next(((a + z) // 2 for t, a, z, _ in self.planos if t in tipos), None)
        cheia = next(((a + min(z, a + 4 * self.fps)) // 2 for t, a, z, _ in self.planos if t == 'capa'), self.NF)
        return {'1_calma': self.quadro(self.POUSA), '2_kick': meio(('agulha', 'pouso', 'toque')) or self.quadro(self.td * 0.7), '3_caixa': meio(('sulco', 'alto')) or self.quadro(self.td * 0.9),
                '4_hat': min(self.NF, self.QD + int(0.17 * self.fps)), '5_baixo': cheia, '6_drop': meio(('volta', 'rosto')) or self.NF}

    def resumo(self):
        return 'agulha pousa em %.2f s; revelacao em %.2f s; planos %s; rosto a no maximo %.1f graus' % (self.POUSA, self.td, ' '.join('%s@%.2f' % (p[0], (p[1] - 1) / self.fps) for p in self.planos), self.graus)


def _mediana_dif(ts, padrao):
    d = sorted(b - a for a, b in zip(ts, ts[1:]))
    return d[len(d) // 2] if d else padrao
