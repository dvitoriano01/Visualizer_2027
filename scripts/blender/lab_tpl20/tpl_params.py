# TPL20 - fabrica de templates 3D (EXPERIMENT 2026-12-10). TUDO trocavel aqui: formato, paleta, familias, variantes.
# Contrato de audio = o do T3 (CANAIS/GRUPOS) + 'onda' (fase da batida 0..1, dente de serra) para LEDs sequenciais.
# Referencias de terceiros = so TECNICA (CANON 12-03): mecanismo reproduzido com elementos nossos e paletas trocaveis.
ROOT = 'F:/Projetos_2/Visualizer_2027'

CYCLES_MAX = 32                     # teto de amostras do Cycles em TUDO (dono, 24/12). Nao subir sem o "ok" dele: ruido se resolve com denoise

P = dict(
    formato='16x9',
    amostras=32,
    motor='CYCLES',                 # 'EEVEE' = previa rapida; CYCLES = qualidade (luz indireta, nevoa e LEDs iluminando o volume)
    fog_mult=1.0, fog_ruido=True,   # neblina: densidade global e ruido
    cinema=True,
    exposicao=0.0,
    bloom=dict(limiar=1.0, forca=0.55, tamanho=0.6),
    fps=30,
)

FORMATOS = {
    '9x16': dict(res=(1080, 1920), lente=24.0),
    '16x9': dict(res=(1920, 1080), lente=22.0),
}

CANAIS = ('kick', 'caixa', 'hat', 'baixo', 'drop', 'base', 'onda')
ESTADOS = [
    ('1_calma',  dict(kick=0.00, caixa=0.00, hat=0.00, baixo=0.10, drop=0.0, base=0.55, onda=0.10)),
    ('2_kick',   dict(kick=1.00, caixa=0.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0, onda=0.30)),
    ('3_caixa',  dict(kick=0.15, caixa=1.00, hat=0.00, baixo=0.15, drop=0.0, base=1.0, onda=0.50)),
    ('4_hat',    dict(kick=0.10, caixa=0.00, hat=1.00, baixo=0.15, drop=0.0, base=1.0, onda=0.70)),
    ('5_baixo',  dict(kick=0.05, caixa=0.00, hat=0.10, baixo=1.00, drop=0.0, base=1.0, onda=0.85)),
    ('6_drop',   dict(kick=1.00, caixa=0.80, hat=1.00, baixo=0.80, drop=1.0, base=1.0, onda=0.20)),
]
GRUPOS = {                           # expressao do driver sobre os canais (quadratico: o evento domina)
    'kick':     'kick*kick + 0.35*drop',
    'caixa':    'caixa*caixa + 0.25*drop',
    'hat':      'hat*hat + 0.20*drop',
    'baixo':    'baixo*baixo + 0.15*drop',
    'drop':     'drop',
    'ambiente': 'base',
    'heroi':    '0.30*base + 0.45*kick + 0.40*drop',
}

PALETAS = {                          # cores LINEARES; cada template escolhe uma (trocavel por tema)
    'ciano':    dict(luz=(0.02, 0.55, 1.00), alt=(0.10, 1.00, 0.95), fundo=(0.004, 0.012, 0.03), nevoa=(0.05, 0.25, 0.7)),
    'magenta':  dict(luz=(1.00, 0.04, 0.55), alt=(0.35, 0.10, 1.00), fundo=(0.02, 0.005, 0.03), nevoa=(0.5, 0.08, 0.6)),
    'ambar':    dict(luz=(1.00, 0.30, 0.03), alt=(1.00, 0.75, 0.25), fundo=(0.03, 0.01, 0.005), nevoa=(0.7, 0.25, 0.05)),
    'violeta':  dict(luz=(0.30, 0.10, 1.00), alt=(0.02, 0.45, 1.00), fundo=(0.008, 0.004, 0.03), nevoa=(0.25, 0.1, 0.7)),
    'verde':    dict(luz=(0.05, 1.00, 0.30), alt=(0.60, 1.00, 0.10), fundo=(0.003, 0.02, 0.01), nevoa=(0.05, 0.5, 0.2)),
}

# Catalogo (20). familia -> modulo fam_<familia>.py com build(core, spec). 'novo' = nasce aqui; 'evolucao' = reaproveita lab_t*.
TEMPLATES = [
    # --- F1 tunel de aneis (ref 1) ---
    dict(id='aneis_ciano',   familia='aneis',    paleta='ciano',   semente=3,  aneis=22),
    dict(id='aneis_magenta', familia='aneis',    paleta='magenta', semente=5,  aneis=26),
    dict(id='aneis_ambar',   familia='aneis',    paleta='ambar',   semente=8,  aneis=18),
    # --- F2 corredor de LEDs (refs 2, 3) ---
    dict(id='corredor_violeta', familia='corredor', paleta='violeta', semente=2),
    dict(id='corredor_circuito', familia='corredor', paleta='ambar',  semente=4, circuito=True),
    dict(id='corredor_verde',  familia='corredor', paleta='verde',   semente=6),
    # --- F3 planeta alienigena com lago (refs 4, 5, 6) ---
    dict(id='planeta_rosa',  familia='planeta',  paleta='magenta', semente=1),
    dict(id='planeta_azul',  familia='planeta',  paleta='ciano',   semente=9),
    dict(id='planeta_ambar', familia='planeta',  paleta='ambar',   semente=11, ev=0.4),
    # --- F4 lua + grade + notas (refs 7-10) ---
    dict(id='lua_grade',     familia='lua',      paleta='violeta', semente=4),
    dict(id='lua_agua',      familia='lua',      paleta='ciano',   semente=7, agua=True),
    dict(id='lua_nuvens',    familia='lua',      paleta='magenta', semente=12, nuvens=True),
    # --- F5 esfera-olho LED sobre plateia (ref 11) ---
    dict(id='esfera_olho',   familia='esfera',   paleta='ambar',   semente=3),
    dict(id='esfera_cristal', familia='esfera',  paleta='ciano',   semente=5),
    # --- F6 holograma flutuante sobre plateia (refs 12, 13) ---
    dict(id='helice_dna',    familia='helice',   paleta='ciano',   semente=2),
    dict(id='helice_fita',   familia='helice',   paleta='magenta', semente=6),
    # --- evolucoes dos nossos (reaproveitam lab_t1/t2/t3/t4): variam reacao e ambiente ---
    dict(id='galeria_agua',  familia='evolucao', base='t3', paleta='ciano',   semente=1, ev=0.8),
    dict(id='tunel_runico',  familia='evolucao', base='t1', paleta='violeta', semente=1),
    dict(id='monolitos_fog', familia='evolucao', base='t2', paleta='ambar',   semente=1, ev=0.5),
    dict(id='artefato_alien', familia='evolucao', base='t4c', paleta='verde', semente=1),
]
