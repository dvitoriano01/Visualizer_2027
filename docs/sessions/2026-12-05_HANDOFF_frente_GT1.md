# HANDOFF — Frente GT1: gabarito de bateria INDEPENDENTE (2026-12-05)

Status: **EXPERIMENT** (gabarito pronto para medir; nada de detector foi ajustado). Regras lidas antes: ISSUE-2026-12-04-02 e ISSUE-2026-12-05-02
(andamos em círculo ajustando kick/caixa contra gabaritos heurísticos). O GT1 é a régua exata que faltava: **tempo e rótulo de cada evento
são conhecidos por construção**, nada sai de NMF, limiar ou stem separado.

## O que é
Misturas controladas com complexidade de mix final L/R:
- **Bateria humana:** grooves do GMD (Magenta, MIDI, CC BY 4.0; `reference/datasets/groove/`, 1.150 MIDI + `info.csv`). O E-GMD contém as
  MESMAS performances re-tocadas em 43 kits (mesmos MIDI); usamos o MIDI do GMD (menor) e os NOSSOS kits no lugar dos kits Roland.
- **Bateria programada** (o que o GMD não tem): house/techno 4x4 (clap no 2 e 4, hat aberto no contratempo, contratempos de clap, intro com
  kick grave sem ataque), trap/hip-hop (808 longo monofônico com glide e notas, caixa/clap no 3 em meio-tempo, hats em rolo 1/24, 1/32, 1/48),
  pop eletrônico (kick sincopado, caixa+clap em camada no 2/4, ghost notes, virada com toms, build-up 8→16 avos), dnb (two-step, ghosts, virada).
- **`kick_soft`:** intro de house (50%) e pop (40%) e 30% dos GMD (kicks dos 4 primeiros compassos) — sorteio por arquivo.
- **Em todos:** viradas, ROLLS de caixa/clap acelerando (4→8→16→32 avos com crescendo) em build-ups antes de um drop (crash + volta do kick),
  ghost notes, `kick_soft` (pulso grave sem ataque, rampa 8–20 ms, sem clique — como Mambo 8–23 s), 808 longo.
- **Timbres:** kits sintéticos NOSSOS (`gt1_kits.py`, 11 kits por semente: varia timbre, afinação, decaimento, clique, drive; clap = rajadas
  de ruído sem tom, distinto da caixa). Pack real do usuário: `--kit pack:<pasta>` (ver abaixo).
- **Acompanhamento real:** soma dos stems Bass + Other (Sweet: Leads) + Vocals das 6 faixas, **sem Drums**. A bateria toca no BPM do
  acompanhamento (oitava escolhida pelo gênero/BPM original do groove) e em FASE com ele: BPM refinado (±0,6%) e fase pelo pente sobre o
  envelope de onset do stem Drums (Sweet: Metronome) — esse stem serve **só para alinhar**, nunca como verdade. Razão pico/média do pente
  gravada em `acc_alinhamento_pente` (6–14 = bom).
- **Mix:** bateria −12/−9/−6/−3/0/+3 dB (RMS ativo) relativa ao acompanhamento; estéreo (hats ±0,35, claps ±0,15, toms/crash/ride abertos;
  kick/caixa no centro); reverb de sala na caixa/clap/toms (75% dos arquivos, envio −16…−8 dB, RT 0,35–1,1 s); sidechain do kick no
  acompanhamento (55% programados, 20% GMD; 30–60%, release 120–220 ms); master: compressor RMS (2–4:1) + limitador com teto −1 dB.

## Como gerar
```
blender -b --factory-startup --python scripts/audio/gt1_render.py -- [--only teste|validacao|treino] [--kit pack:<pasta>] [--tag _sufixo] [--limit N]
blender -b --factory-startup --python scripts/audio/gt1_baseline.py -- teste tuned4,tuned9          # linha de base (só mede)
blender -b --factory-startup --python scripts/audio/gt1_baseline.py -- teste tuned4 --solo         # convenção de tempo (bateria sem acompanhamento)
blender -b --factory-startup --python scripts/audio/gt1_check_gmd.py                               # sanidade da grade do GMD
```
Reprodutível (sementes fixas por faixa/arquivo/kit). ~2,3 s por arquivo. Saída: wavs estéreo 16 bit/44,1 kHz em `lab/gt1/` (fora do Git;
`*_solo.wav` = só a bateria, no conjunto de teste), JSON por arquivo + `manifest.json` em `assets/audio/gt1/` (no Git).

## Divisão FIXA (nenhum groove, acompanhamento ou kit em dois conjuntos; o script faz `assert`)
| conjunto | acompanhamento | grooves GMD | variantes programadas | kits | arquivos |
|---|---|---|---|---|---|
| treino | Sweet, Candy, Private Idaho | split `train` do GMD | v0–v5 | synth_k0–k5 | 96 |
| validação | Love Missile | split `validation` | v6–v7 | synth_k6–k7 | 24 |
| teste | Freaky, Mambo | split `test` | v8–v9 | synth_k8–k10 | 36 (+36 solo) |
O split do GMD é o oficial da Magenta (por performance/ID); conferido que nenhum ID aparece em dois conjuntos. Gêneros por faixa (pelo BPM):
Sweet/Freaky 129 → GMD, house, trap, pop; Candy 98 e Love Missile 96 → GMD, pop; Idaho 166 → GMD, dnb; Mambo 74 → GMD, techno 148, trap 148.
Metade dos arquivos de cada faixa é GMD (humano).

## Rótulos (JSON `rotulos`: rótulo → tempos em s; `vel` paralelo)
- **Convenção de tempo:** início FÍSICO do evento = amostra onde o one-shot começa (síntese: ataque na amostra 0; pack: 1ª amostra ≥ −40 dB do
  pico, e o renderizador desloca a amostra para esse ponto cair no tempo do gabarito). Tempo quantizado na amostra.
- Grupo kick: `kick`, `kick_soft` (grave sem ataque), `kick_808`. Grupo caixa: `snare_backbeat` (caixa no 2/4; no trap, no 3 do meio-tempo),
  `snare_fill` (caixa fora do backbeat: virada OU síncope), `snare_roll` (roll de build-up, caixa ou clap), `clap` (clap no backbeat),
  `clap_offbeat` (contratempo de clap), `ghost` (GMD: vel. normalizada < 50; programado: vel 22–42). Grupo hat: `hat_closed`, `hat_open`,
  `hat_roll` (programado: rolos; GMD: intervalo < 60% de semicolcheia).
- **Neutros** (renderizados, fora das 3 classes do detector; não contam FP nem FN): `tom`, `rim` (cross-stick), `ride`, `crash`, `hat_pedal`.
- Camadas (808+kick, caixa+clap) = um evento só. Eventos do mesmo grupo a < 25 ms fundem (tempo do 1º, rótulo do mais forte).
- `secoes`: intro / groove / virada / buildup (ini, fim) e drop (t). `downbeats_s`, `beats_s`, `bpm`, `compasso` 4/4 (GMD: grade nominal;
  o baterista oscila em torno dela).
- **Mapa de notas GMD** (o `info.csv` e o README do pacote NÃO trazem o mapa; conferido pelo histograma de notas dos MIDI, que bate com o
  mapa Roland TD-11 documentado pela Magenta): 36 kick; 38/40 caixa (pele/aro); 37 cross-stick→rim; 42/22 hat fechado; 46/26 hat aberto;
  44 pedal; 48/50, 45/47, 43/58 toms; 49/55/57/52 crash; 51/59/53 ride. Notas 35 não ocorrem. Velocidade normalizada por peça e arquivo
  (p90 → 110), porque o kick do TD-11 tem velocidade mediana 47.
- **Grade do GMD:** a fase 0 = clique do GMD vale, mas o MIDI deriva do BPM nominal em tomadas longas; `gmd_take` ajusta tempo (±3%) e fase
  por janela (pente de kick + caixa forte) e escolhe o compasso (kick 1/3 + caixa 2/4). 70% dos arquivos GMD exigem caixa forte no 2/4 ≥ 0,6
  na janela (grooves de backbeat); 30% livres (funk/latin/jazz: a caixa sai como `snare_fill`/`ghost` pela posição — definição, não erro).

## Métrica (gt1_baseline.py)
Por classe do detector: pareamento 1-1 (±50 ms; também ±33 ms) primeiro com os rótulos exigidos; sobras pareiam com opcionais (`ghost`) e
neutros (descartadas); o resto é FP. `caixa_backbeat` = snare_backbeat + clap, com FP fora de virada/build-up; `fills_rolls` = snare_fill +
snare_roll, com FP dentro de virada/build-up. Erro de tempo = predito − verdade (mediana assinada).

## LINHA DE BASE — conjunto de TESTE (36 arquivos, ~32 min; Freaky + Mambo; só medição, nada ajustado)
`assets/audio/gt1/baseline_teste.json` (+ `_solo`). tuned4 = padrão da exportação via `pipeline.analyse` (filtro de posição da caixa ligado);
tuned9 = EXPERIMENT `nmf_flux` (o pipeline desliga o filtro para ele). Formato: F1 (precisão/recall), ±50 ms.

| grupo / rótulo | tuned4 | tuned9 | tuned4 SÓ bateria (solo) |
|---|---|---|---|
| kick (kick+kick_soft+808) | **0,380** (0,25/0,85) | **0,405** (0,63/0,30) | 0,749 (0,67/0,85) |
| caixa backbeat (snare_backbeat+clap) | **0,515** (0,49/0,54) | **0,367** (0,24/0,80) | 0,745 (0,65/0,87) |
| fills + rolls | **0,219** (0,76/0,13) | **0,572** (0,77/0,45) | 0,260 |
| caixa total (grupo) | 0,378 | 0,453 | 0,540 |
| hat (fechado+aberto+rolo) | **0,474** (0,81/0,34) | **0,744** (0,69/0,81) | 0,772 |
| F1 ±33 ms (kick/backbeat/fills/hat) | 0,337 / 0,503 / 0,211 / 0,464 | 0,356 / 0,348 / 0,539 / 0,725 | 0,731 / 0,743 / 0,258 / 0,770 |
| erro mediano assinado (kick/caixa/hat, ms) | −2,1 / +2,2 / +3,2 | +7,6 / +2,9 / +3,1 | −8,1 / +0,3 / +3,7 |

Recall por rótulo (tuned4 | tuned9): kick 0,85 | 0,36; kick_808 0,83 | **0,10**; kick_soft 0,82 | 0,45 (n 71); snare_backbeat 0,54 | 0,76;
clap 0,54 | 0,86; clap_offbeat 0,09 | 0,64; snare_fill 0,22 | 0,55; snare_roll **0,08** | 0,40; ghost 0,04 | 0,18; hat_closed 0,36 | 0,83;
hat_open 0,28 | 0,86; hat_roll 0,18 | 0,67.

Por gênero, F1 kick / caixa backbeat / fills+rolls / hat:
- tuned4: GMD 0,30/0,48/0,32/0,53 · house 0,48/0,53/0,14/0,41 · pop 0,43/0,57/0,17/0,52 · trap 0,42/0,54/0,11/0,47
- tuned9: GMD 0,40/0,32/0,65/0,61 · house 0,51/0,46/0,48/0,79 · pop 0,59/0,44/0,63/0,80 · trap **0,17**/0,31/0,51/0,82

Por nível da bateria (dB rel. ao acompanhamento), F1 kick / caixa backbeat (tuned4 | tuned9):
+3: 0,40/0,69 | 0,43/0,43 · 0: 0,45/0,65 | 0,46/0,51 · −3: 0,32/0,64 | 0,43/0,41 · −6: 0,33/0,44 | 0,35/0,29 · −9: 0,43/0,40 | 0,43/0,34 ·
−12: 0,35/**0,15** | 0,31/0,22. Por acompanhamento: ver `baseline_teste.json` (`acc:Freaky`, `acc:Mambo`).

**Leitura (onde estamos de verdade):**
1. **Convenção de tempo validada:** no solo, erro mediano kick −8,1 / caixa +0,3 / hat +3,7 ms — o mesmo do bench sintético exato
   (−10 / +1 / +2,5; ISSUE-2026-12-04-01). Ambos os detectores ficam dentro de 1 quadro a 30 fps em tempo; o problema é ACERTO, não atraso.
2. **Kick do tuned4 = detector de grave:** no acompanhamento SOZINHO (sem bateria) dispara 258 (Freaky) e 357 (Mambo) kicks/min
   (`gt1_acc_check.py`); no mix são ~240 FP/min. Recall alto (0,85), precisão 0,25. O tuned9 corta esse FP (20–61/min no acompanhamento) mas
   perde 63% dos kicks e 90% dos 808. Nenhum dos dois chega perto da meta (F1 ≥ 0,85).
3. **Caixa:** o tuned4 (com filtro de posição) é melhor no backbeat (0,52 × 0,36), mas cai quando a bateria está baixa (−12 dB: 0,15) e
   quase não vê fills/rolls/contratempos (filtro de posição os remove — esperado). O tuned9 vê rolls/fills/claps fora do tempo mas com 2.795 FP
   (precisão 0,24 no backbeat). Combinar "backbeat com lógica de barra" + "camada 2 fora do backbeat" (plano SNARE2) é coerente com esses números.
4. **Hat:** tuned9 claramente melhor (0,75 × 0,46); o tuned4 perde hats no mix (recall 0,33).
5. No solo o tuned4 chega a kick 0,75 / backbeat 0,75 / hat 0,77: o teto sem acompanhamento também está abaixo da meta.

## Como plugar packs reais
`--kit pack:<pasta>`: qualquer subpasta, wav/aif/flac/mp3; peça pelo prefixo do nome (`kick*`/`bd*`, `808*`, `kick_soft*`/`subkick*`,
`snare*`/`sd*`, `clap*`, `rim*`, `hat_closed*`/`chh*`, `hat_open*`/`ohh*`, `hat_pedal*`, `ride*`, `crash*`, `tom_hi*`/`tom_mid*`/`tom_lo*`;
lista completa em `gt1_kits.PACK_NAMES`). Peça ausente → kit sintético de reserva (registrado). Use `--tag _pack1` para não sobrescrever.
Para manter a divisão, use packs diferentes por conjunto (ex.: gerar `--only teste --kit pack:<pack_teste>`).

## Limitações
- Acompanhamento só de 6 faixas (2 no teste); stems Other/Vocals ainda podem conter resíduo de bateria do separador (vazamento real seria
  "verdade ausente"; nas faixas com stems ≈ Demucs, o resíduo é pequeno). Bateria sintética: sem sangria de microfones nem salas reais.
- Fills do GMD vêm de arquivos curtos e são encaixados na grade nominal (fase 0), sem ajuste local.
- Rótulo `snare_fill` mistura virada e síncope fora do backbeat (as seções dizem qual é qual).
- O detector só tem 3 classes (kick/snare/hat): clap/rolls/ghosts são medidos dentro da classe snare.
- Teste tem só 71 `kick_soft` (todos em GMD/intros); o pulso grave do Mambo real ainda precisa da escuta como verdade final.
- `hat_closed` domina o grupo hat (6.782 de 8.512): o F1 do hat é quase o do hat fechado.

## Espaço
`lab/gt1/` = 1,7 GB (156 mixes + 36 solos, ~9 MB cada); `assets/audio/gt1/` = 1,8 MB (JSONs). F: tinha 22 GB livres antes, 20 GB depois.

## Arquivos
`scripts/audio/gt1_render.py` (gerador), `gt1_kits.py` (kits sintéticos + pack), `gt1_baseline.py` (métrica/linha de base),
`gt1_check_gmd.py` (grade do GMD), `gt1_acc_check.py` (detecções no acompanhamento sozinho). `assets/audio/gt1/*.json`, `manifest.json`,
`baseline_teste.json`, `baseline_teste_solo.json`. Logs em `lab/gt1/*.log`.

## Próximos passos (para SNARE2 / KICK, NÃO feitos aqui)
1. Ajustar SÓ no treino, escolher no validação, reportar no teste (uma vez). Nunca mexer em limiar olhando o teste.
2. KICK: o problema nº 1 é o grave do acompanhamento (tuned4) × perda de 808/kick (tuned9); medir candidatos no GT1 por gênero e nível.
3. SNARE2: camada 1 backbeat (lógica de barra) + camada 2 fora do backbeat (fills/rolls/contratempos); o GT1 já separa os rótulos.
4. Packs reais do usuário: gerar uma 2ª versão (`--kit pack:` + `--tag`) e repetir a linha de base.
