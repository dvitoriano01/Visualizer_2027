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
| 2026-12-04 | **Audio Analyser: meta = DETECTAR elementos (kick, snare, hat, baixo, leads, vocal, estrutura) numa mix L/R com precisão suficiente para animar em nível profissional.** NÃO é meta entregar stems limpos (Virtual DJ/Serato/Moises) nem perseguir a precisão máxima de stem; não travar o projeto nisso. Critério proposto e aceito: erro de tempo ≤ 1 quadro a 30 fps (~33 ms); F1 ≥ 0,85 em kick/snare/hat reais. Stems são só gabarito, nunca entrada do produto. | CANON | Aprovado (usuário) | CLAUDE.md (seção Audio Analyser), MASTER_BRIEF §3 |
| 2026-12-04 | Push de 21 commits (`47ad15f..6feb0f0`) executado pelo usuário no terminal (o classificador de permissões bloqueou o push do agente: "vazamento de informação sensível"; regra de permissão é do usuário). | PRODUCTION | Aprovado (usuário) | CLAUDE.md §Regras de push |
| 2026-12-04 | Sound Nodes Lite descartado: não aparece no Get Extensions; função coberta pelo nó nativo `Sample Sound Frequencies` e pelos nossos scripts. | EXPERIMENT | Decisão do agente, aceita | handoff 2026-12-04 |
| 2026-12-05 | Instalação autorizada (dupla confirmação) em `F:` (`lab/site`, ignorado pelo Git, Python do Blender, `pip --target`): librosa, scipy/numba, soundfile, PyTorch (CPU), torchaudio, demucs, onnxruntime, basic-pitch (ONNX, sem TensorFlow), resampy, pretty_midi, mir_eval. **Demucs só em laboratório/teto de medição; nunca no produto** (licença dos pesos incerta, provável NC). | CANON | Aprovado (usuário) | handoff 2026-12-04, atualizações 3–4 |
| 2026-12-05 | **Separação em stems por modelo, laboratório (usuário, dupla confirmação 09:0x UTC):** "o user vai mandar áudio stereo. Vamos pegar este áudio, separa-lo em STEMS e analisa-lo internamente" + escolha "Demucs no lab + checar licença". Agora: separar a mix L/R com Demucs `htdemucs` (já baixado em `lab/hf`, CPU) e rodar os detectores nos stems separados, medindo contra os stems reais (teto). **Produto:** só com separador de licença comercial verificada (Demucs/Open-Unmix/Spleeter-ONNX a checar); Demucs continua fora do produto até a licença dos pesos ser confirmada. | CANON (lab) | Aprovado (usuário) | ESTADO_AUTONOMO 2026-12-05 |
| 2026-12-05 | **Licenciamento resolvido pelo usuário (~12:20 UTC):** Demucs `htdemucs` (código MIT; pesos de uso científico/não comercial) fica **estritamente em P&D local**: pesquisa, benchmarking, prototipagem, validação. **O produto final não empacota, distribui nem depende de pesos de terceiros**; stems temporários só como referência de validação, descartados depois. O entregável é o vídeo renderizado (com a master original) e o **motor próprio de DSP/análise**. Daqui em diante o foco é engenharia: DSP, extração de atributos, arquitetura do algoritmo próprio. | CANON | Aprovado (usuário) | ESTADO_AUTONOMO 2026-12-05 |
| 2026-12-05 | Downloads autorizados: GMD e E-GMD só-MIDI (CC BY 4.0, Google/Magenta, SHA256 conferidos) em `reference/datasets/`; pesos `htdemucs` (81 MB, Hugging Face) em `lab/hf`. Áudio dos datasets NÃO baixado (GMD 4,76 GB; E-GMD 90 GB). | CANON | Aprovado (usuário) | handoff 2026-12-04, atualização 4 |
| 2026-12-05 | **Frente A (análise musical) roda no Opus 5.5 esforço ALTO** (o Fable não está disponível no app do usuário). Orçamento: até 100% da janela de 5 h, liberado por progresso mensurável (freios: 20 pontos sem progresso, 15 pontos em 15 min, 85% fecha). Esta decisão SUBSTITUI, para este agente, o teto de ~50%/60% do Opus herdado. Créditos de uso extra DESATIVADOS pelo usuário. Monitor: Sonnet a cada ~20 min; encerrar sessão só com OK do usuário. | CANON | Aprovado (usuário) | docs/sessions/BRIEF_FABLE_A_analise_musical.md, FILA_DE_AGENTES.md |
| 2026-12-05 | Músicas comerciais e datasets de terceiros ficam só locais (`reference/Audio Reference/`, `reference/datasets/`, `lab/` no `.gitignore`). No Git vão só manifestos e JSON de tempos de eventos. | CANON | Aprovado (usuário) | .gitignore |
| 2026-12-06 | **CANON (usuário): profundidade de imagem no PRODUTO = Depth Anything V2 Small** (Apache-2.0, pesos sha256 715fade1…), com página de créditos/licenças de terceiros. NUNCA as versões Base/Large/Giant (CC-BY-NC). Reserva sem IA: pistas procedurais (08). A fonte de profundidade é peça trocável (09 ↔ 08). Fotos de usuários no servidor → termos de uso/LGPD; revisão jurídica antes do lançamento. |
| 2026-12-07 | **Cubo com a capa: centralizado por padrão, com opção acima / centro / abaixo para o usuário final**; a detecção do assunto continua como ferramenta opcional (`posicao=auto`). | CANON | Aprovado (usuário) | docs/sessions/2026-12-07_HANDOFF_frente_C5.md iter31 |
| 2026-12-07 | **Curva de atividade (voz, leads, baixo) = CANON** após escuta V1 do usuário ("Acompanha", vídeos `val_Sweet.mp4` e `val_Love_Missile.mp4`). Ressalva medida no GT2: a voz ainda dispara em material sem voz (pendência VOZ-GATE). | CANON | Aprovado (usuário) | docs/sessions/ESCUTAS_SEGUNDA.md § RESPOSTAS |
| 2026-12-07 | **Direção (usuário):** precisaremos de muitos templates de estilos diferentes; as referências de reação por grupos de luz valem como inspiração de técnica (a 1ª para 3D e foto do usuário, a 2ª para modelo 3D), somadas à nossa técnica de profundidade. | CANON | Aprovado (usuário) | docs/TECNICAS_PROCEDURAIS.md |
| 2026-12-07 | **Direção (usuário):** no modo luz por zonas, símbolo central representa capa/logo/foto do usuário, usando o NOSSO Ico, SEM o anel. A implementação (C4/T3) segue EXPERIMENT até avaliação. | CANON | Aprovado (usuário) | handoff 2026-12-07 |
| 2026-12-07 | **Direção (usuário):** no template com foto, a iluminação deve vir do reconhecimento da imagem; manter movimento e profundidade; a capa vai como textura de um CUBO aceso (o Ico não a sustenta); reaproveitar o que já existe em vez de recomeçar. | CANON | Aprovado (usuário) | handoff 2026-12-07 |
| 2026-12-07 | **Prioridade (usuário):** o foco é o 3D procedural; foto do usuário como cenário (detecção, profundidade) é só uma pequena parte do 3D Visualizer e recebe pouco tempo. | CANON | Aprovado (usuário) | docs/sessions/PENDENCIAS.md |
| 2026-12-07 | **Direção (usuário):** cinema no visualizer: câmera com tremor e textos estáticos; luz e sombra explícitas no chão/objetos; desfoque só no FUNDO, no kick 1, por 1 s; vídeo só depois de o .blend estar aprovado. | CANON | Aprovado (usuário); implementação EXPERIMENT | handoff frente C5 |
| 2026-12-08 | **Direção (usuário):** um único projeto com as saídas (Reels 9:16, YouTube 16:9, PNG); desfoque só por Depth of Field da câmera, intercalando no kick 1: fundo, nítido, cubo+legendas, nítido. | CANON | Aprovado (usuário); implementação EXPERIMENT | handoff frente C5 |
| 2026-12-08 | **Direção (usuário):** a transformação da foto do usuário em cenário pseudo-3D é o diferencial: não pode parecer troca de fundo; qualidade cinemática. Provar o mesmo template em várias cenas, com amostras de vídeo. | CANON | Aprovado (usuário) | docs/sessions/2026-12-08_HANDOFF_sessao.md |
| 2026-12-08 | **Direção (usuário):** três câmeras intercaladas (principal, alta e baixa na diagonal, girando em sentidos opostos, fundo levemente desfocado), as duas novas em CLOSE no objeto; textos fixos; o passo "desfoca cubo+legendas" do kick 1 CONTINUA (não tirar); giro sem 180°, até o limite aceitável. | CANON | Aprovado (usuário); implementação EXPERIMENT | handoff 2026-12-08 §5d |
| 2026-12-08 | **Direção (usuário):** 16:9 sem globo wireframe, rodapé no pé e cabeçalho no alto, com sombra suave nas letras (aprovada). Refazer os outros modelos com as novas câmeras; havendo janela, trabalhar nos modelos 3D reais. | CANON | Aprovado (usuário); implementação EXPERIMENT | handoff 2026-12-08 §5f–5h |
| 2026-12-08 | **Pedido (usuário):** duas animações no cenário 3D real: cabeça feminina branca reativa que fragmenta no drop (turbilhão, cortes, glitch, calmaria x caos) e cubos misturando sólido fragmentado, vidro e fio de luz. | CANON | Pedido; cubos EXPERIMENT, cabeça pendente | PEDIDO_cabeca_e_cubos.md |
| 2026-12-08 | **Reprovado (usuário):** cubos misturados (T4), "muito confuso". Pedido: um cubo de vidro, mini cubos satélites, luz interna reagindo; no drop abre, não explode. | CANON | Pedido; T4b EXPERIMENT | build_t4b.py |
| 2026-12-08 | **Correção (usuário):** o cubo é sólido, pedra vítrea opaca, chanfros retos, muitos cubinhos de tamanhos diferentes (artefato alien), não caixa de vidro. | CANON | Pedido; T4c EXPERIMENT | build_t4c.py |
