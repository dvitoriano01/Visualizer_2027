# HANDOFF frente KICK3 — recall/precisão do kick na mix (2026-12-05, EXPERIMENT; modo autônomo econômico)
Divisão fixa: ajuste = Sweet, Candy, Love Missile; teste = Freaky, Mambo, Idaho; juiz = bench sintético. Gabarito v2. Escolha só pelo ajuste (+ restrição do bench). tuned4..7 e gabaritos intactos; snare/hat idênticos.

## Resultado: `assets/audio/bench/tuned8.json` (kick por escore logístico)
| F1 kick | tuned7 | tuned8 |
|---|---|---|
| mix ajuste | 0,730 | **0,843** |
| mix teste | 0,759 | **0,814** |
| bench treino / teste | 0,952 / 0,908 | **0,968 / 0,910** |
Por faixa tuned7 → tuned8: Sweet 0,82→0,88; Candy 0,99→0,95; Love Missile 0,67→0,82 (P 0,89 / R 0,76); Freaky 0,44→0,84 (P 0,98 / R 0,74); Mambo 0,47→0,74 (P 0,91 / R 0,62); Idaho 0,83→0,82. Erro mediano no bench 1,2 ms. **tuned8 vence no ajuste sem piorar o bench** (restrição: treino ≥ 0,93, teste ≥ tuned7 − 0,01). Meta 0,85: ajuste 0,843 (quase), teste 0,814 (não); Mambo (recall 0,62) e Idaho são os que faltam. Não troquei o padrão do run_export (decisão do coordenador). Custo: ~ +2 s por faixa de 4 min? (o pool frouxo calcula atributos de ~600–2900 candidatos; `tempo.track` já era chamado no tuned7).

## O que mudou no código
- `onsets.py`: nova `kick_lr` + opção `kick.lr` (desligada por padrão; tuned4..7 inalterados, o bench do tuned7 reproduz 0,952/0,908). Pool frouxo (limiar local k 1, piso 0,06, sem portão de banda) → atributos → p = sigmoide(w·x) → p ≥ th → supressão por vizinho mais forte usando p.
- Atributo-chave NOVO **dcen** (queda de altura): centroide log-frequência 30–160 Hz em 0..+20 ms menos o de +50..+100 ms (oitavas). Kick varre para baixo (mediana 0,5–1,0 oitava nas 5 faixas), nota de baixo/vazamento ~0 (−0,2…0,1) — separa kick de baixo SEM modelo de notas (o veto do Basic Pitch segue NEGATIVO) e recupera kicks fracos (Freaky/Mambo "perdidos" tinham dcen 0,5). Outros: act, gv (portão de banda como atributo, não corte), clk, rise, rel (pico do sub acima da mediana local ±2 s), cvar (variação do centroide), gridc (distância à grade limitada a 0,3), dec, sn.
- Scripts: `test_drums_kick3_feat.py` (extrai UMA vez o pool + traços; cache `lab/kick3/pool.json`, fora do Git), `test_drums_kick3_rules.py` (regras/grade sem áudio), `test_drums_kick3_lr.py` (regressão logística treinada SÓ no ajuste, varre th/ns, LOFO no ajuste). Avaliação real: `test_drums_eval_q1b.py` e `test_drums_bench.py` (conferem exatamente o offline).

## Diagnóstico (pool frouxo: recall do pool 0,99–1,00 em todas; tuned7 só 0,37–0,44 em Freaky/Mambo)
- Freaky: kicks perdidos coincidem com snare (sn 0,8) e têm subida pequena (rise 11,7 < 12 dB): a regra rise_db do tuned7 os cortava. Mambo: sub alto constante, subida 10 dB.
- Regras simples (sem aprendizado): `dcen ≥ 0,2` no lugar de rise_db (rise 6, gv0 0,2): ajuste 0,723 (sem ganho), teste 0,761, Freaky 0,89; `rise ≥ 25 OU dcen ≥ 0,15` + bônus: ajuste 0,771/teste 0,748. A combinação aprendida foi o que moveu o ajuste (0,73→0,84) — Love Missile 0,67→0,82.

## Negativos / ressalvas
- **Grid ilimitado** (`grid` ×4 sem teto): ajuste 0,855, teste 0,860, mas bench cai (0,919/0,896 < tuned7): o rastreador de batida erra no bench sintético e a grade pesa muito (peso −4,9). Guardado como `tuned8_grid.json` (th 0,7, ns 0,3/1,1; NÃO é o escolhido). O `gridc` (teto 0,3) mantém o bench e custa ~0,04 no teste. Sem nenhum termo de grade: ajuste 0,78, teste 0,80, bench 0,97/0,94.
- L2 forte (30): sem ganho (0,839/0,79). `gridd` (teto 0,15): ajuste 0,795.
- Honestidade: LOFO dentro do ajuste (treina em 2 arquivos, prediz o 3º) ≈ 0,77 — com só 3 arquivos de treino há sobreajuste moderado; o teste (0,81–0,86) é a medida não vista. Rótulos = gabarito v2, ele próprio um critério NÃO validado pela escuta do usuário (pendente), e dcen/rise são do mesmo "mundo" do v2 (circularidade parcial; o bench de verdade exata melhora, 0,952→0,968).
- Pesos treinados com um pool que incluía a união com os picos do tuned7; o detector real usa só o pool frouxo — a diferença é nula (conferido: 0,843/0,814 reais = offline).

## Recomendação
1. Se o coordenador aceitar, ligar `tuned8` na exportação (kick); snare/hat idênticos. Rodar a escuta do usuário com o kick do tuned8 (Freaky/Mambo/Love Missile).
2. Mambo (recall 0,62): percussão grave tipo conga/surdo pode ser ambiguidade de gabarito; ver escuta.
3. Mais faixas no ajuste (e gabarito v2 validado) reduzem o sobreajuste dos pesos; retreinar com `test_drums_kick3_lr.py` é barato (segundos).
