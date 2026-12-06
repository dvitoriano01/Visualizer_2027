# HANDOFF — modo autônomo, detecção L/R "nível stems" (2026-12-05, 08:16–12:00 UTC)
Fonte de estado detalhada: `2026-12-05_ESTADO_AUTONOMO.md`. Placar por canal: `2026-12-05_PLACAR_DETECCAO.md`. Contrato: `DATA_ENGINE_CONTRATO.md` § Acréscimos 2026-12-05 (manhã).

## Situação real (5 linhas, enviada ao usuário ~11:55 UTC)
1. Muito bom: tempo 1 (0,965), compasso (5/5, 0/20 falso), hat (0,86–0,89), notas do baixo (0,84), pan médio por instrumento (erro ≤ 0,02), erro de tempo ≤ 5 ms.
2. Bom, abaixo da meta: snare 0,80; voz 0,74/0,87; leads 0,78/0,91; envelope do baixo 0,69/0,88; acordes AUC 0,78; seções 22/35.
3. Fraco: kick em música real (0,64 ajuste / 0,72 teste; só Candy 0,97 e Idaho 0,86 passam); tempo 1 em hip-hop de sample (Shoop 1×3).
4. Ressalva: stems de referência ≈ saída do Demucs (forma de onda corr 0,98–0,99) → números aproximados; verdade independente = bench sintético + escuta.
5. Nível stems de verdade: separação por modelo (lab: ~0,9 em todos os envelopes); para o PRODUTO falta separador com licença comercial (decisão do usuário).

## O que entrou no analisador (todos EXPERIMENT; exportação = `scripts/audio/run_export.py` → `lab/export/*.full.v02.json`, 9 faixas, v4 final 11:47)
- Bateria: `assets/audio/bench/tuned6.json` (D1 nmf_flux + D2 veto por decaimento/prior de grade), padrão do `run_export`. tuned4/5 intactos.
- Voz: `vocal.vocal_activity` → `curves.vocal_env/vocal_conf/vocal_active` (V2). Leads: `curves.lead_env2` = `vocal.lead_activity.env` (INT1); legado em `lead_env2_legacy`.
- Baixo: `bass.bass_activity` → `curves.bass_env` (centro por coerência L/R + HPSS 61×31; B3); legado `bass_env_legacy`; `bass_conf`.
- Estéreo: bloco `stereo` (L1): `static` (pan/width/activity por canal) + curvas a 10 qps.
- Seções: `structure.NOV_K = 2` (SEC1; reverter = 4).
- Correções: deriva de quadros do vocal_env antigo (hop 220 a 22,05 kHz); métrica a 10 qps para voz/leads no `test_export_envelopes.py` (o 0,51 era log duplo).
- Custo: exportação completa 1,25–1,43× tempo real (CPU).

## Laboratório (não produto)
- E1: Demucs htdemucs separou as 6 faixas (`lab/sep/`), ~35 s de relógio por minuto de áudio. Teto inflado (Demucs vs stems ≈ Demucs).
- Licenças (`HANDOFF_frente_E1_separacao.md`): nenhum separador pronto com pesos/dados de licença limpa para venda; Spleeter (MIT) é o de menor risco, a conferir no LICENSE.

## NEGATIVOS do dia (não repetir; detalhes nos handoffs de cada frente)
Veto de kick por nota do baixo (Basic Pitch marca nota no próprio kick); decaimento como veto geral; Basic Pitch na voz; chroma do side para melodia; salience harmônica + Viterbi para melodia (MEL1, 0,49 vs 0,58); autossimilaridade xadrez e canais por banda nas seções; HPSS kernel 101 e banda 40–200 no baixo; ridge com todos os atributos no baixo (sobreajusta).

## Pendências do USUÁRIO
- **Escuta consolidada** `2026-12-05_ESCUTA_CONSOLIDADA.md` (`lab/escuta2/`, 7 itens, resposta numa linha `1A 2B 3nenhuma 4sim ...`). Desbloqueia o kick e o tempo 1.
- **Separador do produto** (Spleeter a conferir / consulta sobre pesos do Demucs / treino próprio).
- Formato compacto das curvas (Blue Monday 6,1 MB em JSON).
- Promoção a CANON (usar o PLACAR).
- Permissão de push: o push 2 automático foi bloqueado pelo classificador; feito com o "PUSH" do usuário (`fb966dc..ccc5285`).

## Próximos passos (fila)
1. Com a escuta: corrigir gabarito de kick (Sweet/Love Missile/Mambo) e refazer o ajuste do kick; tempo 1 nas 4 faixas inusitadas.
2. Se o usuário escolher separador: integrar separação opcional no pipeline (modo "stems internos") e medir com verdade independente.
3. Gabarito independente: bench sintético com acompanhamento real (E-GMD) também para voz/baixo.
4. Seções: validar NOV_K=2 numa faixa nova anotada por escuta.
5. Animação (T1/T2 no Blender) só depois de o coordenador julgar o nível atingido (mandato).

## Atualização 14:25 UTC (janela 3)
- Kick: gabarito v2 (QUAL1a; o v1 marcava baixo como kick) + tuned7 (QUAL1b: ajuste 0,73 / teste 0,76 / bench 0,95/0,91) → padrão do `run_export`. Reexportação v6 (tuned7) em `lab/run_export_v6.log`.
- FE2: exportação 0,34× tempo real (métricas iguais). VOZ2: bench sintético confirma voz/leads/baixo; colapso do baixo com kick longo (caso 4).
- Escuta: usuário validou o metrônomo (todas as batidas). Pendente: escuta3 (3 kicks v2) + tempo 1 (4 faixas), enviados 14:20.
- Rodando: KICK3 (Sonnet, recall Freaky/Mambo + precisão Love Missile → tuned8) e BAIXO2 (Opus, baixo × kick longo).
- Push 3 bloqueado pelo classificador; aguarda "PUSH" do usuário. Handoff final ao fim da janela 3.

## FECHAMENTO DA JANELA 3 (~16:15 UTC, uso 84%)
**Exportação atual** (`run_export.py` → `lab/export/*.full.v02.json`, v11, 9 faixas, 0,31–0,36× tempo real):
- Kick `tuned9` (KICK3 escore logístico + KICK4 2º modelo para 808): F1 vs gabarito v2 ajuste 0,837 / teste 0,818 / bench 0,969/0,919 / 808 sintético 0,54.
- Baixo: `bass_activity` com `kick_sub` mono (BAIXO3): 0,686 → **0,705** (AUC 0,888), nenhuma faixa cai.
- Voz: `vocal_activity(variant='v3mix')` (VOZ3): 0,738 → **0,760** (AUC 0,877).
- Leads: `lead_activity(variant='lead3all')` (LEAD3): 0,748 → **0,765** (AUC 0,916).
- Placar completo: `2026-12-05_PLACAR_DETECCAO.md` (QA2). Escutas pendentes, numa lista só: `2026-12-05_ESCUTAS_PENDENTES.md`.

**Bloqueado pela ESCUTA do usuário (prioridade 1 da próxima sessão):**
1. Kick v2 (escuta3) e Mambo 8–23 s (escuta5: existe bumbo? KICK5 mostrou que 18/19 perdidos estão lá) → decide se o gabarito v2 vale e se o kick já está ~0,85.
2. Caixa A×B (escuta4) → o gabarito v1 da caixa está inflado (SNARE1); sem escuta, a caixa não tem número confiável.
3. Tempo 1 em 4 faixas (escuta2 04–07).

**NEGATIVOS da tarde (não repetir):** tuned10 (caixa logística, LOFO 0,16); tuned8_grid; KICK5 periodicidade ±1 batida; VOZ4 vibrato/jitter de f0 (piora generalização); veto por nota do baixo (manhã).

**Fila (próxima sessão):** (1) aplicar as escutas → gabaritos v2 → refazer kick/caixa; (2) pulso grave sem ataque (fluxo 40–120 Hz com subtração da cauda) se a escuta5 disser "A certo"; (3) Love Missile leads (0,60) e Freaky voz (0,64); (4) seções numa faixa nova anotada por escuta; (5) mais faixas com gabarito (sobreajuste com 3 faixas de treino é o risco nº 1); (6) animação (T1/T2) quando o coordenador julgar o nível atingido.

**Push:** push 3 agendado foi BLOQUEADO pelo classificador; ~48 commits locais aguardam "PUSH" do usuário.

## DECISÃO FINAL DO DIA (~16:45 UTC) — LER NA RETOMADA (reset 18:30Z)
- **Revertido para tuned4** (usuário; escuta6: kick 2×1 e caixa 1×1 para o tuned4; Sweet caixa: nenhum acertou). `export.KICK_SUB = False`. Exportação v12: baixo 0,686, voz 0,760, leads 0,765. tuned5..9 = EXPERIMENT, não usar.
- **CONGELADOS kick e caixa** até existir gabarito E-GMD (misturas controladas) ou escuta do usuário (ISSUE-2026-12-05-02; ISSUE-2026-12-04-02). Gabarito heurístico só para diagnóstico.
- **Plano aprovado (sugestão do agente Sonnet, usuário concorda):** (1) Opus mantido, mas fora de kick/caixa; (2) Opus em baixo, leads, voz, estrutura e SNARE2 (regra 4x4: frequência + lógica de barra, memória `snare-regra-4x4`) validada pela escuta; (3) **marcar a VALIDADE de cada medição** de baixo/voz/leads: todas usam stems ≈ Demucs como gabarito e podem estar infladas/enviesadas como as de bateria — separar o que tem verdade exata (bench sintético VOZ2/BAIXO2) do que é aproximação, e exigir escuta antes de promover.

## JANELA 4 (18:30–23:30Z) — estado às ~20:25Z (LER após resumo de contexto)
- **GT1** (gabarito de bateria INDEPENDENTE, 156 misturas, handoff frente_GT1): linha de base honesta tuned4 kick 0,38 / caixa 0,52; tuned9 0,41 / 0,37.
- **KICK7/8** (`analyser/kick2.py`, não integrado): teste GT1 0,603 (P 0,92 / R 0,45), falsos 3,7/min no acompanhamento. **SNARE2** (`analyser/snare2.py`, não integrado): camada 1 backbeat 0,738, camada 2 fills 0,670; build-up negativo; não generaliza em Sweet/Mambo reais. **Gargalo comum: DADOS** (só 4 acompanhamentos reais e kits sintéticos) → aguardando packs/projetos do usuário (ele vai dar acesso às pastas; registrar a pasta no CLAUDE.md como leitura).
- **T1F**: tempo 1 corrigido em Hey Ya/Falco/Psycho (escuta OK); Turn the Lights = deslize de grade → frente **T1G** rodando.
- **VAL**: `2026-12-05_VALIDADE_MEDICOES.md` (curva de atividade candidata a CANON após escuta; voz/leads inflados ~0,01–0,04). Vídeos val_*.mp4 enviados, aguardam resposta.
- **ANIM1**: T1 reage a batida/tempo 1/frases; clipes anim1_sweet_1.mp4 e anim1_heyya_1.mp4 enviados; pergunta aberta: baixar section_flash 0,5→0,3 (Hey Ya quadro 210). Após a reexportação v13 (com T1F), apagar lab/anim1/*.tempo_overlay.json.
- Exportação: tuned4, KICK_SUB=False, voz v3mix, leads lead3all; v13 rodando (lab/run_export_v13.log).
- Heartbeat de gestão b3fa4bf3 (a cada 30 min, ~20%/h, até 2 agentes, 1 Opus). Fechar antes de 95% com push (pedir ao usuário).

## FECHAMENTO DA JANELA 4 (~21:55Z, uso 84%, semana 60%) — LER PRIMEIRO
- Tempo 1 APROVADO por escuta em 9 faixas (Turn the Lights após T1H; slip_fix ligado). Exportação v15 = tuned4 + T1F/T1G/T1H + voz v3mix + leads lead3all, KICK_SUB=False.
- Bateria sobre o GT1 (não integrada): kick2 0,603; snare2 camada 1 0,738 / fills 0,670; **hat2 0,888 (meta atingida no GT1)** — escuta10 enviada, aguarda resposta (ok/sobra/falta).
- ANIM1 aprovado pelo usuário ("grande salto, bem fluida"; falta qualidade cinemática — conversar antes de mudar). Pergunta aberta: section_flash 0,5→0,3.
- Pendências do usuário: packs (samples/loops/MIDI) em preparo → registrar a pasta no CLAUDE.md (leitura) e regerar o GT1 com timbres reais; escuta10 (hat); vídeos VAL; push.
- Próxima sessão: (1) GT1 com packs → KICK/SNARE/HAT de novo; (2) integrar hat2 se a escuta aprovar; (3) qualidade cinemática do ANIM (conversar antes).

## ACRÉSCIMO FINAL (~22:40Z, uso 92%)
- Packs liberados (só leitura, Vandalism/Vengeance) e seleção feita: `2026-12-05_PACKS_SELECAO.md`. O brief do GT2 é o 1º da fila.
- **C1 — cenário a partir de imagem** (nova frente, EXPERIMENT): `2026-12-05_C1_CENARIO_IMAGEM.md`. Blender 100% procedural, des-projeção pela câmera da foto; erro 0,01–0,04 em câmera movida. **Decisão aberta:** fonte de profundidade (DA V2 Small local, licença Apache-2.0 / MiDaS / profundidade do usuário). Instalação só com dupla confirmação.
- C1 iter03–05: profundidade procedural "túnel" (sem IA) para fotos de ponto de fuga único; vídeo de prova `c1_iter05_caverna_dolly.mp4` (local). Fotos de teste em `assets/images/` (ignoradas pelo Git). Retomar pela seção Iter03–05 do doc C1.

## FECHAMENTO FINAL DO DIA (~23:15Z, janela ~99%) — LER PRIMEIRO NA RETOMADA
- **Prioridade 1: C2 v2**, a foto do usuário como ELEMENTO PRINCIPAL. Plano em `FILA_DE_AGENTES.md` (última seção). Feedback do usuário sobre C2 iter01–03: "sem profundidade, muito cortada, o octógono toma conta". Recomeçar do zero se necessário: os .blend `lab_c2_*.blend` (cópias, locais) são descartáveis; os originais `lab_t1_anim1_*.blend` estão intactos (16:57/16:58).
- C1/C2: scripts em `scripts/blender/lab_c1_cenario_img/` (C1 iter01–05, C2 iter01–03), doc `2026-12-05_C1_CENARIO_IMAGEM.md`. Profundidade sem IA: `tunel` e `horizonte`. Fonte por IA continua decisão aberta (nada instalado).
- Fotos de teste: `assets/images/` (21; ignoradas pelo Git; as imagens derivadas ficam locais).
- **Prioridade 2: GT2 com os packs** (`2026-12-05_PACKS_SELECAO.md`; E: só leitura; nada copiado).
- Pendências do usuário: escuta10 (hat); vídeos VAL; section_flash do ANIM1.
- Heartbeat cron b3fa4bf3 ativo (30 min).

### DIRETRIZ DO USUÁRIO (~23:20Z) — CANON para C2
**"Não quero que seja apenas uma imagem de fundo. Nossa animação deve parecer estar DENTRO da imagem!!"** Ordem:
1. **PROFUNDIDADE primeiro:** uma fórmula que atenda QUALQUER imagem (não só túnel/horizonte); construir um extrusor procedural se for preciso. Os elementos 3D ficam ENTRE as camadas da foto, com oclusão (partes da foto passam na frente), luz do núcleo sobre o relevo, névoa/sombra por profundidade, e a câmera se move pelo volume.
2. Depois: importar a animação e a reação ao áudio do T1/ANIM1.
3. Depois: voltar às pendências do analisador (GT2/packs etc.).
Retomada automática às 20:31 locais (23:31Z). Resultados enviados ao celular (SendUserFile) a cada passo visual.

## JANELA 5 (pós-reset 23:30Z) — C2 v2 em andamento
- Extrusor procedural (`05_extrusor.py`) + camadas + elementos dentro (`06_camadas.py`, `c2_dentro.py`). Padrões: alvo 2,5×near, foto segue 75% da câmera, sem contraluz na foto (light linking), lente ×0,55 (chaves escaladas). Detalhes e iterações: doc C1 § C2 v2 (iter05–17). Vídeo iter13 (sala/Hey Ya) enviado.
- Retomar: névoa por profundidade, esticão do chão perto da câmera, vídeo com a lente nova, reação ao áudio da foto; DEPOIS, as pendências do analisador (GT2 packs).

### DECISÃO DO USUÁRIO (~00:45Z 06/12) — C2 v2 REPROVADO, recomeçar o tema "imagem como cenário"
"Não estou gostando de nada disso. Perdemos a consistência após o primeiro teste de image to depth. Precisamos voltar ao início do assunto de usar imagem como background. Volte às ferramentas nativas do Blender para transformar imagens 2D em 3D e/ou outra opção melhor."
- C2 v2 (extrusor procedural, camadas, `c2_dentro.py`) fica como EXPERIMENT pausado, só referência. Não continuar sem novo OK.
- Recomeçar pelas ferramentas NATIVAS do Blender (Images as Planes, Displace, Geometry Nodes, UV Project/projeção de câmera), com comparação lado a lado e portão de aprovação antes de integrar ao T1.
- **OBJETIVO DA FERRAMENTA (CANON, usuário ~01:00Z 06/12):** o mais perto possível de um cenário 3D a partir de QUALQUER foto do usuário. É uma ilusão de ótica: falso 3D com profundidade suficiente para a animação parecer estar num cenário 3D de verdade ou num túnel real. Meios: extrusão, displacement, efeitos de câmera e iluminação. Usuário aprovou: refazer o C1 em Geometry Nodes nativo ("Foto3D") e comparar com o C1 original (caverna).
- **C3 FEITO (aguardando o portão):** o C1 foi refeito no node group nativo "Foto3D", e a comparação `renders/iterations/c3_iter03_gn_x_c1.png` mostra que ficou idêntico. A Sobra 1,5 com MIRROR elimina o vazio de borda. Abrir: `blender/lab_c3_foto3d_caverna.blend`. Detalhes: doc C1 § C3. Próximo, com OK: mais fotos → luz no relevo → efeitos de câmera → T1 e áudio.
- **zForm analisado (iter04):** Suavizar e Recorte do fundo entraram no Foto3D. O portal funciona, mas com a profundidade procedural o recorte cai no lugar errado. **DECISÃO ABERTA:** a fonte do mapa de profundidade (procedural, IA local com dupla confirmação, ou mapa enviado). Detalhes: doc C1 § C3 zForm.
- **C3 iter05 (pistas sem IA, 21 fotos):** relevo + bump + luz do elemento funcionam em TODAS as fotos (manter). A estrutura por pistas acerta túneis, corredores e ruas, e erra em altas luzes, céu claro e cenas abertas. DECISÃO ABERTA: ajustar as pistas ou IA local. Blend: `blender/lab_c3_pistas.blend`.
- **C3 iter06 — IA LOCAL AUTORIZADA E TESTADA** (Depth Anything V2 Small, Apache-2.0, CPU, `lab/models/`). Supera as pistas em quase todas as 21 fotos. Próximo: normalizar PERTO/LONGE por foto, corte de bordas com fundo, luz do elemento no volume; depois os elementos do T1 e o áudio. Blend: `blender/lab_c3_ia.blend`.
- **C3 iter07 (usuário aprovou a IA):** perto/longe por foto, corte de bordas com fundo reconstruído e elemento no volume. O elemento já ilumina o chão e as paredes por dentro da foto em ~15 de 21. Falta: estruturas finas viram confete, placas soltas no neon, serrilhado na caverna. **Pendente do usuário:** aprovar o DA-V2 Small NO PRODUTO (SaaS) como CANON; a licença permite, com créditos. Blend: `blender/lab_c3_ia2.blend`.
- **Usuário (~02:40Z 06/12): "A e depois B na sequência".**
  - **A (bordas):**
    - Corte suave por transparência: atributo de face `estica` no Foto3D, material com `suave=(1,06; 1,2)`. Não apaga geometria, então não há buracos nem ilhas.
    - Estruturas finas viram uma camada suave (`09.afina`), o que acaba com o "confete".
    - A máscara de imagem (`09.mascara_borda`, `C3_MASC=1`) piorou as árvores (iter95) e ficou só como opção.
    - Rodando: iter08 nas 21 fotos (`c3_iter08_ia2_p*.png`).
  - **B (T1 dentro da foto):** script `c3_dentro.py`, com o esqueleto do c2_dentro + Foto3D com IA. Nunca sobrescreve os `lab_t1_anim1_*.blend`; o `C3_SAVE` salva cópia. Próximo: rodar nas melhores fotos (estrada ha-sanh, beco jdgromov, corredor iban/quang, NY STOP lukas) com o Hey Ya e o Sweet, e depois um vídeo com áudio.
  - Pendente recorrente: esticão à esquerda na caverna mehmet (borda + camada de fundo).
- **iter09 FEITO:** o T1 dentro da Foto3D com IA convence: estrada com Hey Ya, corredor com Sweet (fragmentos com sombra no chão da foto). Próximo, com OK: vídeo com áudio; mais fotos; polir o esticão recorrente; depois o analisador (GT2/packs).
- **DECISÃO CANON (usuário, ~03:00Z 06/12): "Ok, seguimos com o Depth Anything!"** O DA-V2 Small entra no PRODUTO, com créditos e reserva procedural. Ver GENERAL_GUIDE §6.

## 2026-12-06 — LISTA ÚNICA DE PENDÊNCIAS
Todas as pendências passam a viver em `docs/sessions/PENDENCIAS.md` (pedido do usuário). Ler junto com este handoff na retomada.
