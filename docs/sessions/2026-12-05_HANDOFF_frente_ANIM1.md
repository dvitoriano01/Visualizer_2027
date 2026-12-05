# HANDOFF — Frente ANIM1 (T1 "Túnel rúnico fraturado" ligado à exportação v12) — 2026-12-05 — EXPERIMENT
Escopo: só ligar dados a verbos que JÁ existiam no T1 (nenhuma geometria, material ou conceito novo). Nada em `scripts/audio/analyser/*` foi alterado.

## Por que mudou
O verbo principal do T1 (iter04) disparava no **kick** individual (tuned4, F1 ~0,4–0,5 na mix): pulso irregular. A detecção validada por escuta é a **grade** (batida + tempo 1: Sweet, Blue Monday, Hey Ya, Falco, Psycho Killer). Voz/leads/baixo são curvas de atividade (aproximação, AUC ~0,88–0,92; `2026-12-05_VALIDADE_MEDICOES.md`) → só reações secundárias, com ganho.

## Mapeamento dado → verbo → elemento (ganho em `PARAMS['react']`, `t1_params.py`)
| Dado (exportação v0.2) | Sinal (`t1_signals.Signals`) | Verbo | Elemento | Ganho padrão |
|---|---|---|---|---|
| `tempo.beats_s` | `beat` (batida comum 0,55; tempo 1 = 1,0; ataque 10 ms, queda 140 ms) | scale_punch (mola 3 Hz ζ 0,42) + pico de emissão/luz + giro da gaiola; onda que sai do núcleo pelos 21 anéis com LED interno | **núcleo (principal)** + anéis | `beat` 1,0 |
| `events.downbeat` / `tempo.downbeats_s` | `down` (queda 320 ms), `bar_phase` | acento extra no soco (`downbeat_accent` 0,8); empurrão + roll alternado de câmera; tremor curto | núcleo, câmera | `downbeat` 1,0 |
| `events.phrase_4` / `phrase_8` | `phrase` (frase 4 = 0,6; frase 8 = 1,0; queda 700 ms) | clarão longo do coração/luz (`phrase_heat` 1,2, `phrase_light` 0,5); giro de 1/24 do halo; corte de plano (`cut_event`) | núcleo, halo, câmera | `phrase` 1,0 |
| `music.sections` (fronteiras) | `sec_changes` | não-drop: abertura parcial do portal (`section_open` 0,35) + clarão (`section_flash` 0,5); **drop**: explosão do portal + abertura do túnel + plano de drop; ganho de seção (breakdown 0,35 … drop 1,0) | portal, anéis, câmera | `section` 1,0 |
| grade: tempos 2 e 4 (pos. no compasso a partir do tempo 1) × `curves.mid` | `backbeat` | disperse/reassemble (piso `backbeat_mid_floor` 0,35) | fragmentos do portal | `backbeat` 0,8 |
| grade: colcheias × `curves.high` | gatilho com `rune_gate` 0,30 | runas em perseguição até o núcleo | runas de parede | `high` 0,8 |
| `curves.bass_env` (+ `bass_midi`) | `bass` | onda/subida do terreno, luz grave magenta, altura/cor do núcleo pela nota | terreno, luz grave, núcleo | `bass` 0,8 |
| `curves.lead_env2` × `leads_chroma` (+ `chord_change`) | `lead`, `chroma` | brilho por classe de altura; giro por troca de acorde | halo de sigilos | `lead` 0,8 |
| `curves.vocal_env` (FRACO) | `vocal` (ataque 80 ms, queda 450 ms) | potência da contraluz × (1 + 1,6 × voz × ganho) | contraluz fria do fim do túnel | `vocal` 0,5 |
| `curves.sub` | acima de `sub_gate` 0,45 | micro-tremor de câmera | câmera | `sub` 0,4 |
| `curves.energy` | | base do LED dos anéis | anéis | `energy` 0,5 |
| `events.kick/snare/hat` (tuned4) | `kick/snare/hat` | (mesmos verbos de antes) | | **0** (desligados; ligar só com detector validado) |

Controlador **`AUDIO_BANDS`** (empty no .blend): `beat, downbeat, bar_phase, backbeat, phrase, section_gain, energy, sub, bass_s, mid_s, high_s, bass_env, lead_env, vocal_env` (keyframes lineares por quadro) para drivers e futura exportação à Unreal.

## Sobreposição de tempo (Hey Ya)
A exportação v12 do Hey Ya (14:11) é ANTERIOR ao T1F (15:43): está em meio-tempo (79,5 bpm, 14 saltos, UM na caixa). O tempo 1 aprovado na escuta7 é o do T1F (159 bpm, UM a cada 1,51 s, 0 saltos). `anim1_tempo_overlay.py` lê o cache `lab/t1f/HeyYa.pkl` e roda `analyser.structure.analyse_structure` (só importa) → `lab/anim1/Outkast___Hey_Ya__Remix.tempo_overlay.json` (local), que substitui batidas, tempo 1, frases e seções **só dentro da janela 30–90 s**. `Signals` aplica qualquer `<slug>.tempo_overlay.json` de `PARAMS['tempo_overlay_dir']`; sem arquivo = exportação pura. **Quando a exportação for refeita com o T1F, apagar a sobreposição.**

## Como reproduzir
```
blender -b --factory-startup --python scripts/blender/lab_t1_tunel/anim1_tempo_overlay.py -- HeyYa Outkast___Hey_Ya__Remix
blender -b --factory-startup --python scripts/blender/lab_t1_tunel/build_t1.py -- F:/Projetos_2/Visualizer_2027/blender/lab_t1_anim1_sweet.blend sweet auto
blender -b --factory-startup --python scripts/blender/lab_t1_tunel/build_t1.py -- F:/Projetos_2/Visualizer_2027/blender/lab_t1_anim1_heyya.blend heyya 34.7
blender -b blender/lab_t1_anim1_<m>.blend --python scripts/blender/lab_t1_tunel/render_t1_video.py -- <saida.mp4> 50 12
```
Trocar a música = trocar a chave (`SONGS`: sweet, candy, mambo, bluemonday, freaky, heyya, psycho); geometria/materiais idênticos.

## Renders
Locais (fora do Git), 960×540 (50%), Cycles 12 amostras OptiX, 30 fps, H.264 + AAC, ~7,3 min cada:
- `renders/iterations/anim1_sweet_1.mp4` — Sweet 41,23–51,23 s (build → **drop em 4,0 s**, 21 batidas, 6 tempos 1). `aud`: 10,01 s, RMS 0,290.
- `renders/iterations/anim1_heyya_1.mp4` — Hey Ya 34,7–44,7 s (trecho da escuta7 aprovado; 27 batidas a 159 bpm, 7 tempos 1, mudança de seção em 6,82 s). `aud`: 10,01 s, RMS 0,233.
- Folhas de quadros: `anim1_sweet_1_quadros.png` (62 antes do UM / 67 tempo 1 / 81 batida comum / 128 drop) e `anim1_heyya_1_quadros.png` (67 / 72 tempo 1 / 84 batida comum / 210 seção + UM).
Leitura: hierarquia clara — repouso escuro, tempo 1 com clarão forte e gaiola maior, batida comum em nível médio; fragmentos acendem no contratempo; drop da Sweet abre o portal com o núcleo à vista; mesma cena/materiais nas duas faixas (só keyframes mudam).
Observação (não corrigida, aguarda o olhar do usuário): Hey Ya quadro 210 fica claro demais (clarão de seção + tempo 1 + corte para o plano 3 próximo ao portal no mesmo instante). Ajuste sugerido só por parâmetro: `section_flash` 0,5→0,3 ou `phrase_light` 0,5→0,3.

## Próximos passos
1. Escuta/olhar do usuário nos 2 clipes: o núcleo pulsa em TODA batida com acento claro no UM? a frase/seção se percebe? as secundárias não competem com o núcleo?
2. Refazer a exportação com o T1F (Hey Ya 159 bpm) e apagar `lab/anim1/*.tempo_overlay.json`.
3. Ajustes finos só por `react.*` (ex.: `vocal` 0,5→0,3 se a contraluz "respirar" demais).
4. Kick/caixa individuais voltam (`react.kick/snare` > 0) só quando houver detector validado por escuta.
