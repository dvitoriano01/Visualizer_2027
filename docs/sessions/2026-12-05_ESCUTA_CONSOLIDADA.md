# ESCUTA CONSOLIDADA (ESC2) — 2026-12-05 — ~15 min, pelo celular

Os stems de referência são quase saída do Demucs, então a verdade independente é a **sua escuta**. Todos os arquivos estão em `F:\Projetos_2\Visualizer_2027\lab\escuta2\` (WAV 44,1 kHz 16 bits, fora do Git). Gerados por `scripts/audio/test_listen_pack.py`; detalhes dos recortes em `lab/escuta2/info.json`.

## Parte 1 — Kick (itens 1 a 3): A ou B ou nenhuma
Cada item tem duas versões de 15 s do MESMO trecho da música real (mix a −12 dB). Só existe **um bip grave (150 Hz, centro) = kick**. Nada de snare nem hat.
- **A** = bips do GABARITO (derivado do stem Drums, ≈ Demucs).
- **B** = bips do DETECTOR (tuned6) na mix.

**Pergunta fechada:** qual versão tem o bip em cima de cada bumbo, sem bips sobrando e sem bumbo sem bip: **A, B ou nenhuma**? (Se as duas forem boas, responda "AB".)

| # | Arquivos | Trecho | Kicks no trecho (A / B) | O que ouvir |
|---|---|---|---|---|
| 1 | `01_sweet_kick_A.wav`, `01_sweet_kick_B.wav` | Sweet, 55–70 s | 72 / 61 | bip colado em cada bumbo? sobra ou falta? |
| 2 | `02_lovemissile_kick_A.wav`, `02_lovemissile_kick_B.wav` | Love Missile, 190–205 s | 87 / 92 | idem |
| 3 | `03_mambo_kick_A.wav`, `03_mambo_kick_B.wav` | Mambo, 15–30 s | 27 / 63 | B tem mais que o dobro de bips: são bumbos reais (percussão grave) ou sobra? |

## Parte 2 — Tempo 1 "inusitado" (itens 4 a 7)
Música a −12 dB + **um bip agudo (2,5 kHz) só no tempo 1 de cada compasso** (formato so1). Recortes de 20 s, centrados em um salto de fase que o detector marcou (cai em ~8 s do arquivo).

**Pergunta fechada:** o bip cai no UM? **sim / não / atrasado / adiantado** — e se pular, diga **"pula em X s"** (opcional).

| # | Arquivo | Recorte (do original) | O que ouvir |
|---|---|---|---|
| 4 | `04_heyya_tempo1.wav` | Hey Ya, 4,7–24,7 s | compassos de 2 tempos no meio da progressão: os bips devem "recomeçar" junto; salto detectado em ~8 s |
| 5 | `05_falco_tempo1.wav` | Rock Me Amadeus, 17,2–37,2 s | os saltos do detector (~8 s e ~19 s) são reais? |
| 6 | `06_turnlights_tempo1.wav` | Turn The Lights Off, 5,7–25,6 s | suspeito (7 saltos em 60 s); salto em ~8 s |
| 7 | `07_psycho_tempo1.wav` | Psycho Killer, 38,7–58,7 s | baixo marcante; salto em ~8 s |

## Modelo de resposta (copie, edite e envie em UMA linha)
```
1A 2B 3nenhuma 4sim 5adiantado 6não 7sim
```
Regras: itens 1–3 = `A`, `B`, `AB` ou `nenhuma`; itens 4–7 = `sim`, `não`, `atrasado`, `adiantado` (acrescente `pula8s` etc. se quiser). Pode ignorar um item escrevendo `?`.

## Como o resultado será usado
- 1–3: decide se o gabarito (A) ou o detector (B) está errado. B ganha → o F1 real do kick é maior que o placar; A ganha → o detector precisa melhorar; nenhuma → o kick dessas faixas vira "sem verdade confiável".
- 4–7: vão para `assets/audio/analysis/escuta_usuario.json` e viram gabarito de tempo 1 (`gt_escuta_*`).
