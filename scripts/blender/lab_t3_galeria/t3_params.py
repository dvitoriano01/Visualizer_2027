# T3 - GALERIA 3D DE LUZ POR ZONAS (EXPERIMENT 2026-12-07). Tudo trocavel aqui: formato, tema, capa, geometria, grupos, estados.
ROOT = 'F:/Projetos_2/Visualizer_2027'

P = dict(
    formato='9x16',                 # '9x16' ou '16x9' (ou --formato na linha de comando)
    capa=None,                      # imagem do usuario (capa, logo ou foto); None = marca provisoria (ou --capa)
    tema='ultravioleta',
    engine='EEVEE',
    amostras=48,
    exposicao=0.0,
    semente=7,
    bloom=dict(limiar=1.2, forca=0.45, tamanho=0.55),   # halo no compositor; None desliga
)

FORMATOS = {
    '9x16': dict(res=(1080, 1920), lente=24.0, cam=(0.0, 0.0, 2.5), shift_y=0.13),
    '16x9': dict(res=(1920, 1080), lente=22.0, cam=(0.0, 0.0, 2.5), shift_y=0.07),
}

TEMAS = {
    'ultravioleta': dict(branco=(0.86, 0.93, 1.00), destaque=(1.00, 0.02, 0.30), fundo=(0.04, 0.35, 1.00), filete=(0.55, 1.00, 0.92)),
    'cobalto_acido': dict(branco=(1.00, 0.96, 0.90), destaque=(0.45, 1.00, 0.02), fundo=(0.10, 0.12, 1.00), filete=(1.00, 0.75, 0.30)),
}

# Geometria (metros). A galeria corre em +Y; a camera fica em y=0.
G = dict(
    porticos=(8.0, 13.5, 19.0, 24.5, 30.0, 35.5, 41.0),   # posicao Y de cada portico
    vao=3.25,                       # meia largura do vao
    ombro=7.2,                      # altura onde comeca o chanfro
    cume=10.4,                      # altura do teto do vao
    topo_meia=1.15,                 # meia largura do trecho plano do teto
    portico_prof=1.0,
    parede_x=5.2,
    fundo_y=49.0,
    simbolo=dict(y=12.0, z=4.95, lado=2.7),
)

CANAIS = ('kick', 'caixa', 'hat', 'baixo', 'drop', 'base')
# Mesmos estados do C4 (c4_params.py): no video virao das curvas/eventos do analisador.
ESTADOS = [
    ('1_breakdown', dict(kick=0.00, caixa=0.00, hat=0.00, baixo=0.12, drop=0.0, base=0.6)),
    ('2_kick',      dict(kick=1.00, caixa=0.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0)),
    ('3_caixa',     dict(kick=0.15, caixa=1.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0)),
    ('4_hat',       dict(kick=0.10, caixa=0.00, hat=1.00, baixo=0.15, drop=0.0, base=1.0)),
    ('5_baixo',     dict(kick=0.05, caixa=0.00, hat=0.10, baixo=1.00, drop=0.0, base=1.0)),
    ('6_drop',      dict(kick=1.00, caixa=0.80, hat=1.00, baixo=0.80, drop=1.0, base=1.0)),
]

# Grupos de luz: expressao do driver sobre os canais. Valor final = piso + ganho * expr (emissao, watts ou densidade).
GRUPOS = {                          # quadratico: sinais fracos quase nao acendem, o evento domina
    'laterais': 'kick*kick + 0.35*drop',           # perto/meio: lamelas laterais
    'meio':     'caixa*caixa + 0.25*drop',         # cor de destaque nos porticos do meio
    'filetes':  'hat*hat + 0.20*drop',             # teto
    'fundo':    'baixo*baixo + 0.15*drop',         # abside e nevoa do fundo
    'linhas':   'drop',                            # linhas finas no piso e no teto
    'simbolo':  '0.30*base + 0.45*kick + 0.40*drop',
    'ambiente': 'base',
}

GANHO = dict(
    lamela_em=6.0, lamela_w=120.0,
    meio_em=7.0, meio_w=420.0, meio_nevoa=0.032,
    filete_em=9.0, filete_w=30.0,
    fundo_em=6.0, fundo_w=2600.0, fundo_nevoa=0.060,
    linha_em=6.0,
    simbolo_em=1.15, simbolo_w=240.0,
    ambiente_w=340.0,
    nevoa_base=0.004,
)

MAT = dict(
    estrutura=dict(cor=(0.045, 0.048, 0.055), metal=0.35, rug=0.42),
    parede=dict(cor=(0.022, 0.023, 0.027), metal=0.0, rug=0.65),
    metal=dict(cor=(0.11, 0.115, 0.125), metal=0.9, rug=0.30),
    piso=dict(cor=(0.012, 0.013, 0.016), rug_molhado=0.03, rug_seco=0.36, relevo=0.012),
)
