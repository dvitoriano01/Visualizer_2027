# TPL20 - artefato_alien v2 (2026-12-10, EXPERIMENT): UM heroi = cubao formado por centenas de cubinhos (4 tamanhos)
# encaixados como artefato; pedra/vidro fosco OPACO; chanfro reto so nas 12 arestas da silhueta; nucleo de luz quente
# atras das frestas. Reacao CONTIDA e REVERSIVEL: cada cubinho = origem + deslocamento(canais) e rotacao(canais);
# todos os termos sao funcoes do valor ATUAL dos canais do AUDIO_BANDS (sem integral): canais em zero -> origem exata.
# Substitui o T4c reprovado (cubo + 4 satelites + blocos de fratura). Reuso: divide()/chanfra_cubao() do build_t4c
# (via core_evolucao), generalizados aqui para 4 tamanhos.
import bpy, math, random
from mathutils import Vector
import tpl_core as K
import core_evolucao as E

# ---------------- parametros (tudo trocavel; nada solto no codigo) ----------------
ART = dict(
    lado=2.6, n=12, semente=23,
    tamanhos=((4, 0.10), (3, 0.22), (2, 0.40)),     # (tamanho em celulas, prob. de tentar) - o resto vira 1
    fresta=0.012, fresta_ao=0.06, fresta_ganho=4.0,             # fresta entre cubinhos (x lado)
    chanfro=0.065,             # chanfro reto das 12 arestas externas (x lado)
    relevo=0.22,               # saliencia maxima de repouso (x celula), so fora das arestas
    # reacoes (distancias em x lado do cubao)
    kick=0.035,                # respiro: afastamento radial curto
    baixo=0.025,                # deriva lenta (direcao propria)
    hat=0.006,                 # tremor fino (so a fracao hat_frac)
    hat_frac=0.45, hat_freq=2.3,
    caixa_frac=0.12, caixa_ang=28.0, caixa_sai=0.35,   # poucos giram rapido (graus) e saem meia peca
    drop_min=0.08, drop_max=0.70,                      # dispersao limitada (x lado)
    drop_lim=(0.0, 0.45), cascas=5,   # limiar por casca (cantos/arestas e pequenos soltam primeiro)
    drop_giro=40.0,            # giro maximo no drop (graus), atrasado em relacao ao deslocamento (env^2)
    flutua=0.05, flutua_freq=(0.035, 0.08), flutua_giro=10.0,   # flutuacao suave (so com envelope > 0)
    z_min=-0.35,               # componente vertical minima da direcao (ninguem afunda no piso)
    pedra=((0.16, 0.165, 0.175), (0.22, 0.22, 0.225), (0.12, 0.125, 0.135), (0.26, 0.25, 0.24)),
    rug=(0.30, 0.55), coat=0.35,
    nucleo=(1.0, 0.80, 0.60), nucleo_lado=0.55,        # branco-quente, quase dessaturado
    nucleo_expr='0.22 + 0.6*kick*kick + 0.25*baixo + 0.5*drop',
    luz_w=320.0, nucleo_ganho=3.0,
)


_CTRL = {}


def _ctrl():
    """Objeto-controle com 1 envelope de drop por CASCA (limiar proprio): env_j = ease-out cubico de
    max(0, drop - lim_j)/(1 - lim_j). Expressao curta (limite de 256 caracteres do driver) e 'simple expression'."""
    o = bpy.data.objects.get('Art_Ctrl')
    if o:
        return o
    o = bpy.data.objects.new('Art_Ctrl', None); bpy.context.scene.collection.objects.link(o)
    lo, hi = ART['drop_lim']; nc = ART['cascas']
    for j in range(nc):
        lim = lo + (hi - lo) * j / max(nc - 1, 1)
        o['env%d' % j] = 0.0
        x = '(1-max(0,drop-%.3f)/%.3f)' % (lim, 1.0 - lim)
        K.driver(o, '["env%d"]' % j, '1-%s*%s*%s' % (x, x, x), 1.0, 0.0)
    _CTRL['o'] = o
    return o


def _drv(o, caminho, idx, expr, casca):
    """Driver curto: variaveis k,c,h,b (canais) e e (envelope da casca); 'frame' embutido."""
    d = o.driver_add(caminho, idx).driver
    bd, ct = K.bands(), _ctrl()
    for nome, alvo, dp in (('k', bd, '["kick"]'), ('c', bd, '["caixa"]'), ('h', bd, '["hat"]'), ('b', bd, '["baixo"]'),
                           ('e', ct, '["env%d"]' % casca)):
        if (nome + '*') in expr or ('*' + nome) in expr:
            v = d.variables.new(); v.name, v.type = nome, 'SINGLE_PROP'
            v.targets[0].id = alvo; v.targets[0].data_path = dp
    d.expression = expr
    assert len(expr) < 256, expr


def divide(n, rnd, tamanhos):
    """Generaliza build_t4c.divide: blocos de 4/3/2/1 celulas sem sobreposicao; devolve so os que tocam a casca."""
    livre = {(x, y, z) for x in range(n) for y in range(n) for z in range(n)}
    saida = []

    def poe(c, s):
        if any(c[i] + s > n for i in range(3)):
            return
        cels = [(c[0] + i, c[1] + j, c[2] + k) for i in range(s) for j in range(s) for k in range(s)]
        if all(x in livre for x in cels):
            livre.difference_update(cels); saida.append((c, s))
    for s, p in tamanhos:
        ordem = sorted(livre); rnd.shuffle(ordem)
        for c in ordem:
            if rnd.random() < p:
                poe(c, s)
    for c in sorted(livre):
        poe(c, 1)
    return [(c, s) for c, s in saida if any(v == 0 or v + s == n for v in c)]


def pedra(nome, cor, rnd):
    """Pedra/vidro fosco OPACO, dessaturado: rugosidade com ruido, verniz leve, microrelevo (sem transmissao)."""
    A = ART
    m = K.pbr(nome, cor, 0.15, sum(A['rug']) / 2)
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    b.inputs['Coat Weight'].default_value = A['coat']; b.inputs['Coat Roughness'].default_value = 0.18
    tc = K._no(m, 'ShaderNodeTexCoord')
    ns = K._no(m, 'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 6.0 + rnd.uniform(0, 3)
    ns.inputs['Detail'].default_value = 8.0
    rp = K._no(m, 'ShaderNodeMapRange'); rp.inputs['To Min'].default_value, rp.inputs['To Max'].default_value = A['rug']
    bp = K._no(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.01
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector']); nt.links.new(ns.outputs['Fac'], rp.inputs['Value'])
    nt.links.new(rp.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # luz interna nas FRESTAS: emissao quente = (1 - oclusao) -> so dentro das fendas/encaixes; pulsa com o nucleo
    ao = K._no(m, 'ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = A['fresta_ao']
    inv = K._no(m, 'ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    pw = K._no(m, 'ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
    mu = K._no(m, 'ShaderNodeMath'); mu.operation = 'MULTIPLY'
    nt.links.new(ao.outputs['AO'], inv.inputs[1]); nt.links.new(inv.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], mu.inputs[0])
    K.driver(mu.inputs[1], 'default_value', A['nucleo_expr'], A['fresta_ganho'], 0.0)
    b.inputs['Emission Color'].default_value = (*A['nucleo'], 1)
    nt.links.new(mu.outputs[0], b.inputs['Emission Strength'])
    return m


def _unit(rnd):
    return Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()


def artefato(pai, col='heroi'):
    """Cria os cubinhos (filhos de `pai`) com drivers de reacao. Devolve a lista (obj, origem)."""
    A = ART
    rnd = random.Random(A['semente'])
    L, n = A['lado'], A['n']
    cel = L / n
    mats = [pedra('Art_Pedra_%d' % i, c, rnd) for i, c in enumerate(A['pedra'])]
    meshes, pecas = {}, []
    for idx, (c, s) in enumerate(divide(n, rnd, A['tamanhos'])):
        p0 = Vector(tuple((c[i] + s / 2) * cel - L / 2 for i in range(3)))
        nfaces = sum((c[i] == 0) + (c[i] + s == n) for i in range(3))
        aresta = nfaces >= 2
        d = max(range(3), key=lambda i: abs(p0[i]) + rnd.random() * 0.02)
        fora = Vector((0, 0, 0)); fora[d] = 1.0 if p0[d] >= 0 else -1.0
        sal = 0.0 if aresta else rnd.uniform(-0.8, 1.0) * A['relevo'] * cel
        sal = max(sal, 0.0) if nfaces else sal
        m = rnd.randrange(len(mats))
        lado_c = s * cel - A['fresta'] * L
        if aresta:                                   # chanfro reto so na silhueta: malha propria cortada
            me = E.cubo('Art_m_%03d' % idx, lado_c, mats[m])
            E.chanfra_cubao(me, p0, L / 2 - A['fresta'] * L / 2, A['chanfro'] * L)
        else:
            if (s, m) not in meshes:
                meshes[(s, m)] = E.cubo('Art_m%d_%d' % (s, m), lado_c, mats[m])
            me = meshes[(s, m)]
        o = bpy.data.objects.new('Art_%03d' % idx, me); K.colecao(col).objects.link(o)
        o.parent = pai
        org = p0 + fora * sal
        o.location = org; o['org'] = tuple(org)
        _reacoes(o, org, s, nfaces, rnd)
        pecas.append((o, org))
    return pecas


def _reacoes(o, org, s, nfaces, rnd):
    """Deslocamento e giro = soma de termos (canal atual) x (parametros aleatorios fixos). Nenhum termo acumula."""
    A = ART
    L = A['lado']
    r = org.normalized() if org.length > 1e-6 else Vector((0, 0, 1))
    dd = (r + 0.45 * _unit(rnd)).normalized()                       # direcao do drop: radial com desvio proprio
    dd.z = max(dd.z, A['z_min']); dd.normalize()
    db = (0.5 * r + _unit(rnd)).normalized()                         # deriva do baixo
    canto = (nfaces >= 2) * 0.5 + (s == 1) * 0.3                     # cascas: cantos/arestas e pequenos soltam antes
    nc = A['cascas']
    casca = min(nc - 1, max(0, int(round((rnd.random() - 0.45 * canto) * (nc - 1)))))
    u = rnd.random()
    dist = (A['drop_min'] + (A['drop_max'] - A['drop_min']) * u * u * u) * L / (1.0 + 0.25 * (s - 1)) * (1 - 0.4 * casca / max(nc - 1, 1))
    w = rnd.uniform(*A['flutua_freq']); ph = [rnd.uniform(0, 6.283) for _ in range(6)]
    hat = rnd.random() < A['hat_frac']
    cx = rnd.random() < A['caixa_frac']
    kk = A['kick'] * L * rnd.uniform(0.6, 1.4)
    hf = A['hat_freq'] * rnd.uniform(0.8, 1.2)
    g3 = lambda x: ('%.4g' % x)
    for k in range(3):                                   # pos = origem + k*k*a + b*b*a + e*(D + F*sin) [+ h*H*sin] [+ c*c*C]
        t = '%s+%s*k*k+%s*b*b+e*(%s+%s*sin(frame*%s+%s))' % (g3(org[k]), g3(kk * r[k]), g3(A['baixo'] * L * db[k]),
                                                              g3(dist * dd[k]), g3(A['flutua'] * L), g3(w), g3(ph[k]))
        if hat:
            t += '+%s*h*sin(frame*%s+%s)' % (g3(A['hat'] * L), g3(hf), g3(ph[k + 3]))
        if cx:
            t += '+%s*c*c' % g3(A['caixa_sai'] * s * L / A['n'] * r[k])
        _drv(o, 'location', k, t, casca)
    eixo = _unit(rnd); g = math.radians(A['drop_giro']) * rnd.uniform(0.3, 1.0)
    gc = math.radians(A['caixa_ang']) * rnd.choice((-1, 1)) if cx else 0.0
    for k in range(3):                                   # giro = e*e*G (atrasado: sai, depois gira) + flutuacao [+ caixa]
        t = 'e*(e*%s+%s*sin(frame*%s+%s))' % (g3(g * eixo[k]), g3(math.radians(A['flutua_giro']) * eixo[(k + 1) % 3]),
                                              g3(w * 0.8), g3(ph[k + 3]))
        if cx:
            t += '+%s*c*c' % g3(gc * eixo[k])
        _drv(o, 'rotation_euler', k, t, casca)


def nucleo(pai, centro, col='heroi'):
    """Nucleo de luz interna branco-quente (cubo emissivo + ponto) atras das frestas; pulsa com kick/baixo/drop."""
    A = ART
    me = E.cubo('Art_Nucleo', A['lado'] * A['nucleo_lado'], K.emissivo('Art_Nucleo', A['nucleo'], A['nucleo_expr'], A['nucleo_ganho'], 0.3))
    o = bpy.data.objects.new('Art_Nucleo', me); K.colecao(col).objects.link(o); o.parent = pai
    o.visible_shadow = False
    K.luz('Art_Luz', 'POINT', tuple(centro), None, A['nucleo'], A['nucleo_expr'], A['luz_w'], tam=(0.35, 0.35))
    return o
