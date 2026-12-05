# HANDOFF — Frente S (cena cinematográfica T1 "Túnel rúnico fraturado") — 2026-12-05
Status: **EXPERIMENT, PAUSADO** por mudança de prioridade do usuário (detecção de áudio primeiro; animações voltam depois como laboratório).

## O que foi construído
- `scripts/blender/lab_t1_tunel/` (tudo por script; rebuild do zero em ~3 s):
  - `t1_params.py` (THEME paleta/ambiente, PARAMS geometria/reações/câmera/render, SONGS sweet/candy/mambo/bluemonday/freaky), `t1_signals.py` (carregador tolerante v0.2: prefere `.full.v02.json`; sem curva, sintetiza envelope por eventos com ataque/decaimento por canal; aceita `chord_change` e `vocal_env` opcionais), `t1_lib.py` (nós, bake rápido de keyframes via channelbag do Blender 5).
  - `01_tunel.py` … `08_render_pos.py` + `build_t1.py`; `render_t1.py` (folha de quadros), `render_t1_video.py` (MP4 H.264 + AAC, verifica áudio com `aud`), `mp4_quadros.py` (quadros de um MP4 pelo VSE, sem ffmpeg), `t1_eventos.py` (quadros de cada evento no trecho).
- `blender/lab_t1_tunel.blend` (Sweet, 41,2–51,2 s, drop no quadro 121), `blender/lab_t1_tunel_candy.blend` e `_mambo.blend` (builds anteriores a iter03; refazer). Ficam LOCAIS (não commitados).

## Mapa canal → verbo (07_reacoes.py)
| Canal | Verbo | Dinâmica |
|---|---|---|
| kick | núcleo scale_punch + clarão; onda que sai do núcleo pelos 21 anéis (atraso = distância/42 m/s) com LED interno; micro-tremor de câmera | mola 3 Hz ζ 0,42 (overshoot); anéis 4 Hz ζ 0,5 |
| snare | 48 fragmentos do portal dispersam e remontam; rachaduras internas acendem | cada peça com direção, atraso 0–4 quadros, massa e giro próprios |
| hat | runas de parede cintilam em sequência (perseguição até o núcleo, 2 runas por hat) | ataque 0, queda 70 ms |
| baixo | terreno ondula (onda GN que corre do núcleo; amplitude e velocidade pelo `bass_env`) e sobe; luz grave magenta; nota do baixo move o núcleo na vertical e muda a cor do coração | mola 1,3 Hz ζ 0,9 (inércia) |
| leads | halo de 12 sigilos: brilho = `lead_env` × `leads_chroma[pc]`², cor fixa por classe de altura | ataque 60 ms, queda 350 ms |
| estrutura | tempo 1: empurrão + roll alternado; corte em `phrase_4` e a cada 2 compassos no drop (chaves de subquadro: motion blur não mistura planos); drop: explosão do portal + abertura dos anéis + clarão + plano de drop; breakdown/build: ganho de seção 0,35/0,65 | |

## Renders existentes (`renders/iterations/`)
- `T1_iter01.png`, `T1_iter02.png` (6 quadros: 30, 118, 126, 140, 200, 280), `T1_iter03.png` (30, 128, 200). 960×540, 20 amostras, OptiX. Tempo: ~2,5 s/quadro (1ª execução +165 s de compilação do kernel).
- **Nenhum MP4.** `T1_iter04_sweet.mp4` foi interrompido no início (pedido do coordenador) e apagado.
- Estimativa medida: clipe de 10 s (300 quadros) a 960×540 ≈ 12–13 min; 1080p deve passar de 15 min → dividir em 3 partes de 100 quadros ou baixar amostras.

## Próximos passos (ao retomar)
1. Rebuild (iter04 já está nos scripts: rachaduras só nos veios, plano de drop mais lento, cortes no drop) e renderizar `T1_iter04_sweet.mp4` (`render_t1_video.py -- <mp4> 50 16`), conferir com `mp4_quadros.py` nos quadros de evento (`t1_eventos.py`).
2. Mesma cena com `candy` e `mambo` (`build_t1.py -- blender/lab_t1_tunel_<m>.blend <m>`), clipes `T1_iter04_candy.mp4`, `T1_iter04_mambo.mp4`; depois 1 clipe 1080p.
3. Observações de dados para a frente A/B: Mambo sem hats após 3,9 s do trecho e só 4 snares em 10 s; Candy sem bateria antes do drop (intro) e só 9 kicks em 10 s; Sweet sem snares antes do drop. Quando `events.chord_change` existir, o halo já gira 1/24 de volta por troca.
4. Pendências de visual: chão ainda com cara de areia (testar sombreamento facetado ou textura de rocha local de `F:\FREEPIK` copiada para `assets/textures/t1/`); conferir a vinheta (máscara elíptica do compositor 5.2) e a onda do terreno em movimento.

## Commits
Ver `git log` (mensagens começando com "T1"). Sem push.
