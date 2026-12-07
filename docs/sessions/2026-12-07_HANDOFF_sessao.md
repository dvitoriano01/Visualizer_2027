# HANDOFF 2026-12-07 — LER PRIMEIRO NA RETOMADA
Junto com `docs/MAPA_DE_REUSO.md` (o que já existe; LER ANTES DE CRIAR), `PENDENCIAS.md` e `ESCUTAS_SEGUNDA.md`.

## Mandato (usuário, 2026-12-07 ~19:40Z)
"Administre a janela que temos até amanhã... consumir os 100% de forma inteligente, ~12 h." Gargalo = SEMANAL (81–82%; renova 2026-12-08 18:00Z). Fechar docs + commit antes de 95%. Cron de checagem :17 (sessão).

## FEEDBACK DO USUÁRIO SOBRE O C4 (~20:35Z) — manda na fila
1. A iluminação tem de nascer do RECONHECIMENTO da foto do usuário (hoje o C4 só usa geometria/brilho; posições das luzes são fixas na tela). Sem isso "não faz sentido".
2. A imagem ficou estática: PERDEMOS movimento e profundidade. Recuperar (o que já existe no C3 / ANIM1).
3. Usar a capa real: `reference/capas/GPR001_too_sweet.png` (local, fora do Git; origem SpaceAndTime/reference/desafio_audioreativo).
4. "Parar de inventar tudo do zero": estudar o que existe; melhorar a documentação para consistência entre agentes.
5. Ico não sustenta capa: capa como textura de um CUBO ACESO (imagens do usuário: cubo com a capa nas faces, flutuando, partículas, chão, texto "Available on all platforms").

## Fila (ordem)
1. Agente Sonnet escrevendo `docs/MAPA_DE_REUSO.md` (em andamento); incluir o mapa no onboarding.
2. Cubo aceso com a capa real, REUSANDO o cubo do Space & Time (`scripts/blender/template_cube/02_cube_hero.py`) e o movimento/profundidade existentes. Quadros antes de vídeo.
3. Análise da foto: superfícies, fontes de luz reais, cores e tipo de cena -> plano de iluminação; mostrar imagem do que foi identificado. Sem modelos novos sem autorização.
(Adiados: 16:9, temas, vídeo Hey Ya.)

## Estado
- PUSH feito pelo usuário (~20:30Z; 0 commits pendentes naquele momento).
- C4 (`scripts/blender/lab_c4_luz_zonas/`), T3 (`lab_t3_galeria/`) e final do estudo de áudio: EXPERIMENT; detalhes nos handoffs das frentes. Vídeo C4 `renders/iterations/c4_iter08_video_sweet_drop.mp4`.
- C4 rodar: `c4_ico.py -- <pasta> <poses> 0.50 0.40 0.23 [capa=img]`; `c4_luz.py -- <saida> ico=<pasta> [foto=img]`; `c4_video.py -- <mp4> <full.v02.json> <wav> <t0> <seg> ico=<pasta>`.

## Agentes lançados ~20:50Z (não duplicar)
- Opus: cubo com a capa + movimento/profundidade, `scripts/blender/lab_c5_cubo_capa/`, `2026-12-07_HANDOFF_frente_C5.md` (quadros e vídeo de 8 s).
- Sonnet: reconhecimento da foto e plano de luz, `lab_c4_luz_zonas/c4_analise.py`, `2026-12-07_HANDOFF_frente_ANALISE_FOTO.md`.
- Os dois terminaram. MAPA_DE_REUSO pronto e no onboarding (CLAUDE.md 4b).
- Áudio Too Sweet: `reference/Audio Reference/TOO SWEET [SAMPLE].mp3` (local). Análise em `lab/export/TOO_SWEET__SAMPLE.full.v02.json` (124 BPM; drop em 13,13 s). C5 passou a usá-la (trecho 7,9–15,9 s).
- Plano de luz já levado à cena do cubo (`c5_fontes.py`); vídeo `c5_iter09_video_luz_da_foto.mp4`. Próximo: avaliação do usuário; testar outras fotos.
- PRIORIDADE (usuário): 3D procedural; foto é parte pequena. 9 imagens novas em `assets/images` testadas (`c4_iter14`, 7/9 no tipo de cena). Em seguida: animar a T3 com a Too Sweet.
