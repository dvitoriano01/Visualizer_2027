# HANDOFF frente SNARE2 — caixa/clap em duas camadas, treinada no GT1 (2026-12-05, EXPERIMENT)
Regras lidas: ISSUE-2026-12-04-02 e ISSUE-2026-12-05-02. Treino SÓ no treino do GT1 (96 mixes), escolha SÓ na validação (24), TESTE (36) reportado UMA vez. Nenhum gabarito heurístico usado.

## O que foi feito
- `scripts/audio/analyser/snare2.py`: `detect_snare(x, sr, beats, kicks=None, x_lr=None, params)` -> eventos com rótulo (`snare_backbeat`, `snare_fill`, `snare_roll`, `clap_offbeat`, `ghost`), camada (1/2), curva de densidade (por batida/compasso) e build-ups. Coeficientes: `assets/audio/bench/snare2.json` (GBDT numpy, 197 KB).
- Estágio A = SÓ frequência (corpo 150–300 Hz, ruído 1–3/3–8 kHz, tilt, rajadas 1–3 kHz = clap, decaimento, estéreo, regularidade): pA. Pool denso (23 cand/s, recall 1,00 a ±35 ms; erro de tempo mediano -0,2 ms).
- Estágio B = pA + lógica de barra: perfil por posição aprendido da própria faixa (invariante ao tempo 1), distância às batidas e AOS KICKS (anterior/posterior/meio entre kicks/perfil de kick/kick coincidente), repetição a ±1/±2 compassos e a ±meio compasso. Um GBDT por alvo (backbeat, fill+roll, clap_offbeat, ghost). pA do treino é out-of-fold (4 dobras por arquivo).
- Camada 2 só emite com pA >= 0,3 e prob. do alvo >= limiar (val). Build-up = densidade suavizada de eventos da camada 2 por batida (d_min 1,5, len_min 6 batidas; val).
- Scripts: `snare2_prep.py` (cache beats+kicks tuned4 e atributos A em lab/snare2), `snare2_fit.py` (fit | teste), `snare2_listen.py`. Resultado: `assets/audio/gt1/snare2_teste.json`.

## TESTE do GT1 (36 arquivos, F1 ±50 ms, erro de tempo mediano -0,3 ms)
| | kicks tuned4 | kicks EXATOS (teto) | linha de base tuned4 / tuned9 |
|---|---|---|---|
| camada 1: caixa backbeat (backbeat+clap) | **0,738** (P 0,73/R 0,75) | **0,771** (P 0,86/R 0,70) | 0,52 / 0,37 |
| camadas 1+2: fills+rolls | 0,670 (P 0,95/R 0,52) | 0,652 | 0,22 / 0,57 |
| camadas 1+2: backbeat (FP da camada 2 contam aqui) | 0,589 | 0,599 | — |
| build-up (início ±1 compasso, 21 reais) | F1 0,17 (P 0,15/R 0,19) | 0,20 | — |
Recall por rótulo (1+2, tuned4): clap 0,87; snare_backbeat 0,79; clap_offbeat 0,45; snare_fill 0,55; snare_roll 0,50; ghost 0,09.
Por gênero (backbeat/fills, tuned4): gmd 0,53/0,72; house 0,71/0,61; pop 0,63/0,64; trap 0,52/0,68. Por acompanhamento: Freaky 0,49/0,62; Mambo 0,69/0,71.
Por nível da bateria (backbeat/fills): +3 0,65/0,83; 0 0,72/0,87; -3 0,68/0,82; -6 0,56/0,68; -9 0,56/0,40; **-12 0,30/0,30** (era 0,15 no tuned4).
Caixa x clap: clap recall 0,87 > caixa 0,79 (clap tem rajada em 1–3 kHz); caixa perde nos níveis baixos.

## Leitura honesta
1. A meta CANON (backbeat F1 >= 0,85) NÃO foi atingida: 0,74 (0,77 com kicks exatos). Ganho real e independente vs a linha de base (0,52 -> 0,74; fills 0,22 -> 0,67 com precisão 0,95), com erro de tempo ~0 (< 33 ms de sobra). Kicks exatos só adicionam +0,03: o gargalo NÃO é o kick do tuned4, é o recall da caixa em mix baixa (-9/-12 dB) e em GMD (Freaky).
2. Rodar a camada 2 sobre a 1 piora o "backbeat" (0,59) porque os FP da camada 2 fora de virada contam como FP de backbeat nessa linha; os rótulos clap_offbeat/ghost são reconhecidos fraco (0,45/0,09). Usar a camada 1 sozinha como "caixa" na animação; a camada 2 é opcional/dica.
3. BUILD-UP FALHOU: val 0,60, teste 0,17 (sobreajuste de 2 parâmetros em 21 casos de validação; limiar de densidade permissivo gera muitos falsos). Não adotar. Próximo: usar a rampa de densidade (crescimento por compasso) e o drop (queda de energia/volta do kick), com os 114 build-ups do treino.
4. CHECAGEM REAL (escuta9, sem ajustar): o detector se comporta MAL em música real. Sweet 35–50 s: só 8 eventos na camada 1 (~1 por batida, ideal seria ~15) e 78 na camada 2, quase tudo "snare_roll" num build-up de 30,3–43,4 s inventado; Mambo 8–23 s: 2 na camada 1 e 36 rolls; Candy 7,5–22,5 s: 12 na camada 1 (intervalo 2,0 batidas = 2 e 4, plausível) e 3 fills. Ou seja: o treino é só sintético (kits NOSSOS + acompanhamento real) e NÃO generaliza ainda para a caixa de Sweet/Mambo (caso que nenhum detector acertou). Escuta pelo usuário decide; sem ela, não promover a CANON.
5. Candidatos para o próximo passo: (a) mais variedade de timbre no GT1 (packs reais, `--kit pack:`), (b) treino com ruído/saturação de master, (c) camada 2 mais conservadora em música real (exigir repetição), (d) detector de build-up por rampa de densidade.

## Arquivos de escuta (lab/escuta9/, fora do Git; música -18 dB + bip 2,5 kHz camada 1; 3,5 kHz camada 2)
`1_sweet_caixa2.wav`, `1_sweet_fills2.wav`, `2_mambo_caixa2.wav`, `2_mambo_fills2.wav`, `3_candy_caixa2.wav`, `3_candy_fills2.wav`; `info_caixa2.json`.

## Não alterado
onsets.py, pipeline.py, grid.py, tempo.py, tuned*.json, export.py, music.py, structure.py, vocal.py, bass.py, kick2.py; GT1 só leitura. Caches: `lab/snare2/` (fora do Git); log do fit: `lab/snare2/fit1.log`, teste: `lab/snare2/teste.log`.
