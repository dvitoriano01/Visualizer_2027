# MASTER BRIEF — Visualizer_2027 (conteúdo ESTÁVEL)

Guarda só o que muda raramente: protocolo, visão, decisões CANON, arquitetura, mapa de documentação, ambiente e glossário. **Nada temporário aqui** (estado, pendências, decisões em aberto, plano): isso vai no handoff mais recente (`docs/sessions/AAAA-MM-DD_HANDOFF_*.md`). A ordem de leitura está no `CLAUDE.md`. Se outro documento contradiz este, vale este até o usuário dizer o contrário.

---
## 1. Protocolo de consistência (R1–R10, herdado do Space & Time)
1. **Ler antes de agir.** Ler este brief, o doc da área e `ISSUES_AND_SOLUTIONS.md`; depois `grep`/`ls` em `scripts/` e `assets/` para ver o que JÁ existe (aqui e no Space & Time). Na primeira mensagem do bloco: "o que já existe / o que reaproveito / o que é novo".
2. **Nunca criar solução paralela** a algo canônico sem pergunta e aprovação.
3. **Base imutável:** o que foi aprovado não se edita direto; trabalha-se em cópia. Cenas de teste levam aviso TEST e nunca viram base.
4. **Portões de aprovação:** ao fim de cada fase, enviar capturas comparativas (referência × resultado) e esperar o "ok".
5. **Uma fonte por fato.** Estável → este brief; temporário → handoff; decisões datadas → `GENERAL_GUIDE §6`; problemas → `ISSUES_AND_SOLUTIONS`. Não duplicar: linkar.
6. **Status em toda decisão:** CANON / PRODUCTION / EXPERIMENT, com data.
7. **Evidência antes de afirmar:** "feito/funciona" só com captura, log ou teste; senão "não verificado".
8. **Início de sessão:** onboarding do `CLAUDE.md`; `git status`; conferir Blender; listar decisões abertas; escolher UMA fase.
9. **Fim de bloco/sessão:** commit; handoff do dia; bugs em `ISSUES_AND_SOLUTIONS`; pedir push no combinado.
10. **Economia de contexto:** relatórios curtos; imagens só as necessárias; scripts pequenos e numerados; salvar estado em disco antes de operação longa.

---
## 2. Visão e negócio
- **Visualizer_2027 (CANON 2026-12-02):** laboratório que alimenta (a) as animações audio-reativas do Space & Time e (b) o **Gerador de 3D Visualizers** (app do HUB **ZENTRAW**, mídias híbridas para artistas). Foco: as técnicas mais avançadas de **animação procedural** (3D) e de **análise de espectro de áudio**, com base nas novas tecnologias do Unreal e do Blender, inclusive as incorporadas via IA.
- **Produto (herdado, CANON 2026-11-04):** vendemos **vídeos personalizados**, não templates (sob demanda ou plataforma futura com render em nuvem). Implica parametrização, render headless, desempenho, nenhum valor solto.
- **Regra de ouro (herdada):** tudo modular e trocável; ao trocar o áudio, as reações funcionam proceduralmente.
- **Missão 01 (2026-12-02):** estudar como empresas do mercado fazem visualizers e animação procedural, a partir de 2 vídeos fornecidos pelo usuário (resumo do time, legendas parciais em txt, compilação de imagens), e extrair técnicas aplicáveis. Ver o handoff mais recente.

## 3. Decisões CANON consolidadas
- **Escopo:** Visualizer_2027 = laboratório para Space & Time **e** para o gerador de Visualizer Procedural (ZENTRAW). (2026-12-02)
- **Regras herdadas integralmente do Space & Time:** segurança, push, modos de ritmo, teto do Opus, custo de tokens, hard-surface, hierarquia de referências. (2026-12-02)
- **Referências:** antigas NÃO são duplicadas (ficam no Space & Time e são citadas por caminho); novas são salvas aqui, em `reference/`. (2026-12-02)
- **Templates iniciais** (Holograma, Cubo, Lattice) permanecem em `C:\Projetos\SpaceAndTime` até o usuário pedir migração; evoluções e templates novos nascem aqui. (2026-12-02)
- **Padrão de forma "Ico"** (herdado do handoff de 2026-12-02): gaiola metálica + camada emissiva fina + interior + núcleo + anel; HUD em todos os templates; saídas 16:9 e 9:16; texturas procedurais (Megascans só via documentação).
- **Grade ciano densa SÓ para hologramas.** Busto projetado ABANDONADO.
- **Inspiração ≠ cópia (2026-12-03):** referências de terceiros ensinam técnica; reproduzimos o mecanismo em qualquer mundo/história, com assets e estética próprios e temáveis.
- **Unreal PRÓPRIO** para o laboratório (2026-12-02); caminho/versão a definir. **ZENTRAW paralisado**: documentação virá do usuário quando for a hora.
- **Documentos de ligação entre projetos** (`PROJETOS_IRMAOS.md`) existem nos dois lados, cada um com sua competência.
- **Audio Analyser: meta é DETECTAR elementos em mix L/R para animar em nível pro, não entregar stems limpos nem buscar precisão máxima de stem (2026-12-04, usuário).** Não travar o projeto nisso. Critério "bom o bastante": ≤ 1 quadro a 30 fps (~33 ms), F1 ≥ 0,85 em kick/snare/hat reais. Separação por modelo só com medição que a justifique + autorização dupla. Detalhe em `CLAUDE.md` (seção Audio Analyser).

## 4. Arquitetura
**Fluxo:** Blender (`scripts/blender/**`, `.blend` em `blender/`) → render (Cycles/EEVEE) para vídeos; ou → FBX/JSON → Unreal 5.8.x (`scripts/unreal/**`) para tempo real. Tudo é script; nada só no `.blend`.
**Sinal de áudio:** análise de espectro → JSON por frame (canais `bass_s`, `mid_s`, `high_s`, `energy`, `beat`, `travel` etc.) → controlador `AUDIO_BANDS` (empty com propriedades keyframeadas) → drivers/nós lêem as props. Na Unreal: `MPC_Audio` com os mesmos nomes. Contrato em `PARAMETROS_ANIMACAO.md`.
**Estrutura de pastas:** `docs/`, `scripts/blender/` (comuns em `tpl_common/`, um diretório por template), `scripts/unreal/`, `blender/` (.blend gerados), `assets/` (JSON de áudio, dados), `reference/` (só refs NOVAS), `renders/iterations/`, `notes/`, `tools/`.
**Eixos:** Blender Z-up, 1 m = 100 cm na Unreal; ver `C:\Projetos\SpaceAndTime\docs\unreal\01_pipeline_blender_unreal.md`.

## 5. Mapa da documentação
Entrada: `CLAUDE.md` → este brief → handoff mais recente. Por assunto: `PROJETOS_IRMAOS.md` (relação com Space & Time e ZENTRAW), `TEMPLATES_CATALOGO.md` (templates e status), `TECNICAS_PROCEDURAIS.md` (técnicas procedurais e análise de áudio, incluindo as aprendidas na Missão 01), `PARAMETROS_ANIMACAO.md` (contrato de sinais e parâmetros), `ISSUES_AND_SOLUTIONS.md`, `GENERAL_GUIDE.md` (governança, índice e decisões datadas), `CURRENT_STATE.md`, `SECURITY.md`. Modelos em `docs/templates/`.
Audio Analyser (2026-12-04/05): `AUDIO_ANALYSER_REVISAO_v01.md` (revisão do protótipo do Time IA), `RELATORIO_TIME_IA_2026-12-04.md` (relatório e pedidos ao time), `DATA_ENGINE_CONTRATO.md` (contrato de saída, rascunho), `sessions/FILA_DE_AGENTES.md`, `sessions/RECORRENTES.md`, `sessions/BRIEF_FABLE_A_analise_musical.md` e `sessions/PROGRESSO_FABLE_A.md` (frente A, Opus), handoff `sessions/2026-12-04_HANDOFF_audio_analyser.md` (estado, números, resultados negativos).

## 6. Ambiente e operação
- Blender: porta 9876 via blender-mcp (`.mcp.json`); render em lote: `blender -b X.blend --python <script> -- <ABSOLUTO.png> <frame>` (caminho relativo cai em `C:\renders`). Versão: Blender 5.x, EEVEE Next.
- Blender 5.2.1 LTS: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`; experimentos em modo headless (`-b --factory-startup --python <script> -- <args>`). A sessão aberta na porta 9876 é do Space & Time: não alterar. API 5.2: glare no compositor via socket `Type` e `scene.compositing_node_group`.
- Git: `origin` = `https://github.com/dvitoriano01/Visualizer_2027.git` (privado), LFS ativo (`.gitattributes`).
- Ferramentas disponíveis (verificado 2026-12-02): git, git-lfs, node, uvx. **Ausentes:** ffmpeg, whisper, Python no PATH. Instalar qualquer uma exige autorização expressa e dupla confirmação.
- **Laboratório de áudio/IA (2026-12-05):** pacotes em `lab/site` (ignorado), usados no Python 3.13 do Blender com `import lab_env` (`scripts/audio/lab_env.py`; entram no FIM do `sys.path`, o numpy 2.3.4 do Blender manda). Pesos em `lab/hf`/`lab/torch`. Python do sistema NÃO existe. WSL Ubuntu-22.04 (WSL2): Python 3.10 sem pip, sem libs de áudio; 24 núcleos, 15 GB RAM, GPU RTX 4060 (PyTorch com CUDA não cabe no F:). Discos: C: 21 GB livres; F: ~23 GB livres (2026-12-05); o "952 GB" do `df` no WSL é o tamanho virtual do disco, não espaço real.
- Armadilhas: `ISSUES_AND_SOLUTIONS.md`.

## 7. Glossário
Visualizer = animação 3D reativa a áudio; Template = cena parametrizada reutilizável; Ico = padrão visual de forma (gaiola + emissivo + núcleo + anel); `AUDIO_BANDS` = controlador de sinais de áudio; HUD = camada gráfica de legendas/medidores; Simbiose = grade/moldura reagindo ao elemento central; ZENTRAW = HUB de mídias híbridas (destino do gerador); Handoff = documento da última sessão; CANON/PRODUCTION/EXPERIMENT = status de decisão.
