# TÉCNICAS PROCEDURAIS E ANÁLISE DE ESPECTRO

Biblioteca viva de técnicas para animação procedural 3D e análise de áudio, com status e fonte de cada uma. Toda técnica entra como **EXPERIMENT** e só vira PRODUCTION/CANON com validação e aprovação do usuário.

## Formato de cada entrada
`### T-NN — nome` · origem (vídeo/empresa/ferramenta, data) · o que faz · como aplicar (Blender / Unreal) · parâmetros expostos · riscos/custo · status · onde testamos.

## Áreas
1. **Análise de espectro de áudio:** bandas, percentis, suavização, detecção de beat, integrais, stems. Saída: JSON por frame (contrato em `PARAMETROS_ANIMACAO.md`).
2. **Animação procedural em Blender:** Geometry Nodes (instâncias, Voronoi, campos), drivers, shader nodes emissivos reativos, render headless.
3. **Animação procedural em Unreal:** Niagara, materiais com MPC (`MPC_Audio`), Level Sequence, Blueprints, instâncias (HISM).
4. **Ferramentas de IA** incorporadas ao Blender e ao Unreal: avaliar caso a caso (custo, privacidade, licença, reprodutibilidade), sem instalar nada sem autorização expressa e dupla confirmação.
5. **Composição e saída:** HUD, 16:9/9:16, câmeras, pós-processamento.

## Missão 01 — técnicas de empresas (vídeos fornecidos pelo usuário)
**Fonte (2026-12-02):** `reference/Videos Tutoriais/Video_001_Vizibeat` (luzes de um templo por notas) e `Video_002_Vizibeat` (mãos MetaHuman, texto que explode, unhas; "nenhum keyframe"). Material: transcrição em inglês + 20 quadros e montagem por vídeo. **Limite da análise:** as montagens são pequenas, então os grafos de nós (Motion Graph, Light Function, Stutter) NÃO são legíveis; o que está abaixo vem da fala e do que se vê nos quadros. Os nomes exatos de assets/plugins da Unreal citados no vídeo (Note Sequence, Motion Graph, Stutter) NÃO foram verificados na nossa instalação. Todas as entradas são **EXPERIMENT**.

Ideia central dos dois vídeos: **a animação é gerada por dados (áudio ou partitura), nunca por keyframes manuais**, e uma camada de dados escolhe qual "olhar" (motion graph, câmera) toca em cada trecho.

### T-01 — Duas camadas de controle: ANÁLISE (espectro) × PARTITURA (notas)
- Vídeo 1: o espectro do áudio (bins por faixa de frequência, limiar) serve quando a faixa tem subidas e descidas marcadas ("Good"/"Bad" nos quadros 06–08); em faixa suave, desenha-se uma sequência de notas à mão, com BPM sincronizado à faixa, padrões e loops de notas.
- Aplicar: nosso contrato hoje só tem a camada ANÁLISE (`AUDIO_BANDS`). Acrescentar a camada PARTITURA (`SCORE`): JSON com `bpm`, `tracks[]` (alvo, notas com `beat`, `len`, `pitch`, `vel`) e `loops[]`. Mesmo controlador, mesmos drivers; o template escolhe a fonte por canal.
- Blender: viável e simples (gerar o JSON por script, keyframar propriedades de um empty `SCORE`, loops por módulo de beats). Unreal: baixar para curvas/MPC (como já fazemos com o `MPC_Audio`) ou usar o recurso nativo se existir no 5.8.4 (verificar).
- Valor para o produto: o usuário/artista "desenha" o ritmo sem depender de uma faixa punchy; determinístico e editável.

### T-02 — Flash e swell de luzes por nota
- Cada luz lê uma trilha; nota = flash (ataque rápido) e swell (subida/queda suave). Envelope por nota: `attack`, `hold`, `release`, `peak`.
- Blender: luzes com `energy` por driver lendo `SCORE`. Unreal: parâmetro de luz/MPC por trilha. Baixo custo, alta confiança.

### T-03 — Runas por decal + spotlight com light function ("empilhados")
- Vídeo 1 (quadros 17–20): padrão de runas que acende nos corredores nas batidas de bateria: um **decal** que brilha a textura na superfície mais próxima + um **spotlight com light function** usando o mesmo padrão.
- Unreal: decal emissivo + Light Function material no spot (parâmetro de intensidade ligado à trilha de bateria). Blender: projetor por spot com textura (nós de luz/EEVEE Next a verificar) ou plano/mesh emissivo projetado; padrão gerado por Geometry Nodes/SVG. Médio.

### T-04 — Partitura que escolhe o "olhar" e a câmera
- Vídeo 2: 4 "looks" costurados por uma sequência de notas que diz qual segmento toca; as notas também escolhem o motion graph da camada de animação e **trocam a câmera ao mesmo tempo**.
- Blender: marcadores de câmera gerados a partir das notas + seletor de efeito por nota (NLA/atributos). Fácil. Unreal: camera cuts na sequência a partir da mesma fonte de dados; troca de grafo depende do recurso Motion Graph.

### T-05 — Stutter (queda de frame rate) + luz estroboscópica sincronizada
- Vídeo 2: reduzir o frame rate da simulação e pulsar a luz em sincronia dá o efeito "stop-motion violento".
- Blender: quantização de tempo (modificador Stepped nas F-curves, ou driver com `floor(frame/n)*n`); strobe pela mesma trilha. Muito fácil. Unreal: nó de Stutter do Motion Graph (a verificar) ou amostrar a animação em taxa menor.

### T-06 — Texto/objeto fraturado no Blender → animação esquelética na Unreal
- Vídeo 2: texto fraturado no Blender, simulação, importado como skeletal animation.
- Blender: fratura (Cell Fracture é addon incluso mas desligado; alternativa: Voronoi por Geometry Nodes) + rigid body → bake para armature (um osso por pedaço). Unreal: FBX skeletal. **Risco:** número de ossos/pedaços e licença de addon (habilitar exige autorização). Alternativas: VAT (vertex animation texture) ou Geometry Collection. Médio/alto.

### T-07 — Blend shapes por elemento + movimento cíclico com offset por dedo
- Vídeo 2: cada unha é um blend shape separado; animação de dedos = movimento cíclico com offset em cada dedo; o mesmo ciclo reaproveitado em outra posição; a câmera carrega a batida (soco esquerda→direita).
- Blender: shape keys com driver `sin(2π·(t·f + fase_i))`, fase por dedo; reutilização por parâmetro. Fácil/médio. Unreal: morph targets via FBX + AnimBP/Control Rig ou material.
- **Dependência de asset:** MetaHuman (mãos). Verificar disponibilidade e licença de uso fora da Unreal antes de depender dele; alternativa: mão procedural/rigada nossa.

### T-08 — "Nenhum keyframe": tudo parametrizado
- Princípio já canônico no nosso projeto (tudo é script, nada só no arquivo). Reforça: cena = dados (áudio ou partitura) + regras (drivers/materiais); trocar os dados troca a animação.

## Vídeo 003 (Vizibeat, 2026-12-03): esfera brilhante + anel segmentado
**Fonte:** `reference/Videos Tutoriais/Video_003_Vizibeat/` (18 prints de tela de celular, 1290×2796, vídeo vertical 9:16; cronômetro regressivo 0:11 → 0:05...). **Analisados 6 de 18** (IMG_4518, 4521, 4524, 4528, 4531, 4535); os demais não foram abertos para poupar custo. **Sem transcrição e sem áudio:** a divisão kick/snare vem da **descrição do usuário**, não foi verificada no som. Status: EXPERIMENT.

**O que o usuário descreveu (CANON da observação):** a esfera reage ao **grave** com **shake e escala maior**; sua **luz vermelha ilumina o solo**; em volta há um **anel de vários segmentos** que reage muito ao **snare, abrindo em direção à câmera**, e ao **kick de forma mais fechada e diferenciada**. "Efeito simples, muito bem produzido e sincronizado."

**O que se vê nos quadros**
- **Esfera:** corpo escuro com **aro de borda emissivo** laranja-vermelho fino (rim/fresnel); no quadro 0:05 aparece **cheia de luz** (rosa/salmão) e maior; no 0:08 a luz vermelha **toma a cena inteira**.
- **Luz e cor:** ambiente **verde-azulado frio** (solo de rocha molhada, gotas com brilho especular) contra a luz da esfera **vermelha**: cores complementares. No pico do grave o solo vira todo vermelho (0:08, 0:07), depois volta ao teal (0:05).
- **Anel:** peças **metálicas claras e modulares** (blocos com frestas/encaixes), em anel inclinado em volta da esfera. **Fechado e compacto** em repouso (0:11, 0:05, com trechos vermelhos emissivos entre as peças). **Aberto/disperso** no snare: no 0:08 três blocos enormes em primeiro plano, perspectiva forçada rumo à câmera; no 0:09 e 0:07 peças e **escombros em explosão radial**, com fagulhas laranja.
- **Câmera:** baixa, olhando para a esfera, grande-angular, **motion blur radial/zoom** forte nos picos (0:09, 0:05), raios de luz volumétricos (god rays) saindo da esfera.
- **Solo:** terreno de rocha/escombros com **partículas** e detritos soltos acompanhando as batidas.

### T-09 — Esfera reativa ao grave: escala + shake + luz que ilumina o ambiente
- Escala por envelope do grave (ataque instantâneo, queda curta) + shake de posição/rotação com ruído de amplitude também ligada ao grave; **a mesma energia** pilota a luz vermelha (point/area/spot) que banha o solo e o `Emission` da borda.
- Blender: empty `AUDIO_BANDS` (`bass_s`/`energy`) → drivers em `scale`, `location` (ruído com seed por frame), luz e shader. Unreal: MPC (`AUDIO_Bass`) → material (WPO/emissivo) + luz com parâmetro. **Fácil, alta confiança.**

### T-10 — Anel segmentado com DUAS reações distintas (snare abre, kick fecha)
- Mesmo anel, dois comportamentos: **snare** = abrir os segmentos para fora e em direção à câmera, com atraso/offset por segmento, ease-out e retorno; **kick** = contração curta (raio menor, segmentos mais juntos, pequeno recuo). Cada reação tem `attack`, `release`, `amount`, `direction` e `seed`.
- Exige canais separados `kick` e `snare` (onsets por banda). **Hoje o contrato só tem `bass_s/mid_s/high_s/energy/beat`:** acrescentar `kick` e `snare` (ver `PARAMETROS_ANIMACAO.md`).
- Blender: N segmentos instanciados (poucas peças-base), pivô no centro, deslocamento radial + eixo da câmera por driver. Unreal: HISM/instâncias com WPO por dado customizado ou transformação por curvas pré-calculadas. **Fácil/média.** Já temos base: aros do Space & Time (`RING_Spin_*`, blocos fragmentados).

### T-11 — Luz complementar e inversão de cor por batida
- Ambiente frio (teal) + fonte quente (vermelho); no pico a luz quente domina o ambiente. Parâmetros: `ambient_color`, `hot_color`, `flip_amount`, `flip_decay`. Blender: world/luzes por driver. Unreal: MPC → post-process/luzes. **Fácil.**

### T-12 — Camada de pós: motion blur radial/zoom e god rays nos picos
- Reforça o impacto (0:09, 0:05). Blender: efeito no compositor ou por câmera (dolly + blur), verificar suporte no EEVEE Next/compositor do Blender 5; alternativa: render em passes e blur radial na pós. Unreal: post-process material com blur radial por parâmetro e light shafts. **Média; risco de custo de render.**

### T-13 — Biblioteca de "verbos de reação" (decisão de design, a validar)
O vídeo 3 mostra que poucos verbos bem sincronizados valem mais que muitos efeitos. Proposta para o gerador: cada elemento tem um conjunto de verbos, e cada verbo é ligado a um **gatilho** (kick, snare, hat, grave contínuo, melodia/nota, partitura).

| Verbo | O que faz | Parâmetros |
|---|---|---|
| `scale_punch` | cresce e volta | amount, attack, release |
| `shake` | tremor de posição/rotação | amplitude, freq, seed |
| `open` | segmentos se afastam (axial/radial, rumo à câmera) | distância, eixo, atraso por peça |
| `close` | contração curta | amount, release |
| `fracture` | quebra em pedaços | nº de pedaços, seed, força |
| `disperse` | pedaços voam e retornam ou somem | velocidade, vida, gravidade |
| `light_pulse` | luz/emissivo sobe e cai | gain, cor, ambiente×fonte |
| `time_stutter` | quantiza o tempo | passo (frames) |
| `cam_punch` | câmera dá um soco/dolly | amount, direção |

Combinações (exemplos): esfera `scale_punch+shake+light_pulse` no kick; anel `open` no snare e `close` no kick; blocos `fracture→disperse` em refrões; câmera `cam_punch` no snare; texto/logo `fracture` num drop. Isso une o vídeo 3 com T-04 (partitura escolhe o "look"), T-05 (stutter) e T-06 (fratura): o **gatilho** decide, o **verbo** executa, o **template** só define o elemento.

**Experimento E6 (proposto):** núcleo esférico + anel segmentado (24–32 segmentos) + solo + luz de cor temável, com `kick`/`snare` extraídos de um áudio de teste do Space & Time; saídas 9:16. Critério: abertura no snare e contração no kick visivelmente distintas e em sincronia; render 3 s em meia resolução.
**Resultado E6 (2026-12-03, EXPERIMENT):** mecânica validada no Blender 5.2 com partitura sintética a 128 BPM. Script `scripts/blender/e6_sphere_ring/build_e6.py` (+ `render_e6.py`, `render_video.py`), cena `blender/E6_SphereRing_01.blend`, iterações `renders/iterations/E6_iter01..04` (MP4 de 3 s sem áudio em `E6_iter04.mp4`). Verbos usados: núcleo `scale_punch + shake + light_pulse`; anel `open` (snare, onda por atraso em 6 grupos, rumo à câmera, com giro) e `close` (kick). Glow por compositor (Blender 5.2: o tipo de glare é o socket `Type`, padrão `Streaks`; usar `Bloom`). Lições em `ISSUES_AND_SOLUTIONS.md`. Fonte `audio` (onsets do Space & Time) roda, mas a heurística kick/snare por faixa é fraca (só 2 kicks fortes em 4 s no teste): precisa de separação melhor (stems ou detector próprio) antes de valer.
**Resultado E6 iter05 (2026-12-03, EXPERIMENT):** fonte `sweet` (Sweet Disposition 30–40 s): kick/snare do detector próprio + **riffs de teclado como terceiro gatilho** (verbo lift+grow por classe de altura: nota mod 12 escolhe o grupo de segmentos). MP4 com áudio em `renders/iterations/E6_iter05_sweet.mp4`; sincronia a validar de ouvido. Nó nativo do Blender 5.2 `Sample Sound Frequencies` existe (não testado).
**Princípio (CANON 2026-12-03, usuário):** estes estudos são **ideias de técnica para qualquer mundo/história**, não réplicas. No E6 usar formas neutras (primitivas), paleta por parâmetro (`hot_color`, `ambient_color`) e segmentos trocáveis (placas, cubos, cristais, glifos). A esfera vermelha, o ambiente teal e as placas do vídeo são só o exemplo observado.

## Reação por grupos de luz (referência do usuário, 2026-12-07; EXPERIMENT)
Quadros locais (fora do Git): `reference/luz_por_elemento_2026-12-07/`. Só a TÉCNICA; visual, cores e composição serão nossos.
Observado em 4 quadros (vídeo sem som): a geometria e o enquadramento não mudam; a reação é toda de luz. Grupos independentes por zona de profundidade (painéis laterais, parede do fundo, preenchimento colorido + névoa no meio, filetes no teto, linhas finas na frente, fumaça), piso molhado refletindo; base preto e branco, uma cor de destaque como evento; o apagão é um estado.
Mapeamento PROPOSTO por nós (os gatilhos do original não são conhecidos): kick → painéis laterais; caixa → cor no meio/névoa; hat → filetes; baixo → névoa do fundo; leads → varredura das ripas; drop → tudo + linhas; breakdown → apagão.
