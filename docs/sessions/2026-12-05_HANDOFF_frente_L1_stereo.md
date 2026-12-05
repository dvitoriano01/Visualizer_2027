# Handoff frente L1 — panorama estéreo por instrumento (2026-12-05, EXPERIMENT)
Arquivos: `scripts/audio/analyser/stereo.py`, `scripts/audio/test_stereo.py`, `assets/audio/analysis/stereo_eval.json`.
Rodar: `blender -b --factory-startup --python scripts/audio/test_stereo.py -- base coh` (~6 min, 6 faixas).

## API (`stereo.py`)
- `pan_curves(x_lr, sr, fps=10, variant='coh')` -> `{canal: dict(pan[-1..1, NaN sem energia], width[0..1], energy, conf, valid)}`; canais kick/snare/hat/bass/vocal/lead. Variantes: `base`, `coh` (peso por coerência L/R², padrão), `thr` (implementada, não medida: modo econômico).
- `static_summary(curves)` -> pan/width médios ponderados por energia + fração ativa por canal.
- `band_curves(x_lr, sr, [(lo,hi)], fps)` -> mesma medida só por banda (gabarito nos stems).
- Pan = (ΣeR−ΣeL)/(ΣeR+ΣeL) com máscara HPSS suave por banda; largura = 1 − coerência de fase L/R (independe do pan).

## Resultado (6 faixas; stems TODOS estéreo, nenhum mono)
Média sobre faixas: MAE do pan / corr da curva / erro do pan médio estático.
| canal | base | coh |
|---|---|---|
| kick | .014 / .53 / .006 | .015 / .51 / .007 |
| snare | .070 / .55 / .019 | .066 / .56 / .019 |
| hat | .044 / .74 / .021 | .043 / .74 / .017 |
| bass | .036 / .48 / .015 | .032 / .51 / .012 |
| vocal | .058 / .67 / .012 | .056 / .68 / .011 |
| lead | .117 / .71 / .049 | .126 / .68 / .037 |
Média geral MAE .057 vs .056; estático .020 vs .017 (diferença pequena; `coh` ficou como padrão).
Largura (GT vs est, base): estimada tende a superestimar em canais quase mono (kick/bass/vocal Mambo: GT ~0, est 0,1–0,2); ok em hat/lead (±0,1).
Por faixa: `stereo_eval.json` (`variants.<v>.<faixa>.<canal>`).

## Leitura
- Pan MÉDIO estático: erro ≤ 0,02 em kick/snare/hat/bass/vocal (0,04 no lead) → confiável. A maioria dos GT tem pan perto de 0 (stems quase centrados); os que fogem (Private Idaho kick/bass −0,11, Mambo lead +0,19, Love Missile voz +0,14) são acertados em sinal.
- Curva dinâmica: MAE baixo (≤0,07) mas corr só 0,5–0,7 porque o GT varia pouco (std 0,01–0,25): é útil como deslocamento lento/ping-pong de hat e lead, não como detalhe quadro a quadro. Lead é o pior (0,12), pois o stem Other mistura tudo.
## Próximo passo
Integrar `static_summary` + `pan` (10 qps) como campos do contrato (`export.py`, coordenador); medir `thr` e a largura de forma calibrada (subtrair viés em canais ~mono) se precisar; testar corr só onde GT std > 0,05.
