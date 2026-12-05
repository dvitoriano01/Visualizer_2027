# BRIEF — Fable, frente A: ANÁLISE MUSICAL do Audio Analyser (2026-12-05)
Cole na sessão nova (modelo Fable, pasta `F:\Projetos_2\Visualizer_2027`): "Leia e execute `docs/sessions/BRIEF_FABLE_A_analise_musical.md`."

## Antes de tudo (nesta ordem)
1. Ler `CLAUDE.md` (inclui a seção META E LIMITE do Audio Analyser), `docs/SECURITY.md`, `docs/sessions/2026-12-04_HANDOFF_audio_analyser.md` (estado real, números, resultados negativos) e `docs/DATA_ENGINE_CONTRATO.md`. Em seguida, `docs/sessions/FILA_DE_AGENTES.md` (frente A).
2. Medir uso: `mcp__ccd_session_mgmt__get_usage`. Registrar % da janela de 5 h e da semana no início, a cada marco e ao terminar.

## Meta
A partir da MIX L/R (nunca stems como entrada), detectar para animar em nível profissional: (1) **baixo** (notas e altura, separado do kick); (2) **leads/acordes** (chroma, tonalidade); (3) **estrutura**: tempo 1 do compasso, frases de 4/8/16 compassos, drops/breakdowns. Saída no contrato do Data Engine (segundos). "Bom o bastante para animar" já é suficiente; NÃO perseguir precisão máxima de stem nem separar áudio.

## Ferramentas já instaladas (não instalar mais nada sem pedir)
Python do Blender 5.2: `blender -b --factory-startup --python <script>` com `import lab_env` (scripts/audio/lab_env.py): librosa, scipy, numba, soundfile, torch CPU, onnxruntime, **basic-pitch (ONNX)**, mir_eval, pretty_midi. Demucs instalado mas SEM pesos e **proibido de usar** sem autorização do usuário. Pacote do analisador: `scripts/audio/analyser/` (tempo, grid, onsets, pipeline).
Gabarito disponível: stems da Sweet em `C:\Projetos\SpaceAndTime\reference\audio_stems\SWEET DISPOSITION EDIT` (só leitura), `assets/audio/sweet_stems_analysis.json` (cuidado: gabarito de bateria é circular/viesado, ver ISSUE-2026-12-04-02; para baixo/leads é mais confiável), BPMs conhecidos em `reference/Audio Reference/` (nunca versionar áudio).

## Arquivos que você pode criar/editar (só estes)
`scripts/audio/analyser/music.py`, `notes.py`, `structure.py`, testes `scripts/audio/test_music*.py`, resultados em `assets/audio/analysis/`, docs. NÃO editar `onsets.py`, `tempo.py`, `grid.py` nem `scripts/blender/` (outras frentes). Para ler/compor com eles, importe.

## Entregas e critérios
1. **Baixo:** transcrição via Basic Pitch ONNX com filtro de oitava/harmônicos e de kick; F1 de notas (mir_eval, ±50 ms, ignorando oitava) contra o stem de baixo da Sweet; curva de f0/atividade por quadro.
2. **Leads/acordes e tonalidade:** chroma e tonalidade (Sweet = si menor, 129 BPM); acerto de tonalidade nas músicas de `reference/Audio Reference/Musicas` onde o usuário souber.
3. **Estrutura:** resolver tempo 1 do compasso (hoje `grid.bar_phase` só separa par×ímpar), frases de 4/8/16 compassos, marcação de breakdown/drop por energia/densidade; validar na Sweet (~16 compassos) e Blue Monday.
4. **Integração:** função `analyse_music(x, sr, tempo, grid)` com saída no contrato; sem mudar `pipeline.py` (proponha o ponto de ligação no handoff).
Relatório curto com números honestos, resultados negativos e limites (padrão do handoff de 2026-12-04).

## Gestão de janela v2 (usuário, 2026-12-05) — ORÇAMENTO DE ATÉ 100% DA JANELA DE 5 H, LIBERADO POR PROGRESSO
O usuário desativou créditos de uso extra: ao chegar a 100% da janela, tudo para. Você PODE usar a janela inteira, desde que evolua de forma MENSURÁVEL. Queimar janela sem evolução é inaceitável.
**As travas a resolver (ataque nesta ordem):** (1) tempo 1 do compasso e frases de 4/8/16; (2) baixo separado do kick (notas/altura); (3) oitava do BPM como alternativas ×2/÷2 em conjunto com o ritmo; (4) chroma/tonalidade de leads; (5) drops/breakdowns.
**Registro de progresso obrigatório:** arquivo `docs/sessions/PROGRESSO_FABLE_A.md`, UMA linha nova a cada ~10 pontos de janela (ou a cada marco, o que vier primeiro): `data hora | janela 5h % | semana % | trava atacada | métrica (valor antes → depois) | commit`. Faça `get_usage` antes de escrever a linha. Os primeiros ~5 pontos devem fixar os números BASE (linha "base") de cada trava que você for atacar.
**Definição de progresso:** uma métrica da trava melhora de forma medida (com teste ou script reproduzível) E há commit; ou um resultado negativo documentado que evita repetir erro. Código sem medição NÃO conta como progresso.
**Freios (você mesmo aplica; o monitor externo confere):**
- Se gastar **20 pontos de janela sem nenhuma linha de progresso** → PARE, escreva o que travou e o que tentaria depois.
- Se o ritmo passar de **15 pontos em 15 minutos** → desacelere (menos leituras grandes, menos execuções, sem imagens) e registre.
- Ao atingir **100% de uma trava** (critério "bom o bastante para animar") → pare de refinar e passe à próxima.
- Em **85% da janela** → feche: commit, handoff e atualização de `FILA_DE_AGENTES.md`; use o resto só para o que estiver quase pronto.
- Sempre: commit local a cada marco; push só com "sim" do usuário; sem subagentes, sem `/loop` curto, sem baixar pesos nem instalar nada.
**Monitor externo:** a sessão do usuário (Sonnet) lê `get_usage` e `PROGRESSO_FABLE_A.md` a cada ~20 minutos e avisa o usuário se (a) a janela passar de 35% sem progresso, (b) o ritmo passar do limite, ou (c) o arquivo de progresso não for atualizado.
**Esforço (usuário, 2026-12-05):** começar em MÉDIO. Se passarem ~20 pontos de janela sem linha de progresso, o usuário sobe para ALTO (troca na interface; mesmo contexto) e você retoma pela trava mais travada. Registre no progresso qual esforço estava ativo em cada linha.

## ATUALIZAÇÃO (usuário, 2026-12-05): MODELO = OPUS (o Fable não está disponível no app do usuário)
Este briefing agora é para o **Opus 5.5, esforço ALTO**, na pasta `F:\Projetos_2\Visualizer_2027`. Tudo acima vale igual (onde diz "Fable", leia "Opus"; o esforço médio de partida foi substituído por ALTO). **Orçamento:** até 100% da janela de 5 h liberado por progresso — esta decisão do usuário SUBSTITUI, para este agente, o teto de ~50%/60% do Opus herdado do Space & Time. Os freios por progresso, o registro em `PROGRESSO_FABLE_A.md` (informe o modelo/esforço em cada linha) e o monitor externo continuam valendo.
