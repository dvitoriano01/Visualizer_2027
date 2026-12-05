# Handoff frente INT1 — voz e leads na exportação (2026-12-05) — EXPERIMENT

Modo econômico (Sonnet, lote em background). Medição: `test_export_envelopes.py -- int1` (6 faixas), chave `int1` em `assets/audio/analysis/export_envelopes_eval.json`; log em `lab/int1/` (fora do Git).

## 1) Voz: causa = escala/domínio da métrica, NÃO é bug
- `vocal_activity` devolve `env` já em domínio-log (ridge sobre log1p, normalizado 0..1) a 10 qps interpolado. O teste da exportação (métrica B2) aplica suavização de 5 quadros e `log(v/p99,5+1e-3)` a 100 qps: log duplo + resolução de 100 ms comparada a 10 ms. A integração em `analyse_v02` está correta (mesma curva; comprimento ajustado por `fit`).
- Acrescentada a métrica a 10 qps (`comp10`, a do V2/`test_vocal.score_lin`: rms de 10 quadros, gabarito em log1p(g/p95·10), preditor log comparado direto; linear passa pelo mesmo log). As métricas antigas ficam intactas. Chaves `*_10`.
- Voz (média 6 faixas, corr/AUC): métrica B2 0,508/0,826 → métrica 10 qps **0,738/0,865** (avulso V2: 0,70/0,86 no teste). Dispersão por faixa: Sweet 0,77, Candy 0,77, Freaky 0,60.

## 2) Leads: trocado
| curva | métrica B2 | 10 qps |
|---|---|---|
| lead_env2 antigo (harmônico do side) | 0,652/0,847 | 0,692/0,862 |
| `vocal.lead_activity` (novo lead_env2) | **0,703/0,903** | **0,783/0,911** |
Ganho em Sweet, Freaky (0,58→0,81), empate em Candy; lags mantidos.
- `export.py`: `lead_env2` = `lead_activity['env']` quando há estéreo; o antigo fica em `lead_env2_legacy`; sem estéreo mantém o comportamento anterior (lead_env mono). Descrição em `meta.curves_norm.lead_env2`.
- Atributos de `vocal._lean` calculados UMA vez em `export_full` e passados a `analyse_v02(..., _F=F)` (parâmetro opcional novo; API preservada).
- Custo: exportação 1,35–1,43× tempo real (6 faixas, medido com lead_activity incluído; limite 1,5×). A chroma de `lead_activity` é calculada e descartada (CQT ~pequeno); se precisar de custo menor, usar só o `env`.

## Pendente
- O coordenador reexporta (`run_export.py`); a curva `lead_env2` do JSON exportado muda. Os testes futuros devem usar as chaves `*_10` para voz/leads. Nota: `lead_env2_10` na chave int1 mede o ANTIGO via nome `lead_env2_10`/`lead_env3_10` (na medição o novo estava como `lead_env3`; após a troca, `lead_env2` = novo).
