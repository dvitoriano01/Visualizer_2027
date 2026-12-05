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

## Gestão de janela (obrigatória)
- Commit local + atualização do handoff a cada marco (~15 pontos de janela). Push só com "sim" do usuário.
- **Parar ao atingir ~45% da janela de 5 h** (limite duro 60%) ou ao fim de cada entrega, o que vier primeiro; deixar na fila (`FILA_DE_AGENTES.md`) o que sobrou. Custo alto sem necessidade: avisar e propor alternativa.
- Sem subagentes, sem `/loop` curto, no máximo imagens decisivas.
- Segurança: só pastas autorizadas; nada de rede além do já instalado; disco F: tem ~5,9 GB livres (medir antes de qualquer download).
