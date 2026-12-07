# PENDÊNCIAS — lista única e viva (criada 2026-12-06 a pedido do usuário: "vá listando todas as pendências na documentação para não deixarmos nada pra trás")
Regra: todo item novo entra aqui no mesmo turno em que aparece; ao concluir, marcar [x] com data e onde ficou registrado (commit/doc). Fontes consolidadas: handoffs de 05–06/12, `FILA_DE_AGENTES.md`, `RECORRENTES.md`, `2026-12-05_ESCUTAS_PENDENTES.md`, `notes/progress.md`.
Status: [ ] aberto · [~] em andamento · [U] aguarda o USUÁRIO · [x] feito.

## 1. Audio Analyser (meta: CLAUDE.md § META E LIMITE)
- [x] **GT2 v1** (2026-12-06, commits 20a195c/d7657f6; `2026-12-06_HANDOFF_frente_GT2.md`): 50 mixagens com verdade por construção a partir de 25 kits; kick2 0,93/0,91 (meta atingida em EDM 4x4; tuned4 0,43); rufos snare2 0,73; BPM 50/50; tom 0,78–0,91; baixo notas F1 0,43; leads AUC 0,92; voz AUC 0,78 (dispara sem voz).
- [ ] **ALTA — fase da batida no contratempo** (8/36 mixagens; tempo 1 erra meia batida): ancorar a fase no kick do kick2 (GT2 como régua).
- [ ] **BPM ×4/3** (3 erros nas mixes do produtor; ×2/÷2 não apareceu em 126–140).
- [ ] **GT2 v1.1**: caixa backbeat e hat com nível casado ao Drum Mix do kit (régua v1 inválida para eles; com o clap do kit snare2 = 0,84).
- [ ] **Detector de build-up** por densidade/crescendo (molde dos rufos MIDI: ~9 → 24,5 notas/compasso, velocidade 88 → 117); hoje 13/36.
- [ ] **Voz**: a curva dispara sem voz (média 0,49 em kits sem voz) — corrigir piso/gate.
- [ ] **Tom em Vandalism** (só a tônica 11/22) e **kick dos kits Vandalism** (só 6/16 com verdade confiável).
- [ ] **GT1 v2** com timbres VEH (nomes não batem com `gt1_kits`; caminho no handoff GT2 §7.8).
- [x] **Escuta E2** (2026-12-07, `ESCUTAS_SEGUNDA.md` § RESPOSTAS): verdade de kick validada 3/3; verdade MIDI dos rufos preferida 3/3 sobre o snare2.
- [U] **Integrar o kick2 na exportação?** (verdade validada; 0,93/0,91 em EDM 4x4; no GT1 geral só 0,603).
- [x] **E2c confirmado** (2026-12-07): Palma na batida; 03 e VDX1 no contratempo (VDX1 medido no arquivo; o usuário o ouvira como OK). Entra na frente FASE.
- [ ] **Rufos snare2** (escuta 2026-12-07): segue o piano (You & Me), muitos falsos (Palma), perde poucos (03).
- [ ] **Kick (kick2)**: refazer/medir sobre o GT2 (GT1: 0,603; P 0,92 / R 0,45; falsos 3,7/min). Pulsos graves fracos de Mambo 8–23 s e 808. Congelado até GT2/escuta (ISSUE-2026-12-05-02).
- [ ] **Caixa (snare2)**: camada 1 backbeat (GT1 0,738) + camada 2 fills/ghosts/rolls (0,670); build-up negativo; não generaliza em Sweet/Mambo reais. Regra do usuário 4x4 (memória `snare-regra-4x4`). Depois do GT2.
- [ ] **Hat2**: 0,888 no GT1. Escuta10 inconclusiva (2026-12-07: referências ruins; talvez Sweet correta). Gerar nova escuta com chimbal em destaque (kits do GT2, junto do GT2 v1.1).
- [x] **Baixo/voz/leads — validade**: curva de atividade APROVADA = CANON (2026-12-07, V1; `GENERAL_GUIDE.md` §6).
- [ ] **Oitava do BPM** (×2/÷2: Hey Ya, B-52's, dnb, trap): saída com alternativas. RECORRENTE alta (frente C).
- [ ] **Seções em faixas longas**: poucas fronteiras; limiar adaptativo por janela; validar NOV_K=2 numa faixa nova anotada por escuta.
- [ ] **Frente A restos**: A4 validar `TIMBRE_W` em faixa longa nova anotada; A5 modos por perfil de acordes (baixa). Não refinar baixo (0,844) nem oitava (21/24).
- [U] **Formato compacto das curvas** (Blue Monday 6,1 MB em JSON): escolher formato (npz / curvas decimadas / binário).
- [ ] **Data engine → Blender (frente B)**: ligar `music.analyse_v02` + curvas ao `build_e6.py` no lugar do `sweet_disposition_kicksnare.json`; vídeo de 10 s.
- [ ] **Reexportação v13+**: após confirmar a exportação com T1F/T1G/T1H, apagar `lab/anim1/*.tempo_overlay.json`.
- [U] **Promoção a CANON** das medições aprovadas (usar o PLACAR).
- [ ] **Teto de medição (frente E)**: Demucs só como limite superior de P&D, só com autorização de pesos. Produto = DSP próprio (memória `produto-dsp-proprio`).

## 2. Cenário a partir da foto (C3) — CANON: Depth Anything V2 Small no produto
- [x] Lente ×0,8, foto centrada no fundo (iter11, 2026-12-06, commit 17fadda).
- [x] Anel de energia no lugar do portal octogonal; alternado com o portal de rochas a 70% (iter12–14).
- [x] Clarão do drop contido (joelho nas chaves de luz; iter14).
- [x] **Faixa escura (rochas)** e **anel grande no plano final**: corrigidos (iter15) e testados (iter16, `c3_iter16_*.png`, 2026-12-06).
- [x] **3 vídeos de validação** (2026-12-06 ~05:35Z, enviados; `c3_iter15_*.mp4`). Estrada saiu ANTES das correções iter15; corredor e caverna já com elas. Avaliação do usuário em `ESCUTAS_SEGUNDA.md` § C1. Obs.: Mambo usa o T1 antigo (reações anteriores ao ANIM1).
- [~] **"Parece tela de fundo"** (feedback 2026-12-06 sobre os vídeos iter15; só a Mambo convenceu): iter17 testa avanço da câmera DENTRO da foto (segue 30% do dolly) + luz do anel pulsando. Próximo: quadros → vídeo se evoluir.
- [ ] **iter17 ≈ iter15 para o usuário** (2026-12-07, C2): o avanço de 30% não é perceptível; o "parece tela de fundo" continua.
- [ ] **Fotos de teste sem bons parâmetros** (2026-12-07, C1): escolher fotos com linhas de perspectiva, objetos próximos nas laterais e ponto de fuga claro, para que profundidade e distorção apareçam.
- [ ] **Esticão à esquerda na caverna mehmet / manchas nos troncos** (RECORRENTE).
- [ ] **Placas soltas no neon de Tóquio** (foto pu).
- [x] ANIM1 gerado para Mambo e Candy (2026-12-06: `blender/lab_t1_anim1_mambo.blend`, `lab_t1_anim1_candy.blend`, locais; build_t1.py <m> auto). Teste: `c3_iter16_dentro_mambo_caverna_rochas.png`. Candy acende só 3 colcheias nas runas (gate high 0,30) — conferir na escuta do hat.
- [ ] Créditos de licença do Depth Anything V2 Small no produto (Apache-2.0) e reserva procedural documentados no SaaS.
- [ ] CUDA para o PyTorch (hoje CPU, ~5 s/foto): bloqueado por disco (F: ~19 GB livres); só com autorização.

## 3. Animação (T1 / ANIM1)
- [x] `section_flash`: manter 0,5 (2026-12-07, A1).
- [ ] **Clarão de seção no momento errado** (Hey Ya): entra aos 7 s do vídeo; o certo é o impacto do DROP aos 9 s (43,7 s da música, quadro 270). Corrigir no detector de drop/seção, sem valor fixo na cena.
- [ ] **Ideias para a nossa camada de mapeamento** (painel Audio Trigger, referência de técnica): attack/release, probabilidade + semente, banda e limiar por mapeamento, ouvir o que o detector ouve, deslocamento escalonado entre objetos, bake esparso.
- [U] **Audio Trigger**: a versão Lite não analisa áudio (só grade de BPM); o e-mail não chegou. Instalar qualquer versão exige autorização e dupla confirmação.
- [U] Qualidade cinemática do ANIM1 — conversar antes de mudar.
- [ ] Templates seguintes da fila (T2 monólitos já iniciado; T3 cristais/túnel de luz) depois da validação da cena com foto.

## 4. Gestão e repositório
- [x] **Push**: conferido em 2026-12-07, nenhum commit anterior à sessão por enviar. Pedir "PUSH" no fim do próximo bloco.
- [x] Heartbeat 1×/hora no Normal, a cada 30 min no Acelerado (2026-12-06; memória `economizar-contexto`).
- [ ] Handoff do dia 2026-12-06 ao encerrar a sessão (estado, decisões, pendências → apontar para este arquivo).
- [ ] Atualizar `FILA_DE_AGENTES.md` quando o GT2 entregar (próximos briefs: KICK/SNARE sobre GT2, oitava do BPM, seções).

## 5. Decisões em aberto (do usuário) — roteiro de escuta para segunda-feira: `ESCUTAS_SEGUNDA.md`
- [U] Formato das curvas (D1), qualidade cinemática (D3). (Escutas respondidas em 2026-12-07.)
- [U] Após os vídeos C3: aprovar a cena com foto para seguir (mais fotos/músicas, qualidade final de render).

## 6. Adicionadas em 2026-12-07
- [ ] **Kicks trap/808 locais nunca usados** (`reference/Audio Reference/Samples/808` e `Trap and 808 Kicks`, 74 wav): incluir na régua. Brief pronto em `FILA_DE_AGENTES.md` § FINAL DO ESTUDO.
- [U] **Reação por grupos de luz** (referência 2026-12-07; `TECNICAS_PROCEDURAIS.md`): testar primeiro sobre uma foto (zonas por profundidade + fontes de luz) ou modelar ambiente 3D próprio? Definir se o anel/elemento central continua nesse modo.
- [U] **Opus "final do estudo"**: perguntado em 2026-12-07, sem resposta; brief na fila.
- [~] **C4 luz por zonas + Ico central** (2026-12-07; `2026-12-07_HANDOFF_sessao.md`): quadros entregues; vídeo em render; aguarda avaliação.
- [ ] **Capa legível dentro do Ico** (hoje pequena e cortada pelas arestas).
- [x] **Opus "final do estudo"** lançado em 2026-12-07 (mandato das 12 h).
- [U] **T3 galeria 3D** (`t3_iter04_folha.png`): avaliar. Depois: nosso Ico no centro, animar com áudio, reduzir os 11 s por quadro (3 min de música ≈ 16 h), 16:9 com laterais vazias.

## 7. Final do estudo (Opus, 2026-12-07; `2026-12-07_HANDOFF_frente_FINAL_ESTUDO.md`; tudo EXPERIMENT, nada integrado)
- [ ] **Kick em 808/trap**: kick2 0,28/0,49 e tuned4 0,45/0,54; kick2 não ouve vários 808 curtos nem sozinhos (timbre). Frente KICK9.
- [ ] **Caixa em EDM real** continua ruim (snare2 0,36/0,30): o nível da régua não era a causa.
- [ ] **BPM x4/3** não resolvido (proposta: regra de subdivisão em `tempo.est_bpm`).
- [U] **Integrar fase ancorada no kick** (contratempo 8→0 dev, 1→0 teste) **e fronteira no impacto do drop** (Hey Ya 43,78 s) na exportação — após escuta/vídeo.
- [U] **E3 hat** (`ESCUTAS_SEGUNDA.md`). hat2 0,68/0,78 (meta 0,85).
- [ ] **A1 de novo**: renderizar o clarão do Hey Ya com a fronteira nova.
- [x] Kicks trap/808 na régua e GT2 v1.1 (2026-12-07).
