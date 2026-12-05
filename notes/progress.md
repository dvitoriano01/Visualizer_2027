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
