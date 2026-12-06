# C1 — Cenário a partir de imagem do usuário (EXPERIMENT, 2026-12-05)

**Pedido do usuário:** o usuário (ou a plataforma) sobe um cenário e nós o transformamos no fundo do clipe (túnel, etc.). Avaliar a orientação do Gemini (Depth Anything V2 → plano subdividido + Displace) e dizer se dá para fazer tudo proceduralmente.

## Veredito
- **Blender: 100% procedural e headless.** Script `scripts/blender/lab_c1_cenario_img/` (`build_c1.py`, módulos 01–03, `c1_params.py`). Trocar a imagem = mesmo script.
- **Único passo NÃO procedural: o mapa de profundidade** (uma imagem não traz profundidade; precisa de um modelo de profundidade monocular). Não instalamos nada. Opções a decidir (instalação exige autorização expressa + dupla confirmação; licença a confirmar antes de usar no produto):
  - Depth Anything V2 **Small** (licença Apache-2.0, segundo o repositório oficial; Base/Large/Giant são CC-BY-NC = não comercial). Rodaria LOCAL (PyTorch).
  - MiDaS (licença MIT, segundo o repositório oficial), mais antigo e menos nítido.
  - Sem modelo: o usuário envia a própria profundidade, ou um "falso relevo" procedural (gradiente chão→horizonte + luminância), que é fraco.
  - O Space do Hugging Face sugerido pelo Gemini = **enviar a imagem do usuário a terceiros**: proibido sem autorização (SECURITY).
- **Melhoria sobre o Gemini:** em vez de plano + Displace (empurra em linha reta e entorta a perspectiva), cada vértice vai **ao longo do raio da câmera da foto** (des-projeção). De frente fica idêntico à foto; ao mover a câmera, a paralaxe é geometricamente correta. Não precisa de Subdivision nem do segundo Displace.

## Medição (gabarito exato: cena 3D nossa, neutra, com profundidade medida por raycast)
`renders/iterations/c1_iter01_comparacao.png` e `c1_iter02_comparacao.png`. Coluna esquerda = 3D real; direita = reconstrução só a partir da foto + profundidade. Erro médio por pixel (0–1):
| Pose | iter01 (cortar + cartão) | iter02 (esticar fundo) |
|---|---|---|
| origem (com crop 1,12) | 0,004 | 0,005 |
| dolly in 1,5 m | 0,017 | **0,011** |
| truck 0,8 m | 0,039 | **0,023** |
| pedestal 0,5 m | 0,018 | **0,010** |
| órbita 6° | 0,075 | **0,040** |
- iter01: buracos atrás dos objetos mostravam um "fantasma" do objeto (cartão de fundo).
- iter02: a face de borda lê a cor do lado distante, sem fantasma; sobra uma faixa esticada atrás dos objetos.
- O que está escondido na foto não existe (o pilar magenta só aparece no 3D real). É limite físico; o remédio é limitar o movimento.

## Limites medidos (v1)
Dolly e pedestal ficam ótimos. Truck até ~0,5 m (em 0,8 m a borda do quadro aparece embaixo, à direita). Órbita ≤ 3–4°.

## Próximos passos (conversar antes; mudança de conceito)
1. Decidir a fonte de profundidade (DA V2 Small local × MiDaS × profundidade do usuário) e autorizar a instalação (dupla confirmação).
2. Preenchimento melhor das bordas: inpainting procedural (difusão da cor do fundo) ou camadas por faixa de profundidade.
3. Câmera audio-reativa: kick = empurrão de dolly; tempo 1 = troca de pose; frase = movimento lento, dentro dos limites acima. Ligar a `AUDIO_BANDS`/export v0.2.
4. Variante "túnel": a imagem vira o interior de um cilindro (espelhada/tileável). Não precisa de profundidade e é 100% procedural.
5. Teste com foto real (do usuário ou nossa) assim que houver profundidade.

## Iter03–05 (fotos de teste do usuário, `assets/images/`, 15 imagens Pexels; LOCAIS, fora do Git)
- iter03: folha de contato. Quase todas são de **ponto de fuga único** (becos, corredores, cavernas, estradas); várias em retrato (o clipe 16:9 exige recorte).
- **Profundidade procedural "túnel", SEM IA** (`04_profundidade_tunel.py`): a imagem vira uma caixa-túnel vista de dentro, z = k / max(|dx|/a, |dy|/b) a partir do ponto de fuga. Parâmetros: ponto de fuga e proporção do túnel.
- iter04 (caverna, `mehmet-dusun`, ponto de fuga 0,45/0,50): a aproximação convence ("entra" no túnel). Deslocar para o lado estica a borda direita.
- iter05: vídeo de 6 s (`render_c1_video.py`: aproximação de 2,5 m + balanço lateral de 0,25 m), `renders/iterations/c1_iter05_caverna_dolly.mp4` (local). Render em ~1 min (emissão, 8 amostras, GPU).
- Uso: `build_c1.py -- imagem <foto> tunel <iter> [vp_x vp_y]`, depois `render_c1_video.py -- <saida.mp4> [s]` sobre `blender/lab_c1_imagem.blend`.
- Próximo: ponto de fuga automático (linhas), câmera dirigida pelo áudio (kick = empurrão, tempo 1 = troca de pose), recorte 16:9 de fotos em retrato. Para fotos que não são túnel (praça, paisagem), continua valendo a decisão da fonte de profundidade por IA.

## C2 — foto como BG do template T1/ANIM1 (pedido do usuário, ~23:00Z)
- `c2_bg_template.py` abre `blender/lab_t1_anim1_*.blend`, esconde T1_Tunel/T1_Terreno e põe o cenário C1 atrás, alinhado à câmera do T1 no quadro do meio. near = 1,6 × distância ao núcleo; far = 14 ×; emissão do BG 0,7. Elementos, animação, luzes e áudio intactos.
- iter01 (Sweet + caverna, modo túnel, quadros 30/150/270), imagem LOCAL (contém a foto): a caverna lê bem atrás do núcleo, das fraturas e das runas. A poeira e a gradação roxa do T1 tingem a foto (ajustar a gradação por tema).
- Modo `horizonte` (planos abertos) já está no script; ainda não foi testado.
- iter02 (Hey Ya + plano aberto `darren-lawrence`, modo horizonte 0,42): fica fraco, a poeira volumétrica e a gradação roxa do T1 lavam a foto.
- iter03 (igual, sem `T1_Poeira`, emissão 1,0; variáveis `C2_HIDE_OBJ`/`C2_GAIN`): palmeira, casa e mar leem bem. O roxo restante vem da pós do T1. **Próximo:** gradação/poeira por foto (tirar a cor média da foto para tingir o mundo e as luzes de rebatimento), vídeo do trecho inteiro, mais fotos abertas.

## C2 v2 — EXTRUSOR PROCEDURAL para qualquer imagem (pós-reset, diretriz "animação DENTRO da imagem")
`05_extrusor.py` (sem IA, numpy + scipy do laboratório):
1. **Ponto de fuga automático:** votação das retas pelo gradiente, ignorando as quase verticais/horizontais. Confiança < 0,07 (rocha, folhas) → centro.
2. **Céu:** liso e claro, azul (valor > 0,45, para não pegar fachada azul-marinho) ou da cor da faixa de cima (nuvens/pôr do sol, lisura frouxa), ligado ao topo e acima do horizonte → FAR. Cena aberta (céu > 12%) → sem teto, paredes longe, horizonte = base do céu.
3. **Caixa:** z = min(chão, teto, paredes) a partir do ponto de fuga.
4. **Objetos em pé:** superpixels (k-means cor+posição); segmento sobre o chão e alto (ou passando do horizonte) → cartão na profundidade de contato.
5. **Micro-relevo** pela luminância.
6. **CAMADAS** (`layers`): a frente é cortada só em saltos grandes (`EDGE_CUT` 1,5). O fundo usa a profundidade "afastada" (máximo local) e a foto SEM os objetos (inpainting por convolução normalizada). Sem fantasma e com menos borrão.
- Erros corrigidos no caminho: o fechamento binário apagava a borda de cima (o céu nunca tocava o topo); a fachada azul virava céu; nuvens texturizadas não entravam.
- iter05–09 (`c2_iterNN_extrusor.png`, LOCAIS, contêm as fotos). A vista de origem fica idêntica. Com a câmera entrando ~0,4 × near, o resultado é limpo; com movimentos grandes (0,9 de 1,3–2,6) sobram esticões em rochas e palmeiras. Limite prático da câmera: ~0,4 × near de deslocamento e ±4° de órbita.
- Próximo: elementos do T1 DENTRO do volume (entre as camadas, com oclusão), luz do núcleo sobre o relevo, névoa por profundidade.

## C2 v2 — ELEMENTOS DENTRO DA FOTO (`06_camadas.py` + `c2_dentro.py`)
- Abre `lab_t1_anim1_*.blend`, esconde túnel/terreno/poeira e monta a foto EM CAMADAS na câmera do T1. Escala: o núcleo fica a `C2_ALVO` (2,5) × near dentro do volume da foto, então as camadas da frente passam diante dele.
- Material da foto = emissão (0,65) + difuso (0,8): a luz do núcleo ilumina o relevo e os fragmentos projetam sombra na foto. O mundo fica em 0 (a luz ambiente vem da foto).
- Lente × 0,75 (enquadramento mais aberto). A foto cobre um campo 1/0,82 mais largo que o quadro (`C2_OVER`).
- **A foto acompanha 75% do movimento da câmera** (`C2_FOLLOW`, câmera interpolada: lerp da posição, slerp da rotação). A câmera do T1 anda ~8 m (de 23,7 a 15,9 m do núcleo); com a foto parada, o chão esticava (iter10).
- iter10–12 (LOCAIS): **Hey Ya + sala abandonada** convence (octógono no corredor, luz nas paredes e no chão). **Sweet + praia**: octógono na areia, sombras na água; no fim (q270) a água ainda estica e sobra uma faixa escura fina na borda do q150.
- iter13: vídeo da sala com áudio (`c2_iter13_dentro_heyya_sala.mp4`, local).
- Próximo: gradação de cor por foto (hoje vale a pós roxa do T1); névoa por profundidade; reduzir o esticão do chão perto da câmera (limitar o near da foto à frente da câmera interpolada); mais fotos.
- iter13: vídeo de 10 s com áudio (render ~10 min, 50%, 16 amostras), enviado ao celular.
- **Lilás explicado e resolvido (iter14):** vinha do contraluz azul do T1 (área, 4054 W) somado às luzes laranja/magenta do núcleo sobre a parte difusa da foto. Agora o light linking exclui a foto do `T1_Contraluz` (`C2_EXCL`, padrão) e só o núcleo ilumina o relevo. As cores da foto voltam e a luz laranja do núcleo bate nas paredes.
- iter15: 4 fotos a mais (cavernas francesco/mehmet, beco neon, rochas yana), quadro 120 do Sweet. Todas leem "dentro", mas o octógono intacto ocupa ~1/3 do quadro (a reclamação do usuário).
- iter16–17: **a lente do T1 é ANIMADA** (1 curva). O multiplicador simples era sobrescrito, então agora as chaves são escaladas (helper `_fcurves`, compatível com as ações em camadas do Blender 5). **Lente × 0,55 (novo padrão):** o octógono encolhe e a foto vira protagonista.
- Próximos: névoa por profundidade; reduzir o esticão do chão perto da câmera; vídeo com a lente nova; depois, a reação ao áudio própria da foto (relevo pulsando com o kick, câmera).

## C3 — C1 REFEITO EM GEOMETRY NODES NATIVO (`07_foto3d_gn.py` + `build_c3_gn.py`) — EXPERIMENT, aguardando portão
- Node group **"Foto3D"** (nativo, ao vivo no Blender, sem malha pré-calculada). Grade → cada ponto vai pelo RAIO da câmera da foto, na profundidade do mapa: `z = 1/(d·(1/perto − 1/longe) + 1/longe)`, com branco = perto. É a mesma conta do C1.
- Entradas editáveis no Blender: Foto, Profundidade, Perto, Longe, Lente, Sensor, Aspecto, Resolução, Corte de bordas (100 = desligado) e **Sobra**. A Sobra (1,5, padrão) faz a grade passar da borda da foto, com a textura em MIRROR: a câmera anda sem ver o vazio. Ela substitui o cartão de fundo do C1.
- Blender 5.2: os valores do modificador não aceitam id-props, então cada foto ganha uma cópia do grupo com os padrões ajustados.
- Comparação **C1 × GN** (diferença média por pose):

| Iter | origem | dolly | truck | pedestal | órbita | Observação |
|---|---|---|---|---|---|---|
| 01 | 0,0001 | 0,0011 | 0,0244 | 0,0225 | 0,0004 | sem a sobra, faixa cinza no truck e no pedestal |
| 02 | | | 0,0155 | 0,0098 | | Sobra 1,2 com EXTEND: ainda falta um pouco e a borda sai riscada |
| **03** | 0,0002 | 0,0012 | 0,0103 | 0,0065 | 0,0002 | **Sobra 1,5 com MIRROR: sem vazio** |

- Resultado: o GN reproduz o C1 (origem, dolly e órbita praticamente idênticos). No truck e no pedestal o GN cobre a borda que o C1 preenchia com o cartão.
- Arquivo para abrir: `blender/lab_c3_foto3d_caverna.blend` (local).
- Próximo, depois da aprovação: a ilusão de ótica do objetivo, em passos. (1) Mais fotos de `assets/images/`. (2) Iluminação sobre o relevo (difuso + luz do elemento). (3) Efeitos de câmera (DOF, névoa por profundidade, lente). (4) Só então os elementos do T1 e o áudio.

### C3 — referência zForm (prints do usuário, 2026-12-06): o que é e o que aproveitamos
- **A pilha do zForm:**
  - mapa de profundidade feito por IA (`98_depth.jpg`, silhuetas nítidas);
  - plano com Subdivision Simple (8 níveis);
  - Displace (UV, direção Normal, força 4, meio 0,5);
  - Smooth (fator 2, 5 repetições);
  - Solidify (0,01 m, preenchendo a borda);
  - transparência/Boolean que **recorta o fundo distante**. A abertura da caverna fica vazia e outra coisa entra atrás.
- **Já temos no Foto3D (nativo):**
  - o deslocamento, só que pelo RAIO da câmera (perspectiva correta), enquanto o Displace pela Normal é paralelo e deforma quando a câmera anda;
  - **Suavizar** (Blur Attribute, N passadas = o Smooth);
  - **Recorte do fundo** (limiar de disparidade = a máscara).
  - O Solidify não faz falta na câmera da foto, porque só vira problema com órbita grande.
- **iter04** (`c3_iter04_gn_x_c1.png`, Suavizar 3, Recorte 0,05, aros emissivos de placeholder atrás):
  - o PORTAL funciona: o nosso 3D aparece pelo buraco, com paralaxe certa nas 5 poses;
  - mas o buraco sai no LUGAR ERRADO (meio da parede), porque a profundidade túnel é um palpite pelo ponto de fuga e não acerta o fim real da caverna.
- **Conclusão:** os modificadores são a parte fácil. A qualidade do zForm vem do MAPA DE PROFUNDIDADE (IA), e a fonte de profundidade é a decisão em aberto do usuário. Instalar modelo, pesos ou PyTorch exige autorização expressa e dupla confirmação.

### C3 iter05 — profundidade POR PISTAS (sem IA) + RELEVO passa-alta + luz de um elemento nosso, nas 21 fotos
- O que entrou:
  - `08_profundidade_pistas.py` soma quatro pistas: caixa/túnel pelo ponto de fuga automático (do 05), neblina (dark channel), nitidez e céu = infinito. O resultado passa por um **filtro guiado** pela luminância, para as bordas da profundidade seguirem as da foto.
  - Relevo = passa-alta da luminância.
  - Foto3D: entradas novas **Detalhe** e **Relevo** (deslocamento fino de 2% de z). O material agora é emissão 0,55 + difuso 0,8, com **Bump** de 0,6 pelo relevo.
  - Teste: esfera emissiva com luz pontual laranja (900 W, a 13 m), placeholder do nosso núcleo.
- Imagens (locais): `c3_iter05_pistas_p1..p3.png`. Cada linha mostra foto | profundidade | relevo | dolly | truck.
- **Funciona bem (manter):** RELEVO + BUMP + LUZ. Em todas as fotos a luz do elemento "pega" na textura real (rocha, parede, árvores, asfalto) e dá a sensação de que o elemento está DENTRO da foto. É a parte forte e vale para qualquer foto.
- **Estrutura razoável:** corredores, túneis, becos e ruas com ponto de fuga central (cavernas mehmet/francesco, becos, corredor da porta, túnel de árvores, ruas de NY). O fundo cai no lugar certo e a paralaxe convence.
- **Estrutura falha:**
  1. A neblina lê **luz forte ou branco como "longe"** (neon, janelas, espuma do mar, areia) e gera buracos e deformações.
  2. O céu não é detectado no pôr do sol ou no céu claro (palmeiras, Chrysler parcial).
  3. A confiança do ponto de fuga sai baixa na maioria (só 7 de 21 passam de 0,07), então o centro vira o padrão.
  4. Sem o corte de bordas, o truck "derrete" nos saltos (prédios, letreiros).
- **Conclusão:** as pistas sem IA atendem o tipo "túnel/corredor", que é o do nosso produto (túnel). Para "qualquer foto" no nível do zForm, a estrutura precisa da IA local (decisão do usuário). Ajustes baratos possíveis: tirar das pistas de neblina as altas luzes saturadas, chão mais forte, corte de bordas ~1,3 com preenchimento.

### C3 iter06 — profundidade por IA LOCAL (Depth Anything V2 Small) × pistas, 21 fotos
- **Autorização:** usuário, 2026-12-06 ~01:45Z, com dupla confirmação ("Confirmo").
  - Licença Apache-2.0, conferida no Hugging Face e no README oficial. Base/Large são CC-BY-NC e NÃO devem ser usados.
  - Código: `git clone` oficial em `lab/models/Depth-Anything-V2`. Pesos `lab/models/depth_anything_v2_vits.pth`, 99 MB, sha256 715fade1…, igual ao publicado.
  - Tudo fora do Git e 100% local. Roda na CPU com o PyTorch 2.15+cpu que já estava no `lab/site`: ~5 s por foto, sem nada instalado.
  - O código foi revisado: sem rede nem subprocess. O cv2 e o torchvision do pré-processamento do repositório entram como stubs, e o pré-processamento é nosso.
- Script `09_profundidade_ia.py`. No teste, `C3_FONTE=ia build_c3_pistas.py`. Cada linha mostra foto | prof pistas | prof IA | truck pistas | truck IA.
- **Resultado:** a IA vence com folga em quase todas as fotos.
  - Silhuetas certas: palmeiras, árvores, pessoas, postes, letreiros, estalactites.
  - Céu no infinito sem detector.
  - Paredes e chão contínuos.
  - O truck quase não "derrete" mais (becos, Tóquio, NY, praia, corredor).
- **Pendências:**
  1. Interiores e cenas sem céu ficam "longe demais". A normalização por percentil comprime a faixa: corredor da porta, quarto escuro, praia com pedras. A IA dá profundidade inversa relativa (escala e deslocamento desconhecidos), então falta o mapeamento por foto para PERTO/LONGE.
  2. Ainda sobra esticão nos saltos grandes, como a parede da caverna mehmet. Precisa de corte de bordas + fundo preenchido.
  3. Recolocar a luz do elemento DENTRO do volume certo de cada foto.

### C3 iter07 — IA + três ajustes (aprovados pelo usuário: "Aprovo a IA")
- **Perto/longe por foto:** a saída da IA vira profundidade inversa pura (`modo='razao'`). O PERTO é calibrado para a mediana do centro da foto ficar a 12 m (`alvo_centro`), com mínimo de 2 m (`perto_min`). Com 0,8 m, o chão colava na lente e o truck/dolly abriam vazio, como no teste iter93.
- **Corte de bordas 1,15 + CAMADA DE FUNDO:** o fundo usa a disparidade mínima da vizinhança (21 px), suavizada e 3% atrás. A COR do fundo é reconstruída por inpainting na faixa dos objetos da frente (`09.fundo_cor`, que usa o inpaint do 05).
- **Elemento no volume:** fica a 55% da distância mediana do centro, no eixo, um pouco abaixo. A potência cresce com a distância².
- **Imagens** (locais): `c3_iter07_ia2_p1..p3.png`. Cada linha mostra foto | prof IA | truck do iter06 | truck novo | dolly novo.
- **Funciona:**
  - O elemento agora fica DENTRO da cena e ilumina o chão e as paredes: estrada, becos, corredores, NY com STOP e sombras, praia.
  - Os interiores ganharam paralaxe: a sala da porta e o corredor.
  - O dolly convence na maioria das fotos.
- **Falta:**
  1. Estruturas finas (árvores secas, fios) viram "confete": o corte de bordas deixa buracos, e aparece o céu do fundo.
  2. Tóquio neon: pedaços do chão viram placas soltas na frente.
  3. Caverna mehmet: ainda há esticão à esquerda e borda serrilhada no dolly.
  4. O elemento é só um placeholder (esfera branca).
- Próximo, sugerido: corte adaptativo (desligar em regiões de estrutura fina/alta frequência) e borda suave. Depois, os elementos do T1 e o áudio dentro da foto.

### C3 iter08–09 — A (bordas) + B (T1 DENTRO da Foto3D com IA)
- **iter08 (21 fotos):** corte suave por transparência (atributo `estica`, (1,06; 1,2)) e estruturas finas suaves (`09.afina`). O "confete" das árvores sumiu; sobra um esticão leve nos troncos e na borda esquerda da caverna mehmet (RECORRENTE). A máscara por imagem (`C3_MASC=1`, iter95) piorou e ficou só como opção.
- **iter09 (`c3_dentro.py`):**
  - Monta o T1 com a Foto3D: frente + fundo reconstruído, a foto segue 75% da câmera, lente ×0,55.
  - Escala: a mediana do centro da foto fica a 1,8 × a distância até o núcleo.
  - Só o núcleo ilumina a foto (light linking sem o T1_Contraluz).
  - **Hey Ya + estrada (ha-sanh):** o octógono flutua sobre o asfalto real entre as árvores, com a luz quente no chão.
  - **Sweet + corredor de palha (jdgromov):** os fragmentos fazem SOMBRA no chão da foto, e o núcleo ilumina as paredes. É a primeira vez que a ilusão "dentro da foto" fecha de verdade.
  - Blends (cópias): `blender/lab_c3_dentro_heyya_estrada.blend`, `blender/lab_c3_dentro_sweet_beco.blend`. Os originais `lab_t1_anim1_*` ficaram intactos.

## C3 iter10–17 (2026-12-06, madrugada) — T1 dentro da foto: correções pelo feedback do usuário
- **iter10** (vídeo corredor/Sweet): "muito distorcido". Medido: lente ×0,55 = 22 mm repouso / 16 mm drop.
- **iter11:** lente ×0,8 (32/23 mm); a câmera da foto gira para o ponto mais FUNDO da foto cair no eixo do núcleo.
- **iter12:** portal octogonal "pesava a cena" → **anel de energia** (`10_anel_energia.py`: aro fino + aro externo, mesmo sinal dos fragmentos lido das chaves assadas). Foto segue 90% (75% borrava a parede perto; 100% = sem paralaxe). Montagem de quadros em grade 3×2 (decisão por quadros, vídeo só para validar — memória `quadros-em-vez-de-video`).
- **iter13:** anel na profundidade do núcleo (no plano do portal descentrava por paralaxe). Bateria em 6 fotos (corredor, caverna, estrada, rochas, praia, neon).
- **iter14:** clarão do drop contido (joelho nas chaves de `T1_Nucleo_Luz`/heat: acima de 2×/3× o repouso só 25% passa); anel abre 0,45; **portal de rochas a 70%** (`C3_PORTAL=rochas`), alternado com o anel de energia.
- **iter15/16:** centralização só na zona central (giro ≤ 8°; nas rochas o céu no canto girava 17°), sobra da foto pela lente MAIS ABERTA do clipe (×0,85), anel com tamanho aparente constante nos planos fechados. Vídeos `c3_iter15_{estrada_heyya,corredor_sweet,caverna_mambo}.mp4`. ANIM1 gerado para Mambo e Candy.
- **Feedback dos vídeos iter15:** "só a Mambo mostrou interação ambiente + elementos + música + câmera; o resto parece tela de fundo". Medido: Mambo (T1 antigo) = dolly reto, giro 1,4°; ANIM1 = lateral 2 m, vertical 2,4 m, giro 8°, e a foto seguia 90% de tudo.
- **iter17:** o AVANÇO da câmera segue só 30% (a câmera entra na foto); lateral/vertical/giro 90%; o anel de energia ganha luz pontual pulsando. Vídeo `c3_iter17_corredor_sweet.mp4` aguarda o usuário (roteiro `ESCUTAS_SEGUNDA.md` § C2).
- Padrões atuais de `c3_dentro.py`: lente ×0,8, fol 0,9, fol_frente 0,3, over 0,85 sobre a lente mínima, centro na zona central ≤ 8°, clarão com joelho, `C3_PORTAL` = anel (padrão) | rochas (×0,7).
