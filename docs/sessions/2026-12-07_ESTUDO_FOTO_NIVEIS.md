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
