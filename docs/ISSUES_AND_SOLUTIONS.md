# ISSUES AND SOLUTIONS — Visualizer_2027

Formato: `ISSUE-AAAA-MM-DD-NN — título` · sintoma · causa · solução · status · evidência. Registrar bugs, dificuldades e soluções ao fim de cada sessão. Armadilhas herdadas do Space & Time: `C:\Projetos\SpaceAndTime\docs\ISSUES_AND_SOLUTIONS.md`.

## Herdadas dos templates audio-reativos (origem: handoff Space & Time 2026-12-02)
- **ISSUE-2026-12-02-01 — Volume Scatter do mundo escurece tudo no EEVEE Next.** Sintoma: cena inteira fica escura ao ligar neblina volumétrica no World. Solução: não usar Volume Scatter no World como neblina geral; usar céu por **coordenada Object** e neblina local. Status: solução em uso (Lattice). Fonte: `template_lattice/build_lattice.py`.
- **ISSUE-2026-12-02-02 — Render em lote com caminho relativo grava em `C:\renders`.** Solução: passar caminho ABSOLUTO ao script (`render_still.py -- <ABSOLUTO.png> <frame>`); apagar a pasta vazia criada. Status: contornado.
- **ISSUE-2026-12-03-01 — Drivers com nomes de variável diferentes dos usados na expressão.** Sintoma: "restricted access disallows name". Solução: variáveis do driver com o MESMO nome da expressão; usar só funções do avaliador simples (sin, cos, `frame`). Status: resolvido (E6).
- **ISSUE-2026-12-03-02 — Glare do compositor no Blender 5.2 sai com barras verticais.** Causa: `CompositorNodeGlare` não tem mais `glare_type`; o tipo é o socket de menu `Type` (padrão `Streaks`). Solução: `gl.inputs['Type'].default_value = 'Bloom'`; compositor via `scene.compositing_node_group` + `interface.new_socket('Image', in_out='OUTPUT')`. Status: resolvido.
- **ISSUE-2026-12-03-03 — Onsets por faixa não separam kick e snare.** Sintoma: onsets graves/médios/agudos do Space & Time se distribuem uniformemente no compasso (downbeat confiança 0,08–0,40). Solução provisória: partitura sintética (`SCORE`). Pendente: stems ou detector próprio. Status: aberto.
- **ISSUE-2026-12-03-04 — Blender aberto é do Space & Time.** O Blender na porta 9876 tinha `Artifact_Ico.blend` aberto; para não alterar esse arquivo, o E6 roda em modo headless (`blender -b --factory-startup --python ...`), sem usar a sessão aberta. Status: prática adotada.
- **ISSUE-2026-12-02-03 — Ferramentas de mídia ausentes.** Sintoma: não é possível extrair quadros de vídeo nem transcrever áudio localmente (sem ffmpeg, Whisper, Python no PATH). Solução: usar o material já preparado pelo time (imagens, txt, resumo) ou pedir autorização para instalar. Status: aberto, depende do usuário.
- **ISSUE-2026-12-03-05 — `bpy.ops.sound.mixdown` em modo headless grava WAV truncado (~0,04 s).** Não serve para verificar áudio. Solução: renderizar o MP4 com tira de som no VSE (`render_video_audio.py`) e VERIFICAR com `import aud; aud.Sound(mp4).data()` (duração, RMS). Alinhar o trecho: criar a tira em `1 - off` e `frame_offset_start = off`. Status: resolvido.
- **ISSUE-2026-12-03-06 — Cena do Blender sem som ao abrir o .blend.** Causa REAL: a tira de som só era criada no script de render e não era salva no .blend (o MP4 tinha áudio). Solução: `build_e6.py` (fonte `sweet`) copia o trecho do WAV para `assets/audio/sweet_clip_<ini>s_<n>f.wav` e grava a tira `Musica` na cena (caminho relativo, `sync_mode=AUDIO_SYNC`). Verificado: tira presente, 10 s, RMS 0,20. Status: resolvido; aguardando o usuário ouvir.
- **ISSUE-2026-12-03-07 — Heredoc/perl consomem barras invertidas de caminhos Windows.** Sintoma: `C:ProjetosSpaceAndTime...`. Solução: barras `/` nos caminhos dentro dos scripts; editar com a ferramenta Edit. Status: resolvido.
- **ISSUE-2026-12-03-03 (atualização):** detector próprio criado (`scripts/audio/detect_kick_snare.py`): kicks caem na grade (intervalo mediano 0,46 s), snares menos confiáveis; os riffs de teclado (leads com nota) sincronizam melhor segundo o usuário. Status: parcialmente resolvido.

## ISSUE-2026-12-04-01 — viés de ~−50 ms no gabarito de stems
Sintoma: detector de mix aparentava "+30 ms de atraso". Causa: `stem_analyzer.py` marcava o início da janela STFT e ainda recuava ao vale anterior. Solução: tempo = centro da janela, sem recuo; validar convenção contra gabarito sintético exato (`synth_bench.py`). Tolerâncias de ±50 ms mascaravam o problema; olhar a mediana do erro assinado.

## ISSUE-2026-12-04-02 — gabarito de stems exclui eventos coincidentes
`stem_analyzer.py` remove snares a ≤2 quadros de kicks e hats próximos de kick/snare. Medir FP contra esse gabarito penaliza detecções corretas de eventos simultâneos e leva a "corrigir" vazamentos que não existem. Solução: gabarito independente (MIDI/anotação) ou gerar o gabarito por classe sem exclusão cruzada, e nunca ajustar limiares contra ele.

## ISSUE-2026-12-05-01 — armadilhas de ambiente (Windows + Git Bash + Blender Python)
- **Caminhos:** o `aud` do Blender não abre caminho estilo MSYS (`/f/...`); usar `F:/...` (`cygpath -m`).
- **`python -` no Bash:** sem Python no PATH, `python -` ficou esperando stdin e travou o comando; nunca usar. Rodar tudo via `blender -b --factory-startup --python <script>` (para uma linha: `--python-expr`).
- **ZIP:** o `tar` do Git Bash não abre `.zip`; usar `powershell Expand-Archive` (E-GMD tem ~29 mil arquivos pequenos: demora, rodar em segundo plano).
- **Heredoc com `'\'`:** em strings Python dentro de heredoc `'EOF'`, usar `chr(92)` no lugar de `'\'`.
- **Push do agente bloqueado** pelo classificador de permissões; o usuário roda `git -C F:\Projetos_2\Visualizer_2027 push origin main` no terminal.
- **`start_session` não escala modelo:** só aceita modelo igual ou mais barato que o da sessão que inicia; para Fable/Opus, o usuário abre a sessão manualmente.
