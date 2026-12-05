# HANDOFF frente KICK4 — kick de 808 longo (2026-12-05, EXPERIMENT; modo autônomo econômico)
Problema (BAIXO2): tuned7 e tuned8 não detectam 808 longo (F1 0,01–0,03). Entrega: `assets/audio/bench/tuned9.json` = tuned8 + modelo B em modo OU. tuned4..8, gabaritos, bass.py, export.py, run_export.py intactos; sem `lr2` o código reproduz o tuned8 bit a bit (conferido: t8 0,843/0,814 e bench 0,968/0,910 inalterados).

## Resultado (F1 kick, tol. 50 ms; detector real, confere com o offline)
| conjunto | tuned8 | tuned9 |
|---|---|---|
| mix ajuste (Sweet, Candy, Love Missile) | 0,843 | 0,837 (−0,006) |
| mix teste (Freaky, Mambo, Idaho) | 0,814 | 0,818 |
| bench bateria treino / teste (todos) | 0,968 / 0,910 | 0,969 / 0,919 |
| 808 treino (808_longo_0, 808_sint_0, sem_baixo_0) | 0,032 | 0,812 |
| **808 validação (os `_1`, nunca treinados)** | 0,011 | **0,542** |
| outros do bench BAIXO2 (kick_cauda, sidechain, staccato; só regressão) | 0,793 | 0,904 |
Por caso 808 (validação): 808_longo_1 0,00→0,49; 808_sint_1 0,03→0,58; sem_baixo_1 0,00→0,54. Por faixa real t8→t9: Sweet 0,879→0,863; Candy 0,948→0,956; Love Missile 0,818→0,814; Freaky 0,841→0,885; Mambo 0,736→0,710; Idaho 0,819→0,821.

## Como
- Extração dos atributos do KICK3 nos 12 casos de `lab/baixo2` (pool frouxo recall 97–100 % dos kicks 808; o problema é a escolha, não o pool): `test_drums_kick4_feat.py` → `lab/kick4/pool808.json` (fora do Git). Divisão: treino = `*_0` de 808_longo/808_sint/sem_baixo; validação = `*_1`; kick_cauda/sidechain/staccato = só regressão. Nada medido no que treinou.
- Modelo B (logístico, L2 3, 15 atributos: os do tuned8 + dec20, dec36, c0, risec, relc e dois novos, `jump`/`jump2` = salto de energia 30–160 Hz em 0..+40 ms sobre o nível a −20 ms) treinado em ajuste + 808 de treino. Regra OU: aceita candidato se pA ≥ 0,65 (tuned8) OU pB ≥ 0,7; escore p = pA onde A aceita, senão pB; mesma supressão [0,2 s; 1,1×]. Código: `onsets.kick_lr` opção `lr2` (padrão ausente). Gerado por `test_drums_kick4_mk.py`; avaliação do 808 com o detector real: `test_drums_kick4_808.py`; treino/varredura: `test_drums_kick4_or.py` (OU) e `test_drums_kick4_lr.py` (conjunto único), `test_drums_kick4_diag.py`.
- thB 0,7 escolhido pelo critério (ajuste ≥ −0,01, bench ≥ −0,01): thB 0,65 dá 808 val 0,549 mas ajuste −0,012 (reprova); thB 0,55 val 0,578 / ajuste −0,024.

## Negativos / achados
- **A hipótese "o 808 tem dcen forte" é falsa nesses sintéticos:** dcen do 808 ≈ 0,0–0,1 (glide 61→43 Hz com τ 0,5–0,8 s é lento demais para a janela 0..20 ms × 50..100 ms); os kicks 808 perdidos têm ativação NMF baixa (0,5, contra 1,0 dos achados) por cair sobre a cauda do anterior (choke), e clk ~1,0.
- Modelo ÚNICO (ajuste + 808 no mesmo logístico, mesmos pesos): 808 val 0,55–0,73 mas ajuste cai 0,03–0,06 (0,78–0,81) — o bom 808 e o bom baixo-vs-kick das mixes reais disputam os mesmos pesos; por isso o OU. Pesos maiores para o 808 (×3) pioram o ajuste/bench sem ganho de 808 val.
- Variante `h` (modelo único, peso 808 0,3): bench 0,981/0,947 (melhor bench), mas ajuste 0,80.
- Limite: 808 val 0,54 (recall ~0,45, precisão ~0,86). Meta de F1 0,85 NÃO atingida nos 808; falta detectar o kick que cai em cima da cauda (ideia: fluxo do sub com subtração da cauda exponencial prevista; ou o molde de kick travado do BAIXO2 em iteração). Só 3 casos de treino 808 e sintéticos: risco de sobreajuste a esse gerador; validar com 808 real (não temos gabarito).

## Recomendação
Usar tuned9 no lugar do tuned8 se o coordenador aceitar: custo no ajuste −0,006, teste/bench ≥ tuned8, 808 de 0,01 → 0,54. Para a integração BAIXO2, K = eventos do tuned9 deve alimentar `kick_sub` (re-medir `B2_EVS`). Escuta do usuário em faixa hip-hop/trap real continua pendente.
