# C4 — LUZ POR ZONAS sobre foto + profundidade (EXPERIMENT 2026-12-07). Tudo trocavel aqui: foto, tema, capa, estados.
ROOT = 'F:/Projetos_2/Visualizer_2027'

P = dict(
    foto=ROOT + '/assets/images/pexels-alexwfeeney-30731388.jpg',
    ico=None,                       # pasta com os passes do c4_ico.py; None = placa hexagonal
    capa=None,                      # imagem do usuario (capa, logo ou foto); None = marca provisoria nossa
    largura=1080, altura=1920,      # 9:16
    perto=2.0, longe=45.0,          # metros do ponto mais proximo / mais distante
    lente=0.95,                     # focal em larguras de imagem
    base=0.055,                     # quanto da foto aparece no apagao (preto e branco)
    nevoa=0.0055,                   # densidade da nevoa iluminada
    nevoa_alcance=14.0,             # a nevoa nao acumula alem desta distancia (ceu nao vira cinza)
    fuga=None,                      # ponto de fuga (fracao da tela); None = estimado pelo c4_analise
    plano=None,                     # plano de luz (<foto>_plano.json do c4_analise); None = calculado na hora
    mostra_simbolo=1,               # 0 = sem a peca central (so a foto e as luzes)
    sombra_passos=14,
    molhado=0.85,                   # forca do reflexo no piso
    exposicao=1.0,
    simbolo=dict(centro=(0.50, 0.40), meia_largura=0.21, z_rel=0.55),   # posicao na tela e profundidade relativa ao centro
)

TEMA = dict(
    ico=(0.10, 0.95, 0.80),         # cor do nosso Ico (turquesa do Space & Time)
    branco=(1.00, 0.95, 0.88),
    destaque=(1.00, 0.30, 0.05),    # cor do evento (caixa, drop)
    frio=(0.35, 0.60, 1.00),        # nevoa do fundo (baixo)
)

# Estados = valores dos canais de audio (0..1). No video, virao das curvas/eventos do analisador.
CANAIS = ('kick', 'caixa', 'hat', 'baixo', 'drop', 'base')
ESTADOS = [
    ('1_breakdown', dict(kick=0.00, caixa=0.00, hat=0.00, baixo=0.12, drop=0.0, base=0.6)),
    ('2_kick',      dict(kick=1.00, caixa=0.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0)),
    ('3_caixa',     dict(kick=0.15, caixa=1.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0)),
    ('4_hat',       dict(kick=0.10, caixa=0.00, hat=1.00, baixo=0.15, drop=0.0, base=1.0)),
    ('5_baixo',     dict(kick=0.05, caixa=0.00, hat=0.10, baixo=1.00, drop=0.0, base=1.0)),
    ('6_drop',      dict(kick=1.00, caixa=0.80, hat=1.00, baixo=0.80, drop=1.0, base=1.0)),
]

# Ico central (c4_ico.py). Origem: Space & Time, artifact/02_artifact.py, sem o anel.
ICO = dict(distancia=6.0, inclinacao=14.0, fase=9.0, capa_raio=1.12, capa_avanco=0.0, luz_lateral=120.0, luz_nucleo=22.0,
           amostras=48, fio_esp=0.032, fio_escala=1.04, fios=3.2, nucleo=2.6)

# Como os sinais de audio viram canais no video (segundos).
REACAO = dict(fps=30, tau_kick=0.13, tau_snare=0.16, tau_hat=0.08, tau_drop=1.6, drop_chao=0.35,
              apagao_batidas=1.0, apagao_nivel=0.15, giro_min=14.0, giro_musica=40.0)
