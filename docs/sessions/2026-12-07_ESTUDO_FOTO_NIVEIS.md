# Estudo 2026-12-07 — fotos do usuário x níveis de técnica (EXPERIMENT)
Pedido (usuário): aplicar TUDO o que já temos nas imagens, medir e comparar com olhar crítico, buscando o máximo de cinemática.

## Matriz
4 fotos (`assets/images`): carro (túnel de luzes), rua (noite), lua (mar, difícil), galpão (interior). Too Sweet 7,9–15,9 s (drop em +5,23 s), 9:16.
| Nível | O que tem |
|---|---|
| N0 | controle: zoom plano 2D, sem profundidade nem reação |
| N1 | foto 3D (profundidade IA) + câmera, luz parada |
| N2 | N1 + luz reagindo (centro + fontes reconhecidas) |
| N3 | N2 + cubo com a capa, partículas, texto |
| N4 | foto dentro do túnel T1 (c3_dentro) |
Medidas: movimento, índice de paralaxe (o que um zoom/pan plano não explica), esticão da malha, correlação luz x áudio e atraso,
impacto do drop, área reativa, estouro, preto, tempo por quadro.

## Como rodar (retomável)
`bash scripts/blender/lab_estudo_foto/estudo_lote.sh` e depois `BL scripts/blender/lab_estudo_foto/estudo_medir.py`.
Quadros em `lab/estudo/` (local). Atenção: parar a tarefa em segundo plano NÃO encerra o laço do .sh; encerrar o bash e o Blender sem janela.

## Resultados

**Medido em 12-07 (modo sem distorção), média de 4 fotos** (carro, rua, lua, galpão; 8 s, Too Sweet). Folhas `est_folha_q040/q160.png`, vídeos `est_<foto>_N0aN4.mp4`, números por foto em `est_medidas.json`.

| Medida | N0 plana | N1 foto 3D | N2 luz+áudio | N3 +cubo | N4 túnel |
|---|---|---|---|---|---|
| Movimento (% da altura/s) | 0,22 | 0,32 | 0,33 | 0,94 | 0,36 |
| Paralaxe (o que zoom/pan não explica) | 0,15 | 0,13 | 0,14 | 0,52 | 0,29 |
| Sincronia com o áudio (r) | 0,07 | 0,19 | 0,88 | 0,89 | 0,43 |
| Atraso (quadros) | – | – | 0 | 0 | 0 |
| Impacto do drop (x luz) | 1,01 | 0,99 | 1,37 | 1,28 | 1,20 |
| Área que reage (%) | 1,7 | 1,5 | 34 | 58 | 21 |
| Estouro (%) | 2,8 | 0,0 | 1,3 | 1,4 | 1,5 |
| Preto (%) | 4,7 | 20,5 | 17,9 | 17,5 | 0,6 |
| Render (s/quadro, 33%) | – | 0,79 | 0,86 | 0,95 | 1,44 |

**Leitura:** (1) o ganho grande está em N2 (luz reagindo): sincronia 0,19 -> 0,88 sem atraso. (2) Sem paralaxe na foto, o volume vem do cubo e das partículas (N3: 0,14 -> 0,52); N3 é o nível recomendado. (3) N1 sozinho quase não supera o Ken Burns: a malha 3D só se paga por receber luz. (4) N4 (túnel) tem um véu que mata os pretos (17% -> 0,6%) e sincroniza pior; o elemento central cobre o assunto. (5) O modo fiel corta demais a foto (sobra + zoom): no drop aparece ~73% da largura; carro e trilhos saem do quadro.

(preencher ao fim do lote)

## Distorção: o que foi tentado (iter09–20, beco)
| Versão | Método | Resultado |
|---|---|---|
| iter09 | relevo da IA + relevo pela textura + bump + especular | "derretido"; rejeitado |
| iter16 | profundidade plana por partes, sem bump/brilho | cerca e barris ondulando; rejeitado |
| iter17 | caixa de planos | ondulação p90 26,6 -> 5,5 px; postes ainda inclinados; rejeitado |
| iter20 | FIEL: a foto não se desloca; zoom + panorâmica | ondulação 0,00 px; aguarda avaliação |
Lição: medir na região que o olho aponta; a medida de 13 retas dava 0,00 px com a imagem visivelmente torta.

## Receita automática (iter21, 14 fotos, `estudo_receitas.sh`)
Reconhecimento -> planos e nível -> PORTA medida (paralaxe só se p90 ≤ 1 px e ≤ 1% das janelas > 3 px) -> senão fiel.
Resultado: 1 paralaxe (praia, p90 0,36), 13 fiel (p90 0,5 a 9,2). Mosaico `c5_iter21_mosaico_14fotos.png`.

## Refinamentos por tipo de imagem (fila)
1. Cubo cobre o assunto (escultura, vitrine): detectar o assunto e mover/encolher o cubo por foto; cubo grande demais no drop (~70% da largura).
2. A luz rosa da capa tinge cenas claras/neutras (estúdio branco): misturar com a paleta da foto.
3. Paisagem aberta: testar paralaxe só do chão com céu travado; água e nuvens com movimento 2D leve.
4. Cavernas/folhagem (muito volume fino): modo fiel + névoa em camadas pela profundidade, sem mexer pixels.
5. Volume sem deformar = recortar objetos em camadas (modelo de segmentação: licença + dupla autorização).

## Correções feitas a partir do estudo (12-07, noite)
- Corte da foto no modo fiel: lente começa em 0,91x e zoom menor (`c5_iter28_z1`, `c5_iter29_z2`).
- Véu do túnel: névoa volumétrica x0,2 sobre a foto (`C3_NEVOA`; `c3_iter30_dentro_nevoa_beco.png` contra `c3_iter24`).
- Falta remedir N3/N4 com essas correções (`estudo_lote.sh` após apagar os blends do estudo, `estudo_medir.py`).
- Aberto: no túnel o elemento central cobre o assunto (carro); aplicar `c5_assunto` ao núcleo.

**Remedição com as correções (mesmas 4 fotos), média:** N3 sincronia 0,89, paralaxe 0,48, área reativa 49%, preto 19%.
N4 preto 0,6% -> 9% (véu reduzido), sincronia 0,44 (segue fraca). Anterior em `est_v1_*`.
