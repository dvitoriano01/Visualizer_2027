# HANDOFF Frente B (exportador) — 2026-12-05 (Sonnet, modo Acelerado) — EXPERIMENT
## Entregue
- `scripts/audio/analyser/export.py`: `export_full(x, sr, params, source)` = `music.analyse_v02` + curvas a 100 qps (0..1, p99,5 da faixa, 3 casas): `energy`, `sub/bass/low_mid/mid/high_mid/high` (RMS espectral, STFT 2048 hop 441), `kick/snare/hat_env` (superflux de `onsets.curves`, reduzido a 100 qps por máximo), `bass_env` (HPSS harmônico 30–250 Hz), `lead_env` (HPSS harmônico 300–4000 Hz). `meta.curves_norm` descreve a normalização; `meta.status` marca cada curva nova `experimental`.
- `scripts/audio/run_export.py` (CLI; saída `-` ou lote → `lab/export/<slug>.full.v02.json`, pasta local ignorada pelo Git) e `scripts/audio/test_export.py` (checagens + `assets/audio/analysis/export_full_eval.json`).
- Comando: `blender -b --factory-startup --python scripts/audio/test_export.py -- <faixa> ...`
## Resultados (8 faixas; todas `all_ok`: eventos ordenados, 12 curvas novas 0..1 com comprimento round(dur×100) ±2, nenhuma plana, bass_midi ok)
| Faixa (slug) | Dur (s) | BPM | Análise (×dur) | JSON KB | curvas KB | das novas KB |
|---|---|---|---|---|---|---|
| SWEET_DISPOSITION__AUDIO_TEST__EDIT | 75,0 | 128,9 | 0,32 | 724 | 675 | 516 |
| New_Order___Blue_Monday | 449,2 | 130,4 | 0,34 | 4329 | 4037 | 3088 |
| Usher_Ft__Lil__Jon___Ludacris___Yeah__Pr | 248,8 | 105,0 | 0,31 | 2317 | 2236 | 1714 |
| Candy_Shop__Sample | 54,8 | 98,1 | 0,30 | 521 | 492 | 377 |
| Mambo__Sample | 55,1 | 148,0 | 0,28 | 529 | 494 | 379 |
| The_B_52S___Private_Idaho__Remix | 245,0 | 166,2 | 0,31 | 2367 | 2204 | 1683 |
| Psycho_Killer___Talking_Heads | 308,7 | 128,8 | 0,32 | 3001 | 2777 | 2121 |
| Outkast___Hey_Ya__Remix | 367,1 | 79,5 | 0,32 | 3520 | 3275 | 2502 |
Arquivos: `F:/Projetos_2/Visualizer_2027/lab/export/<slug>.full.v02.json` (mesmos slugs). Eventos: ≤ 276 KB; curvas dominam (~93%).
## Problemas / propostas
- Blue Monday (4,3 MB), Hey Ya (3,5 MB) e Psycho Killer (3,0 MB) passam de ~3 MB; formato NÃO alterado. Custo: ~9,6 KB/s (12 curvas × ~0,72 KB/s + leads/bass). Proposta: (a) `.npz` float16 das curvas (12×100 qps×2 B = 2,4 KB/s → ~1,1 MB p/ 7,5 min, ~4× menor) mantendo o JSON só com eventos/tempo/music; (b) alternativa em JSON: quantizar 0..255 inteiros (curvas como lista de ints, ~3 chars/valor, ~−35%) ou reduzir a 50 qps as bandas lentas (energy/bandas/bass_env/lead_env; kick/snare/hat_env ficam a 100); (c) decisão de contrato do coordenador.
- `hat_env`/`kick_env` herdam o deslocamento de ≤ 1 quadro do centro da janela do onset (não compensado).
- Não verificado auditivamente: as curvas são medidas só por checagem estrutural (faixa/comprimento/não-planas), sem gabarito de envelope.

## B2 — validação dos envelopes contra stems (2026-12-05) — EXPERIMENT
Script `scripts/audio/test_export_envelopes.py`; saída `assets/audio/analysis/export_envelopes_eval.json` (chaves `antes` e `depois_off`). 6 faixas (Sweet + 5 stems), 100 qps, log-envelopes suavizados 50 ms, AUC com limiar 15% do p95 do gabarito; lag −5..+5 quadros (lag<0: curva exportada adiantada).
- **Defasagem confirmada e corrigida:** `kick_env` lag −3 em 6/6 faixas (−2/−3), `snare_env` −1 em 6/6, `hat_env` −1/0. Causa: `_resample_max` ignorava o centro da janela (n/2) que `onsets.to_events` usa. Correção em `export.py`: deslocamento `n/2/sr − lat_ms` por classe (mesmo dos eventos). Depois: lags kick 0/0/+1/0/0/0, snare 0/+1/0/0/+1/0, hat 0/+1/0/0/+1/0.
- Médias (corr/AUC) antes → depois: kick 0,395/0,687 → 0,486/0,779; snare 0,494/0,756 → 0,543/0,810; hat 0,635/0,867 → 0,644/0,881. bass_env 0,581/0,811; lead_env 0,447/0,698 (inalterados; lags de bass_env inconsistentes entre faixas (−5..0), sem correção).
- Pontos fracos: `lead_env` na Mambo (0,14/0,49) e Love Missile (0,36); `bass_env` na Private Idaho (0,26/0,53) e Freaky 1 (0,44); `kick_env` ~0,24–0,5. Nenhuma média < 0,3, então sem variante nova. Propostas: kick_env por fluxo 30–150 Hz do próprio mix (em vez do superflux de classe); lead_env com HPSS + subtração da banda do baixo/voz.
