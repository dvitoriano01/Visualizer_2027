# PEDIDO (usuário, 2026-12-08, manhã) — 2 animações no cenário 3D real. VALE ATÉ CUMPRIDO
Referências (locais, fora do Git): `reference/cabeca_cubos/` (5 imagens: busto branco de banco de imagens, 4 cubos).
São de terceiros: inspiração de TÉCNICA; a cabeça e os cubos são nossos.

## 1) Cabeça
- Cabeça feminina 3D **branca**, como a da modelo, **reagindo ao áudio**.
- Gira **360°**; câmeras acompanham **lentamente e em cortes**, **sempre focadas na face**.
- **Boca e olhos** se movem, mas **em quadros cortados** (jeito picotado).
- No **drop a cabeça se fragmenta**. Lá dentro: **turbilhão de luzes e cores**, **muitos cortes** em ângulos diferentes,
  **glitch** e outros efeitos de caos, em **contraponto com momentos de calmaria**.

## 2) Cubos
- "Se conseguir mesclar a ideia dos cubos com a cabeça, vamos ver o que sai; senão, outra animação só com cubos",
  misturando **cubo sólido fragmentado**, **cubo de vidro** e **cubo de fio de luz** (light wire).
- "Vamos misturar as ideias e ver o que sai."

## Respostas do usuário (12-08)
- Baixa energia: **boca e olhos FECHADOS**; só abrem no drop e em momentos de energia.
- "Temos um busto romano, mas pode baixar no blender": AUTORIZADO baixar a base humana do Blender (só esse arquivo;
  abrir com --disable-autoexec; guardar fora do Git).

- 12-08: blender.org exige verificação humana (Cloudflare); NÃO contornar. O usuário baixa o zip "Human Base Meshes" e
  põe em `assets/third_party/human_base_meshes/` (fora do Git). Depois: abrir com --disable-autoexec e anexar a cabeça
  feminina.

## Ajuste dos CUBOS (usuário, 12-08 ~11h) — substitui o pedido de mistura
- REPROVADO o T4: "ficou muito confuso".
- Focar em: **um cubo de VIDRO**, **mini cubos satélites girando em torno**, **luz dentro pulsando e reagindo ao som**.
- No drop ele **se fragmenta mas NÃO explode: só se abre e reage**. Ref: imagem do cubo com satélites e grade no chão.
- Implementar em `lab_t4_cubos/build_t4b.py` -> `blender/abrir/22_cubo_vidro.blend` (a cabeça segue esperando o zip).

## CORREÇÃO DO CUBO (usuário, 12-08 ~11h15) — VALE ESTA
- "A sua visão está equivocada": NÃO é caixa de vidro transparente com arestas acesas.
- É um **vidro mais sólido, pedra consistente, opaca**, com **chanfros retos nas pontas**, **formado por vários cubinhos
  de tamanhos diferentes**, como um **artefato alien**. Mantém: satélites girando, luz interna reagindo, drop abre sem explodir.
- Implementado em `lab_t4_cubos/build_t4c.py` -> `blender/abrir/23_artefato.blend` (quadros `t4c_iter03_artefato.png`).
- **Vídeo só depois do ok do usuário nos quadros.**
- 12-08 ~12h: "Mude a fratura do cubo para square" -> o drop abre em **8 blocos quadrados** (3 planos), sem girar nem
  espalhar; nenhum cubinho atravessa o corte. `24_artefato_square.blend`, quadros `t4c_iter04_square.png`.
- 12-08 ~12h: fratura quadrada aceita. **Chanfro SÓ nos cubos da borda externa do cubo grande** (entendido como as 12
  arestas); cubinhos das fraturas, placas e satélites sem chanfro. `25_artefato_borda.blend`, `t4c_iter05_borda.png`.
- 12-08 ~13h: não quer só 8 cubos: **separação aleatória, fragmentos flutuando desgarrados e girando** (o padrão de
  8 pode aparecer na animação). **Chanfro SOMENTE nas arestas externas do cubão** (não em cada cubo).
  Feito: `26_artefato_flutua.blend`, quadros `t4c_iter07_flutua.png` (calma, padrão de 8, fragmentos soltos).
