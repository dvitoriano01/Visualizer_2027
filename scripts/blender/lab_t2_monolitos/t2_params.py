# T2 "Terreno de monolitos e simbolos" — PARAMETROS e TEMAS (EXPERIMENT, Visualizer_2027, frente S2, 2026-12-05)
# Nenhum valor solto nos scripts de elemento: tudo que muda visual ou reacao vem daqui.
# THEMES = paleta/formas/ambiente (trocavel por tema).  PARAMS = geometria, reacoes, camera, render.
# SONGS = registro de faixas (JSON de analise v0.2 + audio). Trocar a musica = trocar a chave; a cena nao muda.
# Eixos: Z para cima; artefato no eixo Z (x = y = 0). Angulos em graus no transferidor mundial (0 = +X, 90 = +Y no plano).

ROOT = 'F:/Projetos_2/Visualizer_2027'
EXPORT_DIR = ROOT + '/lab/export'
TEX_DIR = ROOT + '/assets/textures/t2'
FPS = 30

# ------------------------------------------------------------------ TEMAS
# 12 cores por classe de altura (C..B) para os simbolos (leads). Saturadas; view transform Khronos PBR Neutral.
_PC_FRIO = [(0.0, 0.85, 1.0), (0.0, 0.55, 1.0), (0.1, 0.25, 1.0), (0.35, 0.08, 1.0), (0.6, 0.0, 1.0), (0.9, 0.0, 1.0),
            (1.0, 0.0, 0.6), (1.0, 0.1, 0.25), (1.0, 0.35, 0.0), (1.0, 0.65, 0.0), (0.6, 1.0, 0.05), (0.0, 1.0, 0.6)]

THEMES = dict(
    # Tema base: artefato de luz ciano-branca, magma laranja nas fendas, ceu indigo de crepusculo.
    indigo_magma=dict(
        name='indigo_magma',
        core=(0.35, 0.85, 1.0),          # coracao do artefato = LUZ PRINCIPAL (ciano-branco)
        core_hot=(0.85, 0.97, 1.0),      # pico do kick (quase branco)
        bass_light=(1.0, 0.05, 0.35),    # luz grave (magenta)
        art_led=(0.0, 0.7, 1.0),         # LEDs internos dos aneis do artefato
        magma=(1.0, 0.16, 0.015),        # fendas do terreno (onda do kick, rachadura do snare)
        sym_base=(1.0, 0.42, 0.06),      # simbolos em repouso (sem lead)
        pc_palette=_PC_FRIO,
        stone=(0.035, 0.036, 0.040),     # monolitos (pedra escura polida)
        stone_var=(0.11, 0.10, 0.095),
        plate=(0.030, 0.029, 0.028),     # placas do terreno (basalto)
        plate_var=(0.085, 0.075, 0.065),
        metal=(0.05, 0.055, 0.065),      # casca/aneis/fragmentos do artefato
        metal_wear=(0.45, 0.43, 0.40),
        sky_zenith=(0.0012, 0.0016, 0.0045),
        sky_horizon=(0.020, 0.030, 0.075),
        sky_glow=(0.10, 0.045, 0.12),    # faixa baixa no horizonte (poeira iluminada)
        fog=(0.55, 0.65, 0.85),
        rim=(0.35, 0.5, 1.0),            # contraluz fria fraca (lua) — a principal e o artefato
        dust=(0.75, 0.75, 0.75),
        shapes=dict(prism_sides=6, ring_sides=8, art_ring_sides=(7, 9, 12), shard_pts=7),
    ),
    # Variante (prova de modularidade): artefato vermelho, fendas jade, ceu de poeira quente; formas trocadas.
    rubro_jade=dict(
        name='rubro_jade',
        core=(1.0, 0.12, 0.05),
        core_hot=(1.0, 0.6, 0.45),
        bass_light=(1.0, 0.35, 0.0),
        art_led=(1.0, 0.25, 0.0),
        magma=(0.0, 1.0, 0.45),
        sym_base=(0.1, 1.0, 0.55),
        pc_palette=[(1.0, 0.0, 0.1), (1.0, 0.2, 0.0), (1.0, 0.45, 0.0), (1.0, 0.75, 0.0), (0.7, 1.0, 0.0), (0.2, 1.0, 0.1),
                    (0.0, 1.0, 0.5), (0.0, 1.0, 0.85), (0.0, 0.7, 1.0), (0.3, 0.3, 1.0), (0.75, 0.0, 1.0), (1.0, 0.0, 0.6)],
        stone=(0.055, 0.045, 0.040),
        stone_var=(0.16, 0.12, 0.09),
        plate=(0.045, 0.038, 0.033),
        plate_var=(0.12, 0.09, 0.07),
        metal=(0.07, 0.06, 0.055),
        metal_wear=(0.55, 0.45, 0.35),
        sky_zenith=(0.0030, 0.0012, 0.0010),
        sky_horizon=(0.080, 0.030, 0.012),
        sky_glow=(0.16, 0.06, 0.02),
        fog=(0.9, 0.7, 0.55),
        rim=(1.0, 0.6, 0.35),
        dust=(0.8, 0.7, 0.6),
        shapes=dict(prism_sides=3, ring_sides=6, art_ring_sides=(5, 6, 8), shard_pts=5),
    ),
)

# ------------------------------------------------------------------ PARAMETROS
PARAMS = dict(
    art_z=4.4,                       # altura do artefato (m)
    # --- terreno (01): placas de Voronoi com fendas
    plate_seed=5, plate_R=30.0,      # raio do campo de placas
    plate_d0=1.5, plate_dr=0.065,    # distancia minima entre sementes: d0 + dr * raio (placas maiores longe)
    plate_gap=0.16, plate_thick=0.55, plate_bevel=0.035, plate_tilt_deg=1.4, plate_jit_z=0.05,
    glow_z=-0.32,                    # plano de magma sob as placas
    far_R=420.0, far_res=150, far_hill=9.0, far_start=34.0, far_seed=3,
    tex_scale_plate=0.22,            # repeticoes da textura por metro (projecao Box)
    # --- monolitos (02)
    mono_seed=17,
    mono_layout=[  # (tipo, raio m, angulo graus, altura m, escala)  tipo: P prisma, O obelisco, T triangulo, R anel
        ('O', 8.0, 18, 6.8, 1.0), ('P', 7.5, 62, 5.2, 1.0), ('R', 9.0, 108, 2.4, 1.0), ('T', 8.2, 150, 4.6, 1.0),
        ('P', 7.8, 196, 6.0, 1.1), ('O', 8.6, 240, 5.6, 0.9), ('R', 9.2, 288, 2.2, 0.9), ('P', 7.6, 332, 4.8, 0.95),
        ('O', 14.5, 40, 8.5, 1.25), ('T', 15.0, 125, 6.2, 1.2), ('P', 14.0, 172, 7.4, 1.2), ('O', 15.5, 262, 9.0, 1.3),
        ('R', 16.0, 210, 3.2, 1.3), ('P', 14.8, 305, 6.6, 1.15),
    ],
    mono_r=0.72,                     # raio do prisma (m)
    obel_base=0.95, obel_top=0.55, obel_tip=0.75,
    ring_ro=2.0, ring_ri=1.45, ring_depth=0.55,
    mono_bevel=0.03, mono_sink=1.1,  # quanto do monolito fica enterrado em repouso
    glyph_w=0.46, glyph_h=0.62, glyph_stroke=0.055, glyph_depth=0.07, glyph_gap=0.28, glyph_n=(3, 5),
    glyph_seed=29,
    tex_scale_stone=0.35,
    # --- artefato (03)
    core_r=0.55, shell_r=1.15, shell_gap=0.78, shell_thick=0.07,
    art_ring_r=(1.75, 2.3, 2.9), art_ring_w=0.16, art_ring_d=0.10, art_ring_tilt=((18, 0), (-28, 40), (8, 110)),
    art_ring_spin=(0.45, -0.32, 0.22),     # rad/s
    shard_n=46, shard_r=(3.4, 4.8), shard_size=(0.16, 0.42), shard_seed=41, shard_orbit=0.18,   # rad/s
    light_radius=0.35,
    # --- atmosfera (04)
    fog_density=0.010, fog_aniso=0.55, fog_box=(90.0, 90.0, 26.0),
    dust_count=2600, dust_r=0.010, dust_box=(36.0, 36.0, 9.0), dust_spin=0.03,
    rim_strength=0.35, rim_angle=(14.0, 205.0),   # (elevacao, azimute) graus
    world_strength=1.0,
    # --- camera (05)
    lens=35.0, fstop=2.4, sensor=36.0,
    # --- reacoes (06): ataque/decaimento por canal (s)
    env=dict(kick=(0.006, 0.12), snare=(0.006, 0.18), hat=(0.0, 0.085), bass=(0.04, 0.35), lead=(0.08, 0.45)),
    curve_mix=0.25,
    section_gain=dict(breakdown=0.4, build=0.7, main=0.9, drop=1.0),
    # artefato (kick manda)
    core_punch=0.22, core_spring=(3.2, 0.40),
    core_glow_base=14.0, core_glow_kick=60.0,
    light_base=4500.0, light_kick=16000.0, light_drop=30000.0,
    bass_light_base=120.0, bass_light_gain=5000.0,
    led_base=3.0, led_gain=18.0,
    # chao (onda do kick + rachadura do snare)
    wave_speed=26.0, wave_width=1.6, wave_decay=0.55, glow_base=1.2, glow_wave=24.0,
    snare_frac=0.22, snare_R=17.0, snare_speed=34.0, snare_lift=0.30, snare_tilt_deg=5.0,
    plate_spring=(2.6, 0.38), crack_gain=30.0,
    # monolitos (baixo)
    bass_rise=1.35, bass_pc_mix=0.45, mono_spring=(0.85, 0.62),
    # simbolos (hat + leads)
    sym_base=1.5, sym_lead=9.0, sym_flash=28.0, sym_chase=2, chroma_pow=2.5,
    chord_palette_step=3, chord_blend_s=0.6,
    # drop / entrada forte
    drop_dist=2.6, drop_hold=0.5, drop_spring=(0.75, 0.7), drop_tumble=3.0,
    # nevoa (calmaria)
    fog_calm_gain=1.6,               # densidade extra relativa quando a energia cai (breakdown/calmaria)
    # camera
    cut_event='phrase_8', cut_fallback='phrase_4',
    shake_amp=0.02, shake_freq=19.0,
    beat_push=0.35, beat_spring=(1.5, 0.6),
    shots=[  # orbita: raio, altura, angulo inicial (graus), velocidade angular (graus/s), lente, altura do alvo
        dict(r=17.5, h=1.6, a0=-100.0, w=2.2, lens=35.0, tz=3.6),
        dict(r=11.5, h=0.9, a0=-40.0, w=-3.0, lens=28.0, tz=4.6),
        dict(r=22.0, h=4.2, a0=-150.0, w=1.6, lens=50.0, tz=3.2),
    ],
    drop_shot=dict(r=9.5, h=0.7, a0=-70.0, w=6.0, lens=24.0, tz=4.8),
    # render
    samples_preview=16, samples_final=32, res_final=(1920, 1080), res_preview_pct=50,
    motion_blur_shutter=0.5, exposure=0.0,
    bloom=dict(threshold=1.0, strength=0.6, size=0.8, smooth=0.5),
    aberration=0.010, distortion=-0.010, vignette=0.38,
    clip_seconds=10.0, entry_lead_s=3.0,
)

# ------------------------------------------------------------------ MUSICAS (somente leitura das fontes)
_M = ROOT + '/reference/Audio Reference/Musicas/'
SONGS = dict(
    psycho=dict(json='Psycho_Killer___Talking_Heads', audio=_M + 'Psycho Killer - Talking Heads.mp3'),
    heyya=dict(json='Outkast___Hey_Ya__Remix', audio=_M + 'Outkast - Hey Ya (Remix).mp3'),
    usher=dict(json='Usher_Ft__Lil__Jon___Ludacris___Yeah__Pr', audio=_M + "Usher Ft. Lil' Jon & Ludacris - Yeah (Promo Cds).mp3"),
    idaho=dict(json='The_B_52S___Private_Idaho__Remix', audio=_M + 'The B-52S - Private Idaho (Remix ).mp3'),
    snap=dict(json='SNAP_RHYTHM_TEST', audio='C:/Projetos/SpaceAndTime/reference/SNAP RHYTHM TEST.wav'),   # Space & Time
    mambo=dict(json='Mambo__Sample', audio=ROOT + '/reference/Audio Reference/Mambo [Sample].mp3'),
)
