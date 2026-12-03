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

## Backlog de templates/variantes
Simbiose (grade/moldura reagindo ao elemento central), variantes smiley/ícones no padrão Ico, saída 9:16 (mesma câmera, lente grande-angular/fisheye), novos templates a partir da Missão 01.
