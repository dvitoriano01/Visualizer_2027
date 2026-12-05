# PLACAR GERAL DA DETECÇÃO L/R (mix) — 2026-12-05, depois das mudanças da manhã (QA1)

Status: **EXPERIMENTS** (nada aqui é CANON; base para o usuário decidir o que vira CANON). Nenhum código do analisador foi alterado. Escrito às ~10:20 UTC.
Fonte dos números: JSONs de `assets/audio/analysis/` (todos de 05/12 depois das 08:00 UTC, só lidos) + reexecução em `lab/qa1/` do que era mais antigo (meter, meter_fp, multi; cópias dos scripts com saída em `lab/qa1/qa1_music_*_eval.json`; logs `lab/qa1/*.log`).

## Ressalva geral sobre o gabarito (ler primeiro)
- Os stems de referência do usuário são **quase saída do Demucs** (corr 0,98–0,99 em Sweet/Candy/Freaky/Idaho; 0,92 Love Missile; 0,72 Mambo). Todo gabarito derivado deles (onsets de bateria por NMF no stem, envelopes, pan, atividade de voz/leads/baixo, fronteiras por "stems ativos") **herda os erros do separador e é aproximado**. Metas medidas contra ele podem estar infladas (ex.: teto Demucs medido contra Demucs).
- **Verdade independente** = (a) bench sintético (E-GMD, verdade exata) e (b) escutas do usuário. Onde só existe o gabarito-stem, a coluna de confiabilidade diz "média/baixa".
- Divisão de baixo risco usada pelo D1/D2: ajuste = Sweet, Candy, Love Missile; teste = Freaky 1, Mambo, Private Idaho (nada ajustado nas de teste).
- "Manhã cedo" = valores até ~08:00 UTC (linhas do PROGRESSO_FABLE_A e do ESTADO_AUTONOMO). Onde não existia medição, "—".

Legenda de status: **atingido** (meta do CLAUDE.md / estado autônomo cumprida), **perto** (dentro de ~0,1 da meta ou meta cumprida só parcialmente), **longe**.
Metas do CLAUDE.md ("bom para animar"): erro de tempo ≤ 33 ms; kick/snare/hat F1 ≥ 0,85; baixo, leads e vocal como curvas de atividade e notas, exigência menor. Metas "nível stems" do ESTADO_AUTONOMO: kick/snare/hat F1 ≥ 0,85, tempo 1 ≥ 0,95, baixo classe de altura ≥ 0,85, leads corr ≥ 0,7, voz AUC ≥ 0,85.

---

## 1. Bateria (onsets, F1 ±50 ms, mix L/R; detector tuned6 = `nmf_flux` + veto de decaimento + prior de grade)
Fonte: `drums_tuned6_eval.json`, `drums_batch_d2a_eval.json`, `drums_base_pipeline_eval.json`, `drums_tuned5_eval.json`, `drums_sep_tuned5_sep_eval.json`, handoffs D1/D2. Erro de tempo mediano 0–5 ms em todas as faixas (meta ≤ 33 ms: atingida).

### 1a. Kick
| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade do gabarito | Próximo passo |
|---|---|---|---|---|---|
| F1 mix, ajuste (Sweet/Candy/Love Missile) | 0,62 (tuned4) → **0,64** (tuned6) | ≥ 0,85 | **longe** | Média/baixa: gabarito = NMF no stem Drums (≈ Demucs). Sweet e Love Missile: nenhum atributo separa TP de FP (AUC ~0,6) → gabarito provavelmente ruim | Escuta do kick de Sweet/Love Missile (`lab/escuta/<faixa>_drums_gt.wav`) |
| F1 mix, teste (Freaky/Mambo/Idaho) | 0,63 → **0,72** (tuned5 0,60 antes do D2) | ≥ 0,85 | **perto/longe** | idem | Idem; investigar Freaky/Mambo (percussão grave? precisão 0,2–0,3) |
| Por faixa (F1) | Sweet 0,65; **Candy 0,97**; Love Missile 0,62; Freaky 0,42; Mambo 0,32; **Idaho 0,86** | ≥ 0,85 | 2 de 6 atingidas | Candy e Idaho: gabarito coerente (atributos separam) | Se gabarito errado nas demais, medir só bench + Candy/Idaho |
| Bench sintético (treino / teste) | 0,936 / 0,843 (tuned5) → **0,948 / 0,875** | ≥ 0,85 | **atingido** (verdade exata) | **Alta** (sintético) | Manter |
| Erro de tempo (mediano) | — → 0–5 ms | ≤ 33 ms | **atingido** | Média | — |

### 1b. Snare
| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| F1 mix, ajuste | 0,56 → **0,82** | ≥ 0,85 | **perto** | Média: detector e gabarito usam a MESMA decomposição NMF → erros correlacionados podem inflar | Escuta do pacote `drums_gt` (médio à esquerda = snare) |
| F1 mix, teste | 0,58 → **0,80** | ≥ 0,85 | **perto** | idem | Idem |
| Por faixa | Sweet 0,86; Candy 0,78; Love Missile 0,81; Freaky 0,86; Mambo 0,80; Idaho 0,78 | ≥ 0,85 | 2 de 6 atingidas, resto 0,78–0,81 | idem | Candy/Idaho: excesso de FP (precisão 0,66–0,68, recall 0,92–0,95) |
| Bench sintético (treino / teste) | — (0,846 / 0,796 já em tuned5) | ≥ 0,85 | **perto** (treino) / **perto** (teste 0,80) | **Alta** | Só se a escuta mostrar problema |

### 1c. Hat
| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| F1 mix, ajuste | 0,35 → **0,89** | ≥ 0,85 | **atingido** | Média (mesma ressalva do NMF) | Escuta do pacote |
| F1 mix, teste | 0,51 → **0,86** | ≥ 0,85 | **atingido** | idem | — |
| Por faixa | Sweet 0,85; **Candy 0,49**; Love Missile 0,93; Freaky 0,88; Mambo 0,86; Idaho 0,85 | ≥ 0,85 | 5 de 6 atingidas | Candy: precisão 0,36 (150 FP de 234) — hat fraco no gabarito ou FP reais | Escuta da Candy (hat) |
| Bench sintético (treino / teste) | — (0,875 / 0,988 em tuned5) | ≥ 0,85 | **atingido** | **Alta** | — |

Referência (teto com separador, NÃO é o produto): tuned5_sep no drums do Demucs: ajuste 0,78/0,92/0,97, teste 0,89/0,90/0,93 (kick/snare/hat) — medido contra gabarito de origem Demucs, **teto inflado**. Conclusão do D1/D2: DSP na mix chega a ~0,62–0,72 no kick; subir exige separação por modelo (decisão do usuário; licença dos pesos incerta).

---

## 2. Baixo
Fontes: `test_music_multi` (reexecutado em `lab/qa1/qa1_music_multi_eval.json`; reproduz o PROGRESSO), `bass_api_eval.json` (B3), `export_envelopes_eval.json` (`antes` → `estereo_v3`).

### 2a. Notas (classe de altura por batida)
| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| Classe de altura por batida (6 faixas, batidas com baixo) | 0,828 → **0,844** (reexecutado hoje: igual; sem preenchimento do Basic Pitch 0,784) | ≥ 0,85 (teto prático) | **atingido** (0,844 ≈ 0,85; teto prático declarado) | Média: gabarito = consenso pYIN/CQT/Basic Pitch no stem (os 3 concordam 0,89–0,94; stem ≈ Demucs). Rótulos de tom conferidos pelo usuário | Não refinar mais (regra "atingida a meta, parar") |
| Tonalidade exata | 3/6 → 4/6 → **5/6** (reexecutado: exata 5, paralela 1, errada 0) | — | **perto** (único erro: Candy, frígio lido como maior) | **Alta** (rótulos verificados pelo usuário, Beatport) | Modos diatônicos: NEGATIVO, não adotar |
| Afinação | — → erro médio 2,05 Hz (harmônico; 2,26 Hz sem) | — | **atingido** (informativo) | Média | — |
| Oitava do BPM | 16/24 → 5/6 reais, 6/6 nas alternativas | — | **perto** | Média | Mambo 74×148 fica nas alternativas |

### 2b. Envelope (`bass_env`, corr / AUC contra o stem Baixo, lag ±5 quadros)
| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| `bass_env` média 6 faixas (export) | 0,581 / 0,811 → **0,686 / 0,878** (B3 `bass_activity`; standalone `bass_api_eval` 0,687/0,878, 0,02× tempo real) | corr ≥ 0,7 | **perto** (0,69) | Média/baixa (stem ≈ Demucs). Piores: Idaho 0,52/0,74, Freaky 0,57/0,69 | Escutar Idaho/Freaky; B3 já limitou ideias (lag ≤ 1 quadro pela subida) |
| Com separador (referência) | 0,82 / 0,94 | — | — | Inflado (Demucs × Demucs) | Só se o separador do produto for autorizado |
| Lag | −4,−5,0,0,−3,0 → −5,−3,−2,0,−3,+4 (platô; pela subida ≤ 1 quadro em 5/6) | ≤ 1 quadro | **perto** | Média | — |

---

## 3. Leads (envelope e chroma)
Fontes: `export_envelopes_eval.json`, `vocal_final_eval.json` (V2), `bass`/`lead` handoffs.

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| `lead_env` (legado) corr / AUC | 0,447 / 0,698 → 0,447 / 0,698 (mantido na exportação) | corr ≥ 0,7 | **longe** | Média/baixa | Substituído pelo `lead_env2` |
| `lead_env2` (harmônico do side, **exportado**) | 0,447/0,698 → **0,652 / 0,847** (6 faixas) | corr ≥ 0,7 | **perto** | Média/baixa (stem "Other" ≈ Demucs). Fraco: Mambo? (legado 0,14); Love Missile (0,63 no V2) | Decidir se `lead_activity` entra |
| `lead_activity` V2 (leave-one-out, **não integrado**) | — → **0,784 / 0,914** média (Sweet 0,72/0,89, Candy 0,87/0,90, Freaky 0,86/0,96, Love Missile 0,63/0,82, Mambo 0,88/0,96, Idaho 0,75/0,97) | corr ≥ 0,7 | **atingido** (fora do export) | Média (ganho sobre `lead_env2` pequeno; viés da escolha de variantes) | Integrar no `analyse_v02` se o usuário quiser (ganho ~+0,13 corr) |
| Chroma dos leads (classe de altura por quadro) | — → acerto top-1 **0,577**, top-3 **0,861**, cosseno 0,84 (Candy 0,77; Sweet 0,47; Idaho 0,50) | sem meta numérica | **perto** (útil como cor/tonalidade, não como nota) | Baixa/média: chroma do stem Other (≈ Demucs). Chroma do side REFUTADO | Usar como harmonia solta, não notas exatas |

---

## 4. Voz
Fontes: `vocal_final_eval.json`, `export_envelopes_eval.json` (`estereo_v1/v2/v3`).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| `vocal_env` na exportação (corr / AUC) | 0,369 / 0,711 (estereo_v1) → 0,430 / 0,762 (v2, lag corrigido) → **0,508 / 0,826** (v3, V2 integrado) | AUC ≥ 0,85 | **perto** | Média/baixa (stem Vocals ≈ Demucs) | Investigar por que a exportação (0,51/0,83) fica abaixo da medição standalone |
| `vocal_activity` V2 standalone, leave-one-out (corr / AUC) | — → **0,74 / 0,873** (Sweet 0,77/0,94; Candy 0,78/0,86; Freaky 0,61/0,75; Love Missile 0,68/0,83; Mambo 0,70/0,90; Idaho 0,91/0,96) | AUC ≥ 0,85 | **atingido** (AUC); Freaky e Love Missile abaixo | Média; a diferença para a exportação (0,51/0,83) é um ponto aberto (coeficientes/normalização, ou subconjunto) | Conferir coerência export × standalone |
| Atividade ligado/desligado (acurácia) | — → 0,67–0,92 (mediana ~0,78) | exigência menor | **perto** | Média | — |
| Lag | +5 em todas → [5,−5,3,−5,0,−5] (v3), [2,0,1,−1,0,1] (v2) | ≤ 1 quadro | **perto/longe** (platô; lags instáveis) | Média | Medir por subida, como o B3 |

---

## 5. Acordes
Fonte: `music_chords_eval.json` (05/12, 08:08 UTC; lido, não reexecutado; teste de acordes `test_music_chords.py`).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| `chord_change` AUC / corr (média 6 faixas) | 0,78 / 0,52 → **0,78 / 0,52** (sem mudança desde o B/coordenador) | "chord 0,78" no estado; sem meta dura | **perto** | Média/baixa: gabarito = troca de acorde derivada do stem Other (≈ Demucs) | Escuta de acordes com o bip nas trocas |
| Por faixa (corr / AUC) | Sweet 0,55/0,78; Candy 0,37/0,75; Freaky 0,80/0,86; Love Missile 0,36/0,73; Mambo 0,62/0,76; Idaho 0,41/0,79 | — | Freaky melhor; Candy e Love Missile fracos | idem | Mover para agente de alto nível (análise musical, CLAUDE.md) |

---

## 6. Tempo 1 (downbeat)
Fontes: `music_regress_eval.json` (06:55, lido), `test_music_multi` (reexecutado: `db_F_local` 0,965, global 0,959), PROGRESSO (escutas).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| F ±70 ms, 4 faixas com gabarito de stems | 0,000 (base) → 0,748 → **0,965** (Sweet 1,00; Candy 0,87; Mambo 1,00; Idaho 0,99) | ≥ 0,95 | **atingido** | **Alta p/ Sweet e Blue Monday** (escuta "perfeitamente encaixados"); Candy corrigida pela escuta ("com certeza A"); Mambo/Idaho: gabarito stem (média) | Manter; regressão = `test_music_regress.py` |
| Escuta hip-hop (Yeah, Ja Rule, Shoop) | — → 2/3 (Ja Rule 0,81→1,00 com trava de paridade; Shoop 0,00) | — | **perto** | **Alta** (escuta do usuário) | Shoop (1×3 em hip-hop de sample) = LIMITE; precisa mais gabarito de escuta |
| Separar tempo 1 de tempo 3 (pistas) | — → 4/8 a 6/8 (nenhuma pista consistente) | — | **longe** (NEGATIVO) | Média | Padrão de bateria por 2 compassos; só com mais escuta |
| Erro de tempo da batida | ±70 ms F, erro mediano 0–5 ms nos onsets | ≤ 33 ms | **atingido** (onsets) | Média | — |

## 7. Compasso (3/4 × 4/4)
Fontes: `lab/qa1/qa1_music_meter_eval.json` e `qa1_music_meter_fp_eval.json` (reexecutados hoje, scripts originais copiados com saída redirecionada).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| Faixas editadas 4/4 e 3/4 (5 faixas × 2) | 5/5 → **5/5** (F do tempo 1 certo vs errado: 4/4 vale 0,87–1,00 contra 0,26–0,35 no meter errado; versões 3/4 0,58–0,99 contra 0,21–0,46) | manter | **atingido** | **Alta** (edição conhecida, verdade exata) | Candy 3/4 (0,58) é a mais fraca |
| Alarme falso (20 faixas reais em 4/4) | 0/20 → **0/20** (todas medidas como 4) | manter | **atingido** | Média (faixas reais sem gabarito de compasso manual, mas conhecidas 4/4) | Testar música realmente em 3/4 (valsa) e 6/8 |
| Compasso 3/4 em música real | — → não medido (só editadas) | — | **perto** | **Baixa** (sem faixa real em 3/4 anotada) | Pedir ao usuário 1 faixa real em 3/4 |

## 8. Seções (fronteiras e rótulos)
Fontes: `sections_sec1_r1..r4.json`, `music_sections_timbre_eval.json`, handoff SEC1 (leitura; 91ce733: `NOV_K = 2`).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| Fronteiras acertadas (±1 compasso, 4 faixas, 35 no total) | 15/35 → 17/35 → **22/35** (0,63 de recall; k=2 + contraste 0,25) | sem meta numérica no CLAUDE.md (SEC1 pediu > 25/35 sem FP: não atingida) | **perto/longe** | **Baixa/média:** gabarito = troca do conjunto de stems ativos persistente por 2 compassos (derivado de stems ≈ Demucs); só 4 faixas; Candy sem nenhuma | Validar numa faixa nova anotada por escuta |
| Precisão das estimadas | 0,43 → **0,42** (21/49; falsos 23 → 28) | — | **longe** | idem | Só limiares frouxos passam de 25/35 e custam 38 FP |
| Sweet: fronteiras principais / rótulo por compasso | 2/3, 0,90 → **3/3, 0,95** | — | **atingido** | Média/alta (Sweet conferida pelo usuário: fronteiras 8/16/24, drop no comp. 23) | — |
| Por faixa | Freaky 3/4; Love Missile 9/13; Mambo 1/2 (antes 2/2); Idaho 9/16 | — | Mambo piorou 1 fronteira | idem | Usar como sugestão, não como verdade |
| NEGATIVOS | autossimilaridade xadrez; canais por banda; bônus de frases; MFCC | — | — | — | Não repetir |

## 9. Panorama estéreo (L/R por instrumento)
Fontes: `stereo_eval.json` (L1, variante `coh` padrão), bloco `stereo` integrado no `export.py` (contrato atualizado). Não há métrica de estéreo em `export_envelopes_eval.json` (a chave `estereo_v3` mede os envelopes depois do bloco estéreo, não o pan).

| Métrica | Manhã cedo → agora | Meta | Status | Confiabilidade | Próximo passo |
|---|---|---|---|---|---|
| Pan médio estático, erro vs stem (kick/snare/hat/baixo/voz/lead) | "não existe" → **≤ 0,02** (kick 0,007; snare 0,019; hat 0,017; baixo 0,012; voz 0,011; lead 0,037) | panorama por canal no contrato | **atingido** | **Média/baixa:** stems estéreo (≈ Demucs, "Other" largura ~1,1–1,4); a maioria dos GT tem pan perto de 0 (pouco informativo); sem verdade independente; os que fogem (Idaho kick/baixo −0,11, Mambo lead +0,19, Love Missile voz +0,14) acertam o sinal | Teste sintético com pan conhecido e escuta de 1 faixa com instrumento claramente deslocado |
| Pan dinâmico (corr da curva 10 qps) | — → 0,5–0,7 (kick 0,51; snare 0,56; hat 0,74; baixo 0,51; voz 0,68; lead 0,68), MAE médio 0,056 | — | **perto** (útil como deslocamento lento/ping-pong de hat e lead; não para detalhe quadro a quadro) | Média/baixa | — |
| Largura (1 − coerência de fase) | — → superestima em canais quase mono (GT ~0, est 0,1–0,2) | — | **perto** | Média | — |
| Integrado no contrato/exportação | — → bloco `stereo` (pan médio + curvas 10 qps) em `export.py`, teste na Candy OK | contrato | **atingido** | — | Reexportar as 9 faixas (em andamento) |

## 10. Envelopes da exportação (resumo, `export_envelopes_eval.json`, chave `estereo_v3` presente)
Média das 6 faixas, corr / AUC contra o stem; "antes" = linha `antes` (B2 de manhã), "agora" = `estereo_v3`.
| Canal | Antes | Agora | Lag agora (quadros) | Status vs meta (corr ≥ 0,7 / AUC ≥ 0,85) |
|---|---|---|---|---|
| kick_env | 0,395 / 0,687 | **0,486 / 0,779** | 0,0,1,0,0,0 | **longe** (corr) / perto (AUC) |
| snare_env | 0,494 / 0,756 | **0,543 / 0,810** | 0,1,0,0,1,0 | longe / perto |
| hat_env | 0,635 / 0,867 | **0,644 / 0,881** | 0,1,0,0,1,0 | perto (corr) / **atingido** (AUC) |
| bass_env | 0,581 / 0,811 | **0,686 / 0,878** | −5…+4 (platô) | perto / **atingido** |
| lead_env2 | (0,447 / 0,698, lead_env) | **0,652 / 0,847** | 2,2,5,4,−1,1 | perto / perto |
| vocal_env | (0,369 / 0,711, estereo_v1) | **0,508 / 0,826** | 5,−5,3,−5,0,−5 | longe / perto |
Confiabilidade geral: **média/baixa** (todos contra stems ≈ Demucs). O lag de kick/snare/hat foi corrigido na exportação (de −3/−1/−1 para 0/0–1/0–1).

---

## O que depende de ESCUTA do usuário (curta)
1. Kick de **Sweet e Love Missile** (pacote `lab/escuta/<faixa>_drums_gt.wav`: grave centro = kick) e **Mambo/Freaky** (kick e percussão grave): decide se o gabarito está errado ou o detector.
2. Hat e snare da **Candy** (hat 0,49) e snare de Candy/Idaho (FP altos): conferir o pacote `drums_gt`.
3. **Shoop** (1×3 em hip-hop de sample) e mais faixas de hip-hop para o tempo 1.
4. As **8 faixas "inusitado"** (`docs/sessions/ESCUTA_PENDENTE.md`).
5. **Seções:** conferir fronteiras numa faixa nova anotada por você (Freaky/Love Missile/Idaho são só stems).
6. **Acordes** (bip nas trocas) e **voz/leads** (curva de atividade sobre o áudio).
7. **Decisão sem escuta:** separador do PRODUTO (licença: Demucs sem declaração; umxl NC; Spleeter MIT provável) e o que vira CANON.
8. Opcional: 1 faixa real em 3/4 para o compasso; 1 faixa com instrumento claramente deslocado no estéreo.

## Resumo (5 linhas)
1. **Atingido:** tempo 1 (0,965), compasso (5/5, 0/20 falso), hat (0,86–0,89), baixo por batida (0,844), pan médio estático (erro ≤ 0,02), erro de tempo ≤ 5 ms nos onsets; bench sintético de kick/hat OK.
2. **Perto:** snare (0,80–0,82 vs 0,85), `bass_env` 0,69, `lead_env2` 0,65 (`lead_activity` já 0,78, não integrado), voz AUC 0,83–0,87, acordes AUC 0,78, seções 22/35.
3. **Longe:** kick na mix real (0,64 ajuste / 0,72 teste; Candy e Idaho ≥ 0,85, Sweet/Love Missile/Mambo/Freaky não respondem); precisão de seções (0,42); tempo 1 × 3 no hip-hop de sample.
4. Quase todo gabarito vem de stems ≈ Demucs: metas de envelope/voz/leads/seções estão potencialmente infladas; a verdade independente é o bench sintético e a escuta.
5. Ponto aberto para investigar: `vocal_env` na exportação (0,51/0,83) fica abaixo da medição standalone leave-one-out (0,74/0,87).
