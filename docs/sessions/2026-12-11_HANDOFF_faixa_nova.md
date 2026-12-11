# Handoff 2026-12-11 (4ª rodada) — Faixa nova de verdade pelo `rodar_job.py` (frente C)

Faixa: **Ja Rule feat. R. Kelly, Ashanti — "Wonderful"** (`reference/Audio Reference/Musicas/`, 4 min 30 s = 270,5 s, mp3 44,1 kHz estéreo), nunca analisada antes. Cópia local em `lab/jobs_teste/audio/wonderful.mp3` (fora do Git). Sem push; `tpl_*/core_*/fam_*` e `scripts/audio/analyser/` intactos.

## 1. Resultados
| etapa | resultado |
|---|---|
| `preview_stills` (sem `analise`, `ico_tunel`, 9:16, EEVEE 50%/16 spp) | saída 0; **análise completa 100,1 s** (0,37× o tempo real) + build 2,5 s + 6 quadros 5,7 s (0,96 s/quadro) |
| análise **rápida** (novo) | **39,8 s (0,15× o real)** — 2,5× mais rápida |
| `preview_clip` 8 s `auto_drop`, `ico_tunel` **Cycles** 50%/12 spp | saída 0; análise 40,5 s (rápida) + render 259,7 s (1,08 s/quadro) + encode 6,6 s = **312 s**; 2,73 MB; A/V **+1,5 ms** (corr 0,54) |
| `preview_clip` 8 s `auto_drop`, `ico_tunel` **EEVEE** 8 spp | saída 0; análise 0,08 s (cache) + render 91 s (0,38 s/quadro) = **103 s**; 2,83 MB; A/V **+1,8 ms** (corr 0,54) |
Cycles e EEVEE saem quase idênticos na tira (`renders/iterations/faixa_nova_wonderful_tiras.png`: linha de cima Cycles, de baixo EEVEE). MP4: `faixa_nova_wonderful_ico_{cycles,eevee}_9x16_8s.mp4`; stills: `faixa_nova_wonderful_ico_stills.png`. Todos H.264/yuv420p/AAC, faststart, 240 quadros, 8,000 s.

## 2. O `auto_drop` caiu num drop real?
- A análise rotulou **um** drop, em **5,38 s** (seção 5,4–23,5 s); janela 1,37–9,37 s (8 s, drop no meio).
- Auditoria independente (`auditar_drop.py`, salto de energia total+grave entre 4 s antes e 4 s depois, sem usar a análise): maior salto **×6,95 em ~4,8–5 s** (entrada do beat depois da introdução calma), 2º **×1,83 em 22,5 s** (fim da seção do drop), depois saltos de ×1,4 sem expressão. O perfil de energia por 10 s é plano (0,6–0,7 do pico) do 10 s ao 250 s: é uma faixa de hip-hop/R&B, **não há "drop" de EDM**; o único evento forte é a entrada do beat aos ~5 s, e foi isso que o `auto_drop` pegou (diferença 0,4 s).
- Na tira: 4 s de túnel calmo azul → no segundo 4 (drop) clarão, fraturas e virada de cor para brasa. O corte cai no momento certo.
- **Critério atual:** primeira seção rotulada `drop` (`music.sections`); janela centrada (50%). Limitação: em faixas sem drop real o rótulo pode ser o primeiro "beat entra"; em faixas com vários drops só o primeiro conta. Melhoria possível (não feita): escolher o drop de maior salto de energia (a auditoria acima já calcula isso).
- Contrato: `janela: "auto_drop"` não aceita `dur_s` (schema `oneOf`). Para 8 s usei a variável opcional `ZENTRAW_AUTO_DROP_DUR_S=8`.

## 3. Análise: tempo vs duração e o que dá para acelerar
Perfil (cProfile, 98 s no total, faixa de 270 s): predição de notas (basic-pitch/onnx, que serve o baixo/leads), estéreo/pan (~28 s), voz v3 (~26 s), HPSS (~15 s), curvas de onset (~11 s). O custo é ~0,37× o tempo real (menos que o 0,7–1,3× estimado); 4 min ≈ 1,5 min.
**Modo rápido (novo): `scripts/audio/analisar_rapido.py`** = mesmo DSP e parâmetros, em mono (`x_lr=None`): pula estéreo, voz v3 e baixo por coerência L/R. Comparado com a análise completa nesta faixa: kick 612/612, caixa 207/207, hat 545/545, downbeat 105/105, frases 13/13 e batidas 418/418, **todos casando em < 30 ms (100%)**; BPM 92,69 e compasso 4 iguais; **16 seções idênticas** (incl. o drop); curvas `energy`, `kick/snare/hat_env`, `lead_env` correlação 1,000; `bass_env` 0,835; `lead_env2` 0,514 e `stereo` ausente. Serve para preview (ícone: tudo que o `ico_tunel` usa de grade e papéis); para o render final, usar a análise completa.
No `rodar_job.py` (opcionais por ambiente, fora do contrato): `ZENTRAW_ANALISE_RAPIDA=1` e **`ZENTRAW_CACHE_ANALISE=<pasta>`** (chave = sha1 do áudio + modo; stills → clipe → final não reanalisam; vimos 0,08 s no 2º job). Outros ganhos não implementados: analisar em paralelo trechos (a estrutura precisa da faixa inteira), proxy 22 kHz (quebraria o hat 8–16 kHz).
Também: `preview_stills` sem `janela` passa a usar `auto_drop` (antes: início da faixa); aqui a janela ficou igual (drop em 5,4 s).

## 4. Contrato / pegadinha
`analise: null` literal é **rejeitado** pelo `validar()` ("analise deve ser objeto"), igual ao schema (`type: object`); "analise null" = omitir o campo (ou `{"path": null}`). Se o worker mandar `null`, ajustar o worker ou o schema.

## 5. Pendências
Ouvir o áudio dentro do MP4 (não ouvi); escolher o drop pelo maior salto de energia; stills com `ico_tunel` ainda exigem análise (rápida basta); a parte de clipes 8 s da rodada anterior segue com o dono; o `teste_job.py` (70/70) não cobre cache/modo rápido (testados à mão neste handoff).
