# CATÁLOGO DE TEMPLATES

Um template por seção: cena, parâmetros, status (CANON/PRODUCTION/EXPERIMENT), onde mora. Todos reconstruíveis por script. Padrão comum: forma "Ico" (gaiola metálica + camada emissiva fina + interior + núcleo + anel), HUD, saídas 16:9 e 9:16, texturas procedurais.

## Módulo comum — `tpl_common` (PRODUCTION)
- Onde: `C:\Projetos\SpaceAndTime\scripts\blender\tpl_common\` (`00_setup.py`: render 1920×1080, EEVEE Next, Khronos PBR Neutral, `AUDIO_BANDS`; `hud.py`: HUD genérico independente de template). Cadeia de execução compartilhada via `bust\_common.py`.

## Holograma (rosto em pontos) — EXPERIMENT
- Script: `scripts\blender\template_face\build_holo.py` → `blender\Holo_Face_03.blend`.
- Cena: rosto em pontos (foto 06B alternando com capa), grade ciano densa (SÓ hologramas), HUD.
- Pendências: capa do single no holograma ESTACIONADA (usuário: "deixar para depois"); legendas HUD reais (texto a fornecer).
- Busto projetado (`build_face.py`): ABANDONADO.

## Cubo (Rubik padrão Ico em túnel octogonal) — EXPERIMENT
- Script: `scripts\blender\template_cube\build_cube.py` → `blender\Cube_Ring_01.blend`.
- Pendências: texturização PBR procedural do túnel Ico; validar movimento (3 s, meia resolução).

## Lattice (esfera vazada + dunas alien) — EXPERIMENT
- Script: `scripts\blender\template_lattice\build_lattice.py` → `blender\Lattice_Dunes_01.blend`.
- Cena: esfera vazada (ref 08), cascas GN Voronoi animadas, dunas alien, sem túnel.
- Lições: ver `ISSUES_AND_SOLUTIONS.md` (Volume Scatter no EEVEE Next).
- Pendência: a legenda HUD cai sobre a esfera (reposicionar).

(Todos os caminhos de script/blend acima são relativos a `C:\Projetos\SpaceAndTime` enquanto o usuário não pedir a migração.)

## E6 — Núcleo esférico + anel segmentado + solo (nasceu no Visualizer_2027) — EXPERIMENT
- Script: `scripts/blender/e6_sphere_ring/build_e6.py` → `blender/E6_SphereRing_01.blend` (headless: `blender -b --factory-startup --python build_e6.py -- <saida.blend> [score|audio]`); render: `render_e6.py` (contact sheet) e `render_video.py` (MP4).
- Cena: esfera com aro emissivo (scale_punch, shake, light_pulse no grave/kick), anel de 28 segmentos instanciados (open no snare rumo à câmera, close no kick), solo rochoso e luz quente do núcleo; 9:16; paleta em `THEME`, parâmetros em `PARAMS` (também custom props em `E6_Params`).
- Sinais: `AUDIO_BANDS` com `kick`, `snare`, `bass_s` e `snare_d0..5` (atrasos para a onda); fonte `score` (128 BPM sintético) validada; fonte `audio` não validada.
- Pendências: sincronia ouvida com áudio (trilha de clique ou música), ajuste fino do atraso da onda, variantes de segmento (placas, cubos, cristais, glifos) e de tema.

## T1 — Túnel rúnico fraturado (frente S, 2026-12-05) — EXPERIMENT
- Scripts: `scripts/blender/lab_t1_tunel/` — `build_t1.py -- <saida.blend> <musica> [t0|auto] [n_quadros]` reconstrói do zero (01 túnel, 02 terreno, 03 núcleo, 04 fraturas, 05 runas, 06 luzes/câmera, 07 reações, 08 render/pós); `render_t1.py` (folha de quadros), `render_t1_video.py` (MP4 + áudio), `mp4_quadros.py` (quadros de um MP4 via VSE), `t1_eventos.py` (quadros dos eventos). Parâmetros/paleta/músicas em `t1_params.py`; sinais em `t1_signals.py` (prefere `.full.v02.json`, sintetiza envelopes por eventos se faltar curva).
- Cena: 21 anéis (octógono A / hexágono B, 2 peças-base, LED interno), terreno procedural com onda GN, núcleo emissivo (luz principal), portal octogonal fraturado por bmesh (48 peças), 28 runas de parede + halo de 12 sigilos (glifos gerados por semente), névoa volumétrica, poeira GN; Cycles OptiX, DOF, motion blur, bloom/aberração/vinheta, Khronos PBR Neutral. ~2,5 s/quadro a 960×540, 20 amostras.
- Canais → verbos: kick = núcleo scale_punch + onda nos anéis + tremor; snare = portal disperse/reassemble; hat = runas em sequência; baixo = terreno ondula + luz grave + nota move/colore o núcleo; leads = halo por classe de altura; estrutura = empurrão no tempo 1, cortes (phrase_4 e a cada 2 compassos no drop), drop = explosão do portal + abertura dos anéis + clarão.
- Estado: quadros iter01–03 validados por render; vídeos com áudio ainda não renderizados (pausado por prioridade do usuário). Ver `docs/sessions/2026-12-05_HANDOFF_frente_S_T1.md`.

## C4 — Luz por zonas sobre foto + Ico central (2026-12-07) — EXPERIMENT
- Onde: `scripts/blender/lab_c4_luz_zonas/`. Entrada: qualquer foto (profundidade DA-V2) + análise de áudio v0.2; capa/logo/foto do usuário opcional.
- A cena não se mexe; reagem: laterais (kick), cor no meio (caixa), filetes (chimbal), névoa do fundo (baixo), linhas (drop), apagão antes do drop. Ico (Space & Time, sem anel) gira com os médios. Saída 9:16.

## T3 — Galeria 3D de luz por zonas (2026-12-07) — EXPERIMENT
- Onde: `scripts/blender/lab_t3_galeria/`. Nave de pórticos chanfrados, piso molhado, suporte central sem anel, grupos de luz ligados ao `AUDIO_BANDS`. 9:16 (16:9 por parâmetro). ~11 s por quadro (EEVEE). Falta animar com áudio.

## Backlog de templates/variantes
Simbiose (grade/moldura reagindo ao elemento central), variantes smiley/ícones no padrão Ico, saída 9:16 (mesma câmera, lente grande-angular/fisheye), novos templates a partir da Missão 01.

## Foto do usuário como cenário (EXPERIMENT; detalhes em `MAPA_DE_REUSO.md` §2.2)
| Sigla | O que é | Avaliação do usuário |
|---|---|---|
| C1/C2/C3 | foto em relevo 3D (profundidade IA), depois dentro do túnel T1 | "parece tela de fundo" (12-06) |
| C4 | luz por zonas + Ico sobre a foto | estático, Ico não sustenta capa (12-07) |
| C5 | cubo com a capa, luzes da foto, sombra, DOF, 9:16 + 16:9 | em refino; a foto ainda não pode parecer fundo (12-08) |

## 2026-12-08 (EXPERIMENT, aguardando avaliação)
- **C5/C6 em close:** 6 cenas de foto com 3 câmeras (`blender/abrir/13_` a `18_*_close.blend`), 9:16 e 16:9.
- **T3 galeria 3D** com a capa real e 3 câmeras (`19_galeria3d_close.blend`).
- **T4 Cubos na galeria** (`21_cubos_galeria.blend`): reprovado.
- **T4b Cubo de vidro** (`22_cubo_vidro.blend`): reprovado.
- **T4c Artefato alien** (`23_artefato.blend`, EXPERIMENT).
