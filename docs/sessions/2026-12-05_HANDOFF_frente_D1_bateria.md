# HANDOFF frente D1 — bateria em nível de stems (2026-12-05, EXPERIMENT)
Escopo: gabarito real independente (stem Drums) → BASE da mix → melhoria do detector (onsets.py/pipeline.py, tuned5.json).
Divisão fixada ANTES de medir: ajuste = Sweet, Candy_Shop, Love_Missile; teste = Freaky_1, Mambo, Private_Idaho.

## Marcos
- M0: mix e stem Drums alinhados nas 6 faixas (lag 0 ms; `test_drums_align.py`). L/R: corr L/R 0,58–0,94; side/mid 0,18–0,52 (Love Missile e Sweet mais abertas).
  Extrator de gabarito escrito (`test_drums_gt.py`: NMF-KL semi-adaptativa no fluxo em bandas log; sem descarte de coincidentes). Validação sintética: pendente.
- M1 (gabarito + BASE):
  - **Gabarito** `test_drums_gt.py` → `assets/audio/analysis/gt_drums_<Nome>.json`. NMF-KL com 4 modelos FIXOS (kick 30–250 Hz + clique até 5 kHz; snare ruído 1,2–9 kHz + corpo leve; hat 6,5–18 kHz + cauda 3–6,5 kHz; 4º "corpo/tom" 220 Hz não reportado) sobre o fluxo positivo em bandas de 1/4 de oitava; picos por classe + portão de banda núcleo (kick 30–110 Hz, snare 1,5–6 kHz, hat 6–16 kHz); latência calibrada (kick −10 ms, hat −4 ms). Sem descarte de coincidentes.
  - **Validação sintética** (verdade exata, `test_drums_gt_synth.py`): solo kick 0,945 / snare 0,942 / hat 0,963 (erro mediano < 1 ms); acomp. −6 dB 0,927/0,923/0,959; 0 dB 0,897/0,819/0,935. Meta 0,95: kick/snare ficaram ~0,005 abaixo.
  - NEGATIVOS do gabarito: NMF adaptativa (alpha 0,3/0,05) troca componentes (snare aprende o corpo grave do kick → snare P 0,42); clique do kick até 12 kHz cria hats falsos; só o hat adaptando à faixa piora o snare sintético (0,94→0,85) e quase não muda o real (estável).
  - Sanidade real (`test_drums_gt_check.py`): snare na grade de 16 avos 0,78–0,99; kick fora da grade na Sweet/Love Missile (0,61–0,69, suspeito); snare→hat coincidente 0,75–0,98 nas faixas de hat denso (pode ser real). **Escuta pendente:** `lab/escuta/<faixa>_drums_gt.wav` (stem −6 dB; bip grave/centro = kick, médio/esquerda = snare, agudo/direita = hat).
  - **BASE (mix, `tuned4`, `detect_drums`)** F1 kick/snare/hat: Sweet 0,63/0,61/0,68; Candy 0,92/0,74/0,45; Love Missile 0,60/0,53/0,27 | teste: Freaky 0,29/0,57/0,24; Mambo 0,32/0,60/0,64; Idaho 0,80/0,58/0,53. Agregado ajuste 0,62/0,56/0,35; teste 0,63/0,58/0,51. Pipeline (perfil do snare) piora o snare (ajuste 0,45, teste 0,54). Padrão: snare/hat com precisão alta (0,84–1,0) e recall baixo (0,14–0,47); kick com recall alto e precisão baixa (Freaky 0,17, Mambo 0,20). Erro mediano −10…+8 ms (dentro de 33 ms).
