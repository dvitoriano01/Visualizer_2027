# Parametros do ponto de entrada de jobs (rodar_job.py). TUDO que o motor assume por padrao mora aqui (nada de valor solto no codigo).
# Contrato: F:/Projetos_2/Zentraw_2027/contracts (3dv.render_spec.v0.1 / 3dv.render_result.v0.1), somente leitura.
ROOT = 'F:/Projetos_2/Visualizer_2027'
SCHEMA_SPEC = '3dv.render_spec.v0.1'
SCHEMA_RESULT = '3dv.render_result.v0.1'
SCHEMA_SPEC_V02 = '3dv.render_spec.v0.2'          # v0.2 (2026-12-12): aditivo ao v0.1, campos opcionais texto e grade
SCHEMA_RESULT_V02 = '3dv.render_result.v0.2'
SCHEMA_SPEC_V03 = '3dv.render_spec.v0.3'          # PROPOSTA (docs/contratos_propostos): v0.2 + textos[] (letra sincronizada); o result continua v0.2
SCHEMA_SPEC_V04 = '3dv.render_spec.v0.4'          # PROPOSTA: v0.3 + janela.dur_s ate 360 s (longo_lib.DUR_MAX_S)
SCHEMAS_V02 = (SCHEMA_SPEC_V02, SCHEMA_SPEC_V03, SCHEMA_SPEC_V04)
SCHEMAS_TEXTOS = (SCHEMA_SPEC_V03, SCHEMA_SPEC_V04)
SCHEMAS_LONGOS = (SCHEMA_SPEC_V04,)
SCHEMA_ANALISE = '3dv.audio_analysis.v0.2'

# o que define a imagem de um quadro: o CONTEUDO destas pastas (assinatura das partes/segmentos; um commit de documentacao nao descarta render)
MOTOR_PASTAS = tuple('scripts/blender/' + p for p in ('lab_tpl20', 'lab_t1_tunel', 'lab_t2_monolitos', 'lab_t3_galeria')) + ('assets/tpl20',)
MOTOR_IGNORA = ('teste_', 'prova_', 'demo_', 'verifica_', 'junta_faixas', 'mp4_concat')   # testes e juncao nao mudam quadros

# codigos de saida do processo (contrato, secao 2)
SAIDA = dict(ok=0, inesperado=1, validacao=2, midia=3, render=4, timeout=5)

# valores padrao do schema (quando o campo e opcional)
PADRAO = dict(resolucao_pct=50, amostras=24, mux_audio=True, marca_dagua=False)

# limites e escolhas do motor
TIMEOUT_S = 4 * 3600          # teto interno do job (sobrescrevivel pela variavel de ambiente ZENTRAW_TIMEOUT_S)
FLAGS_PERMITIDAS = ('agua', 'nuvens', 'circuito', 'cabos', 'textura_rocha', 'aneis')   # flags de template aceitas do spec (so dados)
AUDIO_EXT = ('.wav', '.mp3', '.flac', '.ogg', '.m4a')
ANALISE_SUFIXO = '.full.v02.json'      # nome que o leitor de sinais (t1_signals) exige
ANALISE_PARAMS = ROOT + '/assets/audio/bench/tuned4.json'   # parametros do analisador (mesmos de scripts/audio/run_export.py)

# janela 'auto_drop': o drop cai nesta fracao da janela (0 = no inicio, 0.5 = centro). Contrato diz "centra no drop".
AUTO_DROP_FRAC = 0.5                   # so em trecho curto demais para a regra de baixo: o drop fica no meio
ANTES_DO_DROP = (4.5, 5.5, 6.5)        # o trecho comeca de 4,5 a 6,5 s antes do drop, o mais perto de 5,5 (dono, 24/12: "5 ou 6 segundos antes")
RESPIRO_S = 0.12                       # e um sopro antes de a voz entrar, para nao cortar a primeira silaba
DROP_JANELA_S = 4.0                    # janela (antes/depois) para medir o salto de energia ao escolher entre varios drops
AUTO_DROP_DUR_S = 15.0                 # duracao usada quando a janela e 'auto_drop' (o schema nao traz duracao)
JANELA_PADRAO = dict(t0_s=0.0, dur_s=15.0)     # sem 'janela' no spec

# folha de estados / miniaturas (preview_stills)
ESTADOS_PADRAO = ('1_calma', '2_kick', '3_caixa', '4_hat', '5_baixo', '6_drop')
FOLHA_COLUNAS = 3
FOLHA_LARGURA_MAX = 2400               # px da folha final
MINIATURA_LARGURA = 480                # px das miniaturas jpg
MINIATURA_QUALIDADE = 85

# encode do video (H.264 + AAC) feito pela montagem de sequenciador (VSE)
ENC = dict(crf='MEDIUM', audio_codec='AAC', audio_bitrate=192, audio_canais='STEREO', gop=48)
MARCA_DAGUA_TEXTO = 'feito com Zentraw'      # dono, 12/12 e 22/12

# camera/cinema (copiado de tpl_animar.py, parametrizado)
CAM = dict(avanco=4.0, emp_drop=1.2, emp_suav=0.05, tremor_x=0.05, tremor_z=0.03, kick_z=0.010,
           soco_kick=0.068, soco_drop=0.045, preroll_s=3.0,
           # QUANDO e QUAL camera aparece: capa_cortes.py, politica unica do motor (dono da Zentraw, 23/12)
           # familias onde o heroi e grande: a macro enche o quadro com textura (lua, medido 12-11); usa principal/baixa
           sem_macro=('lua',))

# ---- templates fora de tpl_params.TEMPLATES (nao altera o catalogo CANON do lote) ----
# ico_tunel = T1/ANIM1 "Tunel runico fraturado" (Artifact_Ico aprovado; ANIM1 aprovado pelo dono em 12-05): pipeline proprio em lab_t1_tunel/.
CATALOGO_EXTRA = [
    dict(id='ico_tunel', familia='ico_t1', paleta='brasa_ciano', semente=0, so_cycles=True),
]
T1_DIR = ROOT + '/scripts/blender/lab_t1_tunel'
T1_MODULOS = ('01_tunel', '02_terreno', '03_nucleo', '04_fraturas', '05_runas', '06_luzes_camera', '07_reacoes', '08_render_pos')
T1_RES = {'16x9': (1920, 1080), '9x16': (1080, 1920)}    # resolucao base por formato (o pct do spec reduz)
T1_SENSOR_RETRATO = 'HORIZONTAL'                         # 9:16: mantem o campo horizontal do 16:9 (tunel enquadrado, mais teto/piso)
# estados de preview_stills do ico_tunel: quadro da animacao que melhor representa cada papel (T1 nao tem estados fixos)
T1_ESTADOS = {'1_calma': 'min_energia', '2_kick': 'down', '3_caixa': 'backbeat', '4_hat': 'hat', '5_baixo': 'bass', '6_drop': 'drop'}

# EEVEE rascunho do ico_tunel (tier gratis): ajustes medidos em 12-11 (ver handoff). Trocavel aqui.
EEVEE_T1 = dict(raytracing=True, rt_scale='1', vol_samples=64, vol_tile='4', vol_shadows=True, motion_blur=True)
