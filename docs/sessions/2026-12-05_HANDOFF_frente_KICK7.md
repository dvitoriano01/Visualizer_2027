# HANDOFF — Frente KICK7: kick na MIX com baixo real, treinado no GT1 (2026-12-05)

Status: **EXPERIMENT** (não está na exportação; `pipeline.py`/`onsets.py`/`tuned*.json` intocados). Regras lidas antes: ISSUE-2026-12-04-02 e
ISSUE-2026-12-05-02. Régua: **só o GT1** (gabarito independente, tempo exato por construção). Protocolo: treinar SÓ no treino (96 mixes + o
acompanhamento sozinho dos mesmos trechos como negativos explícitos), escolher SÓ na validação (24, Love Missile), reportar o TESTE (36, Freaky +
Mambo) UMA vez no fim. Nenhum parâmetro foi mexido olhando o teste nem a escuta.

## Método (`scripts/audio/analyser/kick2.py`, numpy puro; coeficientes em `assets/audio/bench/kick2.json`)
1. **Pool de candidatos** = máximos locais da subida do nível grave 30–160 Hz (STFT 23 ms, passo 2,9 ms; subida em 4 quadros ≥ 1 dB; vão 40 ms).
   Recall no treino ±50 ms **0,991** (kick 0,991 / kick_soft 0,985 / kick_808 0,992); ±33 ms 0,960; ~12,9 candidatos/s. Desvio mediano +3,5 ms
   (descontado como `offset_s`).
2. **Atributos de forma (50)** por candidato: subida por banda (grave, médio-grave, médio, transiente 1–5 kHz, agudo); nível relativo à
   mediana local (normaliza nível da bateria na mix); decaimento do grave em 60/120/250 ms; queda de altura (centroide 25–300 Hz em 3 janelas de
   46 ms: `dcen1`, `dcen2`); estabilidade espectral do grave antes × depois (`sim_pre`, baixo sustentado = alta) e corpo × cauda; picos
   harmônicos (`peaky`); frequência de pico antes/depois; estéreo L/R (lado/meio no grave e no transiente); força relativa aos candidatos em ±3 s;
   espectro da subida + nível relativo em 10 bandas log 60 Hz–14 kHz (v2).
3. **Estágio 1:** árvores de gradiente rasas (300 × profundidade 4, histograma de 32 faixas, numpy; inferência `gbdt_predict`).
4. **Estágio 2 (contexto rítmico):** período de batida T pela autocorrelação do trem de impulsos ponderado por p1; apoio periódico (maior p1 em
   t ± T, 2T, 4T), posto local em ±250 ms, vizinho mais forte em ±100 ms, densidade de p1 em ±3 s. Treinado com p1 FORA DA DOBRA (dobra = faixa
   de acompanhamento: Sweet / Candy / Idaho), para não aprender com p1 otimista.
5. Limiar + supressão de não-máximos (vão) escolhidos na validação; critério: maior F1 ±50 ms com ≤ 5 kicks/min no acompanhamento sozinho (se
   nenhum ponto atinge, maior F1). Rótulo `kick_808` por logística nos positivos do treino.

RESULTADOS: ver abaixo (preenchido ao fim).

## Resultados
**Validação (Love Missile, 24; só GMD + pop — não tem 808 nem trap):** estágio 1 F1 ±50 ms máx. **0,730** (P 0,80 / R 0,67) com limiar 0,80,
mas 22 kicks/min falsos no acompanhamento; ponto escolhido pelo critério declarado antes (≤ 5/min): **limiar 0,95, vão 0,06 s → F1 0,696
(P 0,94 / R 0,55), 4,2/min**. Estágio 2 (contexto rítmico) PIOROU na validação (máx. 0,68) → desligado (`modelo2 = null`; código fica).
v1 (35 atributos, sem espectro da subida): 0,688 (limiar 0,8, 33/min). Linha de base na validação não medida (só no teste).

**TESTE (36 arquivos, Freaky + Mambo; medido UMA vez, `assets/audio/gt1/kick7_teste.json`):**
| recorte | F1 ±50 ms (P / R) | linha de base tuned4 · tuned9 |
|---|---|---|
| **geral** | **0,544** (0,90 / 0,39); ±33 ms 0,540; erro mediano +0,2 ms | 0,380 (0,25/0,85) · 0,405 (0,63/0,30) |
| GMD | 0,590 (0,87 / 0,45) | 0,30 · 0,40 |
| house/techno | 0,656 (0,97 / 0,50) | 0,48 · 0,51 |
| pop | 0,627 (0,86 / 0,49) | 0,43 · 0,59 |
| trap | **0,251** (0,85 / 0,15) | 0,42 · 0,17 |
| nível +3 / 0 / −3 / −6 / −9 / −12 dB | 0,63 / 0,68 / 0,57 / 0,47 / 0,51 / **0,28** | — |
| recall kick / kick_808 / kick_soft | 0,48 / **0,15** (n 748) / 0,24 (n 71) | tuned4 0,85 / 0,83 / 0,82 |
| kicks falsos/min no ACOMPANHAMENTO sozinho | **7,6** (Freaky 15,2 · Mambo 0,0); meta ≤ 5 | tuned4 258–357 · tuned9 20–61 |

**Leitura (onde trava):**
1. **Precisão resolvida, recall não.** O classificador separa bem kick de baixo quando é confiante (P 0,90; acompanhamento 7,6/min contra
   258–357 do tuned4), mas a curva P×R na validação não passa de F1 0,73: em qualquer limiar com recall ≥ 0,7 o baixo volta (≥ 30/min).
   Os atributos de forma não bastam para os casos difíceis (kick baixo −6…−12 dB sob baixo sustentado: F1 0,28 a −12 dB).
2. **808 e trap:** a validação (Love Missile, 96 BPM) só tem GMD + pop, sem 808. O limiar 0,95 foi escolhido sem ver 808 → recall 808 0,15 no
   teste. Isso é falha do DESENHO da divisão para esta frente, não do treino (no treino há 399 808 e o pool tem recall 0,99 neles).
3. **Escuta (checagem real, sem ajuste):** `lab/escuta8/` — Sweet 35–50 s: 11 kicks (44/min; a faixa é 4x4 a 129 BPM → faltam kicks);
   Mambo 8–23 s: 2 kicks (os graves fracos sem ataque NÃO são detectados, coerente com kick_soft 0,24); Candy 7,5–22,5 s: 7 kicks (28/min).
   Bip só nos kicks detectados; o que sobra é falso, o que falta é perda.
4. Tempo: erro mediano +0,2 ms (±33 ms ≈ ±50 ms) — o problema é ACERTO, não atraso.

**Meta CANON (F1 ≥ 0,85 com ≤ 33 ms): NÃO atingida (0,54).** Melhor que tuned4/tuned9 em todos os gêneros exceto trap.

## Próximos passos propostos (não feitos)
1. **Divisão:** validação precisa de 808/trap/house (Love Missile só gera GMD+pop). Opção barata: validação cruzada POR FAIXA dentro do treino
   (Sweet/Candy/Idaho, como as dobras do estágio 2) para escolher limiar por família; ou renderizar mais validação com outro acompanhamento.
2. **Limiar por contexto em vez de global:** o limiar alto que protege do baixo mata 808/kick_soft; um limiar dependente de `p` do baixo
   (penalidade só quando o grave anterior é sustentado e a altura não cai) é a próxima hipótese.
3. **Mais acompanhamentos no treino** (só 3 faixas de baixo real no treino → o modelo aprende "o baixo dessas 3"). O GT1 aceita novas faixas
   com stems; packs reais (`--kit pack:`) também.
4. Estágio 2 rítmico: refazer com período por janela (tempo local) e apoio em ±1 compasso; hoje piorou.

## Arquivos
- `scripts/audio/analyser/kick2.py` — `detect_kick(x, sr, x_lr=None, params=None)` → `[{t, forca, p, rotulo}]` (`kick`/`kick_808`); também
  `features`, `context`, `gbdt_predict`, `nms`. Custo: ~2 s de atributos + 0,5 s de modelo por 50 s de áudio.
- `assets/audio/bench/kick2.json` — coeficientes (árvores do estágio 1, estágio 2 = null, logística 808, limiar 0,95, vão 0,06, offset 3,5 ms).
- `scripts/audio/kick7_feat.py` (cache de atributos: `lab/kick7/feat/`, mix + `acc_*`), `kick7_fit.py` (`pool` | `fit` | `teste`),
  `kick7_listen.py` (escuta8). Logs: `lab/kick7/*.log`; tabela da validação: `lab/kick7/val_report.json`; teste: `assets/audio/gt1/kick7_teste.json`.
- Escuta: `lab/escuta8/sweet_kick2.wav`, `mambo_kick2.wav`, `candy_kick2.wav` (+ `info.json` com os tempos).
- Nada de `onsets.py`, `pipeline.py`, `tuned*.json`, `export.py` e afins foi tocado; JSONs do GT1 só lidos.
