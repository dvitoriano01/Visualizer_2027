# TPL20 — refino das 4 evoluções (2026-12-10) — EXPERIMENT

Arquivos: `scripts/blender/lab_tpl20/fam_evolucao.py`, `core_evolucao.py` (novos: `piso`, `grade_led`). Nada do núcleo nem dos `lab_t*` foi editado.
O T3 recebe o novo mapa **em memória** (`C3.GRUPOS.update` / `C3.GANHO.update` antes de executar `01/02/03`); o arquivo antigo não muda.

## Antes → depois
| Template | Antes | Depois |
|---|---|---|
| galeria_agua (T3) | drop carregado: lamelas brancas + 12 feixes + 70 faíscas competindo com a capa | no drop as lamelas, o meio e os filetes **apagam** (`*(1-0.8*drop)`); a capa (herói) acende forte; 3 pares de feixes; 22 faíscas; glitch 0,018. Lamelas com ganho menor (3,2) |
| artefato_alien (T4c) | galeria do T3 ao fundo, confuso; herói cortado no quadro | salão escuro: piso molhado com pocas + probe, névoa baixa, poeira alta, **grade de LED em quadrados concêntricos** (onda corre para fora), contraluz fria. Herói único (lado 2,6), câmera 17,5 m/50 mm (9:16: 19 m/35 mm), núcleo menos estourado; 4 satélites girando (1 volta/compasso) |
| monolitos_fog (T2) | herói pequeno, anel de pedra pesado no 1º plano | anéis 'R' removidos; herói 1,45× num pivô; anéis giram pela `onda` + tranco na caixa; runas de 2–3 traços; placas com `piso_molhado`; névoa baixa (1,2 m) + poeira fina; 3 feixes; câmera r=15, z=3,4, 30 mm |
| tunel_runico (T1) | bom | não alterado; animação conferida |

## Mapa canal → verbo (REACOES)
| | kick | caixa | hat | baixo | onda | drop |
|---|---|---|---|---|---|---|
| galeria_agua | lamelas + água ondula | pórticos do meio + feixes leves | filetes do teto | abside/névoa do fundo | LED na borda da água | capa acende, feixes cheios, demais apagam, linhas, faíscas |
| artefato_alien | veios A + luz interna | satélites pulsam | veios C + feixes | veios B + névoa baixa | grade do piso para fora / satélites giram | 8 blocos abrem + faíscas + glitch |
| monolitos_fog | núcleo + magma | tranco nos anéis + feixes leves | runas | monólitos sobem + névoa | anéis giram | casca de 20 painéis abre + faíscas |

## Provas (renders/iterations)
- `tpl20_<id>_calma.png`, `_drop.png` (galeria, artefato, monolitos); `tpl20_<id>_9x16.png` (as 4).
- `tpl20_galeria_agua_estados.png`, `tpl20_artefato_alien_estados.png` (1_calma..6_drop, 3×2).
- `tpl20_evolucao_animacao.png`: `tpl_animar` t0=20 seg=4 quadros 8/60/116 — galeria (REEL, Mambo), artefato (REEL, Mambo), monolitos (REEL), túnel (REEL). Os quadros mudam em todos.
- Tempo: montagem 0,2–1,5 s; quadro 50% EEVEE 32 amostras 4–11 s (galeria com névoa até 24 s); quadro animado 40% 1,4–6,5 s.

## Limites
- No trecho 20–24 s não há drop: **drop animado não verificado** (só por estado).
- artefato: kick/caixa/hat/baixo são sutis (veios); feixes do hat pouco visíveis. Topo do cubo verde muito claro (contraluz/névoa).
- monolitos: tudo âmbar (monocromático); piso pouco legível.
- galeria: os feixes do teto quase não aparecem (a névoa extra criou uma faixa sobre a capa e foi retirada).
- `tpl_animar` avança a câmera em +Y do mundo: no artefato (câmera com azimute) o herói escorrega para a direita. **Pedido de núcleo:** avanço ao longo do eixo de visão da câmera.
