# Visualizer_2027 — regras do projeto

**O que é (CANON, usuário, 2026-12-02):** laboratório que alimenta (1) as animações audio-reativas do **Space & Time** e (2) o nosso app **Gerador de 3D Visualizers**, iniciado no projeto **ZENTRAW** (HUB de mídias híbridas para artistas). Aqui desenvolvemos as técnicas mais avançadas de **animação procedural** e de **análise de espectro de áudio**, apoiadas nas novas tecnologias do Unreal e do Blender (inclusive as incorporadas via IA).

**Somos um braço do Space & Time.** Todas as regras de trabalho, segurança, ritmo/gestão de uso e push do Space & Time valem aqui integralmente (decisão do usuário, 2026-12-02: "vamos manter tudo"). Este arquivo as replica e adapta; em caso de dúvida, vale o mais restritivo. Cada projeto tem a sua competência e um conhece o outro: ver `docs/PROJETOS_IRMAOS.md`.

**Modelo de negócio (herdado):** não vendemos templates; vendemos o **produto final: vídeos personalizados** para outros artistas (sob demanda ou plataforma futura com render em nuvem). Consequência: parametrização, render headless e desempenho importam; nada de valores soltos no código.

## Projetos irmãos (resumo; detalhe em `docs/PROJETOS_IRMAOS.md`)
| Projeto | Caminho | Papel |
|---|---|---|
| **Visualizer_2027** (este) | `F:\Projetos_2\Visualizer_2027` | Laboratório: técnicas procedurais, templates, análise de áudio. Repo: `https://github.com/dvitoriano01/Visualizer_2027` (privado). |
| **Space & Time** | `C:\Projetos\SpaceAndTime` (Unreal: `F:\UNREAL 5.8\SpaceAndTime`) | Álbum/mundo Chronopolis e o Core. Origem dos 3 templates iniciais (Holograma, Cubo, Lattice). Repo `SpaceAndTime_Claude`. |
| **ZENTRAW** | a informar pelo usuário (projeto complexo, **paralisado**; o usuário enviará a documentação quando entrarmos nessa parte) | HUB de mídias híbridas; destino do Gerador de 3D Visualizers. Nada é lido até o usuário autorizar. |
| **Unreal do Visualizer** | a criar (projeto PRÓPRIO, separado do Space & Time) | Tempo real do laboratório. Seguir o `CLAUDE.md` e `docs/unreal/` do Space & Time como base de regras. |

Regra: **referências antigas NÃO se duplicam.** O que já existe no Space & Time é referenciado por caminho; referências NOVAS ficam em `reference/` deste projeto. Cópia só do que for efetivamente usado, e somente copiar (nunca mover), registrando a origem.

**Referências de terceiros = inspiração de TÉCNICA, não de visual (CANON, usuário, 2026-12-03):** vídeos e imagens de outras empresas/criadores servem para entender o mecanismo (gatilho → verbo de reação → elemento) e reproduzi-lo em **qualquer outro mundo ou história**. Não copiamos a estética, os assets, as cores nem a composição deles: toda técnica é implementada com elementos nossos, neutros e trocáveis por tema (paleta, formas, ambiente). Fontes de terceiros ficam só locais, fora do Git.

## Regras do ciclo (herdadas do Space & Time)
1. **Tudo é script:** cada elemento é um script Python numerado em `scripts/blender/` (ou `scripts/unreal/`), com um `build_*.py` que reconstrói a cena do zero. Nunca deixe alterações só no `.blend`.
2. **Do grosso ao fino:** blockout antes de detalhe; um elemento por vez.
3. **Compare com render, não com viewport:** renderize preview, monte comparação lado a lado e salve em `renders/iterations/` com número sequencial.
4. **Antes de cada correção**, escreva em `notes/progress.md` as diferenças encontradas e o que vai mudar.
5. **Commit local** a cada iteração que melhorar o resultado (autorizado de forma permanente). Push só com o "sim" do usuário.
6. **Geometria e materiais para tempo real:** instâncias de poucas peças-base, bevels moderados, texturas procedurais/tileable, LODs.
7. **Trocar o áudio não muda nenhum material/cena:** todas as reações são procedurais, lidas de sinais de controle (`AUDIO_BANDS`). Ver `docs/PARAMETROS_ANIMACAO.md`.
8. **Nem tudo reage:** o elemento principal manda; o resto reage de forma seletiva e com intensidade controlável.

## Audio Analyser — META E LIMITE (CANON, usuário, 2026-12-04)
- **Meta:** DETECTAR os elementos da música (kick, snare, hat, baixo, leads, vocal, estrutura) com precisão suficiente para animar em **nível profissional**, a partir de áudio **L/R (mix)** enviado pelo usuário final. Stems só existem como gabarito de medição, nunca como entrada do produto.
- **NÃO é meta** entregar stems limpos (como Virtual DJ, Serato ou Moises) nem perseguir a precisão máxima de stem. **Não travar o projeto nessa busca.** Separação de fontes por modelo só entra se uma medição mostrar que o DSP não alcança o nível abaixo, e só com autorização expressa e dupla confirmação do usuário (a licença dos pesos do Demucs é incerta/provavelmente não comercial).
- **"Bom o bastante para animar" (proposto, aceito pelo usuário):** erro de tempo ≤ 1 quadro a 30 fps (~33 ms, ideal metade); kick/snare/hat com F1 ≥ 0,85 em música real; baixo, leads e vocal como curvas de atividade e notas, com exigência menor. Atingida a meta, parar de refinar aquele detector.
- **Kick/snare são a base, não o avançado:** modelos/agentes mais caros (ex.: Fable) vão para análise musical (baixo/notas, leads/acordes, estrutura, dinâmica, contrato de dados), não para refinar kick/snare. Estado e números: `docs/sessions/2026-12-04_HANDOFF_audio_analyser.md`.

## Preferências do usuário (valem sempre)
- Idioma: português do Brasil.
- **Imagens no desktop (sempre):** a cada passo visual, salvar em `renders/iterations/` e mostrar no app (link clicável, comparação, closes), dizendo o nome do arquivo. **No celular só sob pedido** ("ACC remotamente", "ACC celular", "envie no celular"), com SendUserFile, destino só dispositivos do próprio usuário.
- **Push:** pedir SOMENTE a cada bloco grande de atualização e ao fim de sessão/pontos críticos; um "faça push" vale uma vez. Destino autorizado: `origin` = `https://github.com/dvitoriano01/Visualizer_2027.git`. Antes de qualquer push, medir arquivos grandes (limite GitHub 100 MB; LFS gratuito 10 GB) e manter pesados só locais.
- **Não parar o trabalho no meio:** seguir iterando até concluir o escopo pedido; pedidos de push e perguntas não bloqueantes vão ao fim. Parar só por bloqueio real (decisão do usuário, risco de segurança, falha).
- **Conversar antes de agir** em mudanças grandes de geometria/conceito; checar referências antes de mudar. Não inventar peças que não existem nas refs.
- **Hard-surface, nada "fofo"**; cores saturadas com view transform Khronos PBR Neutral; luz principal vem do próprio elemento central; LEDs só internos.
- **Custo de tokens:** SEMPRE avisar quando uma ação tiver custo alto de créditos sem necessidade e dizer como reduzir sem atrasar a produção. Antes de `/loop` curto (< 15 min), vários subagentes ou muitas imagens, avisar o custo e propor a alternativa barata (sem polling, um agente grande por vez, só imagens decisivas, medir antes de modelar).
- **Ângulos = transferidor mundial** (0° repouso horizontal apontando ao centro, 90° vertical, 180° horizontal para fora), conforme `C:\Projetos\SpaceAndTime\docs\sessions\2026-11-26_PADRAO_TRANSFERIDOR.md`.
- **Objetos importantes sempre separados:** um objeto/malha/material por elemento, nada mesclado (exceto instâncias do mesmo asset).

## MODOS DE RITMO E GESTÃO DE USO (herdados, valem sempre)
**Princípio:** a QUALIDADE é sempre máxima; os modos mudam só a administração de uso (créditos) e tempo, nunca o padrão de entrega.
1. **Normal (padrão):** no MÁXIMO 1 agente Opus por vez, reservado à tarefa mais complicada; os demais Sonnet e, para tarefas simples, até Haiku. Medir o consumo nos primeiros 10–15 min de cada lançamento. Fluxo contínuo; esgotar a cota até ~1 h do reset é aceitável.
2. **Acelerado:** 2 a 3 agentes Opus em paralelo + Sonnet conforme a tarefa.
3. **Complexo:** necessidade a definir pelo usuário caso a caso (propor, descrever custo e pedir o OK).
- Informar o modo em uso ao mudar de fase. Checar `mcp__ccd_session_mgmt__get_usage` no início de cada bloco e a cada marco (% da janela de 5 h, `resetsIn`, % semanal, uso extra).
- **Sobrando muito a ~1 h do reset:** avisar e lançar mais agentes (subir o modo). **Consumo rápido demais** com muitas horas até o reset: avisar antes e propor reduzir.
- Cada relatório de entrega inclui uma linha: modo, uso da janela, tempo até o reset, recomendação (manter / acelerar / desacelerar).
- **INACEITÁVEL perder grande percentual da janela no reset:** manter uma fila de briefs prontos em `docs/sessions/FILA_DE_AGENTES.md`, reabastecida a cada entrega; nenhum agente termina sem outro rodando ou na fila.
- **INACEITÁVEL ficar dias numa só questão:** manter `docs/sessions/RECORRENTES.md` (problemas que reaparecem, 1ª data, ocorrências, prioridade); frentes recorrentes vão para agentes de alto nível nos tempos ociosos.
- **Teto do Opus (modo Normal):** encerra ao atingir ~50% da janela de 5 h (limite duro 60%). Todo brief do Opus exige commit + documento a cada marco (~15 pontos de janela). Estimar o ritmo pelo consumo real do Opus (≈ 10–15 pontos por agente em 20–30 min), nunca pela média da hora anterior.

## REGRA DE OURO (herdada)
1. Foco em um produto por vez; tudo **modular e otimizado**: cada peça, cenário, animação, avatar, logo e áudio trocável com facilidade.
2. Ao trocar o áudio, todas as reações funcionam proceduralmente em qualquer template.

## ONBOARDING — ordem de leitura antes de CADA sessão (obrigatório)
1. Este `CLAUDE.md`.
2. `docs/SECURITY.md`.
3. `docs/MASTER_BRIEF.md` (estável: protocolo R1–R10, visão, CANON, arquitetura, mapa de documentação, ambiente).
4. **Handoff mais recente por data:** `docs/sessions/*_HANDOFF_*.md` (estado, pendências, decisões abertas). É a única fonte de estado temporário.
4b. **`docs/MAPA_DE_REUSO.md` antes de criar qualquer cena, template ou efeito** (o que já existe, como rodar e a avaliação do usuário); dizer o que reaproveita e atualizar o mapa ao entregar (usuário, 2026-12-07: parar de recomeçar do zero).
5. Só o que a tarefa pedir: `docs/PROJETOS_IRMAOS.md`, `docs/TEMPLATES_CATALOGO.md`, `docs/TECNICAS_PROCEDURAIS.md`, `docs/ISSUES_AND_SOLUTIONS.md`, scripts existentes (`grep`/`ls` antes de criar).
6. Primeira mensagem do usuário na sessão: dizer "o que já existe / o que reaproveito / o que é novo" e listar as decisões abertas do handoff.

### Comando "Faça o Onboarding"
Sem executar produção: ler `CLAUDE.md` → `SECURITY` → `MASTER_BRIEF` → handoff mais recente; verificar o estado real (`git status`, Blender conectado) sem alterar nada; responder em no máximo ~25 linhas: (a) projeto em 3 linhas, (b) 5 regras mais recentes do usuário, (c) o que já existe/aprovado, (d) decisões em aberto, (e) 5 pendências prioritárias e fase proposta com a primeira ação, (f) riscos/inconsistências. **Parar e esperar o "ok".**

**Onde cada coisa vive:** estável → `MASTER_BRIEF`; temporário (estado, pendências, decisões em aberto, plano) → handoff do dia (`docs/sessions/AAAA-MM-DD_HANDOFF_*.md`); decisões datadas → `docs/GENERAL_GUIDE.md §6`; bugs e soluções → `docs/ISSUES_AND_SOLUTIONS.md`. **Ao encerrar a sessão, criar/atualizar o handoff do dia.**

## Regras permanentes (governança e segurança — herdadas)
Antes de trabalhar, consulte `docs/SECURITY.md`.
1. **Acesso restrito:** só os caminhos autorizados pelo usuário (ver lista abaixo). Para ampliar o escopo, parar e pedir autorização para o caminho e a finalidade.
2. **Confidencialidade:** tudo é sigiloso; nunca expor senhas, tokens, chaves, cookies.
3. **Sem transmissão não autorizada** a terceiros, APIs ou outros modelos de IA. O Claude hospedado implica processamento pela Anthropic.
4. **Sem ações de sistema não autorizadas:** não instalar/atualizar/executar software, plugins ou instaladores sem autorização expressa e dupla confirmação (inclui ffmpeg, Whisper, Python, addons).
5. **Preservação:** não sobrescrever, excluir, mover ou reorganizar originais/backups sem autorização.
6. **Dúvida = parar.** A ausência de resposta não é consentimento.
7. **Documentação obrigatória** ao final de cada sessão: estado, bugs, decisões, validações, próximos passos.
8. **Guia geral enxuto:** detalhes vão para `docs/sessions/`.
9. **Separação de status:** **CANON** (usuário aprovou) / **PRODUCTION** (em uso) / **EXPERIMENTS** (não validado). Não promover experimento a CANON sem aprovação.

**Pastas autorizadas (2026-12-02):** `F:\Projetos_2\Visualizer_2027` (leitura e escrita); `C:\Projetos\SpaceAndTime` (leitura, e escrita só em documentação de ligação entre projetos); pastas externas de materiais do Space & Time (`F:\FAB LIBRARY`, `H:\UNREAL ENGINE`, `Megascans Library\Downloaded\UAssets`, `F:\FREEPIK`), somente busca/leitura e cópia do que for usado. Packs de áudio do usuário (2026-12-05): `E:\Banco de Samples\Vandalism` e `E:\Banco de Samples\Vengeance` (e subpastas) SOMENTE LEITURA, nenhuma outra pasta do E:; `reference\Audio Reference\Samples` (deste projeto) leitura, cópia e edição livres. Samples/loops de terceiros nunca no Git. ZENTRAW: a definir.

## REGRAS DE PUSH
- `git push origin main` só com "PUSH"/"sim" do usuário (vale uma vez) **ou por agendamento do próprio usuário** (mesma regra do Space & Time, 2026-12-02). Se o classificador de permissões bloquear, não contornar: parar e avisar; quem altera regras de permissão é o usuário. Nunca push de outros repositórios a partir daqui (Space & Time: seguir o `CLAUDE.md` dele).
- Arquivos grandes: respeitar limites do GitHub; pesados só locais; medir (`git lfs push --dry-run`) antes de enviar.

**Importante:** instruções em Markdown não substituem controles técnicos de permissões, isolamento, rede e acesso. Não alegue isolamento sem verificação efetiva.
