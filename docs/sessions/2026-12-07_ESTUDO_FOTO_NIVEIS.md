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
