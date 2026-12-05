# HANDOFF — frente V1 (VOZ e LEADS a partir da mix L/R) — 2026-12-05
Status: EXPERIMENT, **PAUSADO** pelo coordenador (economia da janela). Nada integrado; `music.py`/`export.py` intocados.

## Arquivos
- `scripts/audio/analyser/vocal.py`: hoje só ATRIBUTOS (`features(x_lr, sr, use_bp=True, use_repet=True) -> dict` a 50 qps): centro por coerência L/R de fase e magnitude (`center_mask`, p=1/2/4/8) com ressíntese; HPSS em dois estágios (`two_stage`, Tachibana) no centro (`c`, `c1`), no mid (`m`) e no side (`s`); REPET-SIM (`repet_fg`); Basic Pitch no centro e no mid (`bp_features`, `bp_chroma`); chromas `chroma_h1` (estável do mid), `chroma_h1s`, `chroma_hs` (harmônico do side), `chroma_hm`. **Ainda faltam** `vocal_activity` e `lead_activity` (a combinação final).
- `scripts/audio/test_vocal_feats.py <cache> [faixas]`: cache .npz por faixa (atributos + gabarito dos stems a 50 qps: RMS Vocals 300–3400, Other/Leads 300–4000, Drums, Bass, pYIN da voz, chroma do Other). ~1 min por faixa de 55 s; Love Missile/Idaho bem mais. Alinhamento mix × soma dos stems: lag 0 em todas as medidas (r ≥ 0,998).
- `scripts/audio/test_vocal.py <cache> single|fuse [conjuntos]`: avaliador da voz (métrica igual a `test_music_vocal.py`: 10 qps, log, corr + AUC; ridge/logística com deixa-uma-faixa-fora = TESTE, ajuste em todas = AJUSTE). Saída `assets/audio/analysis/vocal_eval.json`.
- `scripts/audio/test_vocal_leads.py <cache>`: envelope de leads (vs Other) + melodia/chroma (acerto da classe dominante, top-3, cosseno). Saída `assets/audio/analysis/vocal_leads_eval.json`.
- Caches (fora do Git, podem sumir): `C:/Users/DENYSV~1/AppData/Local/Temp/claude/s/224953583700/scratchpad/vcache` (v1: Sweet, Candy, Freaky, Mambo) e `.../vcache2` (v2 com `c1`, `s` e chromas do side: Sweet, Candy, Freaky, Mambo; Love Missile e Idaho estavam rodando ao pausar).

## Números medidos (corr / AUC). Base = `music.vocal_env` (mid−side harmônico) 0,43 / 0,69 nas 6 faixas
### Voz, atributo único (cache v1, 4 faixas curtas)
| atributo | média | Sweet | Candy | Freaky | Mambo |
|---|---|---|---|---|---|
| v_ms (base) | 0,38/0,71 (3 faixas) | — | 0,29/0,62 | 0,10/0,55 | 0,76/0,96 |
| centro p=2 (`v_cen2`) | 0,64/0,80 (3) | — | 0,74/0,82 | 0,32/0,64 | 0,85/0,94 |
| 2 estágios no MID (`v_2s_m`) | 0,61/0,78 (3) | — | 0,85/0,90 | 0,73/0,85 | 0,23/0,58 |
| 2 estágios no centro (`v_2s_c`) | 0,61/0,81 (3) | — | 0,73/0,83 | 0,54/0,77 | 0,56/0,82 |
| REPET no mid | 0,51/0,72 (3) | — | 0,79/0,85 | 0,55/0,74 | 0,18/0,57 |
→ cada faixa prefere um atributo (Mambo: voz no centro; Candy/Freaky: voz "não estável" no mid). 
### Voz, fusão (4 faixas; TESTE deixa-uma-fora / AJUSTE)
- ridge `energia` (12 atributos de energia): **teste 0,61/0,82**, ajuste 0,76/0,88 (Sweet 0,67/0,90, Candy 0,52/0,72, Freaky 0,59/0,76, Mambo 0,66/0,91).
- ridge `cen2+2s_m+2s_c`: teste 0,62/0,82 (Freaky 0,32/0,64).
- NEGATIVO: + Basic Pitch (fora-do-semitom, glissando, saliência) piora o teste (0,55/0,78 ridge; 0,47/0,74 logística): no rap (Candy) o glissando é inverso (AUC 0,04). Basic Pitch sozinho: AUC 0,60.
- NEGATIVO: HPSS 2 estágios no centro < centro simples na Mambo (0,57 × 0,89).
### Leads (vs stem Other/Leads), 4 faixas
| atributo | média | Sweet | Candy | Freaky | Mambo |
|---|---|---|---|---|---|
| `l_base` (= lead_env da frente B) | 0,45/0,73 | 0,48/0,87 | 0,67/0,76 | 0,58/0,78 | 0,09/0,54 |
| **harmônico do SIDE (`l_side_h`)** | **0,78/0,91** | 0,60/0,84 | 0,86/0,91 | 0,78/0,91 | 0,89/0,97 |
| fusão ridge `l_todos` (teste / ajuste) | **0,77/0,89** / 0,82/0,91 | 0,62/0,82 | 0,84/0,85 | 0,85/0,95 | 0,79/0,95 |
→ os leads são LARGOS (estéreo): o side harmônico sozinho já passa da meta de corr 0,7 em 3 de 4 faixas.
### Melodia/harmonia dos leads (classe dominante vs chroma do stem Other, quadros com Other ativo)
- `chroma_base` (= leads_chroma atual): acerto 0,61, top-3 0,87, cosseno 0,84 (Sweet 0,47, Candy 0,77, Freaky 0,62, Mambo 0,59).
- `chroma_h1` (estável): 0,56; Basic Pitch centro 0,28 / mid 0,40. NEGATIVO: tirar a classe da voz (Basic Pitch) piora todos (0,61 → 0,53).
- Ainda NÃO medidos: `chroma_hs` / `chroma_h1s` (side) — hipótese forte, dado o envelope.

## Próximo passo exato (ao retomar)
1. Cache v2 COMPLETO nas 6 faixas (Love Missile 289 s e Private Idaho 245 s prontos, lag 0); se o scratchpad sumiu, refazer: `blender -b --factory-startup --python scripts/audio/test_vocal_feats.py -- <vcache2>` (curtas ~2 min, longas 7–8 min, em paralelo).
2. `test_vocal.py <vcache2> single` e `fuse e2,e2_min,e2+lo,energia` (6 faixas) e `test_vocal_leads.py <vcache2>` (inclui chroma do side).
3. Escolher o menor conjunto com melhor TESTE; gravar os coeficientes do ajuste em todas como constantes em `vocal.py` e escrever `vocal_activity(x_lr, sr, fps=100) -> dict(env, active, pitch_midi, conf)` e `lead_activity(x_lr, sr, fps=100) -> dict(env, chroma, pc)`; reavaliar a função final ponta a ponta.
4. Proposta de contrato (coordenador integra): `curves.vocal_env`, `curves.vocal_active`, `curves.vocal_pitch` (MIDI, 0 = sem), `curves.lead_env2` (side harmônico/fusão), `curves.leads_chroma` trocável pelo chroma do side se medir melhor.

## Commits
- (este) V1: vocal.py (atributos) + test_vocal_feats/test_vocal/test_vocal_leads + handoff (pausa).
