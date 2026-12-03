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

## Backlog de templates/variantes
Simbiose (grade/moldura reagindo ao elemento central), variantes smiley/ícones no padrão Ico, saída 9:16 (mesma câmera, lente grande-angular/fisheye), novos templates a partir da Missão 01.
