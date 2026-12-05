# Data Engine — contrato de saída do Audio Analyser (RASCUNHO, EXPERIMENT 2026-12-04)
Contrato entre o analisador e os motores visuais (Blender/Unreal). Não é CANON até o usuário aprovar. Complementa `PARAMETROS_ANIMACAO.md` (canais `AUDIO_BANDS`).

## Princípios
- **Tudo em segundos** (float). Quem consome converte para o fps do projeto (24/25/30/60) sem reprocessar.
- **Convenção de tempo:** instante estimado do ataque, validado contra gabarito sintético exato (erro mediano −10 a +3 ms). Latências por classe ficam em `meta.latency_ms` e já estão aplicadas.
- **Duas famílias:** `events` (discretos) e `curves` (contínuas, amostradas a `curves.fps`). Valores de curva 0..1, normalizados por faixa (percentil 99,5); estratégia de normalização registrada em `meta`.
- **Toda saída diz o que NÃO sabe:** `meta.status` por detector (`experimental`/`validado`) e a métrica de validação que o sustenta.

## Esquema (JSON, `schema: "3dv.audio_analysis.v0.2"`)
```
{
 "schema": "3dv.audio_analysis.v0.2",
 "source": {"filename", "duration_s", "sample_rate", "channels", "decoder"},
 "meta": {"analyser_version", "params": {...}, "latency_ms": {"kick","snare","hat"},
          "status": {"kick": "experimental", ...}, "validation": {"kick": {"f1": 0.88, "set": "bench_sintetico_teste", "tol_ms": 50}}},
 "tempo": {"bpm": 129.0, "bpm_confidence": 0.0..1.0, "octave_alternatives": [64.5, 258.0], "beats_s": [..], "downbeats_s": [..]|null},
 "events": {"kick": [{"t": 1.234, "strength": 0.0..1.0}], "snare": [...], "hat": [...], "bass_note": [...], "lead_note": [...]},
 "curves": {"fps": 100, "energy": [...], "sub": [...], "bass": [...], "low_mid": [...], "mid": [...], "high_mid": [...], "high": [...],
           "kick_env": [...], "snare_env": [...], "hat_env": [...]}
}
```
- `strength` = pontuação do onset dividida pelo percentil 99,5 da própria curva, truncada em 1 (corrige o `strength` constante do v0.1).
- Eventos ordenados por `t`; classes podem coincidir (kick + hat no mesmo instante são dois eventos).
- Estéreo: curvas por canal em `curves_lr` (futuro); `mid`/`side` quando houver.

## Mapeamento para o Blender/Unreal
`events` → keyframes de impulso (verbos de reação) em `AUDIO_BANDS`; `curves` → propriedades keyframeadas ou textura/MPC. O motor decide ataque/decaimento; o analisador não suaviza para localizar.

## Análise musical (EXPERIMENT 2026-12-05, `analyser/music.py: analyse_music(x, sr, tempo, grid, drums)`)
Acrescenta ao esquema (tudo em segundos; nada lido de stems):
```
"tempo":  {"bpm", "bpm_tracker", "octave_alternatives": [bpm/2, bpm*2], "octave_rule", "beats_s", "downbeats_s", "bar_phase_confidence", "phase_jumps"},
"events": {"bass_note": [{"t","dur","midi","pc","strength"}], "downbeat": [{"t","strength"}], "phrase_4"|"phrase_8"|"phrase_16": [{"t"}]},
"curves": {"bass_midi": [...] (0 = sem nota), "bass_active": [0|1], "leads_chroma": [[12 valores 0..1] por quadro]},
"music":  {"key": {"key": "B minor", "second", "margin", "relative_ambiguous", "tuning_hz": 440.25}, "bass_beat_pc": ["B", null, ...],
           "sections": [{"t0","t1","label": main|breakdown|build|drop,"bar0","bar1"}], "phrase_len", "phrase_offset_bars", "status": {...}}
```
- `downbeats_s` vem de rastreamento LOCAL (Viterbi; aceita batida pulada/edição); `phase_jumps` = quantas vezes a fase do compasso saltou.
- `bpm` só difere de `bpm_tracker` (dobro) quando o snare cai em ≥ 75% das batidas rastreadas e o kick em ≤ 60% (rastreador preso no meio-tempo); o meio-tempo nunca é imposto: fica em `octave_alternatives`. `downbeats_s` local só vale se a fase dominante concordar com a global (trava).
- Mapeamento sugerido: `downbeat`/`phrase_*` → gatilhos de câmera/troca de cena; `sections.label == drop` → verbo de reação forte; `bass_midi`/`bass_beat_pc` → altura/cor do elemento grave; `leads_chroma` → paleta/brilho por classe de altura.

## Exportação v0.2 com análise musical (EXPERIMENT 2026-12-05, continuação)
- `music.analyse_v02(x, sr, params, source)` = `pipeline.analyse` (bateria) + `tempo.track` + `analyse_music` → dict do contrato; `music.to_v02(base, m, source)` só junta (para o exportador da frente B, que acrescenta `energy`/bandas/`*_env` e grava). `pipeline.py` não muda.
- `events.kick|snare|hat[].bar_pos16` = semicolcheia 0..15 contada do **tempo 1 da análise musical** (`tempo.downbeats_s`), não do `grid.bar_phase` antigo (que erra 1×3); `meta.bar_pos16_ref` registra isso. `null` fora das batidas.
- `curves.leads_chroma` a **25 qps** (`curves.leads_chroma_fps`), 2 casas; `bass_midi`/`bass_active` a `curves.fps` (100). Tamanho medido (JSON compacto): Sweet 75 s = 207 KB; Private Idaho 4 min = 683 KB; Blue Monday 7,5 min = 1,24 MB (a 100 qps o `leads_chroma` sozinho seria 2,6 MB). Ritmo ~2,7 KB/s; com as 11 curvas de bandas a 100 qps da frente B, faixas longas passam de ~3 MB → npz/binário continua em aberto.
- Custo: 0,14–0,17× a duração (Blender headless, CPU).

## Em aberto
Formato binário (npz) para faixas longas; compressão de curvas; confiança por evento; separação `side`; notas/chroma (bass/leads) com validação.

## Acréscimos 2026-12-05 (modo autônomo, EXPERIMENT)
- `tempo.meter` (3 ou 4; `structure.meter_estimate`, conservador) e `tempo.meter_scores`; `tempo.downbeat_fallback` (true = rastreamento local descartado por saltos demais; tempo 1 regular pela fase global).
- `events.chord_change` [{t, strength}]: troca de acorde por batida (AUC 0,78 vs stems). Sugestão: troca de cor/paleta, corte de câmera leve.
- `curves.vocal_env` (só se `analyse_v02(..., x_lr=estéreo)`): voz pelo mid−side harmônico, FRACO (AUC 0,69). Usar com intensidade baixa.
- Frente B (`analyser/export.py`): `energy`, `sub`, `bass`, `low_mid`, `mid`, `high_mid`, `high`, `kick_env`, `snare_env`, `hat_env`, `bass_env`, `lead_env` (100 qps, 0..1, p99,5). Tamanho ~9,6 KB/s → formato compacto em aberto (decisão do usuário).

## Acréscimos 2026-12-05 (manhã, mandato autônomo) — todos EXPERIMENT; exigem entrada ESTÉREO (`export_full(..., x_lr=2 x n)`)
- Eventos de bateria pelo **tuned6** (`method: nmf_flux` + veto por decaimento + prior de grade). F1 ±50 ms no mix (teste): kick 0,72, snare 0,80, hat 0,86; erro de tempo mediano 0–5 ms. Envelopes `kick/snare/hat_env` continuam do detector antigo (tuned4), alinhados pelo B2.
- `curves.vocal_env` (agora `vocal.vocal_activity`, corr 0,70 / AUC 0,86 teste), `curves.vocal_conf` (0..1, probabilidade de voz), `curves.vocal_active` (0/1).
- `curves.bass_env` (agora `bass.bass_activity`: centro por coerência L/R + HPSS 61×31; 0,69/0,88), `curves.bass_env_legacy` (o antigo), `curves.bass_conf` (fração tonal/sustentada).
- `curves.lead_env2`: harmônico do SIDE (L−R) 300–4000 Hz (0,65/0,85 vs 0,45/0,70 do `lead_env`); vira cópia de `lead_env` em faixa quase mono (razão side/mid < 0,08, descrito em `meta.curves_norm.lead_env2`).
- Bloco **`stereo`** (L1): `stereo.fps = 10`; `stereo.static[canal] = {pan (-1 esq..+1 dir), width 0..1, activity}` para kick/snare/hat/bass/vocal/lead (pan médio: erro ≤ 0,02; lead 0,04); `stereo.curves[canal] = {pan, width}` a 10 qps, `null` sem energia; usar só como deslocamento lento.
- Ressalva de medição: os stems de referência são quase saída do Demucs (corr 0,98–0,99); números absolutos aproximados, ganhos relativos confiáveis.
- Custo: exportação completa ≈ 0,7–1,3× tempo real em CPU (voz ~0,7×; baixo 0,02×).
