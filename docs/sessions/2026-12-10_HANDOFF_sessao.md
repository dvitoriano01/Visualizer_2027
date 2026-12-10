# HANDOFF 2026-12-10 — LER PRIMEIRO NA RETOMADA
Junto com `docs/MAPA_DE_REUSO.md` (seção TPL20), `PENDENCIAS.md` e `2026-12-10_PLANO_AUTONOMO.md`. O handoff de 12-08 vale para C5/C6/T3/T4c.

## 1. Pedido vigente (usuário, 12-10 ~16h, pelo celular)
- Foco: **evolução dos templates 3D**; variar reações com áudios diferentes; criar **pelo menos 20 templates realistas** (nada de
  aparência plástica/amadora), **automatizáveis e refeitos headless no SaaS**, reaproveitando nossa biblioteca e códigos.
- Recursos pedidos: **água, fog, caos, LEDs reativos e sequenciais**, mesclados com reações no ambiente.
- Referências (12 imagens, locais em `reference/templates_20/`, ignorado pelo Git): túnel de anéis, corredor de LEDs, corredor de
  circuitos, 3 planetas alienígenas, lua + grade + notas (3), olho-esfera LED sobre plateia, mão e hélice holográficas.
  Regra CANON 12-03: só TÉCNICA; elementos, paleta e cenário são nossos.
- "UTILIZE NOSSA BIBLIOTECA" (FAB, Megascans, Freepik, nossos scripts) e "CONFIRA BLENDER CONECTADO".
- Modo: Normal com agentes (usuário pediu administrar agentes). Janela de 5 h em ~7% no início; semanal 1%.

## 2. Estado do Blender MCP
- `blender` (stdio, `uvx blender-mcp`) está **failed / Connection closed** nesta sessão; o Blender 5.2.1 do usuário (sem arquivo,
  aberto 16:10) ouve na porta 9876. Tudo aqui roda **headless** (`blender -b --factory-startup`), sem depender do MCP.
  Reconectar o MCP é ação do usuário (painel de MCP/conectores do app) ou autorização expressa para eu reconectar.

## 3. Fábrica TPL20 (EXPERIMENT) — `scripts/blender/lab_tpl20/`
- `tpl_params.py`: catálogo dos 20 templates (id, família, paleta, semente, flags), PALETAS, canais (kick, caixa, hat, baixo, drop, base,
  **onda**), GRUPOS e ESTADOS. Tudo trocável aqui.
- `tpl_core.py`: materiais PBR (metal escovado, painel, **piso molhado com poças**, água, emissivo reativo), `led_seq`/`expr_onda`
  (LED sequencial pela fase do compasso), `neblina` (volume reativo), `luz` (driver), `camera`, `render_setup` (EEVEE + raytracing +
  bloom; CYCLES opcional), `estado`.
- `build_tpl.py` (um template, estado, PNG/.blend) e `tpl_animar.py` (anima com a ANÁLISE de qualquer áudio de `lab/export`; trocar o
  áudio não muda cena nem material; câmera de cinema com dolly, tremor, empurrão no drop; salva .blend).
- Família feita por mim: `fam_aneis.py` (3 templates: ciano, magenta, âmbar). Quadros: `renders/iterations/tpl20_iter03/04/05_*.png`.
  Medido: ~2,6 s por quadro 960×540 a 32 amostras; ~1 s a 40% em animação.
- Contrato de família: `fam_<familia>.py` com `build(spec, formato) -> camera`. Quem adiciona família não mexe no núcleo.
- Em execução (agentes, 12-10): corredor+planeta (Sonnet), lua+esfera (Sonnet), hélice+evolução dos T1/T2/T3/T4c (Opus).
  Handoffs deles: `2026-12-10_TPL20_*.md`.

## 4. Limites conhecidos do TPL20 (aneis)
- As 3 variantes de anéis diferem só por paleta/semente/qtde: faltam variações estruturais (raio, raios, palco, água).
- O palco do fundo ainda é pequeno e escuro; falta HUD/legendas e saída 9:16 testada; sem partículas/poeira; sem vídeo ainda.
- Biblioteca (FAB/Freepik) ainda NÃO usada: preferência por procedural; usar só com registro de origem e licença.

## 5. Próximos (autônomo)
1. Integrar os relatórios dos 3 agentes; medir tempo por quadro e 9:16 de cada família.
2. Variações de REAÇÃO por template (mapa canal→verbo em `tpl_params`), testando 3 áudios (Sweet, Hey Ya, Mambo).
3. Vídeo curto com som (render_video_audio.py) só dos aprovados nos quadros; depois HUD/legendas (reuso `t3_legendas`/`c5_texto`).
4. Rotina headless única (`rodar_todos.py`) para o SaaS: lote de 20 × áudio × formato.
