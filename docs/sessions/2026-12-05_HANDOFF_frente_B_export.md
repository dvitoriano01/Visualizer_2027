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
