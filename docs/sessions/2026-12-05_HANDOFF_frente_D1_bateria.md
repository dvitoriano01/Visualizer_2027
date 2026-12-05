# HANDOFF frente D1 — bateria em nível de stems (2026-12-05, EXPERIMENT)
Escopo: gabarito real independente (stem Drums) → BASE da mix → melhoria do detector (onsets.py/pipeline.py, tuned5.json).
Divisão fixada ANTES de medir: ajuste = Sweet, Candy_Shop, Love_Missile; teste = Freaky_1, Mambo, Private_Idaho.

## Marcos
- M0: mix e stem Drums alinhados nas 6 faixas (lag 0 ms; `test_drums_align.py`). L/R: corr L/R 0,58–0,94; side/mid 0,18–0,52 (Love Missile e Sweet mais abertas).
  Extrator de gabarito escrito (`test_drums_gt.py`: NMF-KL semi-adaptativa no fluxo em bandas log; sem descarte de coincidentes). Validação sintética: pendente.
