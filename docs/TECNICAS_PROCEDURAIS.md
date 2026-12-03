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
