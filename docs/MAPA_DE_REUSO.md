# MAPA DE REUSO — ler ANTES de criar qualquer coisa (criado 2026-12-07)
Conferido por leitura de código e docs; nada foi executado para escrever este mapa. "Não verificado" está marcado.
Raízes: `VB/` = `F:\Projetos_2\Visualizer_2027\scripts\blender\` · `ST/` = `C:\Projetos\SpaceAndTime\scripts\blender\` (SOMENTE LEITURA).
`BL` = `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python` (caminhos sempre absolutos).

## 1. Antes de criar qualquer coisa
1. Ache a capacidade na seção 2. Se existe, **importe ou copie** o código e diga no início: "o que reaproveito / o que é novo".
2. Peça nova **não pode perder** o que a anterior já tinha: profundidade, movimento de câmera, reação pela grade, áudio no MP4.
3. Leia a seção 3: não repita o que o usuário já rejeitou.
4. Do Space & Time, **copie o trecho** para cá e registre a origem. Não execute os `build_*.py` dele sem passar saída local (o padrão grava lá dentro). Foram feitos para Blender 4.5; **no 5.2 não verificado**.
5. Para decidir: 4–6 quadros em estados diferentes, antes de vídeo. Ao receber avaliação, atualizar as seções 2 e 3 no mesmo turno.

## 2. Inventário por capacidade
Status: C = CANON, P = PRODUCTION, E = EXPERIMENT.

### 2.0 Comum a TODO filme (22 e 23/12, E): usar sempre, nunca refazer
Regra do dono: Reels e YouTube são um filme só; nada decide corte, plano ou efeito olhando o formato (Zentraw E122).
| Preciso de | Arquivo em `VB/lab_tpl20/` | Uso | Avaliação do dono |
|---|---|---|---|
| Batida, snare, clap e canais | `capa_lib.py` (`sinais`), com `capa_batida.py` e `capa_caixa.py` | Os 21 templates, o `ico_tunel` e os de capa | Batida e snares aprovados na escuta (22/12) |
| Quando cortar e para qual câmera | `capa_cortes.py` (`musica`, `plano`, `quadros`) | Todos, menos o `ico_tunel` (planos próprios em `07_reacoes.py`) | "16 tempos"; música rápida também (23/12); a 1ª troca nunca antes de 16, nada rápido perto do drop (24/12) |
| Template de capa novo no motor | `capa_motor.py` (catálogo), `capa_pecas.py` (`Filme` = base de toda família: planos, canais comuns e regra do rosto; `Palco`, `cameras`, `trajeto` = um movimento só por vários enquadramentos, `cedo` = a passada pelo título termina antes, `antes_do_drop` = título, meio e chegada na capa, `painel`, `reage`, `Geo` = o que se move na malha, `busto` = artista em relevo, `imprime` = camadas do kit numa imagem, `vidro` = camadas num vidro aceso (ficha e título), `reta` = plano de câmera em linha reta, `Filme._pulso` e `forca_agora` = pulso do bumbo com a força de cada batida (de `capa_lib.peso_das_batidas`; não usar o `kick` da grade direto), `Filme.desde` = segundos desde a última batida, `canal` = valor do material ligado à música, `acesa` = material que só emite, `nuvem` = névoa acesa num cartão, `clareia` = foto escura ganha luz, `solido` = letra), `fam_capa_<id>.py` (só o que é do template). Luz, poeira, brilho, malha, material e ligação com a música: `tpl_core.py`. `teste_capa_motor.py` reprova repetição. No catálogo: `sem_foto` = não pede foto; `forma` = o kit traz `forma.json`, a geometria que a arte usou | Espiral, Lacre, Íris, Eclipse, Âmbar | Âmbar: movimento e doses aprovados em Reels (24/12) |
| O `.blend` do projeto | `projeto_lib.py` | Todo vídeo do `rodar_job.py`; um arquivo, uma cena por formato | Pedido dele (21 e 23/12) |
| Provar que os dois formatos são um filme só | `teste_um_filme.py` (capas), `teste_formatos_tpl.py` (21 templates) | Rodar em partes | |

Como funciona e o que os testes não provam: `docs/sessions/2026-12-23_UM_FILME_SO.md`.

### 2.1 Profundidade de foto
| Arquivo | O que faz | Status | Avaliação do usuário |
|---|---|---|---|
| `VB/lab_c1_cenario_img/09_profundidade_ia.py` | Depth Anything V2 Small local (`ia_disparity`, `afina`, `calibra_perto`, `fundo`, `fundo_cor`) | C (a fonte) | "Aprovo a IA" (12-06) |
| `.../08_profundidade_pistas.py` | `depth_cues`: sem IA; também gera o relevo fino | reserva (C) | boa só em túnel/corredor (medição nossa) |
| `.../05_extrusor.py` | sem IA: `vanishing_point`, `sky_mask`, `superpixels`, `inpaint` | E | sem registro |

Rodar: é módulo, carregado por `importlib` (ver `c3_dentro.py` ou `c4_luz.profundidade`). Pesos e libs em `lab/models` e `lab/site` (locais, fora do Git); ~5 s por foto na CPU. Nunca Base/Large (não comercial).

### 2.2 Foto como cenário 3D
| Arquivo | O que faz | Rodar | Status | Avaliação |
|---|---|---|---|---|
| `VB/lab_c1_cenario_img/07_foto3d_gn.py` (`add_foto3d`) | **A peça principal.** Geometry Nodes: cada ponto vai pelo raio da câmera; Sobra com espelho; Suavizar; Recorte (portal); material emissão + difuso + bump | módulo; teste: `BL build_c3_gn.py -- <iter> <foto> <vpx> <vpy> - <saida.blend>` | E | sem nota própria |
| `.../c3_dentro.py` | Frente + fundo preenchido, foto dentro do T1, luz do núcleo na foto, câmera entra | `blender -b <lab_t1_anim1_*.blend> --python c3_dentro.py -- <iter> <tag> <foto> <q1,q2,q3>` | E | 12-06: só Mambo teve interação, "o resto parece tela de fundo" |
| `.../02_cenario.py`, `build_c1.py` | C1: malha des-projetada | `BL build_c1.py -- imagem <foto> tunel <iter> [vpx vpy]` | E | substituído pelo 07 |
| `.../06_camadas.py`, `c2_dentro.py`, `c2_bg_template.py` | camadas do extrusor / foto como fundo | ver cabeçalho | E (pausado) | superado pelo C3 |
| `VB/lab_c4_luz_zonas/c4_luz.py` (`Cena`) | 2.5D em numpy: normais, **máscara de piso**, sombra e reflexo em tela, névoa | `BL c4_luz.py -- <pasta> ico=<pasta> [foto=img]` | E | 12-07: **estática, perdeu movimento e profundidade** |
| `VB/lab_c5_cubo_capa/build_c5.py` (C5) | Foto3D (07+09) sem T1 + dolly/órbita + seguidor; **cubo aceso com a capa real** (moldura fora da arte), lascas GN, texto 9:16, canais kick/caixa/hat/baixo/drop; vídeo `render_c5_video.py`; **luzes da própria foto reagindo** (`c5_fontes.py`, plano de `c4_analise.py`) | `BL build_c5.py -- iter=N tag=beco [foto= capa= texto1= texto2=]` | E | aguardando (folhas `c5_iter05_beco` e `c5_iter08_fontes_da_foto`, vídeo `c5_iter09_video_luz_da_foto.mp4`; ver `2026-12-07_HANDOFF_frente_C5.md`) |
| `VB/lab_t3_galeria/t3_audio_video.py` (T3) | galeria 3D procedural animada pela análise (grupos por instrumento) + câmera que avança | `BL <t3.blend> t3_audio_video.py -- <mp4|png>` | E | aguardando (folha `t3_iter06`, vídeo `t3_iter07`) |

Histórico e medições: `docs/sessions/2026-12-05_C1_CENARIO_IMAGEM.md` (cobre C1, C2 e C3).


**C5, módulos por foto (12-07, E, aguardando):** `c5_receita.py` (tipo de cena -> nível de movimento + porta contra deformação), `c5_planos.py` (exposição pela claridade; caixa de planos), `c5_assunto.py` (cubo fora do assunto; cor da luz pela paleta). Lote em várias fotos: `VB/lab_estudo_foto/estudo_receitas.sh`; medida de deformação: `estudo_ondula.py`. Ver ISSUE-2026-12-07-04.
**C5, cinema (12-07, E, aguardando):** `c5_cinema.py` (câmera de mão, objeto vindo do fundo), `c5_sombra.py` (poça de luz + sombra do objeto na foto, qualquer imagem), `c5_lente.py` (Depth of Field da câmera, ciclo no kick 1: fundo, nítido, cubo+legendas, nítido; legendas no plano do cubo).
**C5, três câmeras (12-08, E):** `c5_cameras.py` (`plano_de_cortes`, `constroi`): câmeras extras em close (lente calculada pela silhueta do objeto) giram em volta dele levando foto, sombra e legendas junto; técnica para dar ângulos 3D a um cenário de foto sem distorção.
**C6, cenário em multiplano (12-08, E, aguardando):** `VB/lab_c6_multiplano/c6_camadas.py` (`monta`, `paralaxe`): chão plano + cartões rígidos + fundo refeito; já ligado ao C5 (`CENA multiplano=1`). É a peça atual de foto -> cenário; ver handoff 12-08 §5b.
**C5, um projeto e dois formatos (12-08, E):** cenas `9x16_Reels` e `16x9_YouTube` no mesmo .blend (`build_c5 formatos=`); sombra proporcional à profundidade do chão (`c5_sombra`). **Limite central:** modo fiel = foto parada (13/14); o cenário pseudo-3D de verdade ainda NÃO existe (ISSUE-2026-12-08-04).

### 2.3 Movimentos de câmera
| Onde | Movimento | Observação |
|---|---|---|
| `c3_dentro.py` (bloco `C3_FOTO_seguidor`) | foto segue 90% lateral/giro e 30% do avanço: a câmera **entra** na foto | iter17 ≈ iter15 para o usuário (12-07) |
| T1 `VB/lab_t1_tunel/07_reacoes.py` + `t1_params.py` | planos, cortes na frase, empurrão e roll no tempo 1, tremor, plano de drop | vem com o ANIM1 |
| `VB/lab_c1_cenario_img/03_camera.py`, `render_c1_video.py` | `pose_matrix` (dolly, truck, pedestal, órbita); vídeo de aproximação | limites: truck ≤ 0,5 m, órbita ≤ 3–4° (escala do C1) |
| T1 antigo na caverna (`c3_iter15_caverna_mambo.mp4`) | **dolly reto** ~10 m, giro 1,4° | **referência de qualidade** do usuário (12-06) |
| `ST/artifact/03_camera.py`, `ST/template_cube/04_cams_cube.py` | túnel periódico (zoom infinito), DOF, cortes nas batidas | sem avaliação registrada |

Lente: ×0,55 distorceu (rejeitado); usar ×0,8 (≈32 mm repouso). C4, E6 e T3 têm câmera parada.

### 2.4 Reações audio-reativas (verbos)
| Verbos prontos | Onde | Status | Avaliação |
|---|---|---|---|
| scale_punch, onda nos anéis, empurrão/tremor, disperse/reassemble, runas em sequência, terreno ondula, halo por nota, explosão no drop | T1: `build_t1.py`, `t1_signals.py` (`Signals`), ganhos em `t1_params.PARAMS['react']` | E | grade (batida + tempo 1) validada por escuta; clarão certo é no impacto do drop (12-07) |
| open/close, onda por atraso, pedras soltas com volta suave, riffs por classe de altura | `VB/e6_sphere_ring/build_e6.py` | E | ver seção 3 (12-03) |
| luz por zona: kick laterais, caixa meio, hat filetes, baixo fundo, drop linhas, apagão antes do drop | `c4_video.canais`, `c4_luz.renderiza`, `lab_t3_galeria/03_luzes.py` | E | C4 criticado (12-07); T3 não avaliado |
| faíscas/partículas, estilhaços, giro por integral, limiar por fragmento | `ST/bust/04_audio_fx.py`, `ST/artifact/02_artifact.py`, `ST/shatter/` (não lido) | E | direção 11-30: nem tudo reage igual |

Regra de mapeamento: verbo principal na **grade**; kick/caixa individuais com ganho 0 até o detector passar (ANIM1). O `c4_video.py` ainda usa os eventos fracos (tuned4).

### 2.5 Luz por zonas
| Arquivo | O que faz | Limite |
|---|---|---|
| `c4_luz.py` | luzes ancoradas na superfície (`na_parede`), `fuga_auto`, `vivida` (cor dominante da capa), `lampadas` (pixels claros) | **posições fixas na tela**; não reconhece a foto |
| `VB/lab_c4_luz_zonas/c4_analise.py` (`analisa`, `le`) (12-07, supera o limite da linha acima) | qualquer foto -> plano JSON + máscaras: superfícies, fontes reais, ponto de fuga, paleta, tipo de cena, canais; o `c4_luz.py` já usa (`plano=<json>`). `BL c4_analise.py -- <foto> [folha=<png>]` | E, não avaliado; não sabe o que é cada objeto (ver `docs/sessions/2026-12-07_HANDOFF_frente_ANALISE_FOTO.md`) |
| `VB/lab_t3_galeria/` (`t3_lib.driver/emissor/area`) | grupos ligados por driver ao `AUDIO_BANDS`; `BL build_t3.py -- --iter N [--capa img] [--formato 16x9]` | cena 3D nossa; sem áudio real; ~11 s/quadro |
| `c3_dentro.py` | luz do elemento sobre o relevo; light linking tira o contraluz da foto | a parte que o relevo + bump fez funcionar (iter05) |

### 2.6 Elemento central e suporte da capa
| Elemento | Arquivo | Status | Avaliação |
|---|---|---|---|
| **Cubo aceso** (Rubik 3×3×3, aresta metálica + fio emissivo + núcleo + gaiola + anel; camadas giram nas batidas) | `ST/template_cube/02_cube_hero.py` (`Cube_Ring_01.blend`) | E | 12-07: **é o suporte pedido para a capa** (ainda sem capa) |
| Ico sem anel, com capa em placa | `VB/lab_c4_luz_zonas/c4_ico.py`; origem `ST/artifact/02_artifact.py` | E | 12-07: **não sustenta a capa** |
| Placa com garras + capa (recorte quadrado) | `VB/lab_t3_galeria/02_simbolo.py` | E | não avaliado |
| Núcleo esférico + anel de segmentos/rochas | `build_e6.py` | E | seção 3 |
| Anel de energia com luz | `VB/lab_c1_cenario_img/10_anel_energia.py` | E | pedido no lugar do portal pesado (12-06) |
| Capa em holograma de pontos | `ST/template_face/02_holo_hero.py` (`prep_tex` ajusta contraste) | E | estacionado (12-02) |

**Capa real do single:** `reference/capas/GPR001_too_sweet.png` (local, fora do Git).

### 2.7 Partículas
| Arquivo | O que faz |
|---|---|
| `ST/bust/04_audio_fx.py` (`build_particles`, `build_shards`) | GN com entradas Bass/Mid/High/Beat/Radius: nuvem espiral, aros pontilhados, estilhaços |
| `VB/lab_t1_tunel/06_luzes_camera.py` (`T1_Poeira`) | poeira GN com deriva; lava a foto se densa (C2 iter02) |
| `ST/template_cube/01_tunnel_ring.py` (`Ring_Dust`) | poeira emissiva nos agudos |

### 2.8 Texto, legendas e HUD
`ST/tpl_common/hud.py` (P): título, legendas trocando nas batidas, eco magenta, medidores, cantoneiras, preso à câmera; textos em `HUD` / `HUD_OVERRIDE`. Precisa de `HUD_CAMS`, `HUD_CYCLE`, `env['beats']` e dos helpers de `ST/bust/_common.py`. **Coordenadas 16:9** (adaptar a 9:16). Textos padrão são do Space & Time: trocar. Não há texto/HUD em nenhum script do Visualizer.

### 2.9 Exportação de áudio e canais
- `scripts/audio/run_export.py` (E): `blender -b --factory-startup --python run_export.py -- - <audio>` gera `lab/export/<slug>.full.v02.json` (eventos, curvas, `tempo`, `music.sections`). Já há vários prontos, inclusive Sweet e Hey Ya.
- Curva de atividade voz/leads/baixo = **C** (12-07). Kick2 não está integrado. Estéreo: `analyser/stereo.py`.
- Contrato antigo dos templates ST: `audio_env.json` (`ST/bust/01_audio_analysis.py`), **diferente** do v0.2. Ao copiar, ligar os drivers ao `AUDIO_BANDS` preenchido por `t1_signals.Signals`.

### 2.10 Vídeo com áudio
| Script | Uso |
|---|---|
| `VB/e6_sphere_ring/render_video_audio.py` | **genérico**: `blender -b <cena.blend> --python ... -- <saida.mp4> <pct> <wav> <t0>` |
| `VB/lab_t1_tunel/render_t1_video.py`, `VB/lab_c1_cenario_img/render_c3_video.py` | .blend que já tem a tira de som |
| `c4_video.junta` | sequência PNG + WAV via VSE |

Verificar o áudio com `aud.Sound(mp4)` (ISSUE-2026-12-03-05). Não há ffmpeg.

## 3. Feedback visual do usuário, em ordem
| Data | Gostou / pediu | Rejeitou |
|---|---|---|
| 11-30 (ST) | zoom infinito, DOF, ref do Ico em túnel; cada banda move uma coisa | busto da foto ("horrível"); monólito "muito regular" |
| 12-02 | padrão Ico, HUD em todos, 16:9 e 9:16; grade ciano só em holograma | busto projetado (abandonado) |
| 12-03 | empurrão do centro para fora; pedras soltas e independentes; riffs sincronizam bem | segmentos lisos; vir de fora para o centro; mola em grupo ("cordão/colar") |
| 12-05 | animação **dentro** da imagem (a foto não é papel de parede) | foto como fundo; elemento ocupando 1/3 do quadro |
| 12-06 | profundidade por IA; elemento mais delicado, alternando anel e rochas; caverna/Mambo (dolly reto, paredes perto, sombra) | lente muito aberta; portal "pesando"; "parece tela de fundo" |
| 12-07 | curvas de atividade; luz por grupos como técnica; muitos templates; **cubo aceso com a capa nas faces, flutuando, partículas, chão, "Available on all platforms"** | C4: luz sem reconhecer a foto, imagem estática, Ico com capa; recomeçar do zero |

| 12-08 | um projeto com as saídas; DOF só da câmera; legendas por formato | desfoque por textura; sombra pequena; **foto que parece fundo trocado** |

Sem avaliação registrada: T3, E6 iter10, templates Cubo/Lattice do ST, qualidade cinemática do ANIM1.

## 4. Receita para o objetivo atual (foto + cubo com capa, 9:16)
**Base:** cena 3D do Blender com a Foto3D (não o compositor 2.5D do C4). Nova pasta sugerida: `VB/lab_c5_cubo_foto/`.

| Passo | Reusar | Falta escrever |
|---|---|---|
| 1 Cenário | `09` (`ia_disparity`, `afina`, `fundo`, `fundo_cor`) + `07.add_foto3d` frente e fundo; `F01.save_gray` para os EXR (tudo já encadeado em `c3_dentro.py`) | versão **sem depender do .blend do T1** |
| 2 Câmera | dolly reto entrando (referência Mambo) + seguidor 30%/90% do `c3_dentro`; `pose_matrix` e limites do C1; lente ≈ 32 mm | keyframes dos planos em 9:16 |
| 3 Cubo | receita de `02_cube_hero.py`: aresta metálica (WIREFRAME), fio emissivo, luz pontual, giro | **cubo único** com UV da capa por face (recorte quadrado de `02_simbolo.py`); capa legível e grande; arestas sem cortar a arte; flutuação |
| 4 Luz do cubo | `c4_luz.vivida` (cor da capa); material da foto do 07 (emissão + difuso + bump); light linking | luz por face; sombra/reflexo no chão |
| 5 Reconhecimento da foto | `Cena` do C4 (normais, `piso`, `lampadas`), `fuga_auto`, `05.sky_mask`/`vanishing_point` | **o principal que não existe:** fontes de luz reais (componentes claros -> posição 3D e cor), paredes/teto por normal, paleta, tipo de cena (túnel/interior/aberto) -> plano JSON -> luzes Blender por grupo; imagem de depuração do que foi identificado |
| 6 Partículas | `build_particles` (ST) em órbita do cubo; poeira rala | portar para 5.2 e ligar aos canais |
| 7 Texto | `text`/`with_ghost` de `hud.py` | layout 9:16; "AVAILABLE ON ALL PLATFORMS" como parâmetro |
| 8 Áudio | `run_export.py` + `t1_signals.Signals` (grade no cubo; curvas nas zonas; apagão/drop de `c4_video.canais`) | mapa canal -> grupo de luz do plano |
| 9 Saída | `render_video_audio.py` em 1080×1920 | quadros primeiro; medir tempo por quadro |

Em aberto (perguntar, não inventar): as imagens de exemplo do cubo enviadas pelo usuário **não foram localizadas** no projeto (salvar em `reference/`); o áudio do single "Too Sweet" não apareceu em `reference/Audio Reference` (raiz e `Musicas`); testar com Sweet não é o mesmo que a faixa dele. Modelos novos de reconhecimento só com autorização e dupla confirmação.

## 5. Lacunas da documentação e o que mudar
| Lacuna (conferida) | Efeito | Recomendação |
|---|---|---|
| `TEMPLATES_CATALOGO.md` não tem C1/C2/C3 (foto 3D), T2, nem Artifact/Busto/Shatter do ST | agente conclui que não há cenário 3D com movimento e faz outro | adicionar as linhas, com "avaliação do usuário" |
| Doc "C1" guarda também C2 e C3 | nome esconde o conteúdo | citar pelo mapa (seção 2.2) |
| Feedback visual espalhado em progress, escutas, handoffs e docs do ST | repete o que foi rejeitado | manter a seção 3 deste arquivo como fonte única |
| Onboarding lê só o último handoff, que é reescrito | o que já existia some | incluir `MAPA_DE_REUSO.md` no onboarding do `CLAUDE.md` e no `MASTER_BRIEF §5` (o usuário decide a mudança) |
| MASTER_BRIEF §3: Ico "com anel" é o padrão | contradiz 12-07 (sem anel; capa vai no cubo) | registrar a exceção |
| Contratos de áudio (`audio_env.json` x v0.2) não ligados em `PARAMETROS_ANIMACAO.md` | templates do ST "não reagem" | documentar a ponte via `AUDIO_BANDS` |
| Briefs de agente não citam o que reaproveitar | cada frente começa do zero | todo brief lista as linhas deste mapa e o que **não pode regredir** |

**T3 com 3 câmeras (12-08, E):** `VB/lab_t3_galeria/t3_cameras.py` + `t3_audio_video.py cameras=1`: closes alto/baixo
girando em volta da peça numa cena 3D real (sem limite de foto); reusa os cortes de `c5_cameras.plano_de_cortes`.
`VB/lab_t3_galeria/t3_legendas.py` (`legendas=1`): HUD do C5 num suporte que segue a câmera ativa, reutilizável em
qualquer cena 3D.

**T4 cubos (12-08, E):** `VB/lab_t4_cubos/build_t4.py`: peça em 3 camadas (blocos metálicos, vidro, gaiolas de fio),
explosão + turbilhão de riscos no drop, poses picotadas, um ângulo por batida; glitch em `render_reel.py glitch=<json>`.

**T4b cubo de vidro (12-08, E):** `VB/lab_t4_cubos/build_t4b.py`: um herói de vidro com luz interna, satélites em órbita,
abre em 8 no drop; uma banda por coisa. É o modelo de "um herói legível"; o T4 (muitas camadas) foi reprovado.

**T4c artefato (12-08, E):** `VB/lab_t4_cubos/build_t4c.py`: `divide()` enche um cubo com cubos 3/2/1 e `artefato()`
monta a peça (herói e satélites); material `pedra()` quase opaco; abre pelo centro com uma banda por grupo de peças.
No T4c: `chanfra_cubao()` (chanfro só na silhueta do cubo grande) e fragmentos por grupo com rumo e giro próprios.

**TPL20 fábrica de templates (12-10, E):** `VB/lab_tpl20/` — `tpl_params.py` (catálogo 20, paletas, canais incl. `onda`), `tpl_core.py`
(piso molhado, metal escovado, água, neblina reativa, LED sequencial, luz por driver), `build_tpl.py` (um template/estado),
`tpl_animar.py` (anima com a análise de qualquer áudio de `lab/export`; câmera de cinema), `fam_<familia>.py` (aneis feita; corredor,
planeta, lua, esfera, helice, evolucao em execução). Detalhe e limites: `docs/sessions/2026-12-10_HANDOFF_sessao.md`.
**TPL20 cabos e texturas (12-10, E):** `VB/lab_tpl20/core_cabos.py` (cabos procedurais com catenária, abraçadeiras e conectores; 7 conjuntos; runtime `cabos()` usa ativo em
`assets/tpl20/cabos/` ou monta na hora), `core_texturas.py` (`pbr_de_pasta` triplanar sem UV, `rocha_lib`, `metal_sujo`, `concreto`; fontes e licenças em
`assets/third_party/tpl20/ORIGENS.md`). Projetos abríveis dos 20: `blender/abrir/tpl20/`. Lote headless: `rodar_lote.sh`.

**Motor para a plataforma Zentraw (12-11, E):** `VB/lab_tpl20/rodar_job.py` = ponto de entrada ÚNICO por contrato (`3dv.render_spec.v0.1` -> `result.json` `3dv.render_result.v0.1`, protocolo `ZPROGRESS/ZLOG/ZRESULT/ZERROR`, saídas 0/1/2/3/4/5):
`blender -b --factory-startup --python rodar_job.py -- spec=<ABS>/spec.json`. Reusa `tpl_params/tpl_core/fam_*` (templates), `job_anim.py` (cópia parametrizada da animação de `tpl_animar.py`; canais via `lab_t1_tunel/t1_signals.py`),
`scripts/audio/analisar_job.py` (envoltório de `run_export`/`analyser.export`) e o sequenciador do Blender para H.264+AAC (substitui `e6_sphere_ring/render_video_audio.py` no fluxo de jobs; mesmo método de trilha). Parâmetros em `job_params.py`.
`verifica_video.py` mede quadros, áudio e atraso A/V de qualquer MP4. Vitrine: `renders/iterations/vitrine_lua_agua_{9x16,16x9}.mp4` (+ `_folha.png`); exemplos em `lab_tpl20/exemplos_spec/`. Detalhe, medições e pendências: `docs/sessions/2026-12-11_HANDOFF_rodar_job.md`.
Não regride: o motor NÃO altera `tpl_*`/`core_*`. **Superado em 23/12:** cortes por família (`CAM['por_familia']`) não existem mais; a política é uma só, abaixo.
**Vitrine (12-11, prioridade do dono):** template `ico_tunel` do `rodar_job.py` = T1/ANIM1 via `lab_tpl20/job_t1.py` (módulos de `lab_t1_tunel`; Cycles ou EEVEE rascunho — ver handoff `2026-12-11_HANDOFF_motor_robustez.md`; 9:16 por `sensor_fit` horizontal). MP4: `renders/iterations/vitrine_ico_sweet_{9x16,16x9}.mp4` (15 s, 30 fps, com som; atraso A/V ≈ −4,5 ms). `lua_agua` segue como 2º template. Ver handoff `2026-12-11_HANDOFF_rodar_job.md` §9.

**Motor: robustez, EEVEE e catálogo (12-11, C):** `rodar_job.py` agora faz faststart + checagem H.264/yuv420p/AAC (`mp4_util.py`), grava `result.json` completo também nas falhas (`_falha()`), e tem `teste_job.py` (70 casos, códigos 1–5). `ico_tunel` aceita `motor:"EEVEE"` (rascunho 0,37 s/quadro a 540×960, 8 spp; `job_params.EEVEE_T1`). Miniaturas de catálogo dos 20 templates + `ico_tunel` em 9:16: `lab_tpl20/rodar_catalogo.sh` + `catalogo_folha.py`; folhas `renders/iterations/catalogo_9x16_{kick,drop}.png`, tempos em `catalogo_9x16_tempos.tsv`. Detalhe: `docs/sessions/2026-12-11_HANDOFF_motor_robustez.md`.

**Clipes 9:16 de 8 s e avaliação de movimento (12-11, C):** `lab_tpl20/rodar_clipes_bons.sh` (lote sequencial, espera a GPU), `analisa_movimento.py` (movimento por quadro e reatividade por papel, tira de quadros), `empilha_tiras.py`, `verifica_analise.py` (experimental, inconclusivo). Resultados e leitura (planeta_azul quase estático; Hey Ya com A/V ok): `docs/sessions/2026-12-11_HANDOFF_motor_clipes.md`.

**Faixa nova e análise rápida (12-11, C):** `scripts/audio/analisar_rapido.py` (mono, 2,5× mais rápida, mesmos eventos/seções), `rodar_job.py` com `ZENTRAW_ANALISE_RAPIDA`, `ZENTRAW_CACHE_ANALISE`, `ZENTRAW_AUTO_DROP_DUR_S`; `lab_tpl20/auditar_drop.py` (audita o drop por salto de energia). Medição em faixa completa de 4,5 min: `docs/sessions/2026-12-11_HANDOFF_faixa_nova.md`.

**Contrato 6c57a6d no motor (12-11, C):** `rodar_job.py` aceita `janela {auto_drop:true, dur_s}` e `analise: null`; com vários drops escolhe o de maior salto de energia (`escolher_drop`); `teste_job.py` com 104 casos. O que é produto vs lab: `docs/sessions/2026-12-11_HANDOFF_motor_produto_vs_lab.md`.

**TextFX nativo (12-11, C, experimento):** `lab_tpl20/texto_fx.py` + `exemplos_spec/texto_fx_midnight_city.json` — warp Arc por inverse mapping em shader (nós Math), chromatic e glitch no compositor, ligados ao kick/caixa; texto sobre o `ico_tunel`. Fidelidade e tempos: `docs/sessions/2026-12-11_HANDOFF_texto_fx.md`.

**Texto FX alinhado ao FX Lab (Arc, 2026-12-11):** `texto_fx.py` v2 usa a formula do `warp.mjs` (perfil pro), testada por fixture Node (`gerar_fixture_warp.mjs` + `exemplos_spec/warp_fixture_fxlab.json`, `modo=fidelidade`). Ver `docs/sessions/2026-12-11_HANDOFF_texto_fx_fxlab.md`.

**render_spec v0.2 no motor (2026-12-12):** `rodar_job.py` aceita `3dv.render_spec.v0.2` com `texto` (`texto_fx_lib.py`: receita FX Lab, warp arc/arch/shell por trechos, chromatic/glitch por kick/caixa, folga automatica de largura_rel) e `grade` (`grade_ocio.py`: LUT .cube ou paleta -> OCIO por job com cache sha1 e auto-reexecucao). Exemplo: `scripts/blender/lab_tpl20/exemplos_spec/texto_grade_v02.spec.json`. Nao recriar: reaproveitar. Handoff: `docs/sessions/2026-12-12_HANDOFF_render_spec_v02.md`.

**Efeitos do texto e render por faixa (2026-12-12, C):** `lab_tpl20/texto_fx_efeitos.py` = Líquido, Glow+Sombra, Scanlines, Pixelate, Grão, Raios (paridade FX Lab por `paridade_fx.py` + `gerar_referencia_fx.mjs`; demo `demo_fx.py`). Render por faixa: `ZENTRAW_FAIXA="ini:fim"` + `junta_faixas.py` (prova `prova_faixas.py`); ritmo `medir_ritmo.py`. Ver `docs/sessions/2026-12-12_HANDOFF_efeitos_grao_raios_pixelate_faixas.md`. Avaliação do dono: Líquido, Glow+Sombra e Scanlines aprovados; Pixelate, Grão e Raios aguardam.

**Render por faixa retomável (12-12, C, EXPERIMENT):** `ZENTRAW_FAIXA="ini:fim"` no `rodar_job.py` (uma parte por pasta, `faixa.json` com progresso), `lab_tpl20/junta_faixas.py -- pasta=<saida.pasta>` (mp4 + `result.json`), `faixas_lib.py`, `teste_faixas.py`. Detalhe: `docs/sessions/2026-12-12_HANDOFF_efeitos_grao_raios_pixelate_faixas.md` §9.

**Texto do FX Lab no vídeo, avaliação do dono (12-12):** Líquido, Glow+Sombra e Scanlines **aprovados**; **Pixelate e Raios REPROVADOS** (não oferecer em template, preset ou demo); Grão sem aprovação.

**Lyric video no motor (12-12, C, EXPERIMENT):** `textos[]` com janela por linha (`render_spec.v0.3` proposto em `docs/contratos_propostos/`), `lab_tpl20/linhas_lib.py`, exemplo `exemplos_spec/lyric_video_teste.json`, folha `renders/iterations/lyric_iter01_4linhas.png`. Sem avaliação do dono ainda.

**Vídeo longo, 2 a 5 min (12-12, C, EXPERIMENT, sem prova no Blender):** acima de 60 s o `rodar_job.py` renderiza em segmentos retomáveis (`lab_tpl20/longo_lib.py`) e junta MP4 sem reencodar em Python puro (`mp4_concat.py`); contrato `render_spec.v0.4` proposto. Testes sem GPU: `teste_longo.py`. Exemplo: `exemplos_spec/longo_teste.json`.
