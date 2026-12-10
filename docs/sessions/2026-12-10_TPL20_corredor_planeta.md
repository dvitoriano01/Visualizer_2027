# TPL20 - familias CORREDOR e PLANETA (EXPERIMENT, 2026-12-10)

Modulos: `scripts/blender/lab_tpl20/fam_corredor.py` + `core_corredor.py`; `fam_planeta.py` + `core_planeta.py`.
Rodar: ver `build_tpl.py` (id=corredor_violeta|corredor_circuito|corredor_verde|planeta_rosa|planeta_azul|planeta_ambar).
Nao foram tocados: tpl_core.py, tpl_params.py, build_tpl.py, fam_aneis.py.

## Reaproveitado (nucleo TPL20)
K.mundo, K.metal_escovado, K.painel_escuro, K.piso_molhado, K.led_seq/expr_onda, K.emissivo, K.agua, K.luz (AREA e SUN),
K.neblina, K.camera, K.driver/grupo, K.estado, render_setup (EEVEE + raytracing + bloom + Khronos PBR Neutral).

## Novo
Corredor: baias com pilares + fio vertical de LED; barras de LED por baia/linha acendendo em sequencia (indice = baia*linhas+linha,
largura do pulso em baias); trilhos de piso por baia; fio central correndo CONTRA a onda; faixas do teto (caixa); marcadores do piso (hat);
portal do fundo (heroi, material de degrade + fenda de luz, reativo a heroi) + luz de area que a neblina espalha. Modo circuito:
trilhas ortogonais (so retas e saltos de 90 graus) por parede/piso, nos brilhantes nos cantos (hat), 2 cores (paleta + `paleta2`, padrao ciano),
greeble em relevo. Meshes agrupadas por baia (1 malha por baia/cor) para ficar leve.
Planeta: terreno procedural por malha numpy de passo crescente com a distancia (~110k verts): bacia do lago, serras ridged, picos em
potencia com silhueta serrilhada, detalhe ridged, rochas baixas; rocha estratificada + poeira nas faces planas + microrelevo;
ceu em mundo procedural (gradiente, nebulosa, estrelas Voronoi com brilho por estrela, horizonte reativo); planetas (UV sphere)
com material proprio (veias emissivas / bandas / crateras, rim de atmosfera) + casca de halo (blended) + anel opcional; lago com Displace
(ruido, coordenadas de um Empty que anda com o tempo) + bump reativo; neblina baixa volumetrica com altura e densidade reativas;
sol de contraluz (planeta) + contorno.

## Reacao (contrato de canais)
Corredor: onda = LEDs em sequencia; kick = luz do teto/pulso; caixa = faixas do teto + fio dos pilares na cor alt; hat = marcadores/nos;
baixo = neblina; drop = portal + tudo. Planeta: kick/heroi = veias e halo do planeta principal; caixa = luas e luz de contorno;
hat = cintilacao por estrela; baixo = agua (amplitude do displace + bump) e neblina (altura e densidade); drop = horizonte do ceu.

## Parametros
Dict `CORREDOR` / `PLANETA` no inicio de cada fam_*.py; `PRESETS` por id (verde, azul, ambar); qualquer chave pode ser sobrescrita no dict do catalogo
(ex.: `baias`, `planetas=[...]`, `lago`, `paleta2`). Cores vem de `PALETAS`.

## Provas (renders/iterations, 16:9 pct=50 EEVEE 32 amostras; 9:16 pct=50)
`tpl20_<id>_calma.png`, `tpl20_<id>_drop.png` para os 6 ids; `tpl20_corredor_9x16.png` (corredor_violeta), `tpl20_planeta_9x16.png` (planeta_azul).
Tempo por quadro: corredor ~3 s (montagem ~1 s); planeta ~2,6 s de render (primeiro quadro de cada processo chegou a 13-18 s por compilacao de shaders) + ~3 s de montagem.
Iteracoes: corredor 5, planeta 7 (intermediarias apagadas).

## Limites honestos
- Vistos so os estados calma e drop (todos), mais hat/baixo/caixa em alguns testes do corredor e baixo no planeta_rosa; kick e demais combinacoes por template NAO verificados visualmente.
- Planeta: nao ha fumaca/poeira de particulas (so a neblina volumetrica); estrelas tem aliasing leve; picos tem estrias de estrato visiveis de perto;
  no 9:16 aparece uma lingua de terreno na base do quadro (margem do lago); rosa e azul tem composicao parecida (mudam paleta, planetas e picos).
- Reflexo do planeta na agua depende do ray tracing de espaco de tela do EEVEE (funciona neste enquadramento, pode falhar com outro angulo).
- Planetas sao esferas a 1400 m com camera clip_end=6000; sem trocar o nucleo isso funciona, mas o `render_setup` limita o volume a 90 m; `fam_planeta` sobrescreve `volumetric_end` (500) e tile size 4.
- Corredor circuito: trilhas ficam parcialmente atras dos pilares (intencional); movimento so da onda, nao ha camera animada.
- Animacao (varios quadros) nao testada: os drivers sao os mesmos do nucleo; a ondulacao do lago anda por `frame*ondas_vel` (nao verificado em sequencia).

## O que mudaria no nucleo (sugestao, nao feito)
1. `render_setup`: aceitar volumetric_end/tile por familia (hoje 90 fixo).
2. `K.luz`: `tipo='SUN'` funciona, mas nao documenta `angle`; um parametro `angulo` evitaria acessar `.data`.
3. `K.camera`: parametro `clip_end`.
