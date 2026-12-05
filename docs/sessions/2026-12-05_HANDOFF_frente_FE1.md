# HANDOFF frente FE1: ganhos rapidos do PERF1 (EXPERIMENT, 2026-12-05)

Escopo: so os 3 passos de baixo risco de `2026-12-05_PERF1_perfil_exportacao.md` secao 6. HPSS com recorte em frequencia (`fmax`) NAO foi feito (proxima janela). Modo Normal, 1 agente.

## Passos (1 commit cada, sem push)
1. `export.export_full(..., legacy=False)`: `_lead_side` (HPSS do side, ~38 s) so roda sem estereo ou com `legacy=True`. Com estereo e padrao, `curves.lead_env2_legacy` = `None` e `meta.curves_norm.legacy` = false. Nenhum teste/consumidor mede `lead_env2_legacy` (conferido em `test_export_envelopes.py`). commit 0ec46b8.
2. `tempo.track` memoizado (1 entrada, por identidade do array `x` + `sr`, devolve copia); `export_full` limpa o memo (`tempo.clear_memo()`) no inicio e no fim. API publica igual. Resultado identico por construcao.
3. Chroma harmonico compartilhado: dict opcional `_sh` (`music.leads_chroma/analyse_music/analyse_v02` e `vocal.lead_activity`). `leads_chroma` guarda `_sh['C']`; `lead_activity` o reutiliza (so se `_sh` vier de `export_full`). Diferenca numerica possivel: `leads_chroma` usa a media L/R em float32 resampleada, `lead_activity` usa a media dos canais resampleados (iguais ate ~1e-6, resample e linear).

## Validacao
Linha de base: chave `int1` em `assets/audio/analysis/export_envelopes_eval.json` (6 faixas). Chave nova: `fe1_p3` (passos 1-3 acumulados; rodar 6 faixas por passo nao coube nos ~35 min). Logs locais: `lab/fe1/`. Resultados: ver secao abaixo.

## Resultados
(preenchido ao fim da rodada)
