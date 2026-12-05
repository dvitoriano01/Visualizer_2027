# HANDOFF frente D2 — kick × baixo na mix (2026-12-05, EXPERIMENT)
Escopo: subir o KICK na mix (tuned5 `nmf_flux`, F1 ajuste 0,64 / teste 0,60) para ≥ 0,85 sem derrubar snare/hat. Base e negativos do D1: `2026-12-05_HANDOFF_frente_D1_bateria.md`.
Divisão (a mesma do D1): ajuste = Sweet, Candy_Shop, Love_Missile; teste = Freaky_1, Mambo, Private_Idaho. Juiz principal = bench SINTÉTICO (verdade exata; os stems de referência ≈ Demucs). Escolha só por ajuste real + bench treino; teste só reportado.

## Método (modo econômico)
- `onsets.py`: `nmf_front` (parte comum do caminho nmf_flux, sem mudança de resultado) + `kick_feats` (atributos por candidato: decaimento 30–110 Hz em +60…150 ms, clique ≥ 1 kHz vs mediana local, distância/duração da nota do baixo de `notes.transcribe_bass`, distância à meia-batida de `tempo.track`). API `detect_drums` inalterada.
- `test_drums_kickfeat.py`: extrai UMA vez os atributos de todos os candidatos (conjunto frouxo) → `lab/d2/kickfeat.json` (fora do Git).
- `test_drums_kickrule.py`: testa as famílias de regra sem áudio (veto pelo baixo, prior de grade, decaimento, escore combinado).

## Marcos
- M0 (atributos, `lab/d2/kickfeat.json`; ~1 min p/ 6 faixas + 24 bench): o conjunto frouxo de candidatos cobre o gabarito (Sweet 195/197, Love Missile 940/983) → o problema é PRECISÃO, não recall.
  AUC TP×FP entre os kicks que o tuned5 aceita (>0,5 = maior no TP; <0,5 = maior no FP):
  | grupo | ativação | decaimento 60–150 ms | clique ≥1 kHz | dist. nota baixo | dist. meia-batida |
  |---|---|---|---|---|---|
  | ajuste real | 0,65 | 0,30 | 0,64 | 0,55 | 0,35 |
  | teste real | 0,91 | 0,12 | 0,83 | 0,33 | 0,16 |
  | bench treino | 0,95 | **0,79 (invertido)** | 0,58 | 0,59 | 0,50 |
  | bench teste | 0,96 | 0,66 (invertido) | 0,93 | 0,65 | 0,26 |
  Por faixa: Candy e Idaho separam bem (ativação 1,0/0,97, decaimento 0,26/0,10); **Love Missile (740 FP) e Sweet não separam por nada** (ativação 0,61/0,70) → suspeita de gabarito (o D1 já marcava kick fora da grade nessas duas). No bench o kick sintético SUSTENTA (808/trap), por isso o decaimento só pode vetar candidatos FRACOS.
- M1 (regras sem áudio, `test_drums_kickrule.py`, `lab/d2/rule1/2.json`), F1 kick ajuste / teste / bench treino / bench teste (BASE aprox. 0,619/0,596/0,932/0,841):
  - Ideia 1, veto pelo baixo (início de nota do `notes.transcribe_bass` a ≤ 30–50 ms, nota ≥ 0,1–0,35 s, sem clique): **NEGATIVO**, nenhuma variante muda nada (o Basic Pitch marca nota grave também nos kicks verdadeiros: 58% dos TP e 71% dos FP têm nota a ≤ 60 ms).
  - Ideia 2, prior de grade (fora da meia-batida exige ativação ≥ 0,4): 0,620/0,636/0,938/0,868.
  - Ideia 3, decaimento (dec ≥ 0,35 E ativação < 0,5 → veto): 0,619/0,709/0,938/0,854.
  - 2+3: **0,619/0,715/0,942/0,873** (Candy 0,85→0,97; Idaho 0,70→0,85; Mambo 0,27→0,32; Sweet 0,64→0,63; Love Missile 0,60→0,60). Escore combinado linear: sem ganho além disso.
  - Implementado em `onsets.py` como opções do kick `dec_veto: [D, a]` e `grid_prior: [g, a]` (batidas de `tempo.track`); `tuned6.json` = tuned5 + `dec_veto [0,35, 0,5]` + `grid_prior [0,06, 0,4]`.
- M2 (medição real do detector completo; `drums_tuned6_eval.json`, `drums_batch_d2a_eval.json`, `test_drums_bench.py`), F1 kick/snare/hat BASE tuned5 → NOVO tuned6:
  | conjunto | tuned5 | tuned6 |
  |---|---|---|
  | mix ajuste | 0,638 / 0,817 / 0,885 | **0,641** / 0,817 / 0,885 |
  | mix teste | 0,600 / 0,796 / 0,856 | **0,719** / 0,796 / 0,856 |
  | bench treino (todos) | 0,936 / 0,846 / 0,875 | **0,948** / 0,846 / 0,875 |
  | bench teste (todos) | 0,843 / 0,796 / 0,988 | **0,875** / 0,796 / 0,988 |
  | bench teste (só acomp.) | — | 0,857 / 0,763 / 0,986 |
  Por faixa (kick): Sweet 0,66→0,65; Candy 0,85→**0,97**; Love Missile 0,62→0,62; Freaky 0,41→0,42; Mambo 0,27→0,32; Idaho 0,70→**0,86**. Erro mediano 0–5 ms. Snare/hat idênticos (só o kick muda).
  Isoladas no detector real: só decaimento 0,641/0,712; só grade 0,640/0,640 (a grade sozinha não ajuda na mix real; ajuda no bench). A queda do kick no bench teste (D1: 0,886→0,843) foi recuperada (0,875).
  **Meta 0,85 NÃO atingida na mix** (ajuste 0,64, teste 0,72). Candy e Idaho já passam de 0,85; Sweet/Love Missile não respondem a nenhum atributo; Freaky/Mambo têm precisão 0,2–0,3.

## NEGATIVOS (não repetir)
- Veto do kick por início de nota do baixo (`notes.transcribe_bass`, ±30/50 ms, nota ≥ 0,1/0,2/0,35 s, com ou sem exigir ausência de clique 2/3/5): ganho zero em todas as 24 variantes. O Basic Pitch "vê" nota grave no próprio kick.
- Decaimento como veto geral (sem condição de ativação fraca): derruba o bench (kick sintético sustenta: AUC invertida 0,79).
- Escore linear log(ativação) − grade − decaimento − baixo: não supera a regra 2+3.
- Prior de grade isolado na mix real: 0,640/0,640 (sem ganho).

## Próximos passos
1. **Escuta do usuário** do gabarito de kick de Sweet e Love Missile (`lab/escuta/<faixa>_drums_gt.wav`): nenhum atributo separa TP de FP nelas (AUC ~0,6), o que é típico de gabarito ruim (stems ≈ Demucs; D1 já marcava kick fora da grade). Se o gabarito estiver errado, a meta deve ser medida no bench + Candy/Idaho.
2. Freaky/Mambo: FP em percussão grave (Mambo: congas/surdo?) e precisão 0,2–0,3; investigar com escuta antes de mexer no detector.
3. Decidir com o coordenador se `tuned6` substitui `tuned5` na exportação (ganho no teste e no bench, neutro no ajuste, snare/hat iguais; custo extra: `tempo.track`, ~1 s por faixa).
4. Se o usuário quiser ≥ 0,85 em todas as faixas: separação por modelo no produto (autorização dupla + licença), conforme META E LIMITE.
