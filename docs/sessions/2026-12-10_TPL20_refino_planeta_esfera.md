# TPL20 - refino PLANETA (parcial) e ESFERA (NAO feito) - EXPERIMENT, 2026-12-10

Editados so: `scripts/blender/lab_tpl20/core_planeta.py`, `fam_planeta.py`. Esfera (cristal/olho): NAO tocada (teto de janela atingido: 12 pontos).

## Planeta: antes -> depois
- Terreno: picos gaussianos em potencia (cones de poucos poligonos, estrias de estrato) -> MACICOS = envelope largo x cristas ridged multifractais com
  domain-warp (ruido de gradiente em numpy, vetorizado), erosao termica na grade (talude), rochas em 3 escalas e leitos sedimentares suaves
  (mistura parcial de degraus). Detalhe ADAPTATIVO (oitavas somem onde a malha nao resolve = sem aliasing). Montagem 4 s (era ~3 s; calculo por janela do macico).
- Material da rocha: estratos agora ruido esticado em Z (nao ondas), 2 tons em grande escala, poeira fosca nas faces planas com borda quebrada,
  bump em cristas multi-escala (0,3 m a 4 m), rugosidade variavel. Voronoi de fissuras desligado (parecia lama rachada/paralelepipedo).
- Planeta gigante 'bandas': listras (Wave) -> nuvens turbilhonadas (domain-warp 2 niveis + zona de latitude so como tom suave). Halo mantido.
- Camera agora DENTRO da bacia (`cam_na_agua`, molhe minusculo): a lingua de terreno da base do 9:16 sumiu (prova: `tpl20_planeta_9x16.png`).
- sol_contorno 0.9 -> 2.4 (volume nas faces); poeira da rocha menos ciano.
- rosa: preset `macico_larg=0.95, n_picos_perto=9` (um pilar grande tapava o planeta).

## Continua fraco / nao feito
- Picos ainda lisos de perto (silhueta melhor, textura de rocha ainda "argila" no azul); rosa tem pilar liso a esquerda.
- NAO feitos: particulas de poeira, fumaca baixa adicional (so a neblina existente), planetas 'cratera' com crateras reais, SSS.
- Esfera cristal (joia/IOR/dispersao) e esfera olho (vasos, iris, pupila, estados, plateia): NAO iniciados.
- Animacao: tpl_animar.py planeta_rosa 3 quadros (8,60,116) renderizou sem erro (~1 s/quadro a 40%); mudanca entre quadros NAO inspecionada visualmente.
- Nao verificados: estados kick/caixa/hat/baixo; planeta_azul/ambar em animacao.
