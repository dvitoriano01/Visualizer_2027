# HANDOFF frente KICK5 — kicks perdidos (Mambo e 808) e periodicidade (2026-12-05, EXPERIMENT; modo autônomo econômico)
Resultado: **NEGATIVO; nenhuma mudança em `onsets.py`, sem `tuned10k.json`** (critério de adoção não atingido). tuned4..9 e gabaritos intactos. Tudo offline sobre os caches KICK3/KICK4 (`lab/kick3/pool.json`, `lab/kick4/pool808.json`) + `lab/kick5/beats.json` (batidas do `tempo.track` dos casos sem cache; fora do Git). A base offline reproduz o tuned9 exato (0,837/0,818, bench 0,969/0,920, 808 val 0,542).

## Diagnóstico (`test_drums_kick5_diag.py`, log `lab/kick5_diag.log`)
Onde cada kick do gabarito é perdido (fora do pool / dentro mas escore < limiar / aceito mas apagado pela supressão por vizinho):
| arquivo | gt | acertos | fora do pool | escore baixo | supressão |
|---|---|---|---|---|---|
| Mambo | 52 | 33 | **0** | **19** | **0** |
| Sweet / Candy / Love Missile | 107/71/468 | 91/65/369 | 1/0/0 | 15/6/94 | 0/0/5 |
| Freaky / Idaho | 61/506 | 54/375 | 0/0 | 7/82 | 0/49 |
| 808 val (longo_1, sint_1, sem_baixo_1) | 48/64/59 | 17/27/23 | 1/1/1 (t=0,0 s, borda) | 30/35/35 | 0/1/0 |
- **Causa dominante = escore (o pool tem recall ~100 %; a supressão quase não atua; no Idaho 49 sim, é o único caso).** Portão/pico NMF NÃO é o problema: os perdidos estão no pool. Pico por fluxo 40–120 Hz adicional não traria nada (já 0 fora do pool no Mambo e nos 808, exceto o t=0 s).
- Mambo: 19 perdidos, 18 deles numa seção contínua 10,4–21,6 s com espaçamento ~0,61 s (1 batida). Mediana dos atributos perdidos vs acertos: gv 0,09 vs 0,74 (sem fluxo na banda do kick), act 0,55 vs 0,98, rise 0,30 vs 0,60, dcen 0,38 vs 0,84, dec 0,52 vs 0,16 (cauda longa), jump2 0,05 vs 0,72. pA 0,06–0,39, pB 0,17–0,61 (limiar 0,65/0,7). Ou seja: pulsos graves fracos/longos sem ataque de sub; pode ser ambiguidade do gabarito v2 (conga/surdo) e não um erro do detector — depende da escuta.
- 808 val: pB 0,3–0,6 nos perdidos (mesmo padrão: ativação baixa por cauda do kick anterior).

## Correção testada: periodicidade (`test_drums_kick5_per.py`, `lab/kick5_per.log/.json`)
1. **Apoio por aceito**: candidato rejeitado com max(pA,pB) ≥ pth e a m×período-local de batida (m ∈ {1}, {1,2}, {1,2,4}, {0,5,1,2}; tol 30/50 ms) de um kick ACEITO é aceito (1–3 iterações; supressão refeita). Melhor (pth 0,5, tol 30 ms, m=1, 1 it): ajuste 0,837→**0,850**, teste 0,818→**0,812**, bench treino 0,969→0,956, bench teste 0,920→0,923, 808 val 0,542→0,534, Mambo 0,710→0,695. Limiares mais frouxos pioram o teste (0,795–0,808) e o bench de treino (0,93–0,95). **Reprova**: teste não sobe, bench de treino cai 0,013.
2. **Cadeia** (candidato com vizinhos candidatos a ±1 batida dos dois lados, ou 2 do mesmo lado): pior em tudo (pth 0,5: ajuste 0,845/teste 0,814/Mambo 0,71 = ganho nulo; pth ≤ 0,45 teste 0,78–0,81, Mambo cai a 0,55–0,68). A periodicidade é compartilhada por baixo/percussão não-kick, não discrimina.
3. LOFO: não rodei LOFO completo porque a regra falhou já na seleção pelo ajuste/teste; com 1 melhor configuração no ajuste (+0,013) e teste −0,006, não há o que validar. Mambo não melhora porque na seção perdida não há kick aceito para apoiar (bootstrap impossível) e a cadeia admite falsos periódicos.

## Conclusão e próximos passos
- Para subir o Mambo/808 é preciso um atributo que meça "pulso grave sem ataque" (o gabarito v2 usa subida ≥ 9 dB num envelope de 12 ms), p.ex. fluxo de energia 40–120 Hz com subtração da cauda exponencial prevista do kick anterior (já sugerido no KICK4), alimentando um novo modelo — não periodicidade. Só vale a pena depois da escuta do usuário confirmar se esses 18 pulsos do Mambo (10,4–21,6 s) são kicks de fato.
- Meta 0,85 segue aberta (ajuste 0,837, teste 0,818); não travar nisso (CANON do Audio Analyser).
