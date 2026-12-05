# HANDOFF frente SNARE1 — caixa na mix (2026-12-05, EXPERIMENT; modo autônomo econômico)
Entrega: gabarito de caixa v2 (`assets/audio/analysis/gt_snare_<Nome>_v2.json`, arquivo separado; v1 e kick v2 intactos), `onsets.snare_lr` (opção `snare.lr`, desligada por padrão = tuned9 bit a bit) e `assets/audio/bench/tuned10.json`. **Veredito: NÃO adotar o tuned10 como padrão da exportação**; a meta 0,85 da caixa na mix real não foi atingida nem pôde ser verificada (o gabarito v2 não é validado). Divisão fixa ajuste = Sweet, Candy, Love Missile; teste = Freaky, Mambo, Idaho.

## 1. Auditoria do gabarito v1 da caixa (`test_drums_snare1_audit.py`, `lab/snare1/audit_v1.json`)
v1 está INFLADO (como o do kick) em 5 de 6 faixas. n | eventos/s | intervalo mediano em batidas | fração em tempos 2/4 (tempo 1 = fase de batida com mais kicks v2):
Sweet 223 | 2,98 | 0,49 | 0,47 (histograma por tempo 27/25/28/24 = uniforme, sem backbeat); Candy 66 | 1,21 | 1,52 | **1,00** (0/20/0/19: só 2 e 4; v1 de Candy é plausível); Love Missile 986 | 3,41 | 0,26 | 0,50 (4 abaixo de 90 ms); Freaky 173 | 3,15 | 0,50 | 0,51; Mambo 104 | 1,89 | 0,63 | 0,68 (7 < 90 ms); Idaho 759 | 3,10 | 0,95 | 0,58 (104 < 90 ms). Hat/sibilância/vazamento entram como "caixa" (histograma uniforme por tempo = colcheias/semicolcheias).

## 2. Gabarito de caixa v2 (`test_drums_snare1_feat.py` -> `lab/snare1/gtpool.json`; `test_drums_snare1_gt.py`)
No stem de bateria: candidato = pico do fluxo 1,5–8 kHz (>= 0,4 do topo); CORPO: subida 150–300 Hz >= limiar por faixa (Otsu da faixa, recortado 25–38 dB; a caixa tem corpo, kick/hat vazam com corpo menor e tilt maior); RUÍDO: tilt (dB 1,5–5 kHz menos 8–16 kHz) >= 0 (hat tem tilt negativo); gap 90 ms + supressão por vizinho mais forte (250 ms, 1,25x); latência −2 ms medida no bench.
- **Bench sintético solo (verdade exata, tol. 50 ms): P 1,00 / R 0,945 / F1 0,972, erro mediano −2 ms.** O bench NÃO discrimina limiares (saturado, silêncio digital): os limiares reais foram escolhidos por plausibilidade musical.
- Contagens v1 -> v2 (eventos/s | intervalo em batidas | 2/4): Sweet 2,98 -> 1,31 | 0,75; Candy 1,21 -> 0,97 | 1,23 | 0,88; Love Missile 3,41 -> **0,21** | 2,01 (muito esparso: pode estar sub-detectando); Freaky 3,15 -> 0,47 | 2,01 | 1,00; Mambo 1,89 -> 0,85 | 1,0; Idaho 3,10 -> 0,86 | 2,0 | 0,76 (picos limpos em 2 e 4, 66/85). 0 intervalos < 90 ms.
- Concordância com v1 (fração dos v2 a < 50 ms de um v1): Sweet 0,93, Candy 0,47, Love 0,97, Freaky 1,0, Mambo 0,87, Idaho 0,96; **cobertura do v1 pelo v2 só 0,06–0,41**.
- **NEGATIVOS/ressalvas:** (i) critério de sustento (energia a +200 ms) derrubou as caixas secas do Candy (v1 corretas) e foi retirado; (ii) em Candy o v2 só concorda 47 % com o v1, que lá é muito plausível (2/4 perfeito) — o v2 é conservador mas NÃO validado; (iii) limiar absoluto de corpo é frágil (Love Missile tem caixa com corpo ~44 dB, Idaho 64–68 dB): por isso Otsu por faixa. **Promover a CANON só após escuta do usuário** (bip nas caixas v1 x v2 em Sweet/Love Missile/Candy).

## 3. Detector `tuned10` (`onsets.snare_feats`/`snare_lr`; `test_drums_snare1_pool.py`, `test_drums_snare1_lr.py`, `test_drums_eval_snare1.py`)
Pool frouxo de H[1] -> p = sigmoide(w·x) -> p >= 0,4 -> supressão por vizinho [0,2 s; 1,1x]. Atributos: act, gv, body (subida 150–300 Hz), babs, tilt, sus, nb (fração de bandas 1/4 oit. em 1–8 kHz que sobem >= 6 dB), kk/hh (ativações NMF de kick/hat), gridc (distância à meia-batida com teto 0,3, o prior de backbeat limitado; sem fase de compasso), body*act. Treino só no ajuste contra o v2 (L2 3). Kick e hat idênticos ao tuned9 (kick v2 0,837/0,818; hat 0,885/0,856, conferido).
| F1 caixa | tuned9 | tuned10 |
|---|---|---|
| mix ajuste vs **v2** | 0,221 | **0,378** |
| mix teste vs v2 | 0,327 | 0,369 |
| mix ajuste vs v1 | 0,817 | 0,257 |
| mix teste vs v1 | 0,796 | 0,397 |
| bench treino / teste (todos) | 0,846 / 0,796 | **0,880 / 0,916** |
| bench teste, só acompanhados | 0,763 | 0,933 |
Erro de tempo mediano no bench: 1,1 ms. Por faixa vs v2 (t9 -> t10): Sweet 0,47->0,31; Candy 0,43->0,44; Love 0,11->0,40; Freaky 0,23->0,31; Mambo 0,55->0,44; Idaho 0,32->0,37. LOFO no ajuste: 0,16 (sobreajuste forte com 3 faixas e rótulos ruidosos).
**Leitura honesta:** o bench (verdade exata) melhora bastante (+0,03 treino, +0,12 teste), mas na mix real o tuned10 despenca contra o v1 (0,80 -> 0,26/0,40) e só sobe contra o v2 até 0,38 (longe de 0,85). O v2 conservador é um alvo que a mix não reproduz bem (rótulos do stem x atributos da mix; poucas faixas) e não está validado; o v1 é o que dá 0,80. Conclusão: **não há evidência de que a caixa real melhorou**; a melhora do bench pode ser real (a restrição de corpo/tilt funciona em sintético).

## Recomendação / próximos passos
1. Escuta do usuário: bip v1 x v2 da caixa em Sweet, Love Missile, Candy (decide qual gabarito vale). Sem isso, manter o tuned9 na exportação.
2. Se o v2 for aprovado: mais faixas de ajuste (só 3), fase de compasso (downbeat de `music.py`, não usada aqui) como prior de backbeat limitado, e Love Missile (v2 esparso).
3. Se o v1 de Candy/Mambo (plausíveis) for o bom: gabarito híbrido (v1 nas faixas com backbeat limpo, v2 nas demais) antes de reajustar.
4. tuned4..9, bass.py, export.py, run_export.py, vocal.py, music.py, v1 e kick v2 intactos. Caches fora do Git: `lab/snare1/`.
