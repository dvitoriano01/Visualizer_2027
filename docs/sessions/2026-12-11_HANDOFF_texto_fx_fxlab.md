# Handoff — texto FX alinhado ao FX Lab (Arc), frente C, 2026-12-11

Pedido da principal (risco NPR 64): o Arc do `texto_fx.py` usava a formula simples do doc 01 antigo; passa a usar a do FX Lab (perfil `pro`, padrao do dono). So o Arc (regra de max. 3 efeitos). Zentraw_2027 lido, nunca escrito.

## O que mudou
- `scripts/blender/lab_tpl20/texto_fx.py` (v2): `warp_ponto` (funcao pura, escalar ou numpy), `warp_ref_imagem` e a cadeia de nos Math do shader (`cadeia_warp`) seguem a leitura LITERAL de `labs/fx-lab/core/warp.mjs` (`warpFast`):
  orientacao (troca de eixos) -> `nx /= max(0.2, 1-ny*h*0.4)`; `ny /= max(0.2, 1-nx*v*0.4)` (usa o nx ja corrigido) -> `b = bend*0.85; shape = cos(clamp(nx,-1,1)*pi/2); ci = 1+ny*0.3; sy = ny + b*shape*ci; sx = nx` -> troca de volta.
  Perfil `v4`: `shape = 1-cx^2`, `ci = 1`. Le `type/bend/h/v/orientation/profile` do mesmo formato do bloco `warp` da receita `fxlab.text_recipe.v1` (JSON do exemplo ganhou `"profile":"pro"`). h/v limitados a ±1; bend final (base + kick) limitado a ±1,5 (como `bendAt`). So `type:"arc"` (Arch PRO e Shell continuam para depois; outro tipo levanta erro).
- `gerar_fixture_warp.mjs` (Node, importa o `warp.mjs` do FX Lab so para leitura): gera `exemplos_spec/warp_fixture_fxlab.json` (6 casos: bend +0,45/−0,30; h/v; vertical; vertical+h/v; perfil v4; cada um com grade 13x13 em ±1,2 e centros de pixel 32x32; guarda o sha1 do warp.mjs). Com `--imagem` tambem deforma o alfa do texto pela MESMA amostragem do `warpPass` do `cpu-pipeline.mjs`. Regenerar: `node scripts/blender/lab_tpl20/gerar_fixture_warp.mjs`.
- `texto_fx.py modo=fidelidade` virou o teste de referencia (gera `fidelidade_fxlab.json`; copia em `renders/iterations/texto_fx_fidelidade_fxlab.json`). Roda em ~14 s.

## SINAL (ponto que a principal pediu para documentar)
Mapeamento INVERSO (destino -> origem, y para baixo). `sy = ny + b*...` com bend>0: o pixel de destino amostra uma linha mais ABAIXO na origem, logo o centro do texto SOBE (arco convexo ∩, tipo arch). Confirmado medindo o alfa deformado (`sentido_bend_positivo: centro SOBE`). A formula antiga (`sy = ny - bend*(1-nx²)`) tinha o sinal OPOSTO (bend>0 abaixava o centro) e 15% mais curva (sem o 0,85); por isso o video v1 curvava para o outro lado no kick. Nao e "erro de sinal" da v1 e sim formula diferente; o do FX Lab e o que vale. O Arc do FX Lab NAO desloca x (so o Arch faz); `sx = nx` salvo H/V.

## Resultados (tolerancia adotada: erro de ponto ≤ 3e-3 em coordenada normalizada; IoU do alfa ≥ 0,99)
| verificacao | resultado |
|---|---|
| funcao pura Python vs fixture (grade 13x13 e centros 32x32, 6 casos) | erro max 5e-13 (precisao de double) |
| shader (sonda EXR, 32x32) vs fixture, 6 casos | erro max 1,95e-3 (constante em todos os casos = quantizacao half-float do buffer de render, nao erro de formula) |
| alfa do texto, shader vs replica Node do warpPass (512²) | IoU 0,9947–0,9971; MAE ≤ 0,0022; centro de massa ≤ 0,03 px |
| alfa do texto, numpy vs FX Lab | IoU 0,9943–0,9983 (diferenca residual = convencao de pixel: FX Lab usa o canto do pixel, o shader/numpy o centro) |
Casos: bend +0,45; −0,30; +0,30 com h 0,4/v −0,3; +0,35 vertical; +0,40 vertical com h −0,5/v +0,5; +0,45 perfil v4 com h 0,2.

## Re-render do trecho de 5 s (EEVEE rascunho, 9:16, mesmo spec/trecho t0=42,733 s)
- `renders/iterations/texto_fx_midnight_city_9x16.mp4` (local, gitignorado), 150 quadros, 540×960, 2,57 MB, faststart ok. v1 preservado como `..._v1_formula_antiga.mp4`.
- Tempo: 0,603 s/quadro (v1: 0,598), render 90,4 s + encode 9,0 s. A formula nova nao muda o custo.
- A/V: −10,1 ms (corr 0,575; meta ≤ 33 ms) — `texto_fx_midnight_city_verifica.json`.
- Folga: canvas ok (alfa na borda 0). Quadro ok: x ∈ [−0,928; 0,94] (limite ±0,97, inclui chromatic+glitch no pior caso), y ∈ [−0,75; 0,19] (limite ±1,78). Com o Arc nao ha deslocamento em x. A area relativa varia (0,90–1,12) por causa de `ci = 1+ny*0.3` (estica/comprime, nao recorta); o criterio antigo "area mantida > 0,995" foi removido.
- Folha: `texto_fx_midnight_city_antes_depois.png` (v1 em `..._v1_formula_antiga.png`). No kick o texto agora faz arco ∩ (antes ∪).
- Bend: mantidos `bend 0,22 + 0,28·kick` (so a amplitude cai 15% pelo 0,85 e o sentido inverte). Ajustar no JSON se o dono quiser a mesma intensidade visual.

## Ambiguidades / observacoes
- `warp.mjs` normaliza com o canto do pixel (`x/W`), o shader com o centro (`(x+0.5)/W`): ≤ 0,5 px, dentro da tolerancia; nao tratado como erro.
- O texto da receita real do FX Lab (`text.size/x/y/font`) nao e lido aqui: o layout continua nos campos `texto`/`layout` do JSON do experimento. Mapear receita -> layout seria o proximo passo se a principal quiser usar a receita diretamente.
- Nao verificado: paridade com uma capa PNG real do FX Lab; Arch PRO e Shell; 16:9.
