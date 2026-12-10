# FILA DE AGENTES (reabastecer a cada entrega) — criada 2026-12-05
Regras: ler `CLAUDE.md` (inclui seção META E LIMITE do Audio Analyser) e `docs/sessions/2026-12-04_HANDOFF_audio_analyser.md` antes de qualquer coisa. Commit a cada marco (~15 pontos de janela). Um escritor por conjunto de arquivos. Não instalar nada novo nem baixar pesos sem autorização do usuário. Python: `blender -b --factory-startup --python <script>` + `import lab_env`. Disco: F: ~5,9 GB livres.

## A — ANÁLISE MUSICAL (Opus alto, em vez do Fable indisponível; sessão nova; maior complexidade)  [arquivos: scripts/audio/analyser/music.py, notes.py, structure.py + testes]
Meta: baixo (notas/altura), leads/acordes (chroma + tonalidade), estrutura (frases de 4/8/16 compassos, tempo 1, drops/breakdowns) a partir da MIX L/R. Usar Basic Pitch ONNX (já instalado) com filtro de oitava/harmônicos, librosa como referência. Validar contra os stems da Sweet (`assets/audio/sweet_stems_analysis.json`, bass_chroma/leads_chroma) e BPMs conhecidos; saída no contrato `docs/DATA_ENGINE_CONTRATO.md`. Critério: baixo F1 de notas (±50 ms, mir_eval) e chroma-acerto; frases coerentes com 16 compassos na Sweet. Parar ao atingir o "bom o bastante para animar".
**Estado 2026-12-05 (Opus, 2º bloco):** ver `2026-12-05_HANDOFF_analise_musical.md` § Continuação. Feito: exportação `music.analyse_v02`/`to_v02` (v0.2), seções com contraste espectral (15/35 → 17/35), diagnóstico da Candy (gabarito no snare). Fila: (A1) Candy CONFIRMADA pelo usuário (tempo 1 0,748 → 0,965); falta a escuta das 3 de hip-hop (refazer com bip só no tempo 1); (A2) só se a escuta mostrar falha em hip-hop: veto de backbeat no tempo 1; (A4) validar `TIMBRE_W` em faixa longa NOVA anotada por escuta; (A5) modos por perfil de acordes (baixa). NÃO refinar baixo (0,844) nem oitava (21/24).
## B — DATA ENGINE + BLENDER (Sonnet) [arquivos: scripts/audio/analyser/export.py, scripts/blender/e6_sphere_ring/*]
Exportador JSON v0.2 (eventos + curvas, segundos): usar `music.analyse_v02(x, sr, params, source)` (frente A, já junta bateria + tempo/tempo 1 + baixo + leads + seções) e acrescentar as curvas de energia/bandas/`*_env`; tamanho: ~2,7 KB/s sem as bandas (avaliar npz para faixas longas); ligar ao `build_e6.py` no lugar do `sweet_disposition_kicksnare.json`; renderizar trecho de 10 s com áudio e comparar iter anterior. Critério: cena E6 reage aos eventos novos; vídeo com áudio em `renders/iterations/`.
## C — ROBUSTEZ DO RITMO (Sonnet) [arquivos: scripts/audio/analyser/tempo.py, grid.py, onsets.py (só aqui) + bench]
(1) comparar nosso beat/onset com librosa nas 21 faixas com BPM conhecido; (2) oitava do BPM (saída com alternativas ×2/÷2); (3) reto × tercina automático; (4) tempo 1 do compasso (junto com A: combinar fase por frase; coordenar via handoff). Critério: tabela de erro de BPM, F1 por classe no bench.
## D — BENCHMARK REAL (Sonnet, depende do usuário)  [arquivos: scripts/audio/eval_*.py, assets/audio/annot/]
Quando o usuário trouxer anotações da escuta dos cliques ou MIDI (GMD/E-GMD): montar gabarito independente, misturas controladas (bateria MIDI + stems), recalcular F1 em música real.
## E — TETO DE MEDIÇÃO (só com autorização de download de pesos)
Demucs como limite superior (nunca produto). Antes: pedir ao usuário nome/origem/tamanho dos pesos e a licença.

## (HISTÓRICO, encerrado) RODANDO 2026-12-05 manhã (modo ACELERADO, plano em `2026-12-05_PLANO_AUTONOMO.md`)
- **B (Sonnet):** `analyser/export.py` + `run_export.py` + `test_export.py`; curvas de bandas, `kick/snare/hat_env`, `bass_env`, `lead_env`; `lab/export/<slug>.full.v02.json` de 8 faixas. Handoff: `2026-12-05_HANDOFF_frente_B_export.md`.
- **S (Opus):** template T1 "Túnel rúnico fraturado" (`scripts/blender/lab_t1_tunel/`), Cycles cinematográfico, 5 canais → 5 verbos, clipes de 10 s com áudio. Handoff: `2026-12-05_HANDOFF_frente_S_T1.md`.
- **A (coordenador Opus):** escuta "inusitado", compasso 3/4×4/4, `vocal_env`, confiança/fallback.
- **Próximos na fila (lançar quando um terminar):** (S2, Opus) template T2 "Terreno de polígonos + monólitos de símbolos" com câmera em travelling e outra família de verbos; (B2, Sonnet) render em lote: mesma cena × 5 músicas (prova da regra de ouro) + tabela de tempo de render; (A2, Sonnet) comparação com librosa/madmom-free nas 21 faixas de BPM conhecido (frente C, só medição).
- **(08:35Z) S2 (Opus) RODANDO:** template T2 "Terreno de monólitos e símbolos" (`scripts/blender/lab_t2_monolitos/`), ≥ 4 músicas diferentes do T1 + 1 áudio do Space & Time + variante de tema; texturas das bibliotecas permitidas com origem registrada; GPU compartilhada com S (checar `Get-Process blender`). Handoff: `2026-12-05_HANDOFF_frente_S2_T2.md`.
- **B2 (Sonnet) RODANDO:** validação dos envelopes vs stems + correção de defasagem em `export.py`.
- Fila depois: (S3, Opus) T3 "Cristais/polígonos em queda + túnel de luz" com outra família de verbos; (B3, Sonnet) reexportar as 8 faixas com `chord_change` + `vocal_env` (passar o estéreo `x_lr`) e o formato que o usuário escolher.

## FILA PARA A PRÓXIMA SESSÃO (atualizada 2026-12-05 ~16:15 UTC; detalhe no handoff `2026-12-05_HANDOFF_autonomo_deteccao.md` § FECHAMENTO)
1. (coordenador) Aplicar as respostas de `2026-12-05_ESCUTAS_PENDENTES.md`.
2. (Sonnet) KICK6: pulso grave sem ataque — só se a escuta5 confirmar bumbo em Mambo 8–23 s.
3. (Sonnet) SNARE2: refazer a caixa com o gabarito escolhido pela escuta4.
4. (Sonnet) LEAD4 Love Missile / VOZ5 Freaky (atributos novos, sempre com estimativa sem contaminação).
5. (Opus) mais gabaritos independentes (bench sintético com acompanhamento real) para reduzir o sobreajuste de 3 faixas.
- **SNARE2 (Sonnet, prioridade 1 junto com tempo 1) — REGRA DO USUÁRIO (2026-12-05):** em 4x4, caixa/clap = FREQUÊNCIA primeiro + LÓGICA DE BARRA: fica no contratempo do kick (entre um kick e outro) ou sobre o kick 2 (tempos 2 e 4). Usar a posição relativa aos kicks já detectados (tuned9) como critério FORTE (não prior fraco de 0,3 como na SNARE1); independe do tempo 1. Refazer primeiro o GABARITO da caixa com essa regra (v1 e v2 reprovados na escuta4: "muitas notas misturadas"), gerar escuta com bip agudo, e só depois o detector. Não quebrar faixas fora do 4x4.

## RETOMADA 2026-12-05 18:30Z (plano aprovado pelo usuário; LER ISSUE-2026-12-05-02 e ISSUE-2026-12-04-02 antes)
Regra: nenhum ajuste de detector contra gabarito heurístico (NMF/limiares/stems ≈ Demucs). Verdade só de: bench sintético exato, misturas E-GMD, escuta do usuário.
1. **GT1 — gabarito de bateria E-GMD (Opus, 1º).** Misturas controladas: grooves humanos do E-GMD/GMD (MIDI em `reference/datasets/`, conferir mapa de notas no CSV) tocados com kits sintéticos NOSSOS (reaproveitar `synth_bench.py`: kick/caixa/clap/hat; incluir 808 longo, clap, ghosts, ROLLS/FILLS e build-ups de caixa) + acompanhamento real (stems Bass/Other/Vocals das 6 faixas, sem Drums) em níveis de mixagem variados. Saída: wavs locais (lab/, fora do Git) + gabarito JSON com tempo exato e rótulo (kick, snare_backbeat, snare_fill, clap, hat, ghost). Divisão treino/validação/teste fixa por groove E por faixa de acompanhamento. Medir tuned4 e tuned9 como linha de base (só medir, sem ajustar). Entregar `docs/sessions/..._HANDOFF_frente_GT1.md`.
2. **T1F — tempo 1 nas faixas inusitadas (Sonnet, paralelo; arquivos: music.py/structure.py/tempo.py, NÃO onsets.py).** Verdade = escuta do usuário (escuta2: Hey Ya falta e cai na CAIXA, Falco falta, Turn the Lights desloca, Psycho Killer desloca; Sweet/Blue Monday já validados como perfeitos — não podem piorar). Usar a pista de que o UM ≠ tempo da caixa (backbeat 2/4) e acento de baixo/frase. Gerar nova escuta (bip agudo 2,5 kHz só no UM) das 4 faixas para o usuário. Handoff `..._HANDOFF_frente_T1F.md`.
3. **SNARE2 (depois do GT1).** Camada 1 backbeat = frequência + posição relativa ao kick (regra do usuário, memória `snare-regra-4x4`); camada 2 = fills/contratempos/ghosts/rolls de clap e snare (evidência de frequência mais forte fora do backbeat, rótulo próprio) + curva de densidade para build-ups e viradas. Medir no GT1; confirmar por escuta começando pela caixa de Sweet (nenhum detector acertou).
4. **KICK (depois do GT1):** recalibrar sobre o GT1; pulsos graves fracos de Mambo 8–23 s (confirmados pelo usuário) e 808.
5. **VAL — validade das medições de baixo/voz/leads** (exato × aproximação) + escuta/vídeo curto da curva antes de CANON.
6. **Laboratório de animação T1/T2** com a grade de batida validada, assim que o GT1 sair.

## PRÓXIMO (prioridade 1, 1 Opus) — GT2 com os packs do usuário (2026-12-05)
Brief: seguir `docs/sessions/2026-12-05_PACKS_SELECAO.md` à risca (só as pastas listadas; E: SOMENTE LEITURA; nada copiado; saídas em lab/gt2/). Passos 1–5 do "Plano de uso". Commit + doc a cada marco (~15 pontos de janela); teto 50% da janela. Entrega: placar GT2 (kick, caixa/clap backbeat, fills, hat, baixo por nota) para tuned4 × kick2/snare2/hat2, mais 3 escutas (formato so1).

## PRIORIDADE 1 APÓS O RESET DE 23:30Z (usuário, 2026-12-05) — C2: foto do usuário como BG do template (eu mesmo, sem agente, ou 1 Opus)
Pedido: "teste mais algumas, com os elementos e animações que a gente já tem. Substitua apenas o BG, como se fosse um template". O usuário acha que com elementos 3D e iluminação vai ficar legal.
- Base: T1 (`scripts/blender/lab_t1_tunel/`, ANIM1 aprovado: núcleo, fraturas, runas, luzes, câmera e reações ao áudio). **Trocar só o fundo**: esconder túnel/terreno do T1 e pôr o cenário C1 (`scripts/blender/lab_c1_cenario_img/`) atrás, alinhado à câmera do T1. Elementos, animação e áudio intactos (regra de ouro: tudo trocável).
- Fotos: `assets/images/` (21; 6 novas de planos abertos; LOCAIS, ignoradas pelo Git; nunca no Git as imagens derivadas).
- Profundidade sem IA: modo `tunel` (ponto de fuga único) e um modo NOVO `horizonte` para planos abertos (chão até a linha do horizonte, z = h·f/(y_h − y); céu no FAR). Fonte por IA continua decisão aberta (nada instalado).
- Iluminação: a luz principal vem do núcleo (regra); o BG é emissivo. Testar a cor do BG tingindo o mundo/rebatimento e a luz do núcleo realçando o BG (mix emissão + difuso). Combinar antes de mudanças grandes de conceito.
- Entrega: 3–4 fotos (1 túnel, 2–3 abertas) × trecho curto do ANIM1 (Sweet ou Hey Ya), mp4 em `renders/iterations/c2_iterNN_*.mp4` + quadros-chave; erros/limites no doc `docs/sessions/2026-12-05_C1_CENARIO_IMAGEM.md` (seção C2).

## PRIORIDADE 1 APÓS O RESET (usuário ~23:10Z) — C2 v2: a FOTO como elemento principal, com profundidade 2D/3D visível
Feedback de C2 iter01–03: "a imagem não está com profundidade e está muito cortada; o octógono toma conta da imagem toda. Readapte para que a imagem tenha profundidade 2D/3D e seja um dos elementos principais do vídeo, pois será uma escolha do user."
Plano (executar em `c2_bg_template.py` → v2, parâmetros no dict C2; um passo por vez, imagem a cada passo):
1. **Enquadramento sem corte:** a foto inteira no quadro. O BG acompanha a translação da câmera com um fator (ex.: 0,85), para que o movimento relativo seja pequeno, a paralaxe controlada e não haja zoom de corte. Construir a partir da câmera mais recuada. Fotos em retrato: encaixar a altura.
2. **Profundidade visível:**
   - relevo mais forte (BG começando logo atrás do núcleo; razão near/far menor);
   - leve balanço/órbita da câmera para revelar a paralaxe;
   - luz do núcleo caindo sobre o relevo (material = emissão + difuso, mostra o volume);
   - névoa por profundidade (camadas);
   - relevo reativo ao áudio (kick empurra o relevo).
3. **Octógono/composição:** a foto fica no centro, livre. Núcleo e runas menores (~0,6), anel de fraturas empurrado para fora (raio ~1,6×) como moldura/vinheta. Conversar se mudar o conceito do T1.
4. **Pós por foto:** sem a gradação roxa fixa; o mundo e o rebatimento são tingidos pela cor média da foto.
Entrega: caverna (Sweet) e praia (Hey Ya), quadros-chave + .blend (cópia) + vídeo curto; documentar em `2026-12-05_C1_CENARIO_IMAGEM.md` § C2 v2.

## FILA ATUALIZADA 2026-12-06 ~06:30Z (após o GT2 v1; detalhe em `2026-12-06_HANDOFF_frente_GT2.md` e `PENDENCIAS.md`)
Semanal em 76% com 2,5 dias até o reset: preferir Sonnet; Opus só com OK do usuário.
1. **FASE (Sonnet, aguarda OK do usuário):** fase da batida no contratempo (8/36 mixagens do GT2; tempo 1 erra meia batida) — ancorar a fase no kick do kick2; atacar BPM ×4/3 (3 erros nas mixes do produtor). Régua: GT2 (divisão por kit, teste uma vez). Arquivos: tempo.py/grid.py/structure.py (um escritor).
2. **GT2 v1.1 (Sonnet):** caixa backbeat e hat com nível casado ao Drum Mix do kit; refazer a régua de snare2/hat2.
3. **BUILDUP (Sonnet/Opus):** detector de build-up por densidade/crescendo a partir do molde dos rufos MIDI (`assets/audio/gt2/estudo_rolls.json`).
4. **VOZ-GATE (Sonnet):** curva de voz dispara sem voz (média 0,49 em kits sem voz).
5. Depois da escuta E2: decidir a integração do kick2 na exportação.

## BRIEF PRONTO 2026-12-07 — FINAL DO ESTUDO (Opus alto; AGUARDA OK do usuário)
Ler: CLAUDE.md, SECURITY, `2026-12-06_HANDOFF_frente_GT2.md`, `2026-12-05_PACKS_SELECAO.md`, `ESCUTAS_SEGUNDA.md` § RESPOSTAS, ISSUE-2026-12-05-02. Em ordem, commit + documento a cada marco:
1. Kicks trap/808 na régua: `reference/Audio Reference/Samples/808` (32 wav) e `Trap and 808 Kicks` (42 wav), nunca usados; verdade por construção, divisão fixa por arquivo; medir kick2 e tuned4. Samples nunca no Git.
2. GT2 v1.1: nível do clap/hat programado casado com o Drum Mix do kit; medir caixa/hat; gerar escuta de hat com chimbal em destaque.
3. Fase da batida ancorada no kick (8/36 no contratempo; VDX1 e 03 confirmados) e BPM x4/3.
4. Build-up por densidade + crescendo e instante do drop (Hey Ya: certo aos 43,7 s da música).
Nada integrado ao padrão sem escuta do usuário. Teto ~50% da janela de 5 h (duro 60%); não instalar nada; E: somente leitura nas pastas da lista.

## ATUALIZADO 2026-12-07 (~20:15Z)
- CONCLUÍDOS: FINAL DO ESTUDO (Opus) e T3 galeria (Sonnet). Sem agentes agora (semanal 81%).
- Briefs prontos para a próxima folga: (1) **KICK9** (Sonnet/Opus): kick que ouça 808 curtos; régua 808/trap + GT2; divisão fixa. (2) **T3-ÁUDIO** (Sonnet): Ico no centro (se aprovado), animar com a análise v0.2, vídeo de 10 s, baixar o tempo por quadro. (3) **BPM 4/3** (Sonnet): regra de subdivisão em `tempo.est_bpm`.

## E — CENÁRIO PSEUDO-3D (prioridade máxima, 12-08) [arquivos: scripts/blender/lab_c6_multiplano/ (novo), lab_c5_cubo_capa/c5_cenario.py]
Brief e critério de pronto: `2026-12-08_HANDOFF_sessao.md` §5. Reusar `09_profundidade_ia`, `05_extrusor.inpaint`,
`lab_estudo_foto/estudo_ondula.py` e `estudo_medir.py`. Sem modelos novos. Amostras em várias fotos de `assets/images`.

## Próximos (2026-12-08)
1. T3 3D: 30 s com o roteiro e opção cubo no lugar da placa (legendas e 16:9 feitos).
2. C5: rodapé 9:16 com partícula na frente das letras; sombra geométrica em piso claro (carro); título atrás de lâmpada.

## FILA TPL20 — REFINO (12-10; ler `2026-12-10_HANDOFF_sessao.md` e os docs `2026-12-10_TPL20_*.md`; um escritor por arquivo)
Regra: não regredir o que está BOM (aneis, corredores, lua_grade/agua, tunel_runico). Provar com quadros calma/kick/caixa/hat/baixo/drop.
1. (Sonnet) **PLANETAS**: picos com silhueta real (ruído ridged + erosão, GN/displace), planetas com rugosidade/atmosfera/nuvens sem faixas; poeira; 9:16 sem língua de terreno.
2. (Sonnet) **ESFERA**: esfera_cristal (cristais como joia: refração, dispersão, facetas), esfera_olho (esclera com vasos/SSS, íris maior, estados mais diferentes), plateia menos repetida.
3. (Sonnet) **HÉLICE**: helice_dna (contas maiores, bastões, mais densidade, resolver o crescente de refração), helice_fita (fita larga com espessura, brilho que corre).
4. (Opus) **EVOLUÇÕES**: drop legível em galeria_agua e artefato_alien (menos elementos, um herói), monolitos_fog (herói maior), todas com animação testada.
5. (Sonnet) **REAÇÕES**: mapa canal→verbo por template em `tpl_params` + teste com 3 áudios (Sweet, Hey Ya, Mambo); nem tudo reage igual.
6. (Haiku/Sonnet) **9:16 + HUD**: prova 9:16 de todos; HUD/legendas (reuso `t3_legendas`/`c5_texto`).
7. (Opus, núcleo — único escritor de `tpl_core.py`): SPOT e `spec_fator` em `K.luz`, `volumetric_end`/`clip_end` por família, céu estrelado procedural, gancho de compositor, `K.driver` por palavra inteira.
