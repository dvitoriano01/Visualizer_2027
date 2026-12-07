# HANDOFF 2026-12-07 — LER PRIMEIRO NA RETOMADA
Junto com `PENDENCIAS.md` (lista única; §0 = o que aguarda o usuário) e `ESCUTAS_SEGUNDA.md` (§ RESPOSTAS e § E3).

## Mandato (usuário, 2026-12-07 ~19:40Z)
"Administre a janela que temos até amanhã. Vamos consumir os 100% de forma inteligente, de agora até umas 12 horas de trabalho à frente."
- Gargalo = limite SEMANAL (81% às ~20:10Z; renova 2026-12-08 18:00Z). Referência: ~6–9 pontos da janela de 5 h = 1 ponto semanal.
- Sem novos agentes por ora. Fechar docs + commit antes de 95%. PUSH sem autorização nesta sessão.
- Checagem por hora (cron de sessão, :17) e computador sem suspender enquanto houver trabalho.

## O que aconteceu
1. Escutas respondidas: gabarito de kick e rufo do GT2 validado; curva de atividade (voz, leads, baixo) = CANON; hat inconclusivo; clarão deve entrar no impacto do drop; VDX1 e 03 no contratempo.
2. Audio Trigger (compra do usuário): a Lite não analisa áudio; usado só como ideia de camada de mapeamento.
3. Direção nova: referências de **reação por grupos de luz** (só a técnica; `TECNICAS_PROCEDURAIS.md`), muitos templates de estilos diferentes, símbolo central = capa/logo/foto do usuário, **nosso Ico, sem o anel**.

## Entregas
| Frente | Onde | Estado |
|---|---|---|
| **C4** luz por zonas sobre foto + Ico | `scripts/blender/lab_c4_luz_zonas/` | EXPERIMENT; quadros `renders/iterations/c4_iter07_ico_beco_e_capa.png`; vídeo `c4_iter08_video_sweet_drop.mp4` em render |
| **T3** galeria 3D (Sonnet) | `scripts/blender/lab_t3_galeria/`, `2026-12-07_HANDOFF_frente_T3.md` | EXPERIMENT; `t3_iter04_folha.png`; ~11 s por quadro |
| **Final do estudo** (Opus) | `2026-12-07_HANDOFF_frente_FINAL_ESTUDO.md` | EXPERIMENT, nada integrado; contratempo resolvido; Hey Ya 43,78 s; 808/trap e caixa fracos |

## Como rodar o C4 (Blender headless; caminhos absolutos)
- `c4_ico.py -- <pasta> <poses> 0.50 0.40 0.23 [capa=img]` (poses cobrem 72°)
- `c4_luz.py -- <saida> ico=<pasta> [foto=img]` (6 estados + folha)
- `c4_video.py -- <mp4> <lab/export/*.full.v02.json> <wav> <t0> <seg> ico=<pasta>`
- Parâmetros em `c4_params.py` (foto, tema, canais, reação, Ico). Origem do Ico: Space & Time `artifact/02_artifact.py`.

## Limites conhecidos do C4
- Capa pequena e cortada pelas arestas; na caverna o piso molhado e os filetes não convencem.
- O vídeo usa o detector padrão da exportação (kick confunde baixo em EDM), não o kick2.

## Fila (ordem)
1. Aplicar a avaliação do usuário (C4, T3, E3).
2. Capa legível (opções em quadros).
3. Nosso Ico na T3 (se o usuário quiser) e animação com áudio.
4. C4: 16:9, temas, molhado/filetes por tipo de foto, vídeo com Hey Ya (já com a fronteira nova).
5. Pedir PUSH.
