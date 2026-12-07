# HANDOFF 2026-12-07 — frente ANÁLISE DA FOTO (reconhecimento -> plano de luz). EXPERIMENT

Pedido (usuário, 12-07): a luz sobre a foto tem de nascer do reconhecimento da imagem; no C4 as posições eram fixas na tela.

## Feito
- `scripts/blender/lab_c4_luz_zonas/c4_analise.py`: qualquer foto -> `lab/c5/<foto>_plano.json` + `<foto>_mascaras.npz` + `<foto>_diag.png`.
  Só o que já existia (Depth Anything V2 Small do 09, `Cena` e `fuga_auto` do C4, `vanishing_point` do 05, numpy/scipy). Nada instalado.
- Plano: superfícies (piso, paredes, teto, céu, fundo) com área e máscara; ponto de fuga com confiança; fontes de luz
  (`sol`, `lampada`, `janela_ou_porta`, `cor_acesa`, e as descartadas `reflexo`, `area_clara`, `ceu_entre_obstaculos`);
  paleta (destaque, frio, branco); tipo de cena com confiança; canais (kick, caixa, hat, névoa do baixo, linhas do drop, molhado).
- Regras de não inventar: sem luz difusa nem névoa no céu; linhas do drop só com parede e fora de paisagem aberta;
  reflexo só com piso; de dia ao ar livre só o sol conta como fonte aceso.
- `c4_luz.py` usa o plano (`plano=<json>` ou calculado na hora; `mostra_simbolo=0` esconde a peça central). As fontes reais
  da própria foto brilham; superfície detectada só quando falta fonte. `c4_video.py` herda sem mudança de uso (não re-renderizado).

## Rodar
```
BL c4_analise.py -- <foto> [foto ...] [folha=<png>]
BL c4_luz.py -- <pasta> foto=<img> [plano=<json>] [mostra_simbolo=0] [fuga=0.5,0.6]
```

## Provas (renders locais)
- Diagnóstico, 5 fotos: `renders/iterations/c4_iter12_analise_5_fotos.png` (círculos = fontes, losangos = luz de superfície,
  K/C/H = kick/caixa/hat, cruz = ponto de fuga, tracejado = linhas do drop).
- 6 estados, neon e praia: `renders/iterations/c4_iter13_analise_estados_neon_praia.png`.

## Onde erra (não sabe o que é cada objeto)
- Tipo de cena: 19 de 21 coerentes a olho; erra o salão (vira corredor) e a fachada de loja (corredor 0,39). Os limiares foram
  ajustados nessas mesmas 21 fotos: **não há teste independente**.
- Parede/teto são só orientação da superfície: tronco e folha de palmeira viram "parede" e "teto"; mar e areia viram "piso".
- Fontes: porta ou parede com sol direto vira "lampada"/"cor_acesa"; faixa de rocha clara pode entrar; coluna de letreiros
  vizinhos vira uma fonte só; lâmpada apagada ou fraca não é vista; saída de túnel de árvores vira "sol".
- Ponto de fuga em interior tende a ficar baixo (base da parede do fundo, não o horizonte); confiança 0,36 nesses casos.
- Molhado é palpite por brilho no piso; não distingue água, areia ou concreto polido.
- Na praia há pouco o que acender: o hat fica sem luz própria (decisão do plano, não falha de render).

## Próximos passos possíveis (aguardam o usuário)
1. Avaliação visual das duas folhas.
2. Correção manual opcional no JSON (ligar/desligar `usar`, mover fonte) como recurso do produto.
3. Usar o mesmo plano na cena 3D com câmera em movimento (Foto3D, frente do cubo).
4. Reconhecer objetos exigiria modelo de segmentação: só com autorização e dupla confirmação.
