# Handoff frente BAIXO3 (2026-12-05) — salvaguarda do kick_sub (queda de Mambo) — EXPERIMENT
Modo econômico (Sonnet, sem imagens). Só `analyser/bass.py` e o novo `scripts/audio/test_bass_kick_guard.py` (+ `bass_guard_variants.json`). Padrão de `bass_activity` inalterado (os parâmetros novos defaultam a 0; `atual` reproduz 0,687 reais / 0,743 VOZ2). Resultados brutos: `lab/baixo3/guard_d*.json` (fora do Git).

## Diagnóstico
Mambo tem baixo SUSTENTADO presente em todos os kicks (stem em 0,3–0,5 do p95 em todos os atrasos 0–0,8 s; mediana global 0,41). O molde por percentil baixo (q25) sobre apenas 41 kicks absorve esse patamar de baixo nos atrasos longos e o subtrai: a queda vem dos atrasos 0,3–0,8 s (L_s=0,3 já recupera Mambo: 0,817; L_s=0,5: 0,798; L_s=0,8: 0,782). Não é kick falso nem normalização. Hipótese "molde parece com o baixo": sim, é um patamar plano, e o kick de verdade DECAI.

## Salvaguardas testadas (corr; bench novo / VOZ2 / média reais / pior variação por faixa real vs atual)
- baseline T9_abs_q25_a15: 0,783 / 0,810 / 0,694 / **−0,048 (Mambo)**.
- beta 0,3–0,5 (limite de remoção): Mambo 0,80, mas perde ganho do Freaky. L_s 0,3: reais 0,703–0,710 sem queda, mas bench novo cai a 0,714 (perde cauda do 808).
- consistência (T_q/mediana)^c: piora VOZ2 e não resolve Mambo. ref (molde − k·mediana do bin nos atrasos > 0,15 s): sem efeito em Mambo.
- **mono (ESCOLHIDA)**: o molde só pode DECAIR a partir do pico do corpo do kick (mínimo corrente por bin, a partir do pico nos primeiros 0,1 s). Remove nota de baixo que entra/patamar que sobe após o kick; mantém 808/cauda (decaem). Regra fixa, sem coeficiente novo.
  - `mono=1, alpha=1,5, q=0,25, L_s=0,8` ("ma15"): bench novo 0,623→**0,729** (≈66 % do ganho do baseline), VOZ2 0,743→**0,797** (≈81 %; caso 4 0,09→0,50), reais 0,687→**0,705**; **nenhuma faixa cai** (pior +0,001).
  - Por faixa real (atual→ma15): Sweet 0,787→0,788; Candy 0,783→0,788; Freaky 0,566→0,643; Love Missile 0,657→0,664; Mambo 0,810→0,816; Private Idaho 0,517→0,533.
  - ma2 (alpha 2): bench 0,730, VOZ2 0,805, reais 0,708, pior 0,000 (marginalmente melhor; não escolhida para manter alpha 1,5 pré-registrado). q40: piora Mambo (−0,03).

## Recomendação de integração (coordenador decide; critério de adoção ATENDIDO)
Na exportação, com os eventos de kick do tuned9 já calculados em J (`kick_times` = lista de tempos ou (t, força) em s):
`bass.bass_activity(x_lr, sr, 100, kick_times=KT_t9, kick_sub=dict(q=0.25, L_s=0.8, mode='abs', alpha=1.5, mono=1))`
Custo ≈ +0,5–0,6 s por faixa de 55 s (≈ 2,9 s em 290 s). Com < 8 kicks detectados a subtração se desliga sozinha. Ressalvas: o 808 do bench é sintético (kick tuned9 treinou nos *_0); staccato travado no kick segue difícil; a conf passa a ser reduzida pela fração explicada. Reexecutar `test_bass_kick_guard.py -- todos <tag>` após qualquer mudança de tuned*.
