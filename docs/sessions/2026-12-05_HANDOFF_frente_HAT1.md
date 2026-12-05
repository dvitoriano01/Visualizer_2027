# HANDOFF frente HAT1 - hi-hat (closed/open/roll) treinado no GT1 (2026-12-05, EXPERIMENT)
Regras lidas: ISSUE-2026-12-04-02 e ISSUE-2026-12-05-02. Treino SO no treino do GT1 (96 mixes), escolha SO na validacao (24, Love Missile: gmd+pop, SEM rolls), teste (36) rodado UMA vez. Nenhum gabarito heuristico.

## O que foi feito
- `scripts/audio/analyser/hat2.py`: `detect_hat(x, sr, beats=None, x_lr=None, params)` -> eventos `hat_closed|hat_open|hat_roll` (t, p, p_open, p_roll). Coeficientes `assets/audio/bench/hat2.json`.
- Estagio A (so frequencia 6-16 kHz, STFT 11,6 ms/hop 2,9 ms): fluxo (SuperFlux), nivel/ataque por banda, decaimento 26-400 ms (open x closed), planura, tilt, largura estereo (lateral), regularidade/densidade -> pA (GBDT numpy). Pool: picos de fluxo, gap 18 ms: recall do pool 1,00 (treino) / 0,998 (val), erro de tempo mediano +2 ms (compensado).
- Estagio B: pA + grade (desvios p/ 1/16, 1/24, 1/32, 1/48, 1/12), perfil por posicao da faixa, repeticao +-1/4,1/2,1 batida e 1 compasso -> 3 GBDTs: det, open, roll. pA do treino out-of-fold (4 dobras).
- Rotulagem do treino: 1 candidato por hat verdadeiro (o mais proximo); duplicatas dentro de 35 ms = peso 0 (1a tentativa sem isso dava val 0,54: duplicatas viravam FP). Neutros (hat_pedal/ride/crash) peso 0.
- Scripts: `hat2_prep.py` (cache lab/hat2/feat), `hat2_fit.py` (fit | teste), `hat2_acc_check.py`, `hat2_listen.py`. Escolhido na val: limiar det 0,3, gap de fusao 40 ms, open 0,3, roll 0,7 (ver ressalva).

## TESTE GT1 (36 arquivos, F1 +-50 ms; beats = tuned4 do pipeline; `assets/audio/gt1/hat2_teste.json`)
- **Hat geral F1 0,888** (P 0,896 / R 0,879); +-33 ms 0,880; erro de tempo mediano +0,2 ms. Linha de base: tuned4 0,47, tuned9 0,74. **Meta CANON (>= 0,85) atingida no GT1.**
- Recall por rotulo: closed 0,896; open 0,955; roll 0,641 (rolls detectados, mas a fusao de 40 ms os reduz).
- Por genero: gmd 0,813 / house 0,930 / pop 0,921 / trap 0,896. Por acompanhamento: Freaky 0,874 / Mambo 0,898.
- Por nivel da bateria: +3 0,925; 0 0,934; -3 0,887; -6 0,834; -9 0,894; -12 0,755.
- **Hats falsos/min no acompanhamento sozinho** (sem bateria): Freaky 2,6; Mambo 12,2 (quase tudo closed; pratos/shakers/sibilancia).
- **FRACO: o ROTULO do rotulo.** Entre os hats achados, o rotulo correto: closed 0,98; **open 0,26; roll 0,08** (matriz em `matriz_rotulos`). Detectar o hat e bom; classificar aberto/rolo NAO. Causas: val sem nenhum roll (limiar de roll nao foi escolhido com dados) e poucos open (348); abertos no GMD tem decaimento curto. Nao usar o rotulo open/roll para animar ainda.
- **Dependencia de grade:** o modelo foi treinado com batidas; sem `beats` (modo degradado) F1 cai a 0,26 (os atributos de grade ficam neutros e o modelo nao viu isso no treino). **Sempre passar beats.** Proximo: treinar com 50% das amostras sem grade.

## CHECAGEM REAL (sem ajuste) lab/escuta10/<faixa>_hat2.wav (musica -18 dB + bip 2,5 kHz por hat; `info_hat2.json`)
Sweet 35-50 s: 52 hats (1,6/batida, 47 closed, 5 open); Mambo 8-23 s: 20 (0,54/batida; Mambo e 74 BPM meio-tempo: esperado ~1-2/batida, pode estar perdendo); Candy 7,5-22,5 s: 5 (0,2/batida; suspeito de pouco). Escuta do usuario decide; sem ela, nao promover a CANON. Suspeita: o treino so tem timbres sinteticos NOSSOS + acompanhamento real; hats reais de Mambo/Candy podem estar fora da distribuicao.

## Limites honestos
Val so gmd+pop sem roll/open abundante; escolha de roll/open sem lastro. O GT1 e sintetico (kits nossos). O teste foi rodado uma vez (a variante sem grade e so diagnostico). Nada de onsets/pipeline/kick2/snare2/tuned* foi alterado; GT1 so leitura. Caches: lab/hat2 (fora do Git); logs fit2.log, teste.log, acc.log, listen.log. Decisoes abertas: escuta de lab/escuta10; integrar hat2 ao pipeline (exige beats); retreino com val mais rica (rolls) e amostras sem grade.
