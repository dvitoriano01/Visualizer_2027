# HANDOFF frente VOZ3 (2026-12-05) — subir a atividade da voz na mix L/R — EXPERIMENT (pronto para integrar)
Sonnet, modo econômico, ~45 min. Editado: `analyser/vocal.py` (só acréscimos; padrão bit a bit igual, conferido) e scripts novos `scripts/audio/test_voz3_*.py`. Coeficientes: `assets/audio/analysis/voz3_coefs.json`. Caches/logs em `lab/voz3/` (fora do Git).

## Divisão e método
Ajuste = Sweet, Candy, Love Missile; teste = Freaky, Mambo, Idaho; juiz = bench VOZ2 (8 mixes, verdade exata, atributos em `lab/voz3/synth`). Cache real = `lab/v2/cache` (atributos de `vocal.features` a 50 qps). Medidas a 10 qps (corr/AUC), mesma métrica da exportação (reproduz o padrão: Sweet 0,767, Candy 0,782, Freaky 0,607, Love 0,680, Mambo 0,700, Idaho 0,905; sintético 0,755/0,903 = VOZ2).
Achados (cache, treino só nas 3 faixas de ajuste):
- O ganho vem de **mais atributos baratos + regularização forte**, não de um atributo novo: centro com outras potências (`v_cen4/8`), fluxo espectral do centro (`v_cen_flux`), graves/agudos (`ctx_low/hi`), formantes (`v_2s_lo/hi` = H2 em 300–1000 e 1000–3400 Hz) e `l_h1_*`/`l_base`/`l_side_h` (contexto de leads) numa **logística única** (lam 300, suavizações 1 e 5 quadros). Ridge com o mesmo conjunto e lam baixo supertreina (Freaky 0,51).
- Seleção progressiva só no ajuste (3 dobras internas) escolhe poucos atributos que levam Freaky a 0,72–0,76 mas **derrubam a Mambo (0,19–0,47)**: cada faixa prefere um atributo (centro × não estável); só o conjunto largo e regularizado é robusto.
- Sem ganho: contraste local (z − média 2–5 s) (+0,01 no ajuste, Mambo piora), `ctx_p2_*` (reflexo da percussão), HPSS do centro/`v_cen_sib` (custam um HPSS a mais, sem ganho), mais suavizações (1,3,5,9), ridge em vez de logística. Basic Pitch, chroma do side e salience+Viterbi seguem NEGATIVOS (não retestados).
- Não testados por tempo: jitter/vibrato de f0 e coerência em banda larga como atributos novos (exigem extração nova); fica como próximo passo.

## Resultado ponta a ponta (`test_voz3_final.py`, a partir da mix, API real; corr/AUC a 10 qps)
| faixa | padrão | v3 (fit só ajuste) | v3all (fit 6) | **v3mix** (média padrão + v3all) | v3mix_adj |
|---|---|---|---|---|---|
| Sweet (aj.) | 0,767 | 0,834 | 0,830 | 0,807 | 0,814 |
| Candy (aj.) | 0,782 | 0,792 | 0,808 | 0,803 | 0,797 |
| Love Missile (aj.) | 0,680 | 0,764 | 0,743 | 0,715 | 0,726 |
| Freaky (teste) | 0,607 | 0,643 | 0,656 | 0,645 | 0,649 |
| Mambo (teste) | 0,700 | 0,679 | 0,699 | 0,702 | 0,694 |
| Idaho (teste) | 0,905 | 0,874 | 0,889 | 0,900 | 0,894 |
| **média real corr/AUC** | 0,740/0,873 | 0,764/0,890 | 0,771/0,889 | **0,762/0,884** | 0,763/0,886 |
| **VOZ2 (8 casos) corr/AUC presença** | 0,755/0,903 | 0,772/0,913 | 0,767/0,911 | **0,766/0,908** | 0,771/0,910 |
- Critério de adoção ("nenhuma faixa real cai > 0,01; média real e VOZ2 sobem"): **v3mix cumpre** (pior queda: Idaho −0,005; real +0,022; VOZ2 +0,011 corr, +0,005 AUC). `v3mix_adj` (fit só no ajuste, estimativa honesta de generalização) falha por 0,001 (Idaho −0,011) com o resto igual. `v3` e `v3all` puros sobem mais a média mas derrubam Idaho/Mambo (−0,031/−0,021 para v3).
- Alvos: Freaky 0,607 → 0,645 (+0,04, ainda < 0,70); Love Missile 0,680 → 0,715 (+0,035; o `v3` puro chega a 0,764). A confiança (`conf`) segue a média dos dois; a AUC de `conf` contra a presença do sintético não foi pior.
- Custo: `_lean_v3` ≈ `_lean` (mesmos two_stage; STFTs reaproveitados; ~+5–10%). Medido 4,8–5,5 s por mix de 64 s (padrão 4,9 s).
- Ressalva: v3all/v3mix têm as faixas de teste no treino da logística (como o padrão atual tem as 6); a estimativa não contaminada é `v3mix_adj`/`v3` (colunas acima). Stems = Demucs ≈ aproximação.

## Integração (o coordenador faz em export.py; NÃO editei)
1. Trocar `F = V._lean(...)` por `F = V._lean_v3(...)` na chamada única de `export_full` (superconjunto: mesmas chaves e valores de `_lean`; `lead_activity(..., _F=F)` e o baixo seguem iguais).
2. Chamar `V.vocal_activity(x, sr, fps, _F=F, variant='v3mix')`. O retorno tem as mesmas chaves (`env`, `active`, `conf`); nada mais muda. Sem `variant`, tudo permanece como antes.
3. Reexportar e conferir com `test_export_envelopes.py` (chave `vocal_env_10`): esperado ≈ 0,76/0,88 na média e por faixa a coluna `v3mix`.

## Arquivos
`analyser/vocal.py` (`_lean_v3`, `_vocal_v3`, `VOZ3_KEYS`, `VOZ3_LOGIT`, `VOZ3_LOGIT_ALL`, `variant=` em `vocal_activity`); `scripts/audio/test_voz3_synthfeats.py` (atributos das 8 mixes), `test_voz3_cache.py`/`greedy.py`/`judge.py`/`run1-4.py` (experimentos de fusão sobre o cache), `test_voz3_fit.py` (ajuste e JSON), `test_voz3_final.py` (ponta a ponta: `-- synth` ou nomes de faixas). Reprodução: Blender headless com `--python <script> --`.
