# Parametros do ponto de entrada de jobs (rodar_job.py). TUDO que o motor assume por padrao mora aqui (nada de valor solto no codigo).
# Contrato: F:/Projetos_2/Zentraw_2027/contracts (3dv.render_spec.v0.1 / 3dv.render_result.v0.1), somente leitura.
ROOT = 'F:/Projetos_2/Visualizer_2027'
SCHEMA_SPEC = '3dv.render_spec.v0.1'
SCHEMA_RESULT = '3dv.render_result.v0.1'
SCHEMA_ANALISE = '3dv.audio_analysis.v0.2'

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
AUTO_DROP_FRAC = 0.5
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
MARCA_DAGUA_TEXTO = 'ZENTRAW'

# camera/cinema (copiado de tpl_animar.py, parametrizado)
CAM = dict(avanco=4.0, emp_drop=1.2, emp_suav=0.05, tremor_x=0.05, tremor_z=0.03, kick_z=0.010,
           soco_kick=0.068, soco_drop=0.045, corte_min_s=3.5, preroll_s=3.0,
           ordem_cortes=(0, 1, 0, 2, 0, 1, 0, 2), drop_cam=2,      # indices: 0 principal, 1 baixa, 2 macro (teleobjetiva)
           # familias onde o heroi e grande: a macro enche o quadro com textura (lua, medido 12-11); usa principal/baixa
           por_familia={'lua': dict(ordem_cortes=(0, 1, 0, 1), drop_cam=1)})
