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

## 2. GT2 v1.1 — caixa/hat com nível casado ao Drum Mix do kit (`scripts/audio/gt2v11.py`)
(em andamento)

## 3. Fase da batida ancorada no kick + BPM x4/3 (`scripts/audio/fase_kick.py`)
(pendente)

## 4. Build-up por densidade + crescendo e instante do drop
(pendente)
