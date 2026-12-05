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
