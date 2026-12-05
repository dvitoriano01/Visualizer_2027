# HANDOFF frente QUAL1a — gabarito de kick v2 (2026-12-05, EXPERIMENT; modo econômico)
Motivo: a escuta do usuário mostrou que o gabarito NMF do D1 (`gt_drums_<Nome>.json`) marca grave de baixo/vazamento em Sweet e Love Missile (72 e 87 "kicks" em 15 s, mediana 0,13 s). O original NÃO foi alterado; o novo é `gt_drums_<Nome>_v2.json`.

## Método (`scripts/audio/test_drums_gt_v2.py`; sintético `test_drums_gt_v2_synth.py`; varredura `test_drums_gt_v2_sweep.py`; avaliação `test_drums_gt_v2_eval.py`; escuta `test_drums_gt_v2_listen.py`)
- Candidato: pico do fluxo positivo 40–120 Hz (STFT 2048/220) acima de limiar local (k=4 MAD) e de 0,5 do topo.
- Subida: envelope grave (Butterworth 40–120 Hz, retificado, 12 ms) sobe ≥ 9 dB entre o mínimo dos 60 ms anteriores e o pico em até 130 ms. **A subida em < 10 ms NÃO é mensurável nessa banda** (o pico de 40–120 Hz chega 70–100 ms depois, pelo varrido de altura do kick; o critério < 10 ms reprovava 60–90% dos kicks do bench); a rapidez fica por conta do fluxo STFT.
- Clique: fluxo 2–5 kHz coincidente (±25 ms) em ≥ 2 quadros acima de k=4 MAD.
- Intervalo mínimo 90 ms (guloso por força) + supressão por vizinho mais forte (< 250 ms e ≥ 1,25× mais forte), que foi o que derrubou o vazamento de baixo. Latência −10 ms (calibrada no bench).
- Grade de semicolcheias (`tempo.track` da mix): só diagnóstico, não filtra.
- NEGATIVO: sem a supressão por vizinho e com limiares frouxos, o v2 saía MAIS denso que o v1 (Sweet 3,2/s, Love 4,2/s); só limiares fortes não bastavam (Love 2,2/s, mediana 0,29 s).

## Validação
1. Sintético (bench solo, verdade exata, kick, tol. 50 ms): P/R/F1 **0,960 / 0,934 / 0,947**, erro mediano −1,3 ms (≥ 0,93 exigido; o kick do D1 era ~0,945). Pior: breakbeat/dnb por snare com corpo grave.
2. Contagem e intervalo (kicks/s | mediana s), v1 → v2; batida do `tempo.track` entre parênteses; fração dos kicks na grade de colcheias v1 → v2:
   Sweet 2,63|0,239 → **1,43|0,464** (0,465; 0,62 → 0,88); Love Missile 3,40|0,155 → **1,62|0,619** (0,621; 0,43 → 0,95); Mambo 1,23|0,609 → 0,94|0,609 (0,405; 0,90 → 1,00); Candy 1,33|0,753 → 1,30|0,763; Freaky 1,22|0,464 → 1,11|0,469 (0,465); Idaho 2,58|0,359 → 2,07|0,524 (0,361). Intervalos < 90 ms: 0 em todas (v1: 26/140/5/2/0/22). Sweet, Love Missile e Freaky agora têm mediana = 1 batida; Mambo 1,5 batida, Idaho 1,45 (plausíveis para o estilo).
3. Bench de mistura do VOZ2 (`test_synth_mix.py`): **não serve para bateria** (a verdade dele é RMS de banda de voz/leads/baixo, sem eventos de bateria).

## tuned6 (mix) contra o v2 (kick, tol. 50 ms; `drums_v2_eval.json`), F1 v1 → v2 (P/R no v2)
Sweet 0,647 → 0,654 (0,50/0,95); Candy 0,966 → 0,979 (0,97/0,99); Love Missile 0,621 → 0,449 (0,30/0,89); Freaky 0,422 → 0,406 (0,28/0,72); Mambo 0,316 → 0,271 (0,17/0,75); Idaho 0,856 → 0,775 (0,65/0,96). Agregado v2: ajuste 0,510 (P 0,35/R 0,91), teste 0,646 (P 0,50/R 0,91).
**Leitura:** o recall é alto (0,72–0,99); o problema do tuned6 é PRECISÃO: detecta 2–3× mais kicks que o gabarito plausível (Sweet 205 vs 107; Love Missile 1389 ≈ 4,8/s vs 468; Mambo 236 vs 52). O erro de tempo é bom (0–10 ms). Próximo passo natural do kick: o detector precisa de supressão por vizinho mais forte e limiar mais exigente (as mesmas regras do v2, aplicadas na mix), medido contra o v2 + bench sintético.

## Escutas (para o usuário confirmar; música −18 dB, bip 2,5 kHz alto em cada kick v2, 15 s representativos)
`lab/escuta3/sweet_kick_v2.wav` (35–50 s, 27 kicks, 1,8/s), `lab/escuta3/lovemissile_kick_v2.wav` (87,5–102,5 s, 26 kicks, 1,73/s), `lab/escuta3/mambo_kick_v2.wav` (25–40 s, 15 kicks, 1,0/s); metadados em `lab/escuta3/info.json`. Perguntas: o bip cai no bumbo, só nele, e não falta nenhum (Mambo: há percussão grave tipo conga/surdo que deveria entrar?).

## Pendências
- Confirmação do usuário pela escuta; se aprovado, o v2 vira o gabarito de kick (promover a CANON só com aprovação).
- Reajustar o tuned6 (QUAL1b) contra o v2 + bench sintético.

# QUAL1b — precisão do kick na mix contra o v2 (2026-12-05, EXPERIMENT; modo econômico)
Divisão fixa: ajuste = Sweet, Candy, Love Missile; teste = Freaky, Mambo, Idaho; juiz = bench sintético (verdade exata). Escolha só pelo ajuste.

## Método
- `test_drums_kickfeat_q1b.py`: extrai UMA vez os kicks que o tuned6 aceita (mesma lógica do `detect_drums_nmf`; contagens conferem: Sweet 205, Love Missile 1389, Mambo 236) + atributos (ativação, fluxo 30–110 Hz, z do clique 2–5 kHz em ±25 ms, subida 40–120 Hz em dB, decaimento, grade) → `lab/q1b/kickfeat_q1b.json` (fora do Git).
- `test_drums_kickrule_q1b.py`: regras sem áudio (5 rodadas, ~400 variantes, `lab/q1b/rules_r*.json`).
- `onsets.py`: nova função `kick_precision` + opções do kick `rise_db`, `click_bonus [cb, cz]`, `ns [W, R]` (desligadas por padrão; API `detect_drums` inalterada; tuned4/5/6 dão o mesmo resultado). `pipeline.py` não mudou.
- `tuned7.json` = tuned6 + `rise_db 12`, `click_bonus [2, 6]`, `ns [0,25 s, 1,1×]`. Avaliação real: `test_drums_eval_q1b.py` → `drums_q1b_eval.json` (kick contra v2; snare/hat contra o gabarito do stem); bench: `test_drums_bench.py`.

## Resultado (F1 kick / snare / hat; o detector real reproduziu exatamente as regras)
| conjunto | tuned6 | tuned7 |
|---|---|---|
| mix ajuste | 0,510 / 0,817 / 0,885 | **0,730** / 0,817 / 0,885 |
| mix teste | 0,646 / 0,796 / 0,856 | **0,759** / 0,796 / 0,856 |
| bench treino | 0,948 / 0,846 / 0,875 | **0,952** / 0,846 / 0,875 |
| bench teste | 0,875 / 0,796 / 0,988 | **0,908** / 0,796 / 0,988 |
Kick por faixa tuned6 → tuned7: Sweet 0,65→0,82; Candy 0,98→0,99; Love Missile 0,45→0,67; Freaky 0,41→0,44; Mambo 0,27→0,47; Idaho 0,78→0,83. Erro mediano do kick no bench 1,2 ms. Snare/hat idênticos (só o kick muda).
**Meta 0,80 no teste NÃO atingida (0,759).** Parei pela regra: 3+ ideias seguidas sem ganho depois da última melhora.

## Por ideia (F1 ajuste / teste, sobre o tuned6 0,510 / 0,646)
- (a) vizinho mais forte: **ganho principal**. ns [0,25, 1,1] 0,677/0,738; [0,3, 1,1] 0,676/0,750. R ≤ 1,0 piora o teste (Idaho).
- (d) clique como bônus: +0,02–0,03 no ajuste sobre (a) (0,704/0,750 com cb 1, cz 6).
- Subida 40–120 Hz ≥ X dB (critério do próprio v2, fora da lista; NOVO): com (a)+(d) 9 dB 0,718/0,790; 10,5 dB 0,722/0,787; **12 dB 0,731/0,759**; 15 dB 0,729/0,714 (Mambo cai a 0,22: penhasco). Sozinha, 9 dB: 0,543/0,777.
- (b) limiar adaptativo por percentil local: NEGATIVO (sozinho no máx. 0,570/0,687; sobre a+d+subida ±0,001).
- (c) intervalo mínimo 90 ms: sozinho 0,545/0,720; sobre (a) sem ganho (subsumido pela supressão).
- Também sem ganho: piso absoluto de ativação (0,3–0,6), piso do fluxo 30–110 Hz, escore pelo fluxo grave (gv) ou média geométrica ativação×gv no lugar da ativação, veto por decaimento extra, cz 10, cb 4.

## Leitura / ressalvas
- **Alternativa NÃO escolhida:** `tuned7_r105.json` (subida 10,5 dB): ajuste 0,722 (−0,009), teste **0,787**, bench teste 0,911. Pela regra (só ajuste) fica o 12 dB; mas 12 dB está a um passo do penhasco (15 dB derruba Mambo/Freaky). Decisão do coordenador/usuário: trocar para 10,5 dB seria escolha olhando o teste.
- Gargalos: Love Missile (P 0,61 / R 0,75: baixo grave com ataque igual ao kick) e Freaky/Mambo (recall 0,44–0,37 com 12 dB; o próprio tuned6 já perdia 25–28% dos kicks de Freaky).
- Risco de circularidade: a subida ≥ dB é o mesmo critério do gabarito v2 (lá ≥ 9 dB num envelope Butterworth de 12 ms; aqui energia STFT 2048 de bandas). O bench (verdade exata) também melhora (teste 0,875→0,908), o que reduz esse risco.

## Próximos passos
1. Escuta do usuário do v2 (pendente) — se aprovado, decidir 12 × 10,5 dB.
2. Kick do Love Missile/Freaky: o que sobra é recall/baixo; candidatos fora do tuned6 (recall de partida 0,72 em Freaky) — exigiria rever o portão/limiar antes da etapa de precisão.
3. Ligar `tuned7` na exportação: decisão do coordenador (custo: o mesmo do tuned6 + ~0,1 s).
