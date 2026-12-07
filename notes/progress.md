# Diário de iterações — Visualizer_2027

Regra: antes de cada correção, registrar aqui as diferenças encontradas (proporção, posição, forma, quantidade, cor, timing, reatividade) e o que vai mudar. Uma entrada por iteração, com o nome do arquivo em `renders/iterations/`.

## 2026-12-02
- Projeto criado. Nenhuma iteração de cena ainda.

## 2026-12-03 — E6 (núcleo esférico + anel segmentado + solo), fonte `score` 128 BPM
**iter01** — `renders/iterations/E6_iter01.png` (frames 12, 15, 19, 23, 29, 33; 34% de 1080×1920).
- Funcionou: anel abre a partir do snare (15→19→23), com onda de atraso por segmento e deslocamento para a câmera; fecha/contrai no kick (29, 33); esfera cresce e a borda acende no kick; luz quente banha o solo e a cor complementar (teal) aparece no ambiente.
- Diferenças a corrigir: (1) **proporção/posição:** esfera pequena (~15% da largura) e no horizonte; alvo: ~26–30% da largura, a ~36% do topo; (2) **composição:** metade superior vazia; (3) **primeiro plano:** rocha grande tapa o quadro (rochas perto da câmera); (4) **solo:** emenda vertical (faces facetadas, sem smooth); (5) **impacto do snare:** deslocamento "para a câmera" ainda lê como lateral porque a câmera está longe; aproximar a câmera. (6) sem glow (bloom) na borda.
- (Aplicado em iter02, ver abaixo.) Mudanças: câmera em (0, −4.4, 0.7) mirando z=0.6; rochas só a ≥ 5 m e fora do cone da câmera, menores; solo suave; tentar glare no compositor (T-12) com fallback.

**iter02** — `renders/iterations/E6_iter02.png` (mesmos frames). Glow no compositor funcionou ("glow OK").
- Melhorou: esfera ~27% da largura; primeiro plano limpo; snare lê como abertura rumo à câmera (frames 19/23), kick contrai (29/33) com esfera maior e luz no solo.
- Diferenças: (1) **glow com barras verticais** (tipo de glare padrão/streaks; `glare_type='FOG_GLOW'` não aplicou); (2) **solo liso** com blob elíptico de reflexo; faltam textura e rugosidade de terreno; (3) **anel quase de perfil** (inclinação 26°) cortado pela linha do horizonte; (4) **cauda do snare invade o kick** (frame 29: segmentos de lado, "gravetos"): decaimento 0,88 longo para 14 frames entre batidas.
- Mudanças: glare 'BLOOM' (fallback FOG_GLOW) e impressão do tipo aplicado; solo: rugosidade 0,7, ruído maior com bump forte, malha mais densa e relevo maior; inclinação do anel 45°; `SDEC` 0,84.

**iter03** — `renders/iterations/E6_iter03.png`. Glow Bloom aplicado (sem barras); solo com relevo; anel a 45°.
- Funcionou: anel inclinado legível; snare varre os segmentos em onda e para o alto/câmera (15→19→23); kick contrai o anel e a esfera cresce com glow forte (29/33); luz quente domina o solo, ambiente frio no fundo; "gravetos" sumiram com SDEC 0,84.
- Diferença: **textura do solo esticada** (estrias tipo madeira, triângulos visíveis) — ruído usava coordenadas Generated.
- Mudança: ruído e bump por coordenada Object; gerar vídeo curto (`render_video.py`) para conferir movimento.

**iter04** — `renders/iterations/E6_iter04.png` + `E6_iter04.mp4` (90 frames, 540×960, 3 s, sem áudio; render 29 s).
- Solo com relevo rochoso legível; anel inclinado; snare abre em onda (segmentos mais distantes no tempo, até 10 frames de atraso) rumo à câmera; kick contrai o anel e a esfera cresce com glow; luz quente domina o solo, ambiente frio ao fundo.
- Observação de ajuste fino (não bloqueante): o último bucket da onda do snare ainda está ~50% aberto quando o kick seguinte bate (frame 29); reduzir `BUCKET_DELAY` ou encurtar `SDEC` deixa o contraste snare×kick mais nítido. Fonte `audio` (onsets reais do Space & Time) roda sem erro, heurística não validada ouvindo.
- Status E6: mecânica validada com a partitura sintética; pendente: sincronia ouvida com áudio (trilha de clique ou música), 9:16 já é o formato.

**iter05 (2026-12-03)** — `renders/iterations/E6_iter05_sweet.mp4` (300 frames, 540x960, 10 s, COM áudio; render 1 min 55 s). Fonte `sweet`: trecho 30–40 s de `SWEET DISPOSITION [AUDIO TEST].wav` (Space & Time, só leitura), kick/snare do detector próprio (`scripts/audio/detect_kick_snare.py`, `assets/audio/sweet_disposition_kicksnare.json`) + riffs de teclado (leads com nota do `sweet_disposition_analise.json`, 12 canais por classe de altura `riff_pc0..11`; segmento `i` reage ao canal `i*12//28`: sobe `riff_lift` e cresce `riff_scale`).
- Diferenças vs iter04: snare real (7 no trecho) e kick real (19); riffs adicionam camada rítmica fina nos segmentos.
- Verificação: `aud.Sound(mp4).data()` mostrou 10,0 s, 48 kHz estéreo, RMS 0,20 (áudio presente). Usuário relatou "sem áudio" na prévia do celular; reenviado como anexo. Sincronia ainda NÃO validada de ouvido pelo usuário.

**iter07 — plano (2026-12-03, pedido do usuário)** — antes de alterar o anel do E6:
- Diferenças a corrigir: (1) o anel "vem de fora da câmera para o centro" (snare abre rumo à câmera, kick contrai); o usuário quer o oposto: **empurrado do centro para fora pelo som, de modo elástico (vai e volta)**. (2) Segmentos **lisos demais**; devem ser **material de asteroide + energia**.
- Mudanças: movimento = mola amortecida (massa-mola) simulada na etapa de bake dos sinais; impulso (kick forte, snare médio, riffs leve por grupo) → canais `push_d0..5` (com overshoot negativo), deslocamento radial para fora a partir do núcleo; sem deslocamento rumo à câmera. Geometria: 4 variantes de rocha (cubo subdividido, ruído, lascas), instâncias. Material: rocha procedural (ruído+voronoi, rugosa, bump forte) + veios de energia (distância à borda do voronoi → emissão na cor `hot`), emissão acompanhando a amplitude do empurrão. Render completo (E6_iter06) cancelado: era do movimento antigo.

**iter07** — `renders/iterations/E6_iter07.png` (quadros 30,33,36,40,46,52). Funcionou: anel empurrado do núcleo para fora e volta elástica (mola, overshoot), grupos em onda; rocha facetada.
- Diferenças: (1) energia estourada (emissão base+ganho altas, veios grossos/densos): a rocha some e tudo vira vermelho-rosa; (2) veios densos demais.
- Mudanças (iter08): `energy_base` 0,5→0,12, `energy_gain` 16→7; veios mais finos (corte 0,085→0,04) e menos densos (escala do voronoi 0,85→0,55); rocha um pouco mais clara para ler volume.

**iter08 — retorno do usuário (2026-12-03):** a mola oscilante (mesma fase, grupos de 6, deslocamento só radial no plano do anel) parece um **cordão/colar**: vai e volta literal, peças dependentes. Querido: quase como antes (impulso com decaimento, snare abre em onda), porém do **centro para fora**, com **pedras soltas e independentes**.
- Mudanças (iter09): cada rocha tem parâmetros próprios (atraso 0–7 quadros, amplitude, peso kick×snare, direção = radial + desvio 3D aleatório, eixo/giro de tumble), resposta quase criticamente amortecida (volta suave, sem oscilar), deriva ociosa lenta (flutuação) por rocha; sem acoplamento entre peças.

**iter09** — `renders/iterations/E6_iter09.png`: pedras soltas, direções próprias, volta suave (OK). Diferença: afastamento exagerado (saem do quadro nos frames 38–43). iter10: `push_radial` 3,2→2,0; vídeo `E6_iter10_solto.mp4`.

## T1 — Túnel rúnico fraturado (frente S, 2026-12-05, EXPERIMENT)
**iter01 — plano.** Cena nova do zero (`scripts/blender/lab_t1_tunel/`): túnel de 21 anéis (A octógono pesado / B hexágono leve, 2 peças-base instanciadas, bevel 2–3 cm, metal com desgaste por nó Bevel + LED interno), terreno procedural (canal sob o túnel + morros, onda GN do baixo), núcleo emissivo (coração + gaiola geodésica + moldura octaédrica, 2 luzes pontuais no centro), portal octogonal fraturado por bmesh (48 peças, faces de corte com energia), 28 runas de parede + halo de 12 símbolos (glifos gerados por semente), névoa volumétrica no mundo, poeira GN, câmera 40 mm f/2.2, Cycles OptiX 20 amostras + denoise, motion blur 0,5, bloom + aberração + vinheta, Khronos PBR Neutral. Sinais: `.full.v02.json` (curvas reais + eventos); Sweet trecho 41,2–51,2 s (drop em 45,2 s = quadro ~121).
- Mapa: kick → núcleo (mola) + onda nos anéis + tremor; snare → portal dispersa/remonta; hat → runas em sequência; baixo → terreno ondula + luz grave; leads → halo por classe de altura; estrutura → empurrão no tempo 1, corte em phrase_4, drop = explosão do portal + abertura dos anéis + clarão + plano de drop.

**iter01** — `renders/iterations/T1_iter01.png` (quadros 30, 118, 126, 140, 200, 280; 960×540, 20 amostras; ~2,4 s/quadro após ~165 s de compilação/sincronização inicial). Funcionou: túnel de anéis com LED ciano lê bem, halo colorido legível, drop explode o portal (quadro 126), planos de câmera variam.
- Diferenças: (1) névoa densa demais + clarão do drop = imagem leitosa, sem pretos (nada hard-surface); (2) faces internas das fraturas com padrão voronoi grosso ("girafa") e brilho alto; (3) na explosão os fragmentos voam para a câmera e tampam o quadro; (4) runas de parede pequenas, quase invisíveis; (5) coração do núcleo estoura em branco (sem cor); (6) chão com rachaduras em ladrilho.
- Mudanças (iter02): névoa 0,022→0,009; luz base/kick/drop 2600/9000/22000→2200/7000/8000; coração 18/55/20→7/30/10; explosão mais radial (para as paredes) e `drop_dist` 4,5→3,0; veios da fratura mais finos (voronoi 13, corte 0,025) e `sep_glow` 6→3; runas 0,78→1,15 m; halo 0,48→0,6 m; contraluz fria 900→2500 W; rachaduras do chão 0,035→0,012. Novo (tolerante): `events.chord_change` gira o halo 1/24 de volta (mola); `vocal_env` lido mas não usado (regra 8).

**iter02** — `renders/iterations/T1_iter02.png` (mesmos quadros; ~2,5 s/quadro com o kernel já compilado). Melhorou: pretos e contraste voltaram, névoa leve com feixe, LED e halo legíveis, drop abre o portal com o núcleo à vista.
- Diferenças: (1) após o drop as faces internas brilham uniformes (laranja chapado, "papelão") e tampam as bordas; (2) os glifos do halo e das paredes parecem LETRAS latinas (R, M, T, A, 1) — inaceitável (não copiar alfabetos); (3) plano 3 da câmera perto demais do portal (fragmentos enormes no quadro); (4) chão parece areia macia.
- Mudanças (iter03): `sep` no estado aberto 1,2→0,3 (o brilho fica para o snare); `drop_dist` 3,0→2,2; plano 3 recuado (y 14→9); bump do chão 0,45→0,8. Gerador de glifos trocado por dois estilos próprios: SIGILO (polígono aberto 5/6/8 lados + raios + polígono interno girado + corda/tique) no halo e ESTACA DUPLA (duas hastes de alturas diferentes + galhos diagonais + ponte + losango) nas paredes.

## T2 — Terreno de monólitos e símbolos (frente S2, 2026-12-05, EXPERIMENT, PAUSADO)
- Base criada: `scripts/blender/lab_t2_monolitos/` (`t2_params.py` com temas `indigo_magma`/`rubro_jade`, `t2_lib.py`, `t2_signals.py` com trecho por maior subida de energia), textura `assets/textures/t2/` (origem em `ORIGEM.md`), JSON do `SNAP RHYTHM TEST` (Space & Time) em `lab/export/` (local).
- Interrompido pelo coordenador antes de qualquer geometria/render (prioridade passou à detecção de áudio). Desenho e próximos passos: `docs/sessions/2026-12-05_HANDOFF_frente_S2_T2.md`.

**iter03** — `renders/iterations/T1_iter03.png` (quadros 30, 128, 200). Funcionou: glifos agora leem como sigilos/runas próprias (nenhuma letra latina), explosão radial abre o túnel sem tampar o núcleo.
- Diferenças restantes: faces internas dos fragmentos ainda chapadas em laranja no quadro 200 (logo após snare); plano de drop avança rápido demais e chega nos fragmentos.
- Mudanças aplicadas (iter04, NÃO renderizado): emissão interna só nas rachaduras (base 0,45→0,06, veios ×1,6); plano de drop y 6→5 e velocidade 0,9→0,45 m/s; corte extra a cada 2 tempos 1 dentro do drop (`drop_cut_bars`). O MP4 `T1_iter04_sweet.mp4` foi INTERROMPIDO no início por mudança de prioridade do usuário (detecção de áudio); nenhum clipe com áudio foi gerado.

## ANIM1 — T1 ligado à exportação v12 (2026-12-05, EXPERIMENT)
**Antes da correção (regra 4).** Diferenças entre o T1 (iter04) e o que a detecção validada permite:
- (1) O verbo principal (soco do núcleo, onda dos anéis, tremor de câmera) dispara no **kick** (tuned4, F1 ~0,4–0,5 na mix) → pulso irregular. Validado por escuta só **batida + tempo 1**.
- (2) Fragmentos do portal no **snare** e runas no **hat** individuais (mesma fraqueza).
- (3) Voz (`vocal_env`), energia por banda (`energy/sub/mid/high`) e `lead_env2` não são usados; não há ganho por reação (regra 8 só implícita).
- (4) Hey Ya na exportação v12 (14:11) ainda está em meio-tempo (79,5 bpm, 14 saltos, UM na caixa): o tempo 1 validado na escuta7 é o do T1F (159 bpm), posterior à exportação.
**O que muda:** núcleo/anéis/câmera passam a BATIDA (beats_s) com acento no TEMPO 1, frase 4/8 e mudança de seção; fragmentos = contratempo da grade (tempos 2 e 4 derivados de batida+tempo 1, não do snare) × energia `mid`; runas = colcheias da grade × `high`; terreno/luz grave = `bass_env`; halo = `lead_env2` × chroma; contraluz = `vocal_env` (fraco, ganho baixo); tremor = `sub`. Ganhos por reação em `PARAMS['react']` (kick/snare individuais = 0, disponíveis). Hey Ya: sobreposição de tempo (`lab/anim1/<slug>.tempo_overlay.json`) gerada do cache T1F, sem editar `analyser/*`. Cena e materiais não mudam.
**anim1 iter1** — `renders/iterations/anim1_sweet_1.mp4` (Sweet 41,2–51,2 s, drop em 4 s) e `anim1_heyya_1.mp4` (Hey Ya 34,7–44,7 s, sobreposição T1F); quadros em `anim1_*_1_quadros.png`. Áudio verificado por `aud` (10,01 s; RMS 0,290 / 0,233). Funcionou: núcleo pulsa em toda batida com acento nítido no tempo 1; contratempo nos fragmentos; drop e mudança de seção legíveis; mesma cena nas duas faixas.
- Diferença restante: Hey Ya quadro 210 (seção + tempo 1 + corte para plano próximo no mesmo instante) estoura o brilho. Próximo ajuste (só parâmetro, após o olhar do usuário): `section_flash` 0,5→0,3.

## 2026-12-06 C3 iter11: video do corredor distorcido (feedback do usuario)
- Diferencas: bordas esticadas ja no repouso; no drop o elemento central perde proporcao; elemento parece fora do centro do corredor.
- Medido: lente 22 mm no repouso e 15,8 mm no drop (x0,55 sobre 40/28,7 mm) = grande-angular extrema -> perspectiva esticada nas bordas e no elemento. O nucleo ESTA no centro da tela (0,50/0,50), mas o fundo do corredor (ponto de fuga da foto) fica a direita -> o elemento nao esta no eixo do corredor.
- Muda: lente x0,55 -> x0,8 (32 mm repouso, ~23 mm drop); camera da foto girada para o ponto mais FUNDO da foto (centroide dos 3% mais longe na profundidade IA) cair no eixo do nucleo (horizontal inteiro, vertical pela metade, limite 15 graus).

## 2026-12-06 C3 iter12: portal octogonal pesado + paredes ainda distorcidas no repouso (feedback do usuario)
- Muda: portal fraturado escondido -> anel de energia fino (10_anel_energia.py), mesmo sinal dos fragmentos (deslocamento medio assado).
- Paredes: teste da causa. Variante A segue 75% da camera (paralaxe); variante B segue 100% (reprojecao exata da foto). Se B ficar limpa, a distorcao vem da paralaxe sobre a profundidade da IA; se nao, vem da propria foto (lente do fotografo).

## 2026-12-06 C3 iter13: nucleo "fora do centro" no plano final + bateria em outras fotos
- Medido (quadros 245-290, plano fechado com lente 36 mm): nucleo em 0,50/0,53-0,55 (leve empurrao de batida da camera), mas o ANEL em 0,45/0,44: ele estava no plano do portal, 5 m a frente do nucleo, e a paralaxe do plano fechado o descentrava.
- Muda: anel na profundidade do nucleo, raio escalado para o mesmo tamanho aparente no plano geral. Bateria de 6 quadros (Sweet) em 6 fotos de tipos diferentes: corredor, caverna, estrada com arvores, rochas, praia/horizonte, beco neon.
- iter13 resultado (c3_iter13_visao_geral.png): anel centrado em todas. Caverna, estrada e neon convencem; corredor ok. Problemas comuns: (1) clarao do drop (4,2 s) lava a cena em todas; (2) anel grande demais no plano fechado final; (3) rochas: faixa escura na borda direita nos quadros 160/215 (borda da foto aparece; sobra insuficiente); (4) praia: folha de palmeira na frente do nucleo no repouso (oclusao correta pela profundidade, mas esconde o elemento).

## 2026-12-06 C3 iter14: correcoes da bateria + anel de energia ALTERNADO com anel de rochas (pedido do usuario)
- Clarao do drop: joelho nas chaves do T1_Nucleo_Luz (acima de 2x repouso so 25% passa; pico era 7,7x) e do heat do coracao (3x).
- Anel de energia abre 0,45 (era 0,9). Sobra da foto: lente da camera da foto x0,72 (era 0,82).
- Portal de rochas (fraturas do T1) reduzido a 70% em torno do proprio centro (C3_PORTAL=rochas, C3_ROCHAS).
- Bateria: corredor/estrada/praia = energia; caverna/rochas/neon = rochas.
- iter14 resultado (c3_iter14_visao_geral.png): drop nao lava mais a foto (joelho funcionou); anel de rochas a 70% cabe na cena (caverna e neon muito bons); anel de energia ainda grande no plano fechado final (9,2 s); rochas: canto/faixa escura na borda direita persiste nos quadros finais (sobra x0,72 nao bastou -> investigar se e buraco do corte suave na borda da foto).

## 2026-12-06 C3 iter15 (pendencias da iter14)
- Rochas, faixa escura: (1) o "ponto mais fundo" era o ceu no canto (u 0,70 v 0,93) -> giro de 17 graus; agora busca so na zona central (20-75% da altura, 15-85% da largura) e giro <= 8 graus; (2) a sobra era calculada pela lente de REPOUSO, e no drop a lente abre (32 -> 23 mm) e a sobra zerava; agora camera da foto = lente MAIS ABERTA do clipe x 0,85.
- Anel de energia no plano fechado final: escala dividida pelo aumento do tamanho aparente (lente/distancia ao nucleo) -> mantem o tamanho do plano geral.
- iter16 (teste das correcoes iter15, c3_iter16_visao.png): rochas sem faixa escura (centro 8/8 graus, sobra pela lente mais aberta); estrada/Hey Ya com o anel do mesmo tamanho no plano fechado. OK.
- ANIM1 Mambo/Candy gerados (build_t1.py <m> auto); caverna/Mambo ANIM1 com rochas: c3_iter16_dentro_mambo_caverna_rochas.png.

## 2026-12-06 C3 iter17: feedback dos videos iter15 — "so a Mambo mostrou interacao ambiente + elementos + musica + camera; o resto parece tela de fundo"
- Medido: Mambo (T1 antigo) = dolly reto 10 m, giro 1,4 graus; ANIM1 (Sweet/Hey Ya) = 9 m com 2 m lateral, 2,4 m vertical e giro 8 graus. A foto seguia 90% de TUDO -> no ANIM1 ela "gruda" na camera.
- Muda: (1) o AVANCO da camera (eixo de visao inicial) segue so 30% -> a camera entra na foto; lateral/vertical/giro seguem 90% (sem distorcer). (2) anel de energia ganha luz pontual que pulsa com o sinal (ilumina chao/paredes).

## 2026-12-07 — C4 luz por zonas, iter01 (diferenças e correções)
- Névoa lava o preto (kick, caixa, drop) e o céu vira cinza chapado → névoa ~4x menor e limitada na distância.
- Luzes no ar aparecem como bolas → ancorar luzes e filetes na superfície real (profundidade no pixel).
- Albedo de-iluminado e detalhe forte dão cara de desenho → desfoque de iluminação maior, menos ganho, detalhe mais fraco.
- Reflexo do símbolo vira um arco laranja solto → reduzir.
- iter02: preto e zonas OK. Falta: filetes em fileira reta → distribuir em perspectiva rumo ao ponto de fuga; kick fraco e com manchas → mais força, menos névoa; linhas do drop → convergir no ponto de fuga; símbolo maior; reflexo dele mais fraco.
- iter05: generaliza para beco, neon e caverna sem ajuste por foto (ponto de fuga pelo fim do piso). Limites: na caverna o reflexo molhado num piso de degraus e os filetes soltos no ar não convencem → molhado e filetes por foto/tema.

## 2026-12-07 C5 iter07–09 — luz a partir do reconhecimento da foto, na cena do cubo
- iter07: fontes do plano achadas na malha da foto por raio (11 de 11); reação fraca demais para ler -> pico 90→420 W, afastamento 0,35→0,9 m, raio 0,12→0,25.
- iter08: kick, caixa e chimbal acendem pontos diferentes do beco (folha nenhum | kick | caixa | hat). Diferença: lascas lêem como confete rosa na Too Sweet (chimbal denso) -> hat_emit 2,5→0,6.
- Limite: parte das fontes da caixa fica atrás do cubo no meio do quadro.

## 2026-12-07 T3 iter05–06 — galeria animada com a Too Sweet
- iter05: grupos reagem por instrumento e a câmera avança (3,0 s/quadro, 540×960, EEVEE 24 amostras). Diferença: no breakdown (5 primeiros segundos) o quadro fica quase preto e a capa some -> `base_calma` 0,6→2,2 (sobe só ambiente e capa fora do drop).

## 2026-12-07 C5 iter11–15 — retas tortas e "derretido" no drop (feedback do usuário)
- Causa vista nas variantes: bump + reflexo especular das nossas luzes sobre malha amassada (brilho de plástico) e relevo pela textura da foto; a profundidade da IA também não é plana.
- Correção: bump 0, especular 0, relevo 0, suavizar 0, profundidade plana por partes (`c5_planos.planifica`; 87–95% da foto em planos); foto clara recebe menos luz (`c5_planos.exposicao`).
- Medida de retas (13 segmentos, beco, drop): desvio mediano 0,27 -> 0,00 px. Ela subestimava o defeito, que era sobretudo de luz sobre o relevo.

## 2026-12-07 C5 iter17 — usuário: cerca e barris continuam distorcidos (iter16)
- A medida de 13 retas dizia 0,00 px e estava errada para este defeito: remendar a profundidade ponto a ponto deixa ondulação nos objetos.
- Troca de método: `c5_planos.caixa` (chão, teto, paredes e fundo; superfície = plano mais próximo, contínua). Medida nova `estudo_ondula.py` na região circulada: p90 26,6 -> 5,5 px; janelas > 3 px 36% -> 14% (o resto são as quinas). Custo: objetos soltos ficam sem volume próprio.

## 2026-12-07 C5 iter18–20 — "a solução tem que reconhecer o tipo de imagem" e "ainda há distorção"
- Receita automática (`c5_receita.py`): tipo de cena do reconhecimento escolhe planos e nível de movimento; testada em 5 fotos.
- A caixa ainda inclinava os postes da cerca (na original são verticais). Regra nova e geral: a foto NUNCA se desloca em relação à câmera (modo `fiel`): movimento = zoom de lente + panorâmica; profundidade vem do cubo, partículas e luz. Ondulação medida 0,00 px (quadros 60, 180, 240).
- Perda: sem paralaxe dentro da própria foto. Recuperar exige recortar objetos em camadas (modelo de segmentação: precisa de autorização).

## C5 iter22–23 (12-07)
Diferença: cubo cobria o assunto em várias das 14 fotos e a luz rosa tingia cena neutra. Mudança: `c5_assunto.py`
(posição/escala pela saliência; luz pela paleta). Mosaico `c5_iter23_mosaico_14fotos.png`: assunto visível nas 14.
