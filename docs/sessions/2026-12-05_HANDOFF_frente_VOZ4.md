# HANDOFF frente VOZ4 (2026-12-05) — vibrato/jitter de f0 e coerência L/R por banda na voz — EXPERIMENT (ganho marginal)
Sonnet, modo econômico. Editado: `analyser/vocal.py` (só acréscimos + parâmetro `keys` opcional em `_vocal_v3`; padrão e v3mix bit a bit iguais) e scripts novos `scripts/audio/test_voz4_*.py`. Coefs: `assets/audio/analysis/voz4_coefs.json`. Caches/logs em `lab/voz4/` (fora do Git).

## O que foi feito
`_voz4_extra` (17 atributos baratos, 50 qps): rastreio do pico harmônico dominante 150–1000 Hz do CENTRO e do MID (parabólica em log-magnitude), jitter local 0,4 s em cents (`j_*`, densidade `jd_*`), energia de modulação 4–7 Hz do f0 (`vib_*`) e da amplitude (`am_*`), proeminência/tonalidade do pico (`tn_*`), coerência L/R ponderada por energia em 5 bandas (`coh_*`) e coerência×energia (`cohe_*`). Custo medido: +0,8 s por 64 s de áudio (≈ 0,013× tempo real; ≤ 0,03).

## Achados (cache, treino só em Sweet/Candy/Love; `test_voz4_fit*.py`; logística lam 300, ctx 1/5; base v3 = 23 atributos)
- **Vibrato/jitter PIORAM a generalização**: v3+jit teste 0,740→0,694; v3+vib 0,678; v3+jit+vib 0,626 (Mambo 0,69→0,53, Freaky 0,66→0,50). Ajuste/sintético sobem um pouco (SYN AUC 0,908→0,914), mas as faixas de teste caem: mesmo padrão da VOZ3 (cada faixa prefere um atributo). Individualmente `j_c/jd_*/vib_*/am_*` também não ajudam. Vibrato como discriminador voz×lead é fraco na mix (voz com reverb/duplos, leads com vibrato/pitch bend, f0 do pico dominante salta entre harmônicos).
- **Coerência por banda: neutra** (+0,003 real, ruído). `tn_m` (proeminência do pico no mid) é o único que sobe de forma consistente: v3+tn_m REAL 0,768 (+0,003).
- Melhor conjunto pequeno (escolhido por seleção entre ~30 testes, logo otimista): v3 + `tn_m`, `coh_lo`, `cohe_v1` (26 atributos): fit só ajuste REAL 0,771/0,895 vs v3 0,765/0,893.

## Ponta a ponta (`test_voz4_final.py`, a partir da mix; corr/AUC a 10 qps)
| faixa | padrão | v3mix | **v4mix** (fit 6) | v4mix_adj (fit só ajuste) |
|---|---|---|---|---|
| Sweet (aj.) | 0,767/0,942 | 0,807/0,956 | 0,820/0,963 | 0,825/0,967 |
| Candy (aj.) | 0,782/0,862 | 0,803/0,874 | 0,801/0,873 | 0,794/0,869 |
| Love Missile (aj.) | 0,680/0,826 | 0,715/0,846 | 0,726/0,853 | 0,735/0,857 |
| Freaky (teste) | 0,607/0,750 | 0,645/0,771 | 0,650/0,761 | 0,659/0,770 |
| Mambo (teste) | 0,700/0,899 | 0,702/0,900 | 0,703/0,905 | 0,689/0,902 |
| Idaho (teste) | 0,905/0,958 | 0,900/0,957 | 0,904/0,959 | 0,900/0,958 |
| **média real** | 0,740/0,873 | 0,762/0,884 | **0,767/0,886** (+0,005) | **0,767/0,883** (+0,005/0) |
| **VOZ2 (8 mixes) corr/AUC presença** | 0,755/0,903 | 0,766/0,908 | 0,768/0,909 (+0,002) | 0,772/0,909 |
Critério: nenhuma faixa cai > 0,01 em corr — v4mix cumpre (pior: Candy −0,002; Freaky AUC −0,010); v4mix_adj falha (Mambo −0,013). Média real e VOZ2 sobem, mas por +0,005 e +0,002: dentro do ruído e com viés de seleção.

## Recomendação de integração (coordenador)
**NÃO integrar por ora** (ganho ≈ ruído; vibrato/jitter, o objetivo da frente, é NEGATIVO). Se quiser o +0,005 mesmo assim: em `export.py` trocar `V._lean_v3` por `V._lean_v4` (superconjunto de `_lean_v3`, mesmas chaves + `tn_m`, `coh_lo`, `cohe_v1`; hoje chama `_lean_v3` internamente, então o custo extra é só +0,013× tempo real) e `variant='v4mix'`; leads/baixo seguem iguais com `_F=F`. Novo NEGATIVO a registrar: jitter/vibrato/tremolo de f0 e coerência L/R por banda na voz da mix.

## Arquivos
`analyser/vocal.py` (`_voz4_extra`, `VOZ4_EXTRA`, `_lean_v4`, `_voz4_cfg`, `variant='v4mix'|'v4mix_adj'`); `test_voz4_extra.py` (extração/cache), `test_voz4_fit.py`/`fit2`/`fit3` (experimentos), `test_voz4_coefs.py` (JSON), `test_voz4_final.py` (ponta a ponta; `-- synth` ou faixas).
