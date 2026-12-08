# C5 "Cubo aceso com a capa dentro da foto 3D" — PARAMETROS e TEMA (EXPERIMENT, 2026-12-07).
# Nenhum valor solto nos scripts: tudo que muda o visual, a reacao ou a saida vem daqui.
# Trocaveis pelo produto: FOTO, CAPA, TEXTOS, TEMA, MUSICA (analise v0.2 + WAV). Linha de comando: chave=valor (ver build_c5.py).
ROOT = 'F:/Projetos_2/Visualizer_2027'
C1 = ROOT + '/scripts/blender/lab_c1_cenario_img'   # Foto3D (07) + profundidade IA (09) + pistas (08): REUSO, sem copia
T1 = ROOT + '/scripts/blender/lab_t1_tunel'         # Signals (t1_signals) + PARAMS de envelopes (t1_params): REUSO
LAB = ROOT + '/lab/c5'                              # intermediarios (EXR, PNG, .blend) — local, fora do Git
ITER = ROOT + '/renders/iterations'

FOTO = ROOT + '/assets/images/pexels-alexwfeeney-30731388.jpg'   # beco (visto pelo usuario em 12-07)
CAPA = ROOT + '/reference/capas/GPR001_too_sweet.png'             # capa REAL do single (local, fora do Git)
TEXTOS = ('AVAILABLE ON ALL PLATFORMS', 'GROOVE PARADISE RECORDS')
CABECALHO = ('PLAYITAGAIN, DENYS VICTORIANO, JACKIT', 'TOO SWEET (DANCE VERSION)')   # artistas e titulo (ref. Reel GPR001); '' desliga
POSICAO = 'centro'   # cubo: 'acima' | 'centro' (padrao) | 'abaixo' | 'auto' (desvia do assunto da foto)

# ------------------------------------------------------------------ TEMA (Khronos PBR Neutral; hard-surface; luz vem do cubo)
TEMA = dict(
    view='Khronos PBR Neutral', look='None', exposicao=0.0,
    luz_cor=None,                 # None = cor viva dominante da CAPA (calculada); ou (r, g, b)
    metal=(0.16, 0.16, 0.17), metal_rough=0.26,    # moldura (arestas)
    borda_cor=(1.0, 0.93, 0.86),  # filete aceso em volta de cada capa (branco quente; mistura com luz_cor)
    borda_mistura=0.25,           # 0 = borda_cor pura, 1 = luz_cor
    capa_emit=0.55, capa_rough=0.5, capa_verniz=0.12, capa_spec=0.2,   # verniz alto lavava a capa nos closes;   # capa: Principled com a arte + emissao baixa (legivel, sem estourar o branco)
    capa_teto=0.82,               # teto da arte antes da emissao (branco da capa nao passa disto)
    particula=(0.72, 0.72, 0.75), particula_rough=0.18, particula_emit_cor=None,   # None = luz_cor
    texto=(0.78, 0.78, 0.80), texto_emit=0.9,
    foto=dict(emit=0.22, diffuse=1.5, bump=0.0),  # material da foto (07.photo_material); bump 0: com bump a luz mostrava a malha amassada (12-07)
)

# ------------------------------------------------------------------ CENA (metros; camera olha +Y; Z para cima)
CENA = dict(
    multiplano=1,                 # C6: chao plano + cartoes rigidos + fundo refeito (0 = relevo antigo)
    perto_min_multi=0.55,         # o mais perto da foto (x dist do cubo) no multiplano
    multi_fol=((0.82, 0.45), (0.88, 0.58), (0.93, 0.72), (0.95, 0.79), (0.97, 0.86)),   # (lateral, frente): do mais movel ao mais contido
    multi_p90=2.0, multi_acima=4.0,   # porta do multiplano: ondulacao tolerada no fundo (px e % das janelas > 3 px)
    multi_paralaxe_max=75.0,      # px (tela de 1080): acima disso o que e refeito atras do cartao aparece demais
    sobe_h=0.22,                  # 16:9: quanto a foto sobe no quadro (fracao da altura)
   
    dist_cubo=7.2,                # camera (fim do dolly) -> centro do cubo
    alvo=1.8, perto_min_rel=0.35, longe_rel=4.0,   # foto: mediana do centro a alvo x dist (mesma conta do c3_dentro)
    over=0.85,                    # lente da camera da foto = sobra sobre a lente do render (ajustada ao aspecto da foto)
    fol=0.9, fol_frente=0.3,      # seguidor da foto (c3_dentro iter17): segue 90% lateral/giro, 30% do avanco
    centro=True, fundo_frac=0.03, centro_v=0.5, centro_max=8.0, centro_zona=(0.25, 0.80, 0.15, 0.85),
    grade=480, suavizar=0, relevo=0.0, planos=0, caixa=1, spec=0.0, suave=(1.06, 1.2), fundo_rec=0.97,   # retas retas (12-07): profundidade plana por partes, sem relevo pela textura
    zoom_fiel=dict(ini=0.98, pleno=0.12, medio=0.10, contido=0.08),   # modo fiel: abre a lente no inicio para cortar menos a foto
    cubo_z=0.35,                  # cubo um pouco acima do eixo (espaco para o texto embaixo)
)

# cubo x assunto da foto (c5_assunto): alturas e pegada em fracao da tela; altura_visivel = metros na distancia do cubo
ASSUNTO = dict(
    posicoes=dict(acima=0.385, centro=0.49, abaixo=0.61), escala_fixa=0.72,
    horizontal=dict(escala=0.648, topo=0.22, base=0.79, posicoes=dict(acima=0.42, centro=0.50, abaixo=0.57)),   # 16:9
    padrao=0.42, alturas=(0.42, 0.36, 0.50, 0.60), escalas=(0.8, 0.7, 0.6), pegada=(0.66, 0.36), topo=0.19, base=0.80,
    altura_visivel=8.1, custo_encolher=0.45, custo_mover=0.35,
    claro=(0.24, 0.46), fagulha_emit=0.9, fagulha_encolhe=0.45,   # luminancia do alto da foto -> particulas viram fagulhas
    lado=0.02, encolhe_min=0.7,   # margens da area util (topo/base acima) medidas na projecao
    sat_neutra=0.22, branco=(1.0, 0.94, 0.9), k_neutra=0.7, k_cor=0.35,
)

CAM = dict(
    lens=32.0, sensor=36.0,       # x0,8 do T1 (lente aberta distorce: rejeitado 12-06)
    dolly=2.6,                    # recuo no quadro 1 (m): a camera ENTRA ate dist_cubo (referencia Mambo: dolly reto)
    perna_s=7.7,                  # duracao de cada movimento (4 compassos a 124 BPM): a profundidade precisa ser VISTA
    poses=((-9.0, 1.0, 0.45), (7.0, 0.2, -0.10), (-7.0, 0.0, 0.10), (8.0, 0.7, -0.05), (-8.0, 0.35, 0.25)),   # (graus, recuo, altura)
    orbita=(-9.0, 7.0),           # graus em volta do cubo (inicio, fim)
    pedestal=(0.45, -0.10),       # altura relativa (m)
    drop_push=0.55, drop_hz=1.6,  # empurrao no drop (m) e mola
    kick_shake=0.006,             # tremor minimo no kick (m)
    mira_z=-0.62,                 # a camera mira abaixo do cubo: o cubo fica no terco de cima, o texto livre embaixo (iter02)
)

# cenario desfocado (so a foto): base = quanto fica borrado; foco = quanto abre nos impactos
# PROFUNDIDADE DE CAMPO da camera (c5_lente): foco no cubo e nas legendas; troca de foco no kick 1 de cada compasso
# 3 cameras intercaladas: alta e baixa girando em volta do cubo, em sentidos opostos; cortes no tempo 1
PLANOS = dict(ligado=1, compassos=2, minimo_s=1.5, borrao=0.009,       # borrao = desfoque leve e constante do fundo nas novas
              close=(1.00, 0.72), giro_cubo=0.3,   # CLOSE no objeto nas novas: parte da tela que o cubo ocupa (9:16 largura, 16:9 altura)
              nivel=2,                                                  # quanto gira (testar o limite aceitavel; nada de 180 graus)
              niveis={1: dict(varre=50.0, giro_fundo=8.0, desliza_m=0.30),     # varre = graus em volta do cubo;
                      2: dict(varre=90.0, giro_fundo=14.0, desliza_m=0.60),    # giro_fundo/desliza_m = quanto o cenario
                      3: dict(varre=130.0, giro_fundo=22.0, desliza_m=1.00)},  # gira (graus) e desliza (m) junto
              alta=dict(sentido=1, centro=-15.0, el=29.0, horizonte=6.5),     # da esquerda para a direita, de cima para baixo
              baixa=dict(sentido=-1, centro=15.0, el=-25.0, horizonte=-6.5))  # da direita para a esquerda, de baixo para cima

LENTE = dict(forca=1.0, borrao=0.012, base=0.0,                 # disco no fundo distante (fracao do lado maior); base = DOF fixo
             ciclo=('fundo', '', 'frente', ''),                # usuario 12-08: NAO tirar o desfoque das legendas
             # um item por KICK 1: desfoca o fundo, nitido, desfoca cubo+legendas, nitido (so na camera principal)
             dura_s=1.0, entra_s=0.2, sai_s=0.45,              # duracao e rampa de cada desfoque
             laminas=7, folga=1.15)                             # folga: o ponto mais proximo da foto fica atras das legendas

# camera de mao (graus): deriva lenta + tremor no impacto e no kick; desfoque de movimento (obturador)
MAO = dict(yaw=1.2, pitch=0.8, roll=0.45, periodo_s=6.0, impacto=0.75, impacto_dura_s=0.35, kick=0.14, tremor_periodo_s=0.17, obturador=0.5)

CUBO = dict(
    entrada_m=11.0, entrada_s=2.6,   # o cubo chega do fundo (metros atras do ponto principal; segundos no clipe sem roteiro)
    fio=False,                    # fio emissivo nas quinas externas: desligado pelo usuario (12-07)
    aresta=1.9,                   # aresta da capa (m)
    moldura=0.075,                # espessura dos tubos da moldura (fracao da aresta)
    recuo=0.018,                  # capa recuada da face (fracao da aresta)
    borda=0.012,                  # filete aceso em volta da capa (fracao da aresta)
    giro=(-38.0, 22.0),           # guinada no clipe (graus): uma face passa quase de frente (capa legivel)
    incl=(10.0, 4.0),             # inclinacao em X (graus)
    flutua=(0.08, 0.35),          # amplitude (m) e frequencia (Hz) da flutuacao
    kick_punch=0.035, snare_borda=9.0, drop_giro=40.0,
)

LUZ = dict(
    cubo=300.0, cubo_raio=0.25,    # luz pontual no centro do cubo (as capas nao fazem sombra: a luz sai pelas faces)
    baixo=300.0, kick=350.0, drop=900.0, drop_joelho=0.6,
    contorno=140.0,               # area de contorno, so no cubo (separa a silhueta; nao toca a foto)
    borda=4.0,                    # emissao do filete em repouso
)

# refletor que desenha a poca de luz e a sombra do cubo no chao / objeto logo abaixo (c5_sombra)
SOMBRA = dict(x=0.5, abaixo=0.10, y_max=0.80, y_max_multi=0.87, chao_rel=1.8, molde_max=1.8,     # ponto na tela onde a sombra cai (centrada sob o cubo)
              altura=3.0,                          # distancia do refletor ao cubo, em multiplos de (cubo -> chao)
              de_cima=0.5,                         # inclina a luz para cima enquanto a sombra continuar visivel
              poca=2.4, borda=1.0, raio=0.24,      # raio da poca (em arestas), suavidade da borda, dureza da sombra
              tamanho=1.45, forca=18.0,               # largura da sombra em relacao ao cubo na tela; W/m2 no chao
              piso=(0.35, 0.75), raio_parede=0.45, forca_parede=0.45,   # normal.z da superficie: parede -> chao
              base=0.85, kick=0.35, baixo=0.2, drop=0.8)

PART = dict(
    n=1400, seed=7, raio=(1.6, 7.5), altura=(-3.2, 4.5), prof=(-5.2, 9.0),   # nuvem em varios planos (y relativo ao cubo)
    tam=(0.03, 0.085), esp=0.012, giro_hz=0.015, sobe=0.10, gira_peca=1.2,
    baixo_empurra=0.10, drop_empurra=0.45, hat_emit=0.6, emit=0.04,
)

# luzes que existem na foto (plano de c4_analise): potencia em W; dist_ref = distancia (m) em que vale o pico cheio
FONTES = dict(base=6.0, pico=420.0, afasta=0.9, raio=0.25, max_por_canal=4, dist_ref=10.0, dist_max=3.0)

AUDIO = dict(
    kick_grade=dict(tol=2, fora=0.35, tempos_min=0.6),   # quadros de folga; peso do kick fora do tempo; so em 4x4
    slug='TOO_SWEET__SAMPLE',      # a faixa da propria capa (analise: scripts/audio/run_export.py)
    wav='F:/Projetos_2/Visualizer_2027/reference/Audio Reference/TOO SWEET [SAMPLE].mp3',
    t0=7.9, seg=8.0, fps=30, preroll=3.0,   # drop em 13,13 s = +5,23 s (quadro ~158)
    drop_decai=0.7,               # clarao do impacto do drop (s)
)

RENDER = dict(res=(1080, 1920), pct=50, spp=24, quadros=(12, 70, 130, 160, 196, 236), denoise=True,   # 160 = impacto do drop (Sweet)
              glare=dict(tipo='BLOOM', limiar=1.0, forca=0.35, tamanho=0.6))
