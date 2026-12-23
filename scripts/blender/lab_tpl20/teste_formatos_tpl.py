# UM FILME SO nos templates antigos (dono da Zentraw, 23/12, E122): os TPL20 e o ico_tunel, montados e animados em 9x16 e 16x9 com a mesma musica.
# Compara cortes, curvas de animacao e reacoes (drivers). So a camera pode mudar de lugar e de lente; o movimento dela, contado da posicao inicial, nao.
#   blender -b --factory-startup --python teste_formatos_tpl.py [-- parte=1/4] [so=lua_agua]     (sem render; as partes podem rodar juntas)
import glob, os, re, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import bpy
import numpy as np
import job_anim as JA, job_params as J, rodar_job as RJ, tpl_params as C, capa_cortes as CC, capa_lib as CL
arg = lambda k, p: next((a[len(k) + 1:] for a in sys.argv if a.startswith(k + '=')), p)
PARTE, DE = (int(x) for x in arg('parte', '1/1').split('/')); SO = arg('so', '')
n = [0, 0]; FPS, DUR = 24, 20.0
CAMS = {'cam_baixa', 'cam_macro'}


def reacao(caminho, expr):
    """A reacao sem o enquadramento: em location sai o lugar (a 1a constante); em scale, o tamanho (tudo dividido por ela)."""
    num = [float(x) for x in re.findall(r'(?<![A-Za-z_])\d+\.?\d*(?:e-?\d+)?', expr)]; forma = re.sub(r'(?<![A-Za-z_])-?\d+\.?\d*(?:e-?\d+)?', '#', expr)
    if num and caminho == 'location': num = num[1:]
    elif num and caminho == 'scale' and num[0]: num = [num[0] and 1.0] + [x / num[0] if i == 0 else x for i, x in enumerate(num[1:])]
    return forma, tuple(round(x, 4) for x in num)


def confere(v, nome):
    n[0 if v else 1] += 1
    if not v: print('FAIL', nome, flush=True)


def curvas():
    """{(dono, caminho, indice): valores} de tudo que tem curva, e o conjunto das reacoes (drivers)."""
    cs, dr = {}, set()
    listas = [getattr(bpy.data, p.identifier) for p in bpy.data.bl_rna.properties if p.type == 'COLLECTION']
    ids = [i for l in listas for i in l if hasattr(i, 'animation_data')]
    ids += [m.node_tree for m in list(bpy.data.materials) + list(bpy.data.worlds) + list(bpy.data.lights) if getattr(m, 'node_tree', None)]
    for i in ids:
        ad = i.animation_data
        if not ad: continue
        nome = type(i).__name__ + ':' + i.name
        for d in ad.drivers: dr.add((nome, d.data_path, d.array_index, *reacao(d.data_path, d.driver.expression)))
        if ad.action:
            for la in ad.action.layers:
                for st in la.strips:
                    for cb in st.channelbags:
                        if cb.slot_handle != ad.action_slot_handle: continue
                        for f in cb.fcurves:
                            v = np.empty(len(f.keyframe_points) * 2); f.keyframe_points.foreach_get('co', v); cs[(nome, f.data_path, f.array_index)] = v.reshape(-1, 2)
    return cs, dr


def filme(tid, formato, arq, slug, t0, nf):
    sp = dict(template=dict(id=tid), formato=formato, motor='CYCLES' if tid == 'ico_tunel' else 'EEVEE', resolucao_pct=50, amostras=16, fps=FPS)
    if tid == 'ico_tunel':
        import job_t1
        bpy.ops.wm.read_factory_settings(use_empty=True); S, _, _ = job_t1.montar(sp, os.path.dirname(arq), slug, AUDIO, t0, nf, FPS, PASTA); cam = bpy.context.scene.camera
        ch, R, _ = CL.sinais(arq, PASTA, FPS, t0, nf, 3.0, AUDIO)
        confere(np.allclose(S.beat, R.beat) and np.allclose(S.clip(S.backbeat), ch['caixa']), 'ico_tunel: batida ou snare fora da leitura unica')
    else:
        tpl, cam, _, _ = RJ.montar(sp); ch, S = JA.sinais(os.path.dirname(arq), slug, FPS, t0, nf); JA.animar(tpl, cam, ch, S, FPS, t0, nf)
        m = CC.musica(S, t0, FPS, nf); esperado = [q for q, _ in CC.quadros(CC.plano(m, macro=tpl['familia'] not in J.CAM['sem_macro']), FPS)]
        confere([k.frame for k in sorted(bpy.context.scene.timeline_markers, key=lambda k: k.frame)] == esperado, tid + ': cortes fora da politica unica')
    sc = bpy.context.scene; cs, dr = curvas()
    return dict(cortes=[(m.frame, m.camera.name if m.camera else None) for m in sorted(sc.timeline_markers, key=lambda m: m.frame)], cs=cs, dr=dr,
                cams={type(x).__name__ + ':' + x.name for o in bpy.data.objects if o.type == 'CAMERA' for x in (o, o.data)}, m=CC.musica(S, t0, FPS, nf))


arq = os.path.abspath(glob.glob(os.path.join(AQUI, '../../../lab/export/TOO_SWEET*' + CL.SUFIXO))[0]); slug = os.path.basename(arq)[:-len(CL.SUFIXO)]
PASTA = tempfile.mkdtemp(prefix='ico_')
AUDIO = os.path.join(AQUI, '../../../lab/jobs_teste/audio/too_sweet.mp3')
ids = [t['id'] for t in list(C.TEMPLATES) + list(J.CATALOGO_EXTRA)]
ids = [i for i in ids if i == SO] if SO else ids[PARTE - 1::DE]
for tid in ids:
    A, B = (filme(tid, f, arq, slug, 8.0, int(DUR * FPS)) for f in ('9x16', '16x9'))
    confere(A['cortes'] == B['cortes'], '%s: cortes diferentes %s / %s' % (tid, A['cortes'], B['cortes']))
    confere(set(A['cs']) == set(B['cs']), '%s: curvas a mais ou a menos %s' % (tid, sorted(set(A['cs']) ^ set(B['cs']))[:3]))
    ruins = []
    for k in set(A['cs']) & set(B['cs']):
        a, b = A['cs'][k], B['cs'][k]; cam = k[0] in A['cams']
        if a.shape != b.shape: ruins.append(k); continue
        if cam:                                                   # enquadramento livre; o movimento e o mesmo
            if k[1] == 'lens': a, b = a / [1, a[0, 1]], b / [1, b[0, 1]]
            elif k[0][k[0].index(':') + 1:] in CAMS: continue     # posicao delas sai da principal e do foco, que e enquadramento
            else: a, b = a - [0, a[0, 1]], b - [0, b[0, 1]]
        if not np.allclose(a, b, atol=2e-4): ruins.append(k)
    confere(not ruins, '%s: animacao diferente em %d curvas %s' % (tid, len(ruins), sorted(ruins)[:3]))
    confere(A['dr'] == B['dr'], '%s: reacoes diferentes %d %s' % (tid, len(A['dr'] ^ B['dr']), sorted(A['dr'] ^ B['dr'])[:2]))
    print('%-16s cortes %s' % (tid, [(round((f - 1) / FPS, 1), (c or '-').replace('cam_', '')) for f, c in A['cortes']]), 'curvas %d reacoes %d' % (len(A['cs']), len(A['dr'])), flush=True)
print('teste_formatos_tpl %d/%d: %d templates, %d ok, %d falhas' % (PARTE, DE, len(ids), *n), flush=True); sys.stdout.flush(); os._exit(1 if n[1] or not ids else 0)
