# Handoff 2026-12-11 (3ª rodada) — Clipes 9:16 de 8 s dos "bons", o que anima, Hey Ya (frente C)

Complementa `2026-12-11_HANDOFF_motor_robustez.md`. Sem push; nada de `tpl_*`/`core_*`/`fam_*` alterado.

## 1. Respostas de contrato (sessão principal) e o que mudou
- `analysis: null` em `preview_stills`, `frames_dir: null` em vídeos, `auto_drop` com 15 s fixos: ok. `janela.dur_s` já é aceito pelo `rodar_job.py` (usado nestes clipes: `dur_s: 8`).
- **`ZENTRAW_TIMEOUT_S`** (opcional): segundos até o timeout interno do job; padrão 4 h (`job_params.TIMEOUT_S`); ao estourar sai com código 5 e `result.json` de erro. **`ZENTRAW_KEEP_FRAMES=1`** mantém os PNG. **`ZENTRAW_FALHA_SIMULADA=render|inesperado`** é só para teste (não usar em produção).

## 2. Vídeos (EEVEE rascunho, 9:16 540×960, 30 fps, 8 s = 240 quadros, 16 spp, Too Sweet t0=10 s)
`lab_tpl20/rodar_clipes_bons.sh` (um job por vez; espera a GPU, ignora o PID 5744 do dono). Cópias: `renders/iterations/clipe_<id>_9x16_8s.mp4`; tempos: `clipes_bons_9x16_tempos.tsv`.
| template | render | s/quadro | MB | atraso A/V | corr |
|---|---|---|---|---|---|
| lua_agua | 154 s | 0,64 | 1,61 | +0,3 ms | 0,73 |
| aneis_ciano | 209 s | 0,87 | 1,97 | +0,3 ms | 0,61 |
| corredor_violeta | 337 s | 1,40 | 1,41 | −0,2 ms | 0,76 |
| tunel_runico | 203 s | 0,85 | 2,18 | −3,1 ms | 0,55 |
| planeta_azul | 153 s | 0,64 | 0,61 | −5,9 ms | 0,52 |
| galeria_agua | 382 s | 1,59 | 1,60 | −4,5 ms | 0,51 |
| aneis_ciano (Hey Ya, t0=20) | 207 s | 0,86 | 1,73 | +5,6 ms | 0,56 |
| ico_tunel (Hey Ya, t0=20, 8 spp) | — | — | — | +4,7 ms | 0,38 |
Todos saída 0, H.264/yuv420p/AAC com faststart, áudio de 8,000 s e 240 quadros. Todos dentro de ±33 ms. Tempo por clipe de 8 s: 2,5 a 6,5 min.

## 3. O que anima (por quadros) — `analisa_movimento.py`, `empilha_tiras.py`
Folha: `renders/iterations/clipes_bons_9x16_tiras.png` (8 quadros por segundo, uma linha por clipe; o corte de câmera aparece em ~4 s). Métricas: `renders/iterations/clipes_bons_mov/*_mov.json`.
Reatividade = movimento médio nos 100 ms após cada evento ÷ movimento médio geral (≥1,3 reage; ~1 indiferente; só eventos fortes).
| template | mov. médio | quadros estáticos | kick | caixa | hat | downbeat | baixo |
|---|---|---|---|---|---|---|---|
| tunel_runico | 0,023 | 0,4% | 1,55 | 2,25 | 1,22 | 2,31 | 1,14 |
| corredor_violeta | 0,017 | 0,4% | 1,65 | 1,62 | 0,54 | 1,82 | 1,20 |
| aneis_ciano | 0,017 | 8,8% | 1,59 | 1,55 | 0,26 | 1,96 | 1,36 |
| galeria_agua | 0,016 | 0,4% | 1,46 | 1,83 | 0,94 | 1,76 | 1,16 |
| lua_agua | 0,006 | 0,4% | 1,70 | 1,93 | 1,03 | 1,84 | 1,27 |
| **planeta_azul** | **0,004** | **38%** | **1,05** | 2,22 | 2,00 | 1,94 | **0,94** |
Leitura:
- **Anima bem:** tunel_runico (mais rico), corredor_violeta, aneis, galeria_agua; reagem a kick, caixa e downbeat. O hat quase não move nada em aneis/corredor (0,26–0,54): só aparece em canais sutis.
- **Anima pouco:** lua_agua (movimento 3× menor; a lua é pequena no 9:16 e a cena ocupa uma faixa fina no meio — reação existe mas é pequena).
- **Não anima como deveria:** planeta_azul (38% de quadros estáticos; kick e baixo ~1,0 → não reage ao grave; só caixa/hat/downbeat). Candidato a reforço (kick/baixo) ou fora do catálogo de vídeo.
- Enquadramento 9:16: lua_agua deixa metade da tela vazia; planeta_azul no corte 2 vira uma massa azul com borda ondulada, pouco legível; os demais enquadram bem.
- Limite: movimento por diferença de quadros mede "algo mudou", não se é a coisa certa que muda; confirmar à vista nos MP4 (o dono).

## 4. Hey Ya
- No pipeline do motor o sincronismo está certo: **+5,6 ms (aneis_ciano) e +4,7 ms (ico_tunel)**, mesmo padrão das outras faixas. O +200 ms medido antes em `anim1_heyya_1.mp4` era um pico espúrio de correlação (0,41) num clipe de 10 s; com a mesma medição em 8 s o pico fica em ~0 ms. O arquivo `anim1_heyya_1.mp4` em si não foi remedido nem refeito.
- A correlação é menor no `ico_tunel` (0,38) porque o grave do Hey Ya é menos percussivo (luminância × grave). Não é erro de tempo.
- **Ressalva da análise (não do motor):** o JSON do Hey Ya tem 2011 "kicks" em 367 s (5,5/s, mediana de força 0,67) — muito mais que o ritmo real; metade são subdivisões/vozes. BPM do tracker = 79,5 (alternativa 159). Para animar, o que importa é grade de batidas/downbeat (reatividade do downbeat 1,9–2,8: boa) e kick forte (≥0,7). A tentativa de medir o desvio análise×áudio direto (`verifica_analise.py`) não é conclusiva: no controle (Too Sweet) já dá −154 ms com corr 0,19, então o método não serve como régua absoluta; só fica registrado.
- Decisão aberta: refinar o detector de kick do Hey Ya (fora do escopo do motor).

## 5. Uso e pendências
Janela de 5 h estava em 64% ao iniciar este bloco (reset em 2 h 24 min); renders não gastam crédito, só a avaliação. Pendências: o dono avaliar os 8 MP4s; decidir o que fazer com planeta_azul e lua_agua em 9:16; `verifica_analise.py` precisa de método melhor ou ser removido; Hey Ya kick; templates restantes (12 dos 20) ainda sem vídeo pelo motor.
