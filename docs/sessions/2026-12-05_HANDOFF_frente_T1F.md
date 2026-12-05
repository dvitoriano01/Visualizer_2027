# Handoff frente T1F — fase do compasso (tempo 1) — 2026-12-05 — EXPERIMENT

Escopo: só `analyser/music.py` e `analyser/structure.py` (+ scripts novos `test_t1f_*.py`). Detector de bateria (tuned4) usado só como diagnóstico, não ajustado (ISSUE-2026-12-05-02).

## Diagnóstico
- **Hey Ya**: o rastreador trava no meio-tempo (79,5 bpm; as batidas caem NA caixa/palma, 77% das batidas com snare, 17% no meio). A regra antiga de dobrar exigia `kick_beat_rate <= 0,6`, mas o detector de kick é ruidoso (82% das batidas) e a regra nunca disparava. Resultado: o compasso de 4 batidas rastreadas = 2 compassos reais, e o bip do UM caía na caixa e aparecia só a cada 3 s ("falta" + "está no snare").
- **Turn the Lights Off / Psycho / Falco**: trechos curtos de fase diferente (7/1/3 saltos), todos de evidência fraca (0,7–1,2 por compasso) ou sem bateria detectada (Turn 0–29 s): saltos espúrios pelo Viterbi com eps 0,03.

## Mudanças (todas com parâmetro)
1. `music.tempo_octave`: novo ramo de dobra (`SNARE_MID_MAX=0,3`, `KICK_MID_MIN=0,5`; `SNARE_MID_MAX=-1` desliga): snare >=0,75 nas batidas E <=0,3 no meio E kick >=0,5 no meio => meio-tempo. Hey Ya 79,5 -> 159,0 bpm (o real é ~159). Das 12 faixas em cache só o Hey Ya dobra.
2. `structure.MIN_SEG_BARS=8`: trecho de fase constante < 8 compassos é absorvido pelo vizinho mais longo (`_merge_short`). Só troca de fase com evidência sustentada. `None` desliga.
3. `structure.MIN_ADV=1,5`: trecho de fase diferente da dominante precisa ganhar >= 1,5 de evidência por compasso sobre a fase dominante, senão volta à dominante (continuidade: sem bateria o UM não pula nem some). `None` desliga. Limiar escolhido olhando 5 trechos (Falco 0,69, Psycho 1,15, Usher 1,05 espúrios; Hey Ya 4,6 real) — poucos pontos, risco de sobreajuste.
4. Pistas de backbeat/baixo/acorde: JÁ existiam (`drum` par/ímpar, `bass`, `harm`, `nov`); não mudei pesos. Em 4/4 o UM não cai na caixa agora no Hey Ya (snare no UM 0,47 -> 0,20 dos tempos 1 vs 0,47 em qualquer batida).

## Medidas (`test_t1f_eval.py`, cache `test_t1f_cache.py`; saída `assets/audio/analysis/t1f_eval_base.json` x `t1f_eval_adv.json`)
| Faixa | antes (saltos / snare no UM) | depois |
|---|---|---|
| Hey Ya | 5 / 0,65 (beats a 79,5 bpm) | 0 / 0,20 (159 bpm, UM a cada 1,51 s) |
| Falco | 3 / 0,57 | 0 / 0,41 |
| Turn the Lights Off | 7 / 0,38 | 0 / 0,45 (sem bateria detectada até 29 s: fase por continuidade) |
| Psycho Killer | 1 / 0,28 | 0 / 0,19 |
| Sweet, Blue Monday, Mambo, Ja Rule, Usher | F 1,00 | idênticos |
| Candy 0,87; Idaho 0,988->0,991 (regressão ponta a ponta, test_music_regress); Shoop 0,00 (1x3 conhecido, não tocado) | | |
Regressão ponta a ponta 0,965 (igual); `test_music_structure` (Sweet editada, recuperação de cortes) idêntica; `test_music_meter` (3/4 editadas) idêntico.

## Limites honestos
- Sem gabarito numérico para as 4 faixas: a verdade é a escuta. Métricas acima são proxies (saltos, snare no UM). A **escuta7 decide**.
- Falco: ainda 89 bpm e UM a cada 2,69 s; se o usuário ainda ouvir "falta", é provável que seja o mesmo meio-tempo (kick em 92% das batidas E 80% no meio, snare não prova); decisão de oitava fica para a escuta.
- Hey Ya: restou a ambiguidade 1x3 (fase entre 2 batidas) — nenhuma pista separa de forma consistente (PROGRESSO_FABLE_A 08:10).

## Escuta nova (`lab/escuta7/`, local, fora do Git; 20 s, mesmos trechos da escuta2; música -12 dB + bip agudo 2,5 kHz só no UM)
- `04_heyya_tempo1.wav` (esperado: bip a cada compasso real, nunca na palma/caixa)
- `05_falco_tempo1.wav` (sem saltos; bips a cada 2,69 s: pode ainda "faltar")
- `06_turnlights_tempo1.wav` (sem deslocamento)
- `07_psycho_tempo1.wav` (sem deslocamento)
Perguntas A/B/C sugeridas por faixa: (A) bip no UM certo e constante, (B) bip regular mas na batida errada, (C) ainda falta/pula.
Regenerar: `blender -b --factory-startup --python scripts/audio/test_t1f_listen.py` (precisa do cache `lab/t1f/*.pkl`).

## Adendo: Turn The Lights Off, bip salta ~14,7 s da faixa (escuta7: Hey Ya, Falco, Psycho OK)
- **Não é corte de edição no arquivo** (test_t1f_cut.py: sem salto de amostra nem de fluxo espectral; o padrão rítmico repete com período 1,82 s: 10,08/11,90/13,72/15,54/17,36). **Também não é troca de fase do compasso** (saltos 0).
- **Causa: deslize da grade do rastreador DP numa intro sem bateria detectada.** Entre 13,25 e 15,3 s há 5 batidas a 0,40–0,42 s (esperado 0,455) e a grade seguinte fica ~meia batida adiantada; intervalo de UM 1,63 s ali. Suporte de pulso (kick+snare): grade anterior estendida 2,46; grade rastreada depois 0,27; confirma que a anterior é a correta.
- **Correção**: `tempo.regularize(beats, pulse, ratio=...)` (corridas regulares separadas por trecho irregular <= 8 intervalos, desalinhadas > 0,15 período; vence a de maior suporte de pulso; refaz a outra na grade vencedora). Com `ratio=1.0` o Turn fica com UM constante (1,80–1,82 s, 0 saltos, 0 batidas fora do período). **NÃO ligada ao `analyse_music`**: ligada, piorava Mambo (F 1,00→0,20), Idaho e Ja Rule (grade real legitimamente irregular); com `ratio=3` protege essas faixas mas deixa de corrigir o Turn (suporte 1,54 x 0,92, sem separar de forma segura de Idaho/Psycho). Sem critério geral seguro, não generalizei (risco de sobreajuste). Saída por enquanto: ajuste manual/por faixa ou critério melhor (ex.: consistência do padrão rítmico de 1 compasso).
- `lab/escuta7/06_turnlights_tempo1.wav` regenerado com a grade corrigida (EXPERIMENTAL, test_t1f_listen_turn.py). Quando o usuário ouvir: se o bip ficar contínuo, a hipótese de deslize de grade está confirmada.
- Ressincronização se fosse corte no arquivo: não aplicável aqui.

## T1G — critério geral de deslize de grade (LIGADO ao `analyse_music`; `music.SLIP_FIX` / `tempo.SLIP_ON` desligam)
- **Por que `regularize` quebrava**: Mambo (desvio de fase 0,45 = meio-tempo, só 2 intervalos irregulares, corridas com bateria forte 8,8/4,0), Idaho (1 intervalo irregular por caso, fase real mudando, suporte 6,8/2,7), Ja Rule e Psycho (trechos irregulares de sinais mistos, swing/ruído; bateria forte). São variações legítimas de fase/ritmo, não uma compressão de batidas numa região sem bateria.
- **Critério (`tempo.slip_fix`, todos os itens)**: (a) entre duas corridas regulares, trecho (<= 8 intervalos) com >= 3 intervalos SEGUIDOS do mesmo sinal desviando > 5% do período global, corridas de mesmo período (|dP| < 3%: tempo constante) e desalinhadas > 0,15 período; (b) região de baixa confiança: suporte de pulso médio das duas corridas < 0,25 x média do envelope de pulso da faixa, E a grade (anterior estendida ou seguinte para trás) tem suporte pulso+banda larga >= 1,5 x o das batidas rastreadas no trecho. Vence a de maior suporte; a outra é refeita nela.
- **Medido** (`test_t1g_diag.py`, `test_t1g_eval.py`, 12 faixas em cache): só o Turn dispara (5 intervalos de -9% seguidos, suporte 1,5/0,9 vs média 16; grade estendida 10,2 x rastreada 3,1). As outras 11 (Sweet, Blue Monday, Hey Ya, Falco, Psycho, Mambo, Ja Rule, Usher, Candy, Idaho, Salt) saem com batidas IDÊNTICAS (a mais próxima, Ja Rule, passa em (a) mas falha em (b)). Regressão ponta a ponta 0,965 (igual: Sweet 1,00 / Candy 0,87 / Mambo 1,00 / Idaho 0,991).
- **Turn pelo caminho de produção** (`test_t1g_listen.py`): UM a cada 1,80-1,82 s, 0 saltos; `lab/escuta7/06_turnlights_tempo1.wav` regenerado (produção, não experimental). Sobra 1 trecho de 4 batidas a 0,51 s (28,1-29,6 s) não corrigido (corrida vizinha já não é de baixa confiança); não gera salto de UM.
- **Limites**: critério calibrado com 1 caso positivo (Turn) e 11 negativos; não validado em bench sintético de grade (tempo constante, bateria forte: (b) deveria barrar). A escuta7 decide.
- **T1G-b (deriva, escuta do usuário: "vai adiantando")**: causa = período do slip_fix pela MEDIANA dos intervalos (quantizada em 10 ms: 0,450 s no lugar de 0,4553 s real = 1,2% curto, ~0,3 s de deriva em 25 s; UM 1,82 -> 1,80 s). Correção geral: período = inclinação do ajuste linear das batidas da corrida e âncora no valor ajustado; suporte tolerante (max em +-10 ms); (b) passa a decidir entre as DUAS grades (anterior estendida x seguinte, margem >= 1,2; o trecho rastreado sempre ganha porque o DP escolhe máximos). Resultado: UM do Turn 1,82 s constante (10 compassos, 0 saltos, sem deriva); 11 faixas idênticas; regressão ponta a ponta ver log (0,965). `06_turnlights_tempo1.wav` regenerado.
