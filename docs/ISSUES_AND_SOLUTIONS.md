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

## ISSUE-2026-12-05-02 — ANDAMOS EM CÍRCULO no kick/caixa (repetição do ISSUE-2026-12-04-02) — LER ANTES DE QUALQUER FRENTE DE BATERIA
**O que a regra de 04/12 já dizia:** "Não ajustar mais limiares contra o gabarito real (stems). Só escuta / MIDI (GMD/E-GMD) / anotação manual destravam a validação real." O próximo passo aprovado era o gabarito independente por MIDI E-GMD + misturas controladas, e o perfil por posição no compasso (lógica de barra) melhorava a caixa no sintético (0,741 → 0,792, `SNARE_THETA`).
**O que fizemos em 05/12 (erro):** D1 chamou de "independente" um gabarito NMF tirado dos stems (≈ saída do Demucs, corr 0,98) e o próprio handoff recomendou o E-GMD, que NÃO foi feito. Depois, QUAL1a (kick v2 heurístico), KICK3/KICK4 (logísticas treinadas contra o v2), KICK5, SNARE1 (caixa v2 heurística + logística) e KICK6 ajustaram detectores contra gabaritos heurísticos. Pior: D1 DESLIGOU o filtro de posição da caixa (`pipeline.analyse`: `snare_profile` só no tuned4) porque "derrubava 0,82→0,71" — medido contra um gabarito que a escuta reprovou ("muitas notas misturadas"). Ou seja, descartamos a regra do usuário (caixa no contratempo do kick / tempos 2 e 4) com base em régua errada.
**Escuta do usuário (05/12 ~16:20):** kick v2 sobra em Sweet/Love Missile; caixa v1 e v2 ruins nas 3 faixas; Mambo 8–23 s: gabarito certo, detector perde.
**Regra (CANON a partir de agora):** (1) gabarito de bateria só de: bench sintético exato, misturas controladas E-GMD, ou escuta/anotação do usuário; gabarito heurístico (NMF, Otsu, limiares) serve só para DIAGNÓSTICO, nunca para treinar/ajustar/escolher parâmetro. (2) Caixa em 4x4 = frequência + lógica de barra (memória `snare-regra-4x4`). (3) Antes de lançar frente de bateria, o brief cita este ISSUE e o ISSUE-2026-12-04-02.
**Estado do código:** tuned9 (KICK3/4) está na exportação; seus ganhos medidos contra o v2 NÃO valem como prova; no bench sintético (verdade exata) o kick subiu 0,886 → 0,969/0,919 (esse número vale). Decisão de manter/reverter: com o usuário. KICK6 parcial guardado em `git stash` ("KICK6 parcial").

## ISSUE-2026-12-07-01 — kick2 não ouve vários 808 curtos (timbre, não mixagem)
Sozinho, sem música, acerta 0% em boa parte dos samples TR-808 curtos e "Simple 808" (régua em `2026-12-07_HANDOFF_frente_FINAL_ESTUDO.md`). Não ajustar limiar de mixagem para isso: o detector precisa cobrir o timbre. Status: aberto.

## ISSUE-2026-12-07-02 — ponto de fuga automático escolhia o céu (resolvido no C4)
"Região mais distante" da profundidade cai no céu. Solução: ponto onde o PISO (normal para cima) termina; reserva pela distância só na faixa central (`c4_luz.py` `fuga_auto`).

## ISSUE-2026-12-07-03 — parar tarefa em segundo plano não encerra o lote .sh
`TaskStop` de um laço bash com Blender deixou o laço vivo, que seguiu para o próximo render. Solução: depois de parar, matar o
shell (`ps -ef | grep estudo_lot[e]`) e só os Blender sem janela e recentes; nunca o Blender com janela aberto pelo usuário.

## ISSUE-2026-12-07-04 — foto como cenário entorta no movimento (retas, postes, grades)
Paralaxe por malha de profundidade deforma a foto, mesmo com caixa de planos. Solução em uso: porta medida
(`c5_receita.porta`, ondulação local) e modo fiel (zoom + panorâmica) quando reprova. Não medir só em poucas retas longas:
comparar a região apontada com a foto original. O nível túnel (`c3_dentro.py`) usa a mesma porta desde o iter24 (beco: p90 5,8 px -> fiel).

## ISSUE-2026-12-07-05 — desfoque "nada cinematográfico"
Misturar a foto inteira com uma cópia borrada em baixa resolução vira borrão e, em foto clara, nuvem cinza. A
profundidade de campo real desfoca também o primeiro plano e os textos presos à câmera. Solução em uso (`c5_lente.py`):
disco de lente em luz linear só sobre os pixels distantes (convolução normalizada pela máscara), ligado por tempo curto.

## ISSUE-2026-12-07-06 — render em laço continuou depois de "parado"
Parar a tarefa e matar o Blender fazia o laço do shell iniciar o render seguinte. Conferir os processos de novo depois
de encerrar (e olhar se ainda há quadros sendo gravados); evitar laços de render em um único comando.

## ISSUE-2026-12-08-01 — legendas presas à câmera desfocam com Depth of Field
Texto a 1 m da câmera sai borrado quando o foco está no cubo. Solução: levar as legendas ao plano do cubo (escala e
posição x distância) e afastar a foto 3D em torno da câmera para ela não passar na frente (`c5_lente.py`).

## ISSUE-2026-12-08-02 — projeto salvo em 25% de resolução
O `.blend` era gravado com o `pct=` das folhas de conferência. Agora o projeto sai sempre em 100% e 32 amostras;
`render_reel.py` também passa a 100% por padrão (`pct=50` para rascunho).

## ISSUE-2026-12-08-03 — sombra do cubo minúscula no 16:9 em tamanho cheio
Causa: molde de sombra com tamanho fixo, ignorando que o chão fica 1,5–1,6x mais longe que o cubo. Solução: calcular o
molde por formato pela razão de profundidades (`c5_sombra`, `SOMBRA['tamanho']`). Conferir sempre medindo (render com e
sem o molde), em tamanho cheio e nos dois formatos.

## ISSUE-2026-12-08-04 — "a foto parece só um fundo trocado" (recorrente)
Causa atual: o modo FIEL (anti-distorção) não desloca a foto em 13/14 imagens; paralaxe medida igual à de imagem plana.
Solução em avaliação (C6, 12-08): multiplano por bordas de oclusão (ver `docs/sessions/2026-12-08_HANDOFF_sessao.md` §5).

## ISSUE-2026-12-08-05 — vídeos 16:9 saíam sem animação
Causa: `render_reel.py cena=16x9_YouTube` renderizava uma cena que não era a ativa; em modo headless o `frame_set` não
atualiza essa cena (cubo, câmera e foto ficavam parados; partículas viravam riscos). O `.blend` estava certo.
Solução: ativar a cena nas janelas (`window.scene = sc`) antes do laço. Conferir: comparar quadros distantes de cada
formato antes de enviar. Quadros antigos em `lab/c6/q_*_16x9` são inválidos (o script pula arquivos existentes: usar
pasta nova).

## ISSUE-2026-12-08-06: referência lida só pelo pedido em texto (cubo "de vidro")
- Sintoma: duas versões reprovadas (T4b: caixas transparentes com fio de luz); a referência mostrava um bloco denso.
- Causa: modelei a partir da palavra "vidro" sem reabrir a imagem; ainda rendi vídeo antes do ok.
- Solução: reabrir a referência e listar material, silhueta, divisão e chanfro antes de modelar; só quadros até o ok.
