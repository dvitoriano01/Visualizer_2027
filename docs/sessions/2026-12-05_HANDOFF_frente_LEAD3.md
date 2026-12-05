# HANDOFF frente LEAD3 (2026-12-05) — subir `lead_env2` (leads/harmonia) — EXPERIMENT (pronto para integrar)
Sonnet, modo econômico, ~40 min. Editado: `analyser/vocal.py` (só acréscimos + parâmetro `variant=` em `lead_activity`; padrão bit a bit igual, conferido em `padrao_ident_v3F=True` nas 14 mixes) e scripts novos `scripts/audio/test_lead3_*.py`. Coeficientes: `assets/audio/analysis/lead3_coefs.json`. Logs em `lab/lead3/` (fora do Git).

## Método
Divisão: ajuste = Sweet, Candy, Love; teste = Freaky, Mambo, Idaho; juiz = bench VOZ2 (8 mixes, verdade exata `gt_lead`/`pres_lead`). Cache real = `lab/v2/cache` (alvo `gt_oth`), métrica a 10 qps = a da exportação (`score_lin`).
Receita da voz transposta: 23 atributos baratos de `_lean_v3` (os mesmos de VOZ3_KEYS) em ridge regularizado (lam 300); o achado novo para leads é **suavização longa**: colunas em 1/3/9/25/75 quadros a 10 qps (leads são sustentados; com só 1/5 o ganho é ~+0,01). Mistura no domínio bruto: 1/3 novo + 2/3 do padrão (o ridge do padrão fica no mix; sem o padrão, Mambo/Idaho caem 0,02–0,07).
Testado e descartado: logística (pior que ridge para leads), ridge+logística, sem ctx_low, sem v_cen, subconjuntos (leads+ctx), ctx 1/5/15/45, lam 30–1000, peso do padrão 1/2 a 3/4. Longas suavizações sobem real mas custam ~0,005–0,01 no VOZ2 (sintético tem on/off mais nítido); lam 300 + padrão 2/3 é o ponto que zera essa perda.

## Resultado ponta a ponta (da mix, API real, corr a 10 qps; `test_lead3_final.py`)
| faixa | padrão | **lead3** (fit só Sweet/Candy/Love = sem contaminação) | **lead3all** (fit 6 faixas) |
|---|---|---|---|
| Sweet (aj.) | 0,721 | 0,737 | 0,726 |
| Candy (aj.) | 0,867 | 0,883 | 0,881 |
| Love Missile (aj.) | 0,630 | 0,692 | 0,664 |
| Freaky (teste) | 0,864 | 0,874 | 0,882 |
| Mambo (teste) | 0,876 | 0,883 | 0,898 |
| Idaho (teste) | 0,745 | 0,762 | 0,765 |
| **média real corr** | 0,784 | **0,805** | 0,803 |
| média real AUC | 0,914 | 0,925 | 0,922 |
| **VOZ2 leads corr/AUC (8 mixes)** | 0,831/0,932 | 0,828/0,930 | **0,839/0,936** |
Obs.: as faixas de TESTE em `lead3` (0,873 médio vs 0,828 padrão: Freaky +0,010, Mambo +0,007, Idaho +0,017) são a estimativa honesta de generalização; o ganho em Love (+0,062) vem de faixa de ajuste. Os números absolutos do padrão aqui diferem dos da exportação (Sweet 0,664, Love 0,569) porque a exportação usa outro caminho de entrada/normalização (`fe`); medir lá com `test_export_envelopes.py` após integrar (esperado: mesmo sentido, +0,02 na média).
- Critério (nenhuma faixa real cai > 0,01; média real e VOZ2 sobem): **`lead3all` cumpre integralmente** (todas as 6 sobem, real +0,019, VOZ2 +0,008/+0,004). `lead3` (honesto) cumpre real (+0,021, nenhuma cai) mas VOZ2 fica −0,003/−0,002 (empate técnico). Sweet sobe só +0,005 em `lead3all` (+0,016 em `lead3`): Sweet e Love seguem as mais fracas (0,73/0,66–0,69) — alvo "Love 0,57" não resolvido por completo, ganho 0,06 no ponto honesto.
- Ressalva: `lead3all` tem as faixas de teste no ajuste (como o padrão atual); stems = Demucs ≈ aproximação.

## Integração (o coordenador faz em export.py; NÃO editei)
1. Com VOZ3 integrada, `F = V._lean_v3(...)` já existe: nenhuma extração nova.
2. Trocar a chamada de leads por `V.lead_activity(x, sr, fps, _F=F, variant='lead3all', ...)` (mesmas chaves `env`/`chroma`; o `_F` DEVE vir de `_lean_v3`; sem `variant` nada muda). Se preferir a versão sem contaminação, `variant='lead3'`.
3. Reexportar e conferir `lead_env2_10` em `test_export_envelopes.py` (esperado: média ~+0,02, nenhuma faixa abaixo do padrão).
- Custo: só a regressão a mais (~115 colunas × ~640 quadros, ms); `_lean_v3` ≈ `_lean` +0–10% (já pago pela voz). Coeficientes lidos de JSON uma vez (lazy).

## Arquivos
`analyser/vocal.py` (`lead_activity(variant=)`, `_lead3_model`, `_lead3_z`), `test_lead3_exp.py`/`exp2`/`exp3` (varreduras sobre o cache), `test_lead3_fit.py` (ajuste + JSON), `test_lead3_final.py` (`-- synth` ou faixas). Próximos passos: atributos novos de leads (coerência em banda larga, jitter) exigiriam extração nova; Sweet/Love precisam de atributo, não de mais regularização.
