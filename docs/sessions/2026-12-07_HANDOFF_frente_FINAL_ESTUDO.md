# HANDOFF — Frente FINAL DO ESTUDO (2026-12-07)

Status: **EXPERIMENT** (só medição e protótipos fora do `analyser/`; nada integrado ao padrão/exportação sem escuta do usuário).
Escopo: brief "FINAL DO ESTUDO" da `FILA_DE_AGENTES.md`, 4 itens em ordem. Regras lidas: CLAUDE.md (META E LIMITE), SECURITY, handoff GT2,
PACKS_SELECAO, ESCUTAS_SEGUNDA (RESPOSTAS), ISSUE-2026-12-04-02 e ISSUE-2026-12-05-02 (gabarito só por construção/MIDI/escuta; nada ajustado
contra gabarito heurístico). Arquivos de áudio gerados só em `lab/` (fora do Git). Samples de terceiros nunca no Git.

## 1. Kicks trap/808 reais na régua (`scripts/audio/fe808_build.py`) — FEITO
**Régua:** 40 mixes (~53 s) no formato GT1: padrões programados do GT1 (`gen_trap`: 808 longo monofônico com notas + top kick em camada;
`gen_house`: 4x4) tocados com os one-shots LOCAIS (`Samples/808` bd1–11 = TR-808; `Trap and 808 Kicks`: 9 Trap 808, 26 Simple 808 Family,
7 Top Kick), sobre o acompanhamento real do GT1 (Sweet 129, Freaky 129, Mambo 148), bateria −12…+3 dB, sidechain/reverb/master do GT1.
Caixa/hat = kits sintéticos do GT1. Verdade = início físico (sample aparado em −40 dB do pico). **Divisão fixa por arquivo** (família
Hi/Lo junta), por classe ~60/20/20 por CRC32: treino 16 mixes, validação 8, teste 16 (lido uma vez). Wavs em `lab/fe808/` (361 MB, local).
Placar: `assets/audio/fe808/placar_fe808.json` (dev) e `_teste.json`; divisão por arquivo em `manifest_fe808.json`.

| F1 ±50 ms | dev (24 mixes, 2256 kicks) | teste (16) | por classe (teste) |
|---|---|---|---|
| **kick2** | **0,279** (P 0,85 / R 0,17) | **0,490** (P 0,94 / R 0,33) | top kick 0,83 · 808 longo 0,31 · bd TR-808 0,13 |
| **tuned4** | 0,454 (P 0,31 / R 0,87) | 0,541 (P 0,39 / R 0,88) | bd 0,77 · top kick 0,64 · 808 0,44 |

**Diagnóstico decisivo (`assets/audio/fe808/solo_kick2.json`):** cada sample SOZINHO em 4x4 a 128 BPM, sem acompanhamento. O kick2 tem
recall 0 em 6/11 bd TR-808 curtos (t90 < 70 ms), em 22/26 Simple 808 (subida lenta, ~1,6 s), em 2/9 Trap 808 e em 3/7 top kicks curtos.
Ou seja, **o kick2 é preso ao timbre dos kicks de EDM/GT1** (decaimento 0,15–1,3 s com ataque): não é mistura nem nível, é generalização
de timbre. O tuned4 acha (R 0,88) mas confunde o baixo (P 0,3–0,4), como no GT1/GT2.
**Leitura:** kick em trap/808 está LONGE da meta (0,85). Próximo passo (não feito, custo): KICK9 = atributos invariantes ao timbre
(subida de energia < 150 Hz normalizada pela própria cauda, sem exigir clique) treinados no fe808 **treino**, escolhidos na validação,
teste uma vez; ou combinar a revocação do tuned4 com a precisão do kick2 (veto por "nota de baixo contínua"). Nada foi ajustado aqui.

## 2. GT2 v1.1 — caixa/hat com nível casado ao Drum Mix do kit (`scripts/audio/gt2v11.py`) — FEITO
**Correção da régua:** para os 9 kits Vengeance (18 mixes A/B), o nível dos one-shots VEH programados (clap/caixa no 2/4 e hats) é casado
com o `Drum Mix 16Bars` do PRÓPRIO kit: alvo = pico 1–5 kHz no 2/4 (clap) e pico 6–16 kHz no contratempo (hat), ambos relativos ao pico
< 150 Hz no tempo (kick); mesma medida na nossa bateria (compassos 8–16), 2 passadas. Partes reais (Clap Loop, Snare, tops) intocadas.
Reusa `gt2_build.build_kit` (mesmos sorteios e divisão por kit). Ajuste aplicado: clap −3…+4 dB, hat −17…+15 dB (`manifest_v11.json`).
Mixes em `lab/gt2v11/` (local). Teste = 2ª leitura do teste do GT2, declarada, só para estas linhas.

| F1 ±50 ms | v1 dev / teste | **v1.1 dev / teste** |
|---|---|---|
| caixa backbeat snare2 c1 | 0,374 / 0,239 | **0,361 / 0,304** (P 0,29 / R 0,47 no dev) |
| caixa backbeat tuned4 | 0,344 / 0,278 | 0,306 / 0,238 |
| hat hat2 | 0,598 / 0,750 | **0,679 / 0,782** |
| hat tuned4 | 0,455 / 0,632 | 0,583 / 0,735 |
**Leitura:** com o nível casado ao produtor, o hat2 sobe e fica acima do tuned4 (meta 0,85 ainda não). A **caixa continua ruim
(0,30–0,36) nos dois detectores**: o problema não era (só) o nível da régua; é o detector em mix real de EDM (falsos positivos, P 0,29).
Nada ajustado. Placar: `assets/audio/gt2v11/placar_v11.json` (dev) e `placar_v11_teste.json`.

**Escuta E3 (nova, hat em destaque)** — `lab/gt2v11/escuta/`, compassos 4–12 (intro só kick + hats → entrada do groove com tops),
música −12 dB + bip 2,5 kHz em cada hat; teste cego A/B por kit (chave em `info.json`; só kits de dev):
`VDX1_134BPM_You_Me_Kit_D_hat_A/B.wav`, `VDX1_128BPM_Frontline_Ki_hat_A/B.wav`, `VDX1_138BPM_Awake_Kit_Fm_hat_A/B.wav`.
Pergunta: qual acompanha o chimbal? `A` / `B` / `C` (iguais). Obs.: no Awake B o hat2 não deu NENHUM bip (127 hats na verdade) — um dos
arquivos sai sem bip; isso já é a resposta "falta" para o hat2 em hats de semicolcheia a −6 dB.

## 3. Fase da batida ancorada no kick + BPM x4/3 (`scripts/audio/fase_kick.py`) — FASE FEITA; x4/3 NÃO resolvido
**Fase (regra geral, `local_shift`):** posição fracionária de cada kick do kick2 dentro da batida da exportação → média circular LOCAL
(±8 batidas). Se a concentração R ≥ 0,6, há ≥ 0,5 kick/batida e o desvio é ≥ 0,25 batida, a batida é deslocada; batida sem kick herda o
deslocamento mais próximo (≤ 16 batidas); depois funde/preenche a grade. O tempo 1 é recalculado com `analyser.structure.analyse_structure`
(só importado) sobre a grade nova. A versão GLOBAL (um deslocamento para a música toda) falhou em 5/8 casos: a grade da exportação
**salta meia batida no meio da música** (R global ~0,33 = metade em fase, metade fora); por isso a regra é local.
Trap/breakbeat (kick sincopado) → R baixo → nada muda.

| GT2 (verdade exata) | dev 36 antes → depois | teste 14 antes → depois (lido 1 vez) |
|---|---|---|
| batida em fase / contratempo / outra | 25 / 8 / 3 → **34 / 0 / 2** | 12 / 1 / 1 → **14 / 0 / 0** |
| tempo 1 (F ±50 ms) | 0,473 → **0,599** | 0,479 → **0,549** |
Arquivos: `assets/audio/fase/fase_gt2.json` e `_teste.json` (por mix: desvio, R, nº de batidas deslocadas). O tempo 1 ainda erra ~40%
mesmo com a batida em fase (a escolha do "UM" no `structure` é o próximo gargalo; não mexido).

**BPM x4/3 (regra (b), `kick_bpm_comb`):** concentração dos kicks na grade de cada razão {1, 3/4, 4/3, 2/3, 3/2} (±1% fino); troca se a
melhor razão ≠ 1 supera R(1) em 0,2 e R ≥ 0,5. Nas 8 Complete Mix Vengeance: R(1) 0,84–1,0 contra < 0,11 nas outras → nada muda (certo).
**Os 3 erros x4/3 (Ibiza, Revolution, 03) NÃO foram corrigidos:** são FULL MIX Vandalism em que o **kick2 acha 0–6 kicks** (deveria achar
~90). A reserva com os kicks do tuned4 foi testada e DESLIGADA (R 0,06–0,4, ruidoso; trocou Drive Me Mad 128 → 96, erro).
Achado novo: o kick2 também falha nas FULL MIX não masterizadas dos Vandalism (nível não importa: −6 dB dá o mesmo; nas versões "demo"
masterizadas acha parte). Junto com o item 1, **o kick2 é frágil fora do timbre/mixagem em que foi treinado**. Proposta (não testada):
regra de subdivisão no `tempo.est_bpm` (a batida certa tem autocorrelação forte em T/2 e T/4; a 4/3 não), sem depender do kick.
Arquivo: `assets/audio/fase/bpm_kick_produtor.json`.

## 4. Build-up por densidade + crescendo e instante do drop (`scripts/audio/buildup_drop.py`) — FEITO (EXPERIMENT)
**Regras gerais (nenhum valor por faixa):**
1. **Impacto** = batida em que o grave (30–150 Hz) volta de forma SUSTENTADA: média de 2 batidas depois / 2 antes ≥ 6 dB (máximo local).
2. **Build-up** antes do impacto (molde dos rolls MIDI): eventos de caixa do snare2 por bloco de 4 batidas (2–8 blocos) crescem — último
   ≥ 1,6× o primeiro e ≥ 4, correlação com o tempo ≥ 0,6 — e a energia 1–5 kHz sobe ≥ 2 dB. Impacto com build-up = `drop`; sem = `entrada`.
3. **Instante (`snap`)**: cada fronteira de seção da análise de estrutura vai para a batida de maior salto grave a ±8 batidas (≥ 2 dB e
   ≥ 1,5 dB acima do salto na fronteira original), refinada no pico de fluxo grave a ±60 ms. **Só fronteiras de ENTRADA** (grave das 8
   batidas seguintes > das 8 anteriores) se movem — a 1ª versão, sem essa trava, tirou do lugar 13 fronteiras certas de breakdown no dev.
Batidas = exportação com a fase do item 3 (`fase_kick.local_shift`).

| GT2 (verdade exata) | dev 36 | teste 14 (lido 1 vez) |
|---|---|---|
| drop achado (±½ batida) / falsos `drop` | **12** / 11 (snare2 antigo: 13 / 62) | **9** / 11 (antigo 5 / 38) |
| início do build-up nos acertos | mediana 0 compasso, 12/12 a ±1 | 0, 8/8 a ±1 |
| erro do instante do drop (acertos) | mediana 13 ms, máx 41 ms | 13 ms, máx 31 ms |
| fronteira da exportação mais próxima do drop ≤ 33 ms: antes → snap | 19 → **22** /36 | 10 → **13** /14 |
| fronteiras movidas pelo snap / certas antes → depois | 19 / 7 → 7 | 12 / 3 → 4 |
Recall do `drop` ainda baixo (o build-up do GT2 nem sempre tem crescendo de caixa detectável); o `snap` é a parte pronta para escuta.
Placar: `assets/audio/fase/buildup_drop_gt2.json` e `_teste.json`.

**Hey Ya (clarão do A1):** a fronteira usada pelo ANIM1 (overlay `lab/anim1/...tempo_overlay.json`) está em **41,52 s**; o `snap` a move para
**43,78 s** (salto grave +3,9 dB, o maior da janela; o usuário marcou 43,7 s = quadro 270 do vídeo; diferença +83 ms ≈ 2,5 quadros, dentro
da precisão de marcar à mão). As outras 3 fronteiras do trecho (65,7 / 73,2 / 83,8 s) ficaram onde estavam. Comando:
`blender -b --factory-startup --python scripts/audio/buildup_drop.py -- faixa "<mp3>" "<overlay.json>"`.
**Não integrado:** levar o `snap` para o `structure`/exportação (e o clarão do T1) depende da escuta/vídeo do usuário (A1 de novo).

## 5. Pendências desta frente (para PENDENCIAS/ESCUTAS — não editei esses arquivos)
1. **Escuta E3** (hat em destaque, §2) e **A1 de novo** com o clarão em 43,78 s (Hey Ya) — antes de integrar `snap`.
2. **KICK9** (kick2 preso ao timbre: trap/808 0,28–0,49; FULL MIX Vandalism vazio) — prioridade alta: a fase/BPM pelo kick dependem dele.
3. **BPM x4/3** sem solução: testar regra de subdivisão no `tempo.est_bpm` (T/2, T/4) nas 24 mixes do produtor + GT2 (sem regressão).
4. Caixa backbeat em EDM real 0,30–0,36 mesmo com régua corrigida → frente CAIXA com a régua v1.1.
5. Tempo 1 (downbeat) ainda 0,55–0,60 com a batida em fase → escolha do "UM" no `structure`.
6. Integrar `local_shift` (fase) na exportação: só após escuta (ex.: refazer E2c `_so1` com a grade nova).
