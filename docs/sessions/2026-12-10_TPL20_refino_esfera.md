# TPL20 - refino das esferas (esfera_olho, esfera_cristal) - 2026-12-10 (EXPERIMENT)
Arquivos: `scripts/blender/lab_tpl20/fam_esfera.py`, `core_esfera.py` (nucleo, params e outras familias intocados).
Provas: `renders/iterations/tpl20_esfera_{olho,cristal}_{calma,drop}.png`, `tpl20_esfera_9x16.png` (olho, estado caixa), `tpl20_esfera_olho_estados.png` (6 estados).
Animacao testada com `tpl_animar.py` (REEL_GPR001, t0=20, 4 s, quadros 8/60/116, esfera_olho): casca gira/pulsa, arcos dos modulos mudam, pupila e camera mudam.

## Antes -> depois
- **Mundo de estudio** (`E.mundo_estudio`): o mundo vira softboxes/tiras/janela 2x2 que so aparecem em reflexo e refracao (camera ve o fundo escuro: Is Camera Ray; difuso/volume nao recebem: Is Glossy/Transmission Ray). Resolve "nada para refletir" sem luzes extras visiveis.
- **Olho**: esclera lisa laranja -> esclera branca-rosada com vasos ramificados (ruido distorcido, linhas |x-0.5| em 2 escalas, mais densos na periferia), variacao rosada, sombra do limbo, SSS leve, coat 1.0 com rugosidade variavel; iris com fibras radiais sem emenda (ruido em cos/sen do angulo), criptas, colarete, limbo escuro e iris recuada atras da cornea (malha com polo em -Y); iris/pupila maiores relativas a abertura (abertura 0.98 rad, iris 0.60); pupila 0.26 -> 0.46 no kick/drop; reflexo da janela 2x2 nitido na cornea. Cor ambar so na iris, luz de ambiente, rim e modulos (esclera nao e mais tingida).
- **Estados mais diferentes**: kick = pupila dilata + casca inteira pulsa (escala); caixa = flash em ARCO dos modulos (largura 3,4 modulos, posicao pela fase `onda`; LEDs nao reagem mais ao kick); hat = filetes finos (laterais dos modulos LED) + celulares (limiar 0.30+0.65*hat); baixo = fumaca + luz de base `lz_base` + casca respira; drop = casca abre.
- **Cristal**: 34 cristais de vidro azulados -> 42 cristais prismaticos facetados (5-7 lados, base, corpo irregular, ombro, pavilhao com facetas alternadas, ponta deslocada, normais chapadas, bevel fino) em 3 classes de tamanho, irradiando em esfera (nao so para a camera), IOR por cristal 1.55-2.45 (Object Info Random), tinta pastel por cristal, dispersao falsa (arco-iris por Layer Weight na emissao), brilho interno com limiar por cristal (caixa/drop), crescem no kick/drop; gema facetada no centro (sombreada por faceta); geoda concava atras (culling); `lz_caustica` (SPOT atras da gema) riscando a fumaca; reflexos do estudio (tiras ciano/quente reativas).
- **Plateia**: 3 -> 6 variantes de cabeca/ombro (coque, bone, cabelo longo, capuz, cacheado), tom por pessoa (Random), escala/altura/rotacao/inclinacao variadas, 4% de buracos, 5 angulos de celular, maos erguidas soltas e uma fileira (a cada 7) de maos abertas com dedos; fumaca e feixes mantidos.

## Tempo por quadro (EEVEE, 32 amostras, 960x540): ~1,5 s montagem + 4-5 s render; animacao 40%: 2,6-4,6 s.

## Limites / continua fraco (honesto)
- Cristal: com o fundo ciano brilhante da geoda e a emissao arco-iris, os cristais ainda leem como vidro pastel leitoso, pouco "joia escura com brilho de borda". Falta caustica de verdade (so luz+fumaca) e dispersao real (EEVEE nao tem). Transmissao atraves de varios cristais e so 1 camada.
- Olho: esclera ainda levemente peche/saturada pela luz ambar (calma ok; estados de energia estouram um pouco com bloom); vasos legiveis so a 50%+; cornea so por coat (sem domo de vidro). Estado `caixa` e o mais sutil.
- Plateia continua silhueta de formas primitivas (bracos tipo bastao) e 2,5 mil objetos (~2,4x o anterior).
- Nao verificado: 9:16 do cristal, Cycles, outros audios, estados 2-5 do cristal, vídeo.
## Pedidos ao nucleo (nao feitos)
1. `K.luz`: `volume_factor` e `spec_fator` por luz; 2. `K.mundo` aceitar o mundo de estudio (hoje `E.mundo_estudio` substitui a cena.world); 3. piso de `K.luz` (8% da potencia) configuravel: atrapalha luzes que devem apagar.
