# Template "ico_tunel" (T1/ANIM1, Artifact_Ico) como funcao para rodar_job.py. NAO altera lab_t1_tunel/: reusa seus modulos 01..08
# na mesma ordem de build_t1.py (origem: build_t1.main, parametrizado por spec/analise/janela). A animacao ja nasce keyframeada (07_reacoes).
import bpy, sys, os, copy, importlib.util
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
import longo_lib as LG


def _carrega(nome):
    sp = importlib.util.spec_from_file_location('t1_' + nome.split('_')[0], os.path.join(J.T1_DIR, nome + '.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def setup_eevee(sc, amostras):
    """Rascunho rapido (tier gratis): mesma cena do T1, motor EEVEE Next (raytracing + volumetria do mundo). Compositor/DOF/motion blur ficam como no T1."""
    sc.render.engine = 'BLENDER_EEVEE'
    e = sc.eevee
    e.taa_render_samples = amostras
    Q = J.EEVEE_T1
    e.use_raytracing = Q['raytracing']
    e.ray_tracing_options.resolution_scale = Q['rt_scale']
    e.volumetric_start, e.volumetric_end = 0.5, 90.0
    e.volumetric_tile_size = Q['vol_tile']
    e.volumetric_samples = Q['vol_samples']
    e.use_volumetric_shadows = Q['vol_shadows']
    sc.render.use_motion_blur = Q['motion_blur']


def montar(sp, export_dir, slug, audio, t0, nf, fps, pasta=None):
    """Constroi a cena T1 + animacao para nf quadros. Retorna (S, cam, resumo)."""
    if J.T1_DIR not in sys.path:
        sys.path.insert(0, J.T1_DIR)
    import t1_params as TP
    import t1_signals
    P = copy.deepcopy(TP.PARAMS)
    P['res_final'] = J.T1_RES[sp['formato']]
    P['res_preview_pct'] = int(sp['resolucao_pct'])
    P['samples_preview'] = int(sp['amostras'])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if pasta:                              # servico: a mesma batida e o mesmo snare dos outros templates (capa_lib, aprovados na escuta em 22/12)
        import capa_lib as CL
        _, S, _ = CL.sinais(os.path.join(export_dir, slug + CL.SUFIXO), pasta, fps, float(t0), int(nf), 3.0, audio)
        S.P, S.backbeat = P, S.caixa_env
    else:                                  # ferramentas de estudo (texto_fx.py, lut_medicao.py): como estava
        S = t1_signals.Signals(export_dir, slug, P, fps=fps, t0=float(t0), nf=int(nf))
    if nf / fps > LG.DUR_CURTA_S:          # video longo: nenhum plano pode passar de CORTE_MAX_S (a camera sairia do tunel); <= 60 s fica igual
        S.cuts = LG.preencher_cortes(S.cuts, S.downbeats, S.drop_starts, S.t0, S.t0 + nf / fps)
    ctx = dict(P=P, TH=TP.THEME, S=S, audio=audio, song='job')
    rel = {}
    for nome in J.T1_MODULOS:
        rel[nome] = _carrega(nome).build(ctx)
    sc = bpy.context.scene
    if sp['motor'] == 'EEVEE':
        setup_eevee(sc, int(sp['amostras']))
    if sp['formato'] == '9x16':
        ctx['cam_data'].sensor_fit = J.T1_SENSOR_RETRATO
    sc.frame_set(1)
    return S, ctx, rel


def quadros_por_estado(S, estados):
    """Para preview_stills: indice de quadro (1..nf) que representa cada estado."""
    C = S.clip
    out = {}
    for est in estados:
        papel = J.T1_ESTADOS[est]
        if papel == 'min_energia':
            v = C(S.beat) + C(S.down) + C(S.bass); q = int(np.argmin(v))
        elif papel == 'drop':
            idx = np.nonzero(C(S.in_drop) > 0.5)[0]
            q = int(idx[0] + int(0.25 * S.fps)) if len(idx) else int(np.argmax(C(S.beat)))
        else:
            arr = {'down': S.down, 'backbeat': S.backbeat, 'hat': S.hat, 'bass': S.bass}[papel]
            q = int(np.argmax(C(arr)))
        out[est] = min(S.nf, q + 1)
    return out
