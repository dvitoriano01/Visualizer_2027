# FILA DE AGENTES

Briefs prontos para lançar (frentes independentes). Reabastecer a cada entrega; nenhum agente termina sem outro rodando ou na fila. Modo atual: **Normal** (no máximo 1 Opus por vez).

| # | Frente | Modelo sugerido | Pré-requisito | Brief |
|---|---|---|---|---|
| 1 | Missão 01: análise do material dos vídeos → entradas T-NN em `TECNICAS_PROCEDURAIS.md` | Sonnet (Opus só se a análise visual for crítica) | Usuário entregar o material | Ler resumo, txt e quadros; listar técnicas, aplicabilidade (Blender/Unreal), custo, riscos; propor 3 experimentos |
| 2 | Consolidar contrato de sinais de áudio (lista completa de canais e faixas) | Sonnet | Leitura de `assets/audio/*.json` do Space & Time (autorizada) | Completar `PARAMETROS_ANIMACAO.md §1` |
| 4 | E6: trilha de clique WAV + MP4 com áudio (iter05) e ajuste fino da onda do snare | Sonnet | Blender 5.2 headless (sem instalar nada) | Gerar WAV com `wave`+numpy no Python do Blender, juntar ao MP4, comparar com iter04 |
| 5 | Detector kick/snare próprio (fluxo espectral por banda) validado no WAV de teste do Space & Time | Sonnet (Opus só se a heurística travar) | Leitura do WAV (autorizada, só leitura) | Saída JSON `kick`/`snare`; comparar com a partitura |
| 6 | Verbos `fracture`/`disperse` + variantes de segmento e tema no E6 | Opus (geometria/fratura é o ponto difícil) | Item 4 concluído | Fratura por Geometry Nodes (sem addon), dispersão por gatilho, tudo temável |
| 3 | Migração dos 3 templates | — | Pedido do usuário | Copiar (nunca mover), registrar origem, ajustar caminhos |
