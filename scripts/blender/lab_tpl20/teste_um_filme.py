# UM FILME SO (dono da Zentraw, 23/12, E122): "um so e o mesmo, que so se difere pela configuracao de formato de camera [...] QUALQUER audio com a mesma precisao".
# Toda familia capa_*: mesma musica = mesmos cortes, planos, canais e caminho de camera em 9x16 e 16x9; so a lente muda. E os momentos obrigatorios de cada template.
#   blender -b --factory-startup --python teste_um_filme.py [-- parte=1/4]     (sem render; as partes podem rodar juntas)
import glob, json, os, re, sys, tempfile, types
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import bpy
import numpy as np
import capa_cortes as CC, capa_lib as CL, capa_motor as CM, fam_capa_espiral as ESP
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
for t in CM.CATALOGO:
    f = 'fam_%s.py' % t['familia']; g = giros(sem_nota(f))
    confere(g, f + ': nenhum giro encontrado para conferir')
    for e in g: confere(not VAI_E_VOLTA.search(e), f + ': giro que vai e volta com a batida: ' + e)
SO_AVANCA = ('giro_vel', 'giro_imp', 'corre', 'pontos', 'giro_disco')      # canais de giro: nunca trocam de sentido

# ---- 2. na pratica: a mesma musica nos dois formatos. Geometria de mentira, igual nos dois; so a planta muda
BETAS = np.radians(np.linspace(-4, 16, 81)); r = np.interp(BETAS, (BETAS[0], BETAS[-1]), (1.05, 0.70)); th = np.interp(BETAS, (BETAS[0], BETAS[-1]), (0.6, 0.9))
PONTA = [(a * np.cos(b), 0.0, -a * np.sin(b)) for a, b in zip(r, th)]


def filme(formato, S, ch, fps, t0, nf):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    D = dict(cam=(0.4, -8.0, 0.2), d=8.0, lente=50.0, B0=float(BETAS[10]), B1=float(BETAS[70]), BETAS=BETAS, R_AG=r, TH_AG=th, PONTA=PONTA, kk=ESP.PLANTAS[formato].get('lente', 1.0))
    F = ESP.Filme(types.SimpleNamespace(S=S, ch=ch, fps=fps, t0=t0, nf=nf, formato=formato), D)
    ESP.E.painel(ESP.CANAIS, 100); F.cameras(); q = {}
    for c in ESP.E.CAMERAS:
        o = bpy.data.objects.get(c); v = []
        for a, z in [(a, z) for _, a, z, k in F.planos if o and F.cortes and k == ESP.E.CAMERAS.index(c)]:
            for k in sorted({a, (a + z) // 2, z, min(z, a + 12)}):
                bpy.context.scene.frame_set(k); v.append((*(x for l in o.matrix_world for x in l), *o.data.dof.focus_object.matrix_world.translation, o.data.dof.aperture_fstop, o.data.lens))
        q[c] = np.array(v)
    return F, q


tmp, vistos = tempfile.mkdtemp(), 0
for arq in sorted(glob.glob(os.path.join(AQUI, '../../../lab/export/*' + CL.SUFIXO)))[PARTE - 1::DE]:
    nome = os.path.basename(arq)[:-len(CL.SUFIXO)]; j = json.load(open(arq, encoding='utf-8'))
    total = float((j['tempo'].get('beats_s') or [30])[-1])
    drop = next((float(s['t0']) for s in (j.get('music') or {}).get('sections') or [] if s.get('label') == 'drop'), total / 2)
    for t0, dur in ((max(0.0, drop - 5), 17.0), (max(0.0, drop - 25), 60.0), (0.0, 60.0)):
        fps = 24; dur = min(dur, total - t0); nf = int(round(dur * fps)); onde = '%s t0=%.1f dur=%.1f' % (nome, t0, dur)
        ch, S, _ = CL.sinais(arq, tmp, fps, t0, nf)
        (A, a), (B, b) = (filme(f, S, ch, fps, t0, nf) for f in ('9x16', '16x9')); vistos += 1
        confere(A.planos == B.planos, onde + ': planos diferentes')
        confere(A.cortes == B.cortes, onde + ': cortes diferentes')
        ruins = [k for k in A.C if not np.array_equal(A.C[k], B.C[k])]
        confere(set(A.C) == set(B.C) and not ruins, onde + ': canais diferentes %s' % ruins)
        confere(all(a[c].shape == b[c].shape and np.allclose(a[c][..., :-1], b[c][..., :-1], atol=1e-4) for c in a), onde + ': caminho da camera diferente')
        confere(set(A.C) == set(ESP.CANAIS), onde + ': canal declarado e nao escrito, ou o contrario')
        confere(len(bpy.data.cameras) == 3, onde + ': %d cameras; o padrao sao 3' % len(bpy.data.cameras))
        confere(A.POUSA <= ESP.SEM_AGULHA, onde + ': disco sem agulha por %.2f s' % A.POUSA)
        for k in SO_AVANCA:
            d = np.diff(np.asarray(A.C[k], float)); confere((d >= -1e-6).all() or (d <= 1e-6).all(), onde + ': o giro %s volta para tras' % k)
        # momentos obrigatorios da Espiral
        for F in (A, B):
            m, uni = F.m, CC.tempo(F.m)
            tipo, a0, z0, cam = next(p for p in F.planos if p[1] <= F.quadro(F.POUSA) <= p[2])
            confere(tipo in ESP.CLOSE_AGULHA, onde + ': a agulha pousa no plano %s, sem close (dono, 23/12)' % tipo)
            confere(a0 == 1 and z0 / fps >= F.POUSA + 2 * uni - 0.05, onde + ': o close do pouso acaba cedo')
            o = bpy.data.objects[ESP.E.CAMERAS[cam]]
            if F is B:
                bpy.context.scene.frame_set(F.quadro(F.POUSA)); dist = float(np.linalg.norm(np.array(o.matrix_world.translation) - F.PT[F.quadro(F.POUSA) - 1]))
                confere(dist < 0.62, onde + ': camera a %.2f da agulha no pouso' % dist)
            confere(any(p[0] == 'capa' and p[1] <= F.QD + 1 <= p[2] for p in F.planos), onde + ': a revelacao nao cai na capa')
print('teste_um_filme %d/%d: %d musicas-trechos, %d ok, %d falhas' % (PARTE, DE, vistos, *n), flush=True); sys.stdout.flush(); os._exit(1 if n[1] or not vistos else 0)
