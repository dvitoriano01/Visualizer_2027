# GENERAL GUIDE — Visualizer_2027

## 1. Finalidade
Índice, governança, decisões oficiais e referências centrais. Deve permanecer conciso: detalhes ficam em `docs/sessions/` e nos documentos por assunto.

## 2. Documentos oficiais
- `../CLAUDE.md` — regras de entrada e operação (raiz).
- `SECURITY.md` — segurança, confidencialidade e autorização.
- `MASTER_BRIEF.md` — conteúdo ESTÁVEL (protocolo, visão, CANON, arquitetura).
- `GENERAL_GUIDE.md` — este guia (governança, índice, decisões).
- `CURRENT_STATE.md` — situação atual e retomada.
- `ISSUES_AND_SOLUTIONS.md` — bugs, dificuldades e soluções.
- `PARAMETROS_ANIMACAO.md` — contrato de sinais de áudio e parâmetros animáveis.
- `PROJETOS_IRMAOS.md` — relação com Space & Time e ZENTRAW.
- `TEMPLATES_CATALOGO.md` — templates, parâmetros e status.
- `TECNICAS_PROCEDURAIS.md` — técnicas de animação procedural e análise de espectro.
- `templates/` — modelos de handoff e de registro de sessão. `sessions/` — documentos por sessão.

## 3. Governança: CANON / PRODUCTION / EXPERIMENTS
- **CANON:** decisões aprovadas pelo usuário; não alterar sem aprovação.
- **PRODUCTION:** métodos atualmente em uso.
- **EXPERIMENTS:** testes e hipóteses não validados; não tratar como oficiais.
Registrar sempre categoria, status e data. Experimento aprovado: documentar a aprovação antes de promover.

## 4. Regras de trabalho
1. Preservar referências e trabalho validado. 2. Alterações pequenas, específicas e verificáveis. 3. Nada de resultado sem evidência. 4. Sinalizar conflitos e informação insuficiente. 5. Não ampliar escopo nem transmitir dados sem autorização. 6. Consultar `SECURITY.md` antes de operação sensível. 7. Ao encerrar, atualizar `CURRENT_STATE.md`, `ISSUES_AND_SOLUTIONS.md` e o handoff do dia.

## 5. Índice de sessões
- **[Handoff 2026-12-03: E6 validado e próxima sessão (LER PRIMEIRO)](sessions/2026-12-03_HANDOFF_e6_proxima_sessao.md)**
- [Handoff 2026-12-02: criação do projeto e Missão 01 (superado)](sessions/2026-12-02_HANDOFF_criacao_e_missao01.md)
- [Fila de agentes](sessions/FILA_DE_AGENTES.md) · [Recorrentes](sessions/RECORRENTES.md)
- [Modelo de handoff](templates/HANDOFF_TEMPLATE.md) · [Modelo de registro de sessão](templates/SESSION_LOG_TEMPLATE.md)
- [Diário de iterações do Blender](../notes/progress.md)
- Origem (Space & Time): handoff dos templates audio-reativos em `C:\Projetos\SpaceAndTime\docs\sessions\2026-12-02_HANDOFF_templates_audioreativos.md`

## 6. Histórico de decisões
| Data | Decisão | Categoria | Status | Referência |
|---|---|---|---|---|
| 2026-12-02 | Visualizer_2027 é o laboratório que alimenta as animações audio-reativas do Space & Time e o Gerador de 3D Visualizers (ZENTRAW); técnicas avançadas de animação procedural e análise de espectro, com tecnologias novas do Unreal/Blender/IA. | CANON | Aprovado (usuário) | MASTER_BRIEF §2 |
| 2026-12-02 | Projeto é braço do Space & Time: herda TODAS as regras (segurança, push, modos de ritmo, teto do Opus, custo de tokens, estética). | CANON | Aprovado (usuário: "vamos manter tudo") | CLAUDE.md |
| 2026-12-02 | Referências antigas não são duplicadas; as novas são salvas em `reference/` deste projeto. | CANON | Aprovado | CLAUDE.md |
| 2026-12-02 | Um projeto conhece o outro (`PROJETOS_IRMAOS.md` nos dois lados), cada um com sua competência; edição do projeto antigo limitada à documentação de ligação. | CANON | Aprovado | PROJETOS_IRMAOS.md |
| 2026-12-02 | Repositório `dvitoriano01/Visualizer_2027` (privado) criado pelo usuário; push só com "sim". | CANON | Aprovado | CLAUDE.md |
| 2026-12-02 | Templates iniciais (Holograma, Cubo, Lattice) continuam no Space & Time até o usuário pedir migração. | PRODUCTION | Proposto pelo agente, a confirmar | TEMPLATES_CATALOGO.md |
| 2026-12-03 | Cópias/inspirações de vídeos de terceiros são apenas ideias de técnica, para reproduzir em qualquer outro mundo/história; sem copiar visual, assets ou paleta; implementação agnóstica de tema. | CANON | Aprovado (usuário) | CLAUDE.md, TECNICAS_PROCEDURAIS.md |
| 2026-12-03 | Experimentos do Blender rodam em modo headless (`blender -b --factory-startup`), sem usar a sessão aberta na porta 9876, que pertence ao Space & Time. | PRODUCTION | Em uso | ISSUE-2026-12-03-04 |
| 2026-12-03 | E6 (núcleo esférico + anel segmentado) validado com partitura sintética; sincronia ouvida e kick/snare de música real pendentes. | EXPERIMENT | Em andamento | TECNICAS_PROCEDURAIS.md |
| 2026-12-02 | O laboratório terá projeto **Unreal PRÓPRIO** (não usa o do Space & Time); local e versão a definir antes de criar. | CANON | Aprovado (usuário) | MASTER_BRIEF §4 |
| 2026-12-02 | ZENTRAW está paralisado (projeto complexo); o usuário enviará a documentação quando precisarmos entrar nessa parte. Nada é lido antes. | CANON | Aprovado (usuário) | PROJETOS_IRMAOS.md |
| 2026-12-02 | Push: mesma regra do Space & Time, liberado com autorização do usuário ou por agendamento dele. Regras de permissão do Claude Code só o usuário altera. | CANON | Aprovado (usuário) | CLAUDE.md |
| 2026-12-02 | Apagar a pasta vazia `F:\Projetos_2\Visualizer` (autorizado). Tentativa falhou: pasta em uso por outro processo (provavelmente a sessão que a tinha aberta). Apagar depois de fechar essa sessão. | PRODUCTION | Pendente | — |
| 2026-12-02 | Instalar ffmpeg/Whisper/Python (para ler vídeo e áudio) exige autorização expressa e dupla confirmação. | CANON | Herdado | SECURITY §6 |
