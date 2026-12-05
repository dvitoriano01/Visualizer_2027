# HANDOFF frente VOZ2 (2026-12-05) — bench sintético com verdade conhecida para voz, baixo e leads
Status: **EXPERIMENTS**. Nenhum `analyser/*.py` alterado (só leitura da API do momento). Modo econômico (~25 min, 1 agente Sonnet).

## O que foi feito
- `scripts/audio/test_synth_mix.py`: monta 8 misturas estéreo de 64 s a 22,05 kHz (`lab/voz2/mix_NN.wav`, fora do Git) combinando stems de faixas DIFERENTES (5 casos: bateria de A, baixo de B, voz de C, other/leads de D; permutação com semente 2027) e 3 casos da MESMA faixa (Sweet, Candy Shop, Private Idaho: baixo + voz + bateria + other juntos). Cada stem tem ganho (bateria 0,8–1,0; baixo 0,8–1,2; voz 0,7–1,1; other 0,5–1,0) e pan (baixo/bateria 0; voz ±0,1; other ±0,4) conhecidos; baixo, voz e other ligam/desligam em blocos de 4–8 s com fade de 50 ms (bateria sempre ligada).
- Verdade (`lab/voz2/truth_NN.npz`, 100 qps): RMS do stem JÁ com ganho/pan/gate na banda do contrato (voz 300–3400, leads 300–4000, baixo 30–250; potência média L/R, janela 20 ms). Presença = bloco ligado E stem audível (> 10% do p95 do stem ligado), porque o stem real tem silêncios naturais dentro de blocos ligados (a 1ª rodada usava só o bloco e deu AUC enganosamente baixa: `lab/voz2/eval_run1_bloco_puro.json`).
- Avaliação (só leitura da API): `vocal.vocal_activity` (env/conf/active), `vocal.lead_activity` (env), `bass.bass_activity` (env/conf), a 10 e a 100 qps. Corr = mesma transformação log do avaliador base (`test_vocal.env`; o env do baixo, linear, passa pelo log). `auc_pres` = vs máscara de presença; `auc_limiar` = convenção antiga (> 0,15·p95). Resultado: `assets/audio/analysis/synth_mix_eval.json`. Tempo 0,31× tempo real (20 s por caso de 64 s).
- Reprodução: `blender -b --factory-startup --python scripts/audio/test_synth_mix.py -- 64 8`.

## Resultados (média dos 8 casos; cruzados / mesma faixa entre parênteses)
| Canal | corr 10 qps | corr 100 qps | AUC presença 10 qps | AUC presença 100 qps | acerto presença |
|---|---|---|---|---|---|
| voz (`vocal_activity.env`) | 0,75 (0,72 / 0,81) | 0,70 (0,66 / 0,76) | 0,90 (0,88 / 0,93) | 0,89 | `active` 0,80; `conf` AUC 0,89; env>0,25 0,69 |
| leads (`lead_activity.env`) | 0,83 (0,81 / 0,88) | 0,80 (0,77 / 0,83) | 0,93 (0,92 / 0,95) | 0,93 | env>0,25 0,80 |
| baixo (`bass_activity.env`) | 0,74 (0,69 / 0,83) | 0,70 (0,65 / 0,77) | 0,92 (0,89 / 0,96) | 0,90 | env>0,25 0,86; `conf` AUC 0,86 |

Por caso (corr/AUC 10 qps): voz 0,41/0,73 no caso 2 (Love Missile como voz, pior) a 0,96/0,99 no caso 7; baixo **0,09/0,52 no caso 4** (baixo do Private Idaho sob bateria Freaky 1 + voz Love Missile) mas 0,87–0,99 nos demais.

## Comparação com o placar contra stems (`PLACAR_DETECCAO`)
| Canal | Placar (stems, 10 qps) | Bench sintético (10 qps) |
|---|---|---|
| voz | 0,74/0,87 (teste deixa-uma-fora 0,70/0,86) | 0,75/0,90 |
| leads | 0,70/0,90 (`lead_activity` avulso 0,77/0,91) | 0,83/0,93 |
| baixo | 0,69/0,88 | 0,74/0,92 |
Os números são **coerentes** (voz e baixo quase iguais, leads um pouco melhores): o placar contra stems não estava inflado de forma relevante, mesmo sendo quase saída do Demucs. Explicação do ganho no sintético: (a) o gate a 0 dá contraste on/off maior do que a música real (stems reais nunca ficam mudos); (b) os stems são Demucs, então no sintético a "verdade" também vem sem vazamento de outros instrumentos (RMS do stem puro), mas a mix sintética tem arranjo menos denso do que as músicas originais (quatro stems de músicas diferentes não se mascaram como num arranjo composto); (c) 8 casos, variância alta (desvio de voz ~0,2).

## Pontos fracos
1. **Baixo**: falha total quando outra fonte grave/central domina (caso 4: 0,09). Hipótese a testar: a bateria Freaky 1 com kick longo/sub ocupando 30–250 Hz no centro (o HPSS de kernel longo 61 tomaria o kick sustentado como harmônico). `conf` ajuda (AUC 0,86).
2. **Voz**: com voz fraca e outra voz/lead no meio (caso 2, Love Missile) corr 0,41. Acerto de presença por `active` só 0,80 (limiar da logística); env>0,25 (limiar fixo) 0,69 — não use limiar fixo no env da voz; usar `conf`/`active`.
3. A 100 qps cai ~0,05 na corr em todos (resolução efetiva ~100 ms da voz; baixo/leads também suavizados): animar a 100 qps não traz informação nova.
4. Bench ainda é pequeno (8 casos, 6 fontes); verdade é Demucs-ish (stems); não cobre voz reverberada nem sub-bass sintético puro.

## Próximo passo sugerido
(1) Reproduzir o caso 4 isolando o que quebra o baixo (testar bateria sem kick: Drums de Freaky 1 vs outro) e, se confirmado, um critério de `conf` que sinalize "baixo não confiável" no contrato. (2) Ampliar a 24+ casos (semente variada) para ter intervalo de confiança. (3) Adicionar espelho do bench para kick (QUAL1) usando o mesmo gerador.
