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

## ORDEM DO USUÁRIO (2026-12-07 ~22:40Z) — VALE ATÉ CUMPRIDA
"Continue administrando o tempo e os estudos. Vá refinando com base em diferentes imagens, pois cada uma precisará de um
algoritmo e um nível diferente de complexidade. Salve tudo e atualize a documentação com detalhes ao chegar em 95%, commite e push."
-> Ao chegar em 95% do SEMANAL: documentar em detalhe, commitar e `git push origin main` (autorizado, uma vez). Se o
classificador de permissões bloquear: não contornar, avisar o usuário. Entregas vão para o celular (SendUserFile).

## Estado C5 (cubo na foto) para retomar
- Feedback do usuário: a foto distorcia (iter09, 16, 17). Causas e soluções em `notes/progress.md` (iter11–20).
- Atual: `c5_receita.py` (tipo de cena -> planos e movimento) + modo FIEL (foto nunca se desloca; zoom + panorâmica), `c5_planos.py`
  (caixa, exposição), medida `lab_estudo_foto/estudo_ondula.py`. Vídeo `c5_iter20_video_fiel.mp4`; folha `c5_iter20_fiel.png`.
- Próximo: nível por foto com porta de medição (paralaxe só onde a ondulação medida é ~0; senão fiel); testar em várias imagens.
- Estudo de níveis N0–N4 (`estudo_lote.sh` + `estudo_medir.py`) está PARADO, esperando o usuário aprovar o movimento.
- iter21: porta medida (paralaxe x fiel) em 14 fotos. Fila de refinamento em `2026-12-07_ESTUDO_FOTO_NIVEIS.md` § Refinamentos (começar pelo 1 e 2).
- iter23: cubo desvia do assunto e luz segue a paleta (`c5_assunto.py`); mosaico enviado ao celular. Detalhe no handoff C5.
  Próximo: porta contra deformação no túnel (`c3_dentro.py`); partículas em céu claro; vídeo do refino quando o usuário pedir.
- Túnel (`c3_dentro.py`) com a porta: `c3_iter24_dentro_porta_beco.png` (retas retas; enviado ao celular). Estudo N0–N4
  rodando em segundo plano (`estudo_lote.sh`, log `lab/estudo/lote.log`; retomável). Ao terminar: `estudo_medir.py`,
  preencher resultados em `2026-12-07_ESTUDO_FOTO_NIVEIS.md`. Para parar o lote: ver ISSUE-2026-12-07-03.

### Fechamento da janela (~23:05 UTC)
- Usuário: "Continue até 100% desta janela e depois retorne na próxima seguindo a lista e refinando os algoritmos do nosso
  visualizer". "95%" = janela de 5 h (convenção da memória `fechar-antes-de-95`): fechamento + push agora, depois seguir.
- Fila para a próxima janela, nesta ordem: (1) medir o estudo N0–N4 (`estudo_medir.py`) e preencher o documento do estudo;
  (2) partículas escuras em céu claro; (3) pegada real do cubo medida pela projeção em vez de estimada; (4) vídeo do
  refino na foto aprovada; (5) itens de `PENDENCIAS.md` que não dependem do usuário (áudio: kick 808, detector sobra).
- Depende do usuário: avaliar `c5_iter20_video_fiel.mp4`, mosaico iter23, túnel iter24, vídeo T3; recorte de objetos
  (modelo de segmentação) só com licença verificada e dupla autorização.

### Janela das 20h20 (local)
- Feito: estudo N0–N4 medido (`2026-12-07_ESTUDO_FOTO_NIVEIS.md`), vídeo `c5_iter27_video_beco.mp4`, menos corte da foto
  (iter28–29), túnel sem véu (c3 iter30). N3 é o nível recomendado.
- Próximo: (1) subject-avoidance no núcleo do túnel; (2) remedir N3/N4; (3) vídeo do túnel sem véu; (4) áudio: voz em
  material sem voz (VOZ-GATE; a curva é CANON, mudar só com medida), alternativas de BPM.
- Commits locais sem push: pedir o OK do usuário (o push das 23h05 UTC usou a autorização anterior).

### Noite (23h40 local) — estado para retomar
- Usuário: **nenhum render de vídeo até o .blend estar aprovado**. Aguardando avaliação de `blender/abrir/5_cine_9x16.blend`
  e `5_cine_16x9.blend` e a resposta: desfoque a cada 4 compassos (atual) ou em todo kick 1 (`LENTE a_cada`).
- Semanal 91%. Até a resposta, só itens pequenos e sem vídeo (o vídeo do túnel da fila fica suspenso pela regra acima).

### 2026-12-08 00h26 — ESTADO ATUAL (substitui o bloco da noite acima)
- Projeto vigente: `blender/abrir/6_projeto_9x16_e_16x9.blend` (cenas `9x16_Reels` e `16x9_YouTube`). Detalhes no
  handoff da frente C5, iter58–60. Aguardando a avaliação do usuário.
- Regras vigentes: sem render de vídeo e sem enviar imagens (só o link do .blend) até o ok; desfoque só por Depth of
  Field, ciclo no kick 1 (fundo, nítido, cubo+legendas, nítido); 9:16 e 16:9 no mesmo projeto.
- Semanal 92%: não abrir frente nova; só atender o retorno do usuário, de preferência em sessão nova (contexto 83%).
- Projeto vigente agora: `blender/abrir/7_projeto_9x16_e_16x9.blend` (ajustes de layout, 12-08).
- 12-08: usar `blender/abrir/8_projeto_9x16_e_16x9.blend` (100%; o 7 saiu em 25%). Pendente: legibilidade do rodapé no 16:9 sobre a poça de luz.
- 12-08 (depois): vigente é `blender/abrir/9_projeto_9x16_e_16x9.blend` (sombra proporcional, iter65). O usuário não salvou os ajustes manuais dele e vai refazê-los depois e pedir para incluir no script. Ver sombra fraca no 9:16 e título coberto pelo poste no 16:9.
