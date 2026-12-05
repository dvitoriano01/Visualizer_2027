# HANDOFF frente FE1: ganhos rapidos do PERF1 (EXPERIMENT, 2026-12-05)

Escopo: so os 3 passos de baixo risco de `2026-12-05_PERF1_perfil_exportacao.md` secao 6. HPSS com recorte em frequencia (`fmax`) NAO foi feito (proxima janela). Modo Normal, 1 agente.

## Passos (1 commit cada, sem push)
1. `export.export_full(..., legacy=False)`: `_lead_side` (HPSS do side, ~38 s) so roda sem estereo ou com `legacy=True`. Com estereo e padrao, `curves.lead_env2_legacy` = `None` e `meta.curves_norm.legacy` = false. Nenhum teste/consumidor mede `lead_env2_legacy` (conferido em `test_export_envelopes.py`). commit 0ec46b8.
2. `tempo.track` memoizado (1 entrada, por identidade do array `x` + `sr`, devolve copia); `export_full` limpa o memo (`tempo.clear_memo()`) no inicio e no fim. API publica igual. Resultado identico por construcao.
3. Chroma harmonico compartilhado: dict opcional `_sh` (`music.leads_chroma/analyse_music/analyse_v02` e `vocal.lead_activity`). `leads_chroma` guarda `_sh['C']`; `lead_activity` o reutiliza (so se `_sh` vier de `export_full`). Diferenca numerica possivel: `leads_chroma` usa a media L/R em float32 resampleada, `lead_activity` usa a media dos canais resampleados (iguais ate ~1e-6, resample e linear).

## Validacao
Linha de base: chave `int1` em `assets/audio/analysis/export_envelopes_eval.json` (6 faixas). Chave nova: `fe1_p3` (passos 1-3 acumulados; rodar 6 faixas por passo nao coube nos ~35 min). Logs locais: `lab/fe1/`. Resultados: ver secao abaixo.

## Resultados
- Tempo (Private Idaho, 245 s, `test_perf_export.py --noprof`, rodando em paralelo com o placar): 342,4 s (1,40x) -> 294,3 s (1,20x). `_lead_side` 37,6 s -> 0; `lead_activity` 16,4 s -> 0,02 s; `tempo.track` 3x, 7,6 s -> 3x, 2,6 s (1 STFT real). Sobram `_lean` 152 s, stereo 54 s, leads_chroma 17 s, HPSS direto 30 s (alvo do `fmax`).
- Metricas (`fe1_p3`, 6 faixas, media): bass_env 0,686/0,878, lead_env 0,447/0,698, vocal_env 0,508/0,826, kick 0,486/0,779, snare 0,543/0,810, hat 0,644/0,881: IDENTICAS a `int1` (corr/AUC). `lead_env2` (agora = `lead_activity`) 0,703/0,903 = `lead_env3` de `int1` (0,652/0,847 era o legado). Queda maxima 0,000 (limite 0,005). `lead_env2_10` (0,748) nao e comparavel ao `lead_env3_10` (0,783): o teste aplica log duplo a `lead_env2` (logdom=False); artefato do teste, nao regressao.
- Validacao so acumulada (passos 1-3 juntos), nao por passo; como nenhuma metrica mudou, nao houve reversao.

## Proximo
`fmax` no HPSS (PERF1 item 3, ~-120 s), depois FrontEnd formal.
