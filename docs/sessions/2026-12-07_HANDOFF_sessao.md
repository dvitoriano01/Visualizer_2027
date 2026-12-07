# HANDOFF 2026-12-07 — LER PRIMEIRO NA RETOMADA (atualizado durante o trabalho)
Junto com `PENDENCIAS.md` e `ESCUTAS_SEGUNDA.md` § RESPOSTAS.

## Mandato (usuário, 2026-12-07 ~19:40Z)
"Administre a janela que temos até amanhã. Vamos consumir os 100% de forma inteligente, de agora até umas 12 horas de trabalho à frente."
Gargalo: limite SEMANAL (80% às 19:55Z; reset 2026-12-08 18:00Z). Referência medida: ~6 pontos da janela de 5 h = 1 ponto semanal.
Modo: Normal ampliado (1 Opus + 1 Sonnet + coordenador). Fechar docs + commit antes de 95%. PUSH: sem autorização nesta sessão (perguntar).

## C4 — luz por zonas sobre a foto (EXPERIMENT; `scripts/blender/lab_c4_luz_zonas/`)
- Pedidos do usuário: referências de reação por grupos de luz (inspiração de técnica); "teste a imagem sem o anel, com símbolo no centro (capa/logo/foto do user)"; "use nosso Icosaedro ao centro"; "sem o anel".
- Feito: relighting 3D sobre a profundidade (DA-V2 Small), canais kick/caixa/hat/baixo/drop/base, névoa analítica, sombra e reflexo em espaço de tela, ponto de fuga automático (fim do piso), Ico do Space & Time em passes 3D (`c4_ico.py`), vídeo com áudio (`c4_video.py`).
- Rodar: `c4_ico.py -- <pasta> <poses> 0.50 0.40 0.23 [capa=img]`; `c4_luz.py -- <saida> ico=<pasta> [foto=img]`; `c4_video.py -- <mp4> <full.v02.json> <wav> <t0> <seg> ico=<pasta>`.
- Quadros: `renders/iterations/c4_iter07_ico_beco_e_capa.png`; vídeo: `c4_iter08_video_sweet_drop.mp4` (Sweet 40–52 s).
- Limites: capa pequena e cortada pelas arestas do Ico; na caverna o piso molhado e os filetes não convencem; vídeo usa o detector padrão da exportação (kick confunde baixo em EDM), não o kick2.

## Agentes em andamento
- Opus alto "FINAL DO ESTUDO" (`2026-12-07_HANDOFF_frente_FINAL_ESTUDO.md`).
- Sonnet "T3 galeria 3D de luz por zonas" (`scripts/blender/lab_t3_galeria/`, `2026-12-07_HANDOFF_frente_T3.md`).

## Fila depois (ordem)
1. Aplicar a avaliação do usuário sobre o vídeo C4.
2. Capa legível (maior, ou à frente do Ico) — mostrar as duas opções em quadros.
3. Saída 16:9 e 2–3 temas de cor; molhado/filetes automáticos por tipo de foto.
4. Segundo vídeo (Hey Ya) para provar que a reação segue qualquer música.
5. Consolidar entregas dos agentes em `PENDENCIAS.md`; handoff final; pedir PUSH.

## Entregas
- T3 galeria 3D (Sonnet) concluída: `renders/iterations/t3_iter04_folha.png`; detalhes em `2026-12-07_HANDOFF_frente_T3.md`. Fila: pôr o nosso Ico no suporte central (pedido do usuário para o C4; confirmar se vale para o T3); render mais rápido (11 s/quadro); animar com áudio.
