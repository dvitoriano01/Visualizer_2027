# Handoff frente SEC1 — seções (fronteiras e rótulos) em faixas longas — 2026-12-05

Modo econômico: features em cache (pickle fora do Git), varreduras em lote, só DSP. Gabarito de fronteiras = troca do conjunto de stems ativos persistente por 2 compassos (`bar_activity` de `assets/audio/analysis/gt_*.json`: Freaky 1, Love Missile, Mambo, Private Idaho = 35 fronteiras; Candy Shop não tem nenhuma) + Sweet (fronteiras 8/16/24 e rótulo por compasso, `test_music_sections_timbre.py`). Acerto = ±1 compasso.

## Resultado (fronteiras acertadas / 35, e estimadas que acertam / total estimado)
| Faixa | antes (k=4) | depois (k=2 + contraste 0,25) |
|---|---|---|
| Freaky 1 | 2/4 (2/4) | 3/4 (3/5) |
| Love Missile | 6/13 (6/14) | 9/13 (9/18) |
| Mambo | 2/2 (2/5) | 1/2 (1/4) |
| Private Idaho | 7/16 (7/16) | 9/16 (8/20) |
| **Total** | **17/35 (17/40)** | **22/35 (21/49)** |
| Sweet | principais 2/3, rótulo 0,90 | principais 3/3, rótulo 0,95 |

Sem o contraste (TIMBRE_W=0, k=2): 23/35 (22/51), Mambo 2/2, mas Sweet rótulo 0,75 → mantido 0,25. Falsos positivos (estimadas que não acertam): 23 → 28; a taxa de precisão fica igual (0,42), isto é, o ganho vem de uma fronteira a mais por faixa, não de filtrar melhor. **Meta >25/35 sem aumentar FP NÃO atingida**; a única alavanca que passou de 25 foi afrouxar limiar/distância (pct60, gap3: 27/35 mas 38 FP).

## O que mudou
`analyser/structure.py`: `NOV_K = 2` (meia-largura do kernel de novidade; antes fixo em 4) e `bar_novelty(k=None)`; `beat_features` ganhou `bands` (6 bandas, nível) e `bflux` (6 bandas, densidade de ataques), aditivos, sem uso por padrão. API e formato de saída intactos. Reverter = `NOV_K = 4`.
Testes: `test_music_sections_cache.py` (cache das features), `test_music_sections_sec1.py` (varredura r1..r4, saídas `assets/audio/analysis/sections_sec1_r*.json`), `test_music_sections_timbre.py` (corrigido o glob que pegava `gt_drums_*`/`gt_escuta_*` e quebrava).

## Negativos (3 ideias sem ganho, parada pela regra)
- (a) Autossimilaridade + kernel xadrez (cos/euclidiana, gaussiano ou não, escalas 2/4/8/16 e somas): melhor 21/35 (euc 2+4) com 20/51; nada passa do diff simples de k=2.
- (b) Canais por banda (nível e densidade de ataques por 6 bandas, como proxy de presença de bateria/baixo/voz; NÃO usei `vocal_activity`/`bass_activity` do export: só leitura e o `analyse_structure` só recebe x/sr/batidas): 11–19/35, sempre pior que sem eles.
- (c) Bônus de grade de frases 4/8/16 antes dos picos: igual ou pior e com mais estimadas (17–23/35, até 73 estimadas).
- Kernel k=3/6/8: pior que 2; produto geométrico de escalas: 18–21/35.
Risco: k=2 escolhido nos mesmos 4 faixas (melhora em 3, Mambo cai 1 de 2); validar numa faixa nova com fronteiras anotadas por escuta antes de promover a CANON.

## Regressão
`test_music_regress.py`: F médio 0,965 (Sweet 1,00; Candy 0,87; Mambo 1,00; Idaho 0,991), idêntico ao anterior.
