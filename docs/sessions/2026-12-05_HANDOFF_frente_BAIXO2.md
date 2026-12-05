# Handoff frente BAIXO2 (2026-12-05) — baixo × kick: bench com verdade exata e correção do colapso — EXPERIMENT
Modo econômico (1 agente Opus, ~60 min, sem imagens). `onsets.py`, `tuned*.json` e `export.py` NÃO foram tocados. Saída padrão de `bass_activity` inalterada (bit a bit: `atual` reproduz 0,687/0,878 nas reais e 0,743 no VOZ2).

## O que foi feito
- **Bench novo** `scripts/audio/test_synth_bass_kick.py` (ao lado do VOZ2, que não mudou): 12 casos de 32 s (6 tipos × 2 variantes: 4×4 e sincopado, 88–136 BPM), em `lab/baixo2/` (fora do Git). Kicks SINTÉTICOS (verdade exata dos tempos), caixa/chimbal sintéticos, `Other` real (pan ±0,4) de enchimento, baixo ligado/desligado em blocos de 4–8 s. Tipos: `808_longo` (808 com glide 61→43 Hz, τ 0,5–0,8 s, choke, saturação + baixo real), `kick_cauda` (corpo curto + cauda tonal fixa 50–62 Hz), `sidechain` (kick curto + baixo real com ducking 85 %/120 ms — a verdade inclui o ducking), `staccato` (baixo SINTÉTICO de 0,12–0,2 s travado no kick), `sem_baixo` (808 longo, nada de baixo: mede falso), `808_sint` (808 + baixo sintético sustentado). Verdade/métricas = as do VOZ2 (RMS 30–250 Hz do baixo já mixado, presença = bloco E >10 % p95; corr log a 10 qps, AUC de presença) + `falso_med` (env médio onde não há baixo) e `conf_auc`.
  Uso: `blender -b --factory-startup --python scripts/audio/test_synth_bass_kick.py -- build|eval` (eval aceita `B2_VARS`, `B2_EVS`, `B2_TAG`). Resultados: `assets/audio/analysis/baixo2_eval.json` (1ª rodada, eventos tuned7) e `baixo2_eval_v2.json` (eventos tuned7 e "relax").
- **Correção** em `analyser/bass.py`: `bass_activity(..., kick_times=None, kick_sub=None)` + `kick_subtract()`. Com os dois parâmetros: molde do kick TRAVADO nos eventos, por bin (≤250 Hz) e por atraso (−pre..0,8 s; cada janela cortada no kick seguinte) = percentil baixo q da potência sobre todos os kicks (o que se repete em TODO kick — corpo, cauda tonal, 808 — entra no molde; o baixo, que muda de nota e liga/desliga, fica acima). Potência limpa = max(P − α·molde, 0,05·P) antes do HPSS. `conf` é multiplicada por (1 − fração da energia 30–250 Hz explicada pelo kick, 0,5 s). Sem coeficientes aprendidos.

## Achado lateral importante (para a frente KICK3)
**O tuned7 quase não detecta kick 808 longo**: 0/73 e 0/69 nos casos `sem_baixo`, 3/51 em `808_longo_0`, 5/64 em `808_sint_1`. Causa: o portão `rise_db` 12 dB (subida 40–120 Hz) — com choke, a cauda anterior e a saturação a subida do 808 fica em ~6–9 dB — e, em menor grau, o `dec_veto`. tuned7 sem `dec_veto`/`rise_db` ("relax"): 72/73, 45/51, 45/58 acertos (≤40 ms) com pouco falso; sem também `ns/grid/click` ("cru") o falso dobra. O tuned8 (logístico, entrou depois) tem `dec`/`rise` como atributos: NÃO medido aqui no 808 (próximo passo: `B2_EVS=t7,t8 B2_VARS=T8_abs_q25_a15 ... -- eval`).

## Números (corr 10 qps; novo/VOZ2 = verdade exata; reais = stem, métrica do B3)
| conjunto | atual | abs_q25 (ev tuned7) | R_abs_q25 (ev relax) | **R_abs_q25_a15** | R_abs_q40 |
|---|---|---|---|---|---|
| bench novo corr / AUC pres | 0,623 / 0,883 | 0,695 / 0,913 | 0,775 / 0,944 | **0,806 / 0,949** | 0,815 / 0,954 |
| bench novo falso_med / conf_auc | 0,434 / 0,644 | 0,375 / 0,646 | 0,213 / 0,882 | **0,179 / 0,880** | 0,173 / 0,886 |
| VOZ2 corr / AUC (caso 4) | 0,743 / 0,918 (0,088) | 0,787 / 0,945 (0,421) | 0,784 / 0,944 (0,397) | **0,807 / 0,960 (0,561)** | 0,800 / 0,954 (0,506) |
| 6 reais corr / AUC | 0,687 / 0,878 | 0,688 / 0,877 | 0,688 / 0,877 | **0,688 / 0,878** | 0,686 / 0,875 |

Por caso do bench novo (corr atual → R_abs_q25_a15): 808_longo 0,56→0,81 e 0,49→0,66; 808_sint 0,88→0,99 e 0,61→0,93; kick_cauda 0,57→0,95 e 0,64→0,68 (com eventos tuned7 0,80); sidechain 0,86→0,96 e 0,75→0,89; staccato 0,41→0,57 e 0,47→0,63; sem_baixo falso_med 0,92→0,05 e 0,98→0,12 (o env deixa de acender com o 808).
Por faixa real (corr atual → R_abs_q25_a15): Sweet 0,787→0,787; Candy 0,783→0,794; Freaky 1 0,566→0,555 (**−0,011**, no limite do ruído); Love Missile 0,657→0,657; Mambo 0,810→0,806; Private Idaho 0,517→0,529. AUC média 0,878→0,878. Custo: <0,5 s por faixa a mais (+ eventos de kick que a exportação já calcula).

## Negativos
- Eventos do tuned7 sozinhos: o 808 não é tratado (poucos eventos ⇒ `min_kicks` desliga ou molde ruim) e `808_longo_1`/`808_sint_0` PIORAM (0,49→0,34; 0,88→0,78) com eventos parciais.
- Detector próprio de subida no grave (STFT 2048 e STFT curta 512): só achou 2–14 % dos 808 (subida pequena) — removido do código.
- `mode='flat'` (preservar baixo pedal) ≈ `abs` em tudo (0,779 vs 0,775): sem ganho, mantido só como opção. `L_s` 1,2 s e `pre=8` sem ganho relevante. q=0,40 é melhor no sintético mas piora Freaky/Mambo (−0,02/−0,01).
- Staccato travado no kick segue o mais difícil (0,57–0,63): o baixo repetido no tempo do kick é em parte indistinguível do corpo do kick; aceitável para animação (exigência menor).

## Recomendação de integração (coordenador decide)
Na exportação, chamar `bass.bass_activity(x_lr, sr, FPS, fe=fe, kick_times=K, kick_sub=dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5))` com **K = eventos de kick SEM o portão de subida** (tuned7 sem `dec_veto`/`rise_db`, ou os candidatos brutos do detector em uso) — NÃO os eventos finais do tuned7, que perdem o 808. Ganho grande no sintético (+0,18 corr, falso −0,25, `bass_conf` passa a sinalizar "grave é kick": conf_auc 0,64→0,88) e neutro nas reais (+0,001; Freaky −0,011 no limite). Se não quiser a 2ª chamada do detector, alternativa conservadora: `R_abs_q25` (α=1,0; Freaky −0,006; sintético 0,775). Antes de integrar: medir com eventos do tuned8 (KICK3) e ouvir Freaky 1 (gabarito do stem é fraco ali).
