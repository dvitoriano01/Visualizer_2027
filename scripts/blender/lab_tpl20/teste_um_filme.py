# UM FILME SO (dono da Zentraw, 23/12, E122): "um so e o mesmo, que so se difere pela configuracao de formato de camera [...] QUALQUER audio com a mesma precisao".
# Toda familia capa_*: mesma musica = mesmos cortes, planos, canais e caminho de camera em 9x16 e 16x9; so a lente muda. E os momentos obrigatorios de cada template.
#   blender -b --factory-startup --python teste_um_filme.py [-- parte=1/4]     (sem render; as partes podem rodar juntas)
import glob, json, math, os, re, sys, tempfile, types
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import bpy
import numpy as np
import capa_cortes as CC, capa_lib as CL, capa_motor as CM, capa_pecas as E, fam_capa_ambar as AMB, fam_capa_eclipse as ECL, fam_capa_espiral as ESP, fam_capa_iris as IRI, fam_capa_lacre as LAC
PARTE, DE = (int(x) for x in next((a[6:] for a in sys.argv if a.startswith('parte=')), '1/1').split('/'))
n = [0, 0]


def confere(v, nome):
    n[0 if v else 1] += 1
    if not v: print('FAIL', nome, flush=True)


# ---- 1. no codigo: o formato so escolhe a planta (enquadramento)
sem_nota = lambda p: re.sub(r'#.*', '', open(os.path.join(AQUI, p), encoding='utf-8').read())
confere(not re.search(r'formato|16x9|9x16', sem_nota('capa_cortes.py')), 'capa_cortes.py olha o formato')
for t in CM.CATALOGO:
    f = 'fam_%s.py' % t['familia']; s = sem_nota(f)
    confere(s.count('formato') == 1 and 'PLANTAS[ctx.formato]' in s, f + ': o formato so pode aparecer em PLANTAS[ctx.formato]')
    confere(len(re.findall(r'16x9|9x16', s)) == 2, f + ': 16x9 e 9x16 so na tabela PLANTAS')

# ---- 1b. nada gira e volta com a batida (dono, 23/12: "HORRIVEL!!! Nao repetir esse tipo de animacao"). O que gira so ganha impulso
VAI_E_VOLTA = re.compile(r'\b(kick|caixa|hat|baixo|voz|drop|secao)\b')
giros = lambda s: re.findall(r"K\.driver\(\w+, 'rotation_euler', (.+), idx=\d\)", s)
confere(VAI_E_VOLTA.search("'0.2*kick'") and giros("K.driver(X, 'rotation_euler', '0.2*kick', idx=1)"), 'o conferidor de giro nao acusa o erro')
SO_AVANCA = ('gira', 'escorre', 'giro_vel', 'giro_imp', 'corre', 'pontos', 'giro_disco', 'vento')      # canais de giro: nunca trocam de sentido
GIRA_NA_MALHA = {'capa_ambar': ('gira', 'escorre')}  # o anel e a massa giram nos nos de geometria, nao no objeto: o que se confere e o canal, na parte 2
for t in CM.CATALOGO:
    f = 'fam_%s.py' % t['familia']; g = giros(sem_nota(f)); m = GIRA_NA_MALHA.get(t['familia'], ())
    confere(g or m, f + ': nenhum giro encontrado para conferir')
    for e in g: confere(not VAI_E_VOLTA.search(e), f + ': giro que vai e volta com a batida: ' + e)
    for k in m: confere(k in SO_AVANCA and "'%s'" % k in sem_nota(f), f + ': canal de giro %s fora da conferencia' % k)

# ---- 2. na pratica: a mesma musica nos dois formatos. Geometria de mentira, igual nos dois; so a planta muda
BETAS = np.radians(np.linspace(-4, 16, 81)); r = np.interp(BETAS, (BETAS[0], BETAS[-1]), (1.05, 0.70)); th = np.interp(BETAS, (BETAS[0], BETAS[-1]), (0.6, 0.9))
PONTA = [(a * np.cos(b), 0.0, -a * np.sin(b)) for a, b in zip(r, th)]


CENA = dict(cam=(0.4, -8.0, 0.2), d=8.0, lente=50.0)
GEOMETRIA = {'capa_espiral': dict(B0=float(BETAS[10]), B1=float(BETAS[70]), BETAS=BETAS, R_AG=r, TH_AG=th, PONTA=PONTA, letras=np.array((0.0, -0.06, 1.2, 0.9))),
             'capa_lacre': dict(nome=np.array((1.5, 0, 1.7)), selo=np.array((-1.2, 0, 1.3)), titulo=np.array((0.0, 0, -2.0)), largo=1.3),
             'capa_iris': dict(rosto=np.array((0.0, 4.0, 0.25)), letras=np.array((0.0, -3.7, -1.2, 0.9))),
             'capa_eclipse': dict(cam=(0.0, -6.25, 0.18), d=6.25, lente=63.0, rosto=np.array((0.0, 0.13, 0.71)), ca=np.array((0.0, 2.95, 0.97)), ra=1.56, chao=-0.84, ponta=np.array((0.0, -0.33, -0.84)), letras=np.array((0.8, -3.0, -0.7))),
             'capa_ambar': dict(cam=(0.0, -13.4, 1.05), d=13.4, lente=135.0, nivel=100, t0=0.0, semente=33, anel=np.array((0.0, -0.26, 0.966)), nucleo=np.array((0.1, 0.0, 0.05)), papel=1.03, titulo=(np.array((-1.6, 1.03, 3.1)), np.array((1.6, 1.03, 1.7))))}
MODULOS = {'capa_espiral': ESP, 'capa_lacre': LAC, 'capa_iris': IRI, 'capa_eclipse': ECL, 'capa_ambar': AMB}
confere(set(MODULOS) == {t['familia'] for t in CM.CATALOGO}, 'template do catalogo sem teste de um filme so')


def filme(M, formato, S, ch, fps, t0, nf):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    D = dict(CENA, **GEOMETRIA[M.__name__[4:]], kk=M.PLANTAS[formato].get('lente', 1.0), tele=M.PLANTAS[formato].get('tele', 1.0))
    F = M.Filme(types.SimpleNamespace(S=S, ch=ch, fps=fps, t0=t0, nf=nf, formato=formato), D)
    E.painel(M.CANAIS, 100); F.cameras(); q = {}
    for c in E.CAMERAS:
        o = bpy.data.objects.get(c); v = []
        for a, z in [(a, z) for _, a, z, k in F.planos if o and F.cortes and k == E.CAMERAS.index(c)]:
            for k in sorted({a, (a + z) // 2, z, min(z, a + 12)}):
                bpy.context.scene.frame_set(k); v.append((*(x for l in o.matrix_world for x in l), *o.data.dof.focus_object.matrix_world.translation, o.data.dof.aperture_fstop, o.data.lens))
        q[c] = np.array(v)
    return F, q


def plano_em(F, x):
    return next(p for p in F.planos if p[1] <= F.quadro(x) <= p[2])


def momentos_espiral(F, onde, fps, deitado):
    confere(F.POUSA <= ESP.SEM_AGULHA, onde + ': disco sem agulha por %.2f s' % F.POUSA)
    tipo, a0, z0, cam = plano_em(F, F.POUSA)
    confere(tipo in ESP.CLOSE_AGULHA, onde + ': a agulha pousa no plano %s, sem close (dono, 23/12)' % tipo)
    confere(a0 == 1 and z0 / fps >= F.POUSA + 2 * CC.tempo(F.m) - 0.05, onde + ': o close do pouso acaba cedo')
    if deitado:
        o = bpy.data.objects[E.CAMERAS[cam]]
        bpy.context.scene.frame_set(F.quadro(F.POUSA)); dist = float(np.linalg.norm(np.array(o.matrix_world.translation) - F.PT[F.quadro(F.POUSA) - 1]))
        confere(dist < 0.62, onde + ': camera a %.2f da agulha no pouso' % dist)


def momentos_lacre(F, onde, fps, deitado):
    c, k, d = F.C, F.quadro(F.FURA) - 1, F.QD - 1
    confere(plano_em(F, F.FURA)[0] in LAC.CLOSE_FURO, onde + ': o plastico fura no plano ' + plano_em(F, F.FURA)[0])
    confere(F.planos[0][0] in ('titulo', 'passa') and F.ESTICA < F.FURA < F.td, onde + ': a historia do rasgo saiu da ordem')
    confere((np.diff(c['folha']) >= -1e-6).all() and (np.diff(c['rasgo']) >= -1e-6).all(), onde + ': o rasgo fecha de novo')
    confere(c['rasgo'][:max(k - 1, 0)].max(initial=0) == 0 and c['folha'][:max(k - 1, 0)].max(initial=0) <= LAC.N_ESTICA + 1e-6, onde + ': rasga antes de furar')
    confere(abs(c['folha'][d] - LAC.CHEIO) < 1e-6 and c['aceso'][d] == 1, onde + ': o rasgo nao esta inteiro na revelacao')
    confere(np.interp(F.FURA + 0.2, F.t, c['rasgo']) > 0.25, onde + ': o furo nao aparece')


def momentos_iris(F, onde, fps, deitado):
    c, d, u = F.C, F.QD - 1, CC.tempo(F.m)
    i = next(k for k, p in enumerate(F.planos) if p[0] in ('mergulho', 'passa')); a, b = F.planos[i], F.planos[i + 1]
    confere(b[0] == 'capa' and b[1] == F.QD and a[3] == b[3] == CC.PRINCIPAL, onde + ': o mergulho aprovado e um plano so, na principal, ate depois do drop')
    confere(i == 0 or F.planos[i - 1][3] != a[3], onde + ': corte para o mergulho na mesma camera')
    confere(b[2] >= min(F.NF, F.quadro(F.td + 8 * u) - 1), onde + ': corta antes de a camera sair do olho')
    o = bpy.data.objects[E.CAMERAS[a[3]]]; lugar = lambda q: (bpy.context.scene.frame_set(q), np.array(o.matrix_world.translation))[1]; cam = [lugar(q) for q in range(a[1], min(b[2], F.quadro(F.td + 6 * u)))]
    confere(max(np.linalg.norm(y - x) for x, y in zip(cam, cam[1:])) < 1.6 * 24 / fps * max(1, 0.484 / u), onde + ': a camera pula no meio do mergulho')
    confere(all(math.hypot(x[0], x[2]) < 0.75 * IRI.PUPILA for x in cam if -0.45 < x[1] < 0.6), onde + ': a camera encosta na iris ao passar pela pupila')
    confere(max(x[1] for x in cam) > 0.6, onde + ': a camera nao entra no olho')
    k = F.quadro(F.MERGULHA) - 1; confere((np.diff(c['pupila']) <= 1e-6).all() and c['pupila'][d] < 0.05, onde + ': a pupila volta com a batida ou nao abriu para a camera')
    confere(np.abs(c['palpebra'][k:]).max() < 0.15, onde + ': olho fechado no mergulho')
    confere(c['escada_t'][d] < 0 and F.TITULO > F.td + IRI.ESCADA * u, onde + ': escada ou titulo antes da hora')


def momentos_eclipse(F, onde, fps, deitado):
    c, d, u = F.C, F.QD - 1, CC.tempo(F.m); k = F.quadro(F.td - u) - 1
    confere((np.diff(c['fora']) <= 1e-6).all() and c['fora'][d] < 1e-6 and c['fora'][max(0, k - 1)] > 0.01, onde + ': o sol nao fecha a totalidade no drop')
    confere(c['traco'][max(0, k - 1)] < 0.02 and c['traco'][d] == 1.0, onde + ': o triangulo nao se desenha no ultimo tempo antes do drop')
    confere(c['titulo_b'][d] < 0 and F.td < F.TITULO < F.FECHA, onde + ': titulo ou ficha fora de hora')
    for x in ('corre', 'sobe'): confere((np.diff(c[x]) > 0).all(), onde + ': o relogio %s volta' % x)
    confere(c['onda_f'][:d].max() < 1e-6 and (np.diff(c['onda_t'][d:]) < 0).sum() >= 0.9 * sum(F.td + 0.3 * u < b < (F.NF - 2) / fps for b in F.m['batidas']), onde + ': batida sem onda na lava')
    i = next(j for j, p in enumerate(F.planos) if p[0] == 'capa'); a, b = F.planos[i - 1], F.planos[i]
    confere(a[0] in ('chega', 'passa') and b[1] == F.QD, onde + ': o plano antes do drop nao chega na capa')
    fim, ini = F.pose(*a[:3])[0](1.0), F.pose(*b[:3])[0](0.0)
    confere(np.linalg.norm(np.array(fim[0]) - ini[0]) < 0.02, onde + ': a camera pula no drop')
    confere(all(c['na_capa'][q[1] - 1:q[2]].max() == 0 for q in F.planos if q[0] in ('lava', 'rosto')), onde + ': ficha acesa em plano fechado')


def pulso(F, S, onde):
    """Dono, 24/12: "o pulso do Kick se repete como um loop". A forca de cada batida vem da musica; compassos seguidos nao saem iguais; musica baixa, pulso baixo."""
    g = np.array([(F.quadro(x) - 1, f) for x, f in F.golpes if 0 <= x < F.NF / F.fps - 0.1])
    if len(g) < 16: return
    f = g[:, 1]; confere(F.C['kick'].max() <= 1 + 1e-6 and F.C['kick'].min() >= 0, onde + ': pulso fora de 0 a 1')
    iguais = [np.abs(f[i:i + 4] - f[i + 4:i + 8]).max() < 0.02 for i in range(0, len(f) - 8, 4)]
    confere(np.mean(iguais) < 0.34, onde + ': %d de %d compassos repetem o pulso do anterior' % (sum(iguais), len(iguais)))
    alto = np.array([S.j['curves']['energy'][min(len(S.j['curves']['energy']) - 1, int(b * 100)):][:30] or [0] for b in S.beats], object); alto = np.array([np.mean(x) for x in alto])
    peso = CL.peso_das_batidas(S.j, S.beats)[0]; baixo, cheio = alto <= np.percentile(alto, 15), alto >= np.percentile(alto, 85)
    confere(peso[baixo].mean() < 0.8 * peso[cheio].mean(), onde + ': a musica baixa e o pulso nao')
    if 'a_x' in F.C:
        o = [(round(float(F.C[x + '_x'][k]), 3), round(float(F.C[x + '_z'][k]), 3)) for x in 'ab' for k in np.flatnonzero(np.diff(F.C[x + '_t']) < 0) + 1]
        confere(len(set(o)) == len(o), onde + ': duas ondas saem do mesmo ponto')


def momentos_ambar(F, onde, fps, deitado):
    c, d = F.C, F.QD - 1
    confere(F.planos[0][0] in ('titulo', 'passa'), onde + ': nao comeca pelo titulo')
    confere(all(x > F.td - 0.1 for x in F.caixas), onde + ': gota antes do drop')
    confere(c['brasa'][d] > 1.8 * c['brasa'][max(0, d - 2)], onde + ': a brasa nao acende no drop')
    confere((np.diff(c['gira']) < 0).all() and (np.diff(c['escorre']) > 0).all(), onde + ': o anel ou a massa para ou volta')


MOMENTOS = {'capa_espiral': momentos_espiral, 'capa_lacre': momentos_lacre, 'capa_iris': momentos_iris, 'capa_eclipse': momentos_eclipse, 'capa_ambar': momentos_ambar}
tmp, vistos = tempfile.mkdtemp(), 0
for arq in sorted(glob.glob(os.path.join(AQUI, '../../../lab/export/*' + CL.SUFIXO)))[PARTE - 1::DE]:
    nome = os.path.basename(arq)[:-len(CL.SUFIXO)]; j = json.load(open(arq, encoding='utf-8'))
    total = float((j['tempo'].get('beats_s') or [30])[-1])
    drop = next((float(s['t0']) for s in (j.get('music') or {}).get('sections') or [] if s.get('label') == 'drop'), total / 2)
    for t0, dur in ((max(0.0, drop - 5), 17.0), (max(0.0, drop - 25), 60.0), (0.0, 60.0)):
        fps = 24; dur = min(dur, total - t0); nf = int(round(dur * fps)); onde = '%s t0=%.1f dur=%.1f' % (nome, t0, dur)
        ch, S, _ = CL.sinais(arq, tmp, fps, t0, nf)
        vistos += 1
        for nome_f, M in MODULOS.items():
            onde = '%s %s t0=%.1f dur=%.1f' % (nome_f, nome, t0, dur)
            (A, a), (B, b) = (filme(M, f, S, ch, fps, t0, nf) for f in ('9x16', '16x9'))
            confere(A.planos == B.planos, onde + ': planos diferentes')
            confere(A.planos[0][1] == 1 and A.planos[-1][2] == nf and all(x[2] + 1 == y[1] for x, y in zip(A.planos, A.planos[1:])), onde + ': planos com buraco ou um por cima do outro')
            confere(A.cortes == B.cortes, onde + ': cortes diferentes')
            ruins = [k for k in A.C if not np.array_equal(A.C[k], B.C[k])]
            confere(set(A.C) == set(B.C) and not ruins, onde + ': canais diferentes %s' % ruins)
            confere(all(a[c].shape == b[c].shape and np.allclose(a[c][..., :-1], b[c][..., :-1], atol=1e-4) for c in a), onde + ': caminho da camera diferente')
            confere(set(A.C) == set(M.CANAIS), onde + ': canal declarado e nao escrito, ou o contrario')
            confere(all(np.isfinite(v).all() for v in A.C.values()), onde + ': canal com conta quebrada')
            confere(len(bpy.data.cameras) == 3, onde + ': %d cameras; o padrao sao 3' % len(bpy.data.cameras))
            for k in SO_AVANCA:
                if k in A.C: d = np.diff(np.asarray(A.C[k], float)); confere((d >= -1e-6).all() or (d <= 1e-6).all(), onde + ': o giro %s volta para tras' % k)
            passo = CC.tempo(CC.musica(S, t0, fps, nf)); antes = [p for p in A.planos if p[1] < A.QD]      # dono, 24/12: sem corte rapido, e nenhum perto do drop
            confere(antes[-1][3] == CC.PRINCIPAL and all(abs((q[1] - A.QD) / fps) >= 7.7 * passo for q in A.planos if q[1] not in (1, A.QD, A.QD + 1)), onde + ': corte rapido perto do drop %s' % [q[:3] for q in A.planos])
            for F in (A, B):
                MOMENTOS[nome_f](F, onde, fps, F is B)
                confere(any(p[0] == 'capa' and p[1] <= F.QD + 1 <= p[2] for p in F.planos), onde + ': a revelacao nao cai na capa')
            pulso(A, S, onde)
print('teste_um_filme %d/%d: %d musicas-trechos, %d ok, %d falhas' % (PARTE, DE, vistos, *n), flush=True); sys.stdout.flush(); os._exit(1 if n[1] or not vistos else 0)
