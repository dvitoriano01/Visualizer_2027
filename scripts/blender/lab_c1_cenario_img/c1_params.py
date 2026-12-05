# C1 "Cenario a partir de imagem" (imagem + mapa de profundidade -> cenario 3D com paralaxe) — parametros. EXPERIMENT 2026-12-05.
# Nada de valor solto nos scripts: tudo aqui.
ROOT = 'F:/Projetos_2/Visualizer_2027'
LAB = ROOT + '/lab/c1'                      # entradas/saidas intermediarias (local, fora do Git)
ITER = ROOT + '/renders/iterations'

RES = (960, 540)            # resolucao da imagem-fonte
FOCAL_MM = 35.0             # lente assumida da foto (produto: parametro; padrao 35 mm)
SENSOR_MM = 36.0            # sensor horizontal (sensor_fit HORIZONTAL)
NEAR, FAR = 4.0, 45.0       # faixa de profundidade: teste = medida; produto = parametro artistico (a IA da profundidade RELATIVA)

# malha de reconstrucao
GRID_STEP = 2               # 1 vertice a cada N pixels (minimo)
GRID_COLS = 480             # no maximo ~480 vertices na largura (fotos grandes)
WORK_W = 960                # largura de trabalho da profundidade e dos renders
EDGE_RATIO = 1.2            # corta a face se z_max/z_min entre os 4 cantos passar disto (borda de objeto -> sem "lencol" esticado)
EDGE_CUT = 1.5             # camadas (C2): so corta a frente em saltos grandes (bordas de objeto), o resto continua costurado
FILL = 'esticar_fundo'      # borda de objeto: 'cortar' (buraco + cartao de fundo; iter01: fantasma do objeto) | 'esticar_fundo' (face mantida com a cor do lado distante)
BACK_MULT = 1.12           # cartao de fundo (preenche buracos) a BACK_MULT * z maximo
BACK_OVERSCAN = 1.6         # o cartao cobre o enquadramento com folga para a camera andar

# camera animada
CROP = 1.12                 # zoom leve (lente * CROP) para a borda da imagem nunca aparecer
PIVOT = 15.0                # distancia (m) do pivo da orbita ao longo do eixo da camera
POSES = [                   # (nome, deslocamento no referencial da camera (x dir, y cima, z para tras), guinada em graus)
    ('origem', (0.0, 0.0, 0.0), 0.0),
    ('dolly_in_1.5m', (0.0, 0.0, -1.5), 0.0),
    ('truck_0.8m', (0.8, 0.0, 0.0), 0.0),
    ('pedestal_0.5m', (0.0, 0.5, 0.0), 0.0),
    ('orbita_6graus', (0.0, 0.0, 0.0), 6.0),
]

# render
SPP_GT = 48                 # cena 3D real (gabarito)
SPP_REC = 8                 # reconstrucao (so emissao)
TILE_PCT = 50               # tiles da comparacao a 50 %
VT_GT = 'Khronos PBR Neutral'
VT_REC = 'Standard'         # a reconstrucao devolve os pixels da foto como estao
