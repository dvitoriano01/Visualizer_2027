# HANDOFF 2026-12-06 (madrugada, ~01:00–06:40Z) — LER PRIMEIRO NA RETOMADA
Junto com: `PENDENCIAS.md` (lista única e viva), `ESCUTAS_SEGUNDA.md` (o que o usuário vai ouvir/ver na segunda, 2026-12-08), `FILA_DE_AGENTES.md` § FILA ATUALIZADA 2026-12-06.

## Estado
- **Cenário a partir da foto (C3):** CANON = Depth Anything V2 Small (Apache-2.0) no produto, com créditos e reserva procedural (GENERAL_GUIDE §6). `c3_dentro.py` põe o T1/ANIM1 dentro da foto; detalhes iter10–17 no doc `2026-12-05_C1_CENARIO_IMAGEM.md` (seção final).
  - Feito: lente ×0,8, centralização na zona central (≤ 8°), anel de energia (`10_anel_energia.py`) alternável com o portal de rochas a 70%, clarão do drop contido, sobra pela lente mais aberta, anel com tamanho aparente constante, câmera ENTRA na foto (segue 30% do avanço) + luz do anel (iter17).
  - Feedback do usuário: "só a Mambo mostrou interação; o resto parece tela de fundo" → iter17 responde; vídeo `c3_iter17_corredor_sweet.mp4` aguarda avaliação.
  - ANIM1 gerado para Mambo e Candy (`blender/lab_t1_anim1_{mambo,candy}.blend`, locais).
- **Audio Analyser — GT2 v1 entregue** (agente Opus; `2026-12-06_HANDOFF_frente_GT2.md`): kick2 0,93/0,91 (meta em EDM 4x4), rufos snare2 0,73, BPM 50/50, tom 0,78–0,91, baixo notas 0,43, leads AUC 0,92, voz AUC 0,78. Novo problema ALTO: fase da batida no contratempo (8/36). Nada integrado; aguarda escuta E2.
- **Gestão:** heartbeat 1×/h no Normal (cron 1a7bfb13, sessão), 30 min no Acelerado. Último uso: janela 41% (reset 09:30Z), semanal 76% (reset 08/12 18:00Z) → segurar o ritmo; próximo agente em Sonnet, com OK do usuário.

## Regras novas do usuário (memória)
- Para decidir: 4–6 quadros em estados diferentes; vídeo só para validar quando as imagens mostrarem evolução (`quadros-em-vez-de-video`).
- Economia de contexto NUNCA corta o fluxo: perguntas de decisão e entregas saem na hora (`economizar-contexto`).
- Toda pendência vai para `PENDENCIAS.md` no mesmo turno (`pendencias-lista-unica`).
- Referência de qualidade da cena com foto: o vídeo da caverna/Mambo (dolly reto, portal de rochas com sombra, paredes perto).

## Decisões em aberto (usuário)
- Lançar a frente FASE (Sonnet) — pergunta feita, sem resposta.
- Escutas/vídeos de segunda (`ESCUTAS_SEGUNDA.md`): E1 hat2, E2 GT2 (9 arquivos), V1 curvas VAL, C1/C2 vídeos da cena, A1 section_flash, D1 formato das curvas, D3 qualidade cinemática.

## Próximos passos
1. Com o OK: FASE (Sonnet). Depois GT2 v1.1, build-up, gate da voz.
2. Cena: aplicar o "entrar na foto" às outras fotos e decidir anel × rochas por tipo de foto após o feedback do iter17.
3. Pendências recorrentes da cena: esticão na caverna mehmet, placas soltas no neon.
