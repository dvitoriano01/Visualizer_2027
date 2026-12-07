# T1 "Tunel runico fraturado" — PARAMETROS e TEMA (EXPERIMENT, Visualizer_2027, frente S, 2026-12-05)
# Nenhum valor solto nos scripts de elemento: tudo que muda o visual ou a reacao vem daqui.
# THEME = paleta/formas/ambiente (trocavel por tema).  PARAMS = geometria, reacoes, camera, render.
# SONGS = registro de faixas (JSON de analise v0.2 + audio). Trocar a musica = trocar a chave; a cena nao muda.

ROOT = 'F:/Projetos_2/Visualizer_2027'
EXPORT_DIR = ROOT + '/lab/export'
FPS = 30

# ------------------------------------------------------------------ TEMA (paleta saturada; view transform Khronos PBR Neutral)
THEME = dict(
    name='brasa_ciano',
    core=(1.0, 0.30, 0.04),          # nucleo: luz principal (ambar quente)
    core_alt=(1.0, 0.07, 0.02),      # nucleo em nota grave alta (vermelho)
    core_bass=(0.85, 0.02, 0.22),    # luz grave do nucleo (magenta profundo)
    led=(0.02, 0.55, 1.0),           # LEDs internos dos aneis (ciano)
    rune_wall=(0.05, 0.85, 1.0),     # runas das paredes (hat)
    rune_flash=(0.75, 0.95, 1.0),    # pico da cintilacao
    # 12 cores por classe de altura (C..B) para o halo de simbolos (leads): ciano -> violeta -> ambar
    pc_palette=[(0.0, 0.75, 1.0), (0.0, 0.45, 1.0), (0.15, 0.2, 1.0), (0.4, 0.05, 1.0), (0.7, 0.0, 1.0), (1.0, 0.0, 0.75),
                (1.0, 0.0, 0.35), (1.0, 0.12, 0.0), (1.0, 0.4, 0.0), (1.0, 0.7, 0.0), (0.55, 1.0, 0.1), (0.0, 1.0, 0.55)],
    fracture_hot=(1.0, 0.22, 0.02),  # faces internas das fraturas (energia exposta)
    metal=(0.045, 0.05, 0.058),      # metal escuro dos aneis
    metal_wear=(0.42, 0.40, 0.37),   # desgaste de borda
    ceramic=(0.30, 0.29, 0.27),      # portal ceramico fraturado
    rock=(0.028, 0.030, 0.034),      # basalto do terreno
    rock_var=(0.075, 0.068, 0.060),
    fog=(0.55, 0.62, 0.75),          # cor da nevoa volumetrica
    world=(0.004, 0.006, 0.010),
    rim=(0.25, 0.45, 1.0),           # contraluz fria no fim do tunel
    dust=(0.8, 0.8, 0.8),
)

# ------------------------------------------------------------------ PARAMETROS
PARAMS = dict(
    # --- tunel (01): aneis poligonais alternados, instancias de 2 pecas-base
    core_y=26.0,                     # posicao do nucleo no eixo do tunel (+Y)
    ring_y0=1.0, ring_step=1.85, ring_count=21,
    ring_pattern='ABB',              # A = octogono pesado, B = hexagono leve
    ringA=dict(sides=8, apothem=4.2, thick=0.45, depth=0.75, bevel=0.03, led_inset=0.07, led_width=0.045),
    ringB=dict(sides=6, apothem=4.7, thick=0.22, depth=0.32, bevel=0.02, led_inset=0.05, led_width=0.03),
    seg_gap=0.03,                    # folga entre segmentos (fracao da largura)
    floor_z=-3.25,                   # altura do piso (terreno) dentro do tunel
    skip_below=-0.80,                # segmento omitido se o centro estiver abaixo de skip_below*apotema (enterrado)
    # --- terreno (02)
    terrain_size=(90.0, 110.0), terrain_res=(220, 260), terrain_seed=7,
    terrain_hill=7.0,                # altura dos morros fora do tunel
    terrain_channel=6.5,             # meia largura do canal plano sob o tunel
    terrain_rough=0.35,              # rugosidade fina do relevo (m)
    # --- nucleo (03)
    core_z=0.25, core_heart_r=0.62, core_shell_r=1.25, core_shell_wire=0.07, core_spin=0.35,   # giro (rad/s)
    # --- fraturas (04): portal octogonal fraturado diante do nucleo
    portal_dy=-5.0, portal_ri=2.35, portal_ro=3.7, portal_depth=0.9, portal_sides=8,
    frac_per_seg=6, frac_seed=11, frac_min_vol=0.004,
    # --- runas (05)
    rune_seed=23, rune_h=1.15, rune_stroke=0.034, wall_rune_angles=(0, 45, 135, 180),   # transferidor mundial: 0 = direita, 90 = topo
    halo_r=2.1, halo_dy=0.9, halo_h=0.6,
    # --- luzes/camera (06)
    light_radius=0.35, rim_power=2500.0, fog_density=0.009, fog_aniso=0.55,
    dust_count=2200, dust_r=0.006,
    lens=40.0, fstop=2.2, sensor=36.0,
    # --- reacoes (07): ataque/decaimento por canal (s) e ganhos
    env=dict(kick=(0.008, 0.13), snare=(0.008, 0.20), hat=(0.0, 0.07), bass=(0.03, 0.30), lead=(0.06, 0.35),
             beat=(0.010, 0.14), downbeat=(0.010, 0.32), backbeat=(0.008, 0.20), phrase=(0.02, 0.70),
             band=(0.02, 0.20), vocal=(0.08, 0.45)),
    # --- ANIM1: GANHO por reacao (0 = nao reage; regra 8 "nem tudo reage"). Verbo principal = GRADE validada por escuta.
    react=dict(
        beat=1.0,          # batida (beats_s) -> soco do nucleo, onda dos aneis, giro da gaiola
        downbeat=1.0,      # tempo 1 -> acento do nucleo, clarao, empurrao/roll de camera
        phrase=1.0,        # phrase_4/phrase_8 -> clarao longo do nucleo + giro do halo (corte de camera: cut_event)
        section=1.0,       # mudanca de secao -> abertura parcial do portal + clarao (drop = verbo forte)
        backbeat=0.8,      # tempos 2 e 4 da GRADE (nao do detector de caixa) x energia mid -> fragmentos do portal
        high=0.8,          # colcheias da grade x energia high -> runas de parede em perseguicao
        bass=0.8,          # bass_env -> terreno + luz grave + altura do nucleo
        lead=0.8,          # lead_env2 x leads_chroma -> halo de sigilos
        vocal=0.5,         # vocal_env (FRACO) -> contraluz fria do fim do tunel
        sub=0.4,           # energia sub -> micro-tremor de camera
        energy=0.5,        # energia global -> base dos LEDs dos aneis
        kick=0.0, snare=0.0, hat=0.0,   # detectores individuais (tuned4, F1 ~0,4-0,5): disponiveis, DESLIGADOS
    ),
    beat_weak=0.55,                  # forca das batidas que nao sao tempo 1 (o tempo 1 = 1,0)
    downbeat_accent=0.8,             # soma do tempo 1 sobre a batida no soco do nucleo
    phrase_heat=1.2, phrase_light=0.5,   # clarao de frase (x heart_kick / x light_drop)
    section_open=0.35, section_flash=0.5,  # mudanca de secao nao-drop: fracao da abertura/clarao do drop
    backbeat_mid_floor=0.35,         # fragmentos: forca = backbeat x (piso + (1-piso) x mid)
    rune_gate=0.30,                  # runas: colcheia so acende se a energia high passar disso (seletivo)
    vocal_rim_gain=1.6,              # contraluz: rim_power x (1 + ganho x vocal x react.vocal)
    sub_gate=0.45,                   # tremor: so a parte da energia sub acima disso
    tempo_overlay_dir=ROOT + '/lab/anim1',   # sobreposicao de tempo por faixa (ver anim1_tempo_overlay.py); sem arquivo = exportacao pura
    curve_mix=0.25,                  # quanto da curva real *_env entra junto com o envelope por eventos (kick/snare/hat)
    section_gain=dict(breakdown=0.35, build=0.65, main=0.85, drop=1.0),
    # nucleo (kick + baixo)
    core_punch=0.30, core_spring=(3.0, 0.42),          # (Hz, amortecimento) -> overshoot natural
    heart_base=7.0, heart_kick=30.0, heart_bass=10.0,
    light_base=2200.0, light_kick=7000.0, light_drop=8000.0,
    bass_light_base=150.0, bass_light_gain=4500.0,
    note_lift=0.35,                  # nota do baixo: deslocamento vertical do nucleo (m por oitava)
    # aneis (onda do kick)
    wave_speed=42.0, wave_falloff=22.0, ring_push=0.07, ring_spring=(4.0, 0.5),
    led_base=0.6, led_gain=14.0,
    drop_ring_open=0.22,             # abertura do tunel no drop (escala extra perto do nucleo)
    # fraturas (snare + drop)
    snare_dist=0.85, snare_tumble=0.55, frac_spring=(2.1, 0.55), frac_delay_max=4,
    drop_dist=2.2, drop_tumble=2.0, drop_hold=0.45, drop_spring=(0.7, 0.75),
    frac_drift=0.04,
    sep_glow=3.0,
    # runas (hat) e halo (leads)
    rune_base=0.35, rune_flash=22.0, rune_chase=2,
    halo_base=0.15, halo_gain=26.0, chroma_pow=2.0,
    # terreno (baixo)
    terr_amp_base=0.03, terr_amp_gain=0.42, terr_k=0.55, terr_speed=1.2, terr_speed_gain=4.0, terr_lift=0.18,
    terr_spring=(1.3, 0.9),
    # camera (estrutura + kick)
    cut_event='phrase_4',            # evento de corte (phrase_4 / phrase_8)
    drop_cut_bars=2,                 # dentro do drop: corte extra a cada 2 tempos 1
    shake_amp=0.018, shake_rot=0.004, shake_freq=23.0,
    beat_push=0.22, beat_roll=0.010, beat_spring=(1.6, 0.6),
    shots=[
        dict(loc=(0.0, 1.6, -1.05), vel=(0.0, 0.32, 0.0), target=(0.0, 26.0, 0.25), lens=40.0, roll=0.0),
        dict(loc=(2.05, 9.5, 1.35), vel=(-0.05, 0.28, 0.0), target=(0.0, 26.0, 0.0), lens=45.0, roll=-0.035),
        dict(loc=(-1.6, 9.0, -1.7), vel=(0.04, 0.22, 0.02), target=(0.0, 25.0, 0.6), lens=50.0, roll=0.025),
    ],
    drop_shot=dict(loc=(0.0, 5.0, -0.4), vel=(0.0, 0.45, 0.0), target=(0.0, 26.0, 0.25), lens=32.0, roll=0.0),
    # render
    samples_preview=20, samples_final=40, res_final=(1920, 1080), res_preview_pct=50,
    motion_blur_shutter=0.5, exposure=0.0,
    bloom=dict(threshold=1.2, strength=0.55, size=0.75, smooth=0.5),
    aberration=0.012, distortion=-0.012, vignette=0.35,
    clip_seconds=10.0, drop_lead_s=4.0,
)

# ------------------------------------------------------------------ MUSICAS (somente leitura das fontes)
SONGS = dict(
    sweet=dict(json='SWEET_DISPOSITION__AUDIO_TEST__EDIT',
               audio='C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav'),
    toosweet=dict(json='TOO_SWEET__SAMPLE', audio=ROOT + '/reference/Audio Reference/TOO SWEET [SAMPLE].mp3'),
    candy=dict(json='Candy_Shop__Sample', audio=ROOT + '/reference/Audio Reference/Candy Shop [Sample].mp3'),
    mambo=dict(json='Mambo__Sample', audio=ROOT + '/reference/Audio Reference/Mambo [Sample].mp3'),
    bluemonday=dict(json='New_Order___Blue_Monday', audio=ROOT + '/reference/Audio Reference/Musicas/New Order - Blue Monday.mp3'),
    freaky=dict(json='Freaky_1__Sample', audio=ROOT + '/reference/Audio Reference/Freaky 1 [Sample].mp3'),
    heyya=dict(json='Outkast___Hey_Ya__Remix', audio=ROOT + '/reference/Audio Reference/Musicas/Outkast - Hey Ya (Remix).mp3'),
    psycho=dict(json='Psycho_Killer___Talking_Heads', audio=ROOT + '/reference/Audio Reference/Musicas/Psycho Killer - Talking Heads.mp3'),
)
