# Proposta: `3dv.render_spec.v0.2` com `texto` e `grade` (frente C, 2026-12-12)

**Status: PROPOSTA.** Quem transforma em contrato é a sessão principal. Nada foi alterado em `rodar_job.py` nem em `contracts/`. Base: contrato v0.1 (`render_spec.v0.1.schema.json`), receita `fxlab.text_recipe.v1` do FX Lab e as medições de `2026-12-11_HANDOFF_texto_fx_fxlab.md`, `2026-12-12_HANDOFF_texto_arch_shell_lut.md` e `2026-12-12_LUT_BLENDER.md`.

## 1. Princípios
- **Aditivo e retrocompatível:** `schema` passa a aceitar `3dv.render_spec.v0.1` e `.v0.2`. Sem `texto` e sem `grade`, o comportamento é idêntico ao v0.1 (os 104 casos de `teste_job.py` continuam valendo).
- Tudo parametrizado, sem valor solto no código; caminhos absolutos com barras normais (como no v0.1).
- Texto e grade são **opcionais e independentes**; valem para `preview_clip` e `final` (ver §5 sobre `preview_stills`).

## 2. Campo `texto` (objeto ou `null`)
```jsonc
"texto": {
  "receita": { /* bloco inteiro fxlab.text_recipe.v1 OU {"path": "<abs>.json"} */ },
  "fonte":   { "arquivo": "C:/Windows/Fonts/impact.ttf" },        // TTF ABSOLUTO (a receita só tem o nome da fonte)
  "layout":  { "centro_x": 0.0, "centro_y": -0.30, "largura_rel": 0.74, "canvas_larg_rel": 1.0, "espaco_linha": 0.85, "intensidade": 2.2, "cor": [1.0, 0.92, 0.75] },
  "janela_s": { "de": 0.0, "ate": null },                          // quando o texto aparece (padrão: o clipe inteiro)
  "trechos": [ { "de_s": 0.0, "warp": "arc" }, { "de_s": 1.67, "warp": "arch" }, { "de_s": 3.33, "warp": "shellLower" } ],   // opcional: alterna o tipo de warp; bend/h/v/orientation/profile vêm da receita
  "reacao": {
    "warp":      { "sinal": "kick",  "ganho": 0.28 },                                    // bend = receita.warp.bend + ganho * sinal
    "chromatic": { "sinal": "kick",  "ganho": 0.022 },                                   // dist_rel = base + ganho * sinal (fração da largura)
    "glitch":    { "sinal": "caixa", "limiar": 0.35, "bandas": 6, "max_rel": 0.07, "prob_faixa": 0.6, "seed": 7 }
  }
}
```
- **`receita`** é o contrato do FX Lab, sem tradução: o motor lê `text.value` (com `\n`), `warp.{type,bend,h,v,orientation,profile}`, `fx.chromatic.{on,amount}`, `fx.glitch.{on,amount,rate}`. `amount` do FX Lab é adimensional (0–1); o motor converte com `dist_rel = amount × 0,01` (chromatic) e `max_rel = amount × 0,175` (glitch) — **a calibrar com o dono**; os campos de `reacao` (distância/limiar/bandas em unidades do motor) têm prioridade quando existirem.
- **`fonte.arquivo`**: exigência nova. O motor valida existência e extensão `.ttf/.otf`. Direitos da fonte são do usuário/plataforma, não do motor.
- **`layout`**: o FX Lab posiciona por `text.x/y` (0–1 sobre o canvas dele); o vídeo precisa de posição no quadro e da relação canvas/quadro. Proposta: `layout` próprio (valores acima testados); `receita.text.x/y/size` são ignorados no vídeo e registrados no resultado. Alternativa a decidir: mapear `x,y` da receita para `centro_x = 2x-1` e `centro_y = 1-2y` quando `layout` faltar.
- **Efeitos suportados hoje no motor (medidos):** warp `arc, arch, arcLower, arcUpper, shellLower, shellUpper` (ambos perfis `pro`/`v4`, h, v, orientação) — IoU ≥ 0,993 e erro de ponto ≤ 2e-3 contra o FX Lab; `chromatic`; `glitch` por faixas. **Não suportados (erro 2 se `on:true`):** `flag, wave, bulge, liquid, glow, shadow, bolts, pixelate, duotone, scanlines, grain`. A regra de **no máximo 3 efeitos** vale (warp + chromatic + glitch).
- **Reação ao áudio** vem do mesmo `analise` (kick/caixa/hat/baixo); a `receita.anim` (`sine/pulse/audio`) não é usada no vídeo: a reação é a de `reacao`.
- **Folga do bounding box:** o motor deforma o alfa no pior caso de bend (base ± ganho) e confere canvas e quadro (inclui chromatic e glitch máximos). Se não couber: **decisão aberta** — (a) erro 2 `texto_fora_do_quadro` ou (b) reduzir `largura_rel` até caber e informar o valor efetivo no resultado. Recomendo (b), com piso de 50% do pedido.
- Texto longo/várias linhas: `\n`; limite 200 caracteres (igual à receita). Uma camada de texto no v0.2; **`textos: []` (até 3) fica como v0.3**.

## 3. Campo `grade` (objeto ou `null`)
```jsonc
"grade": {
  "lut":     { "arquivo": "F:/.../teal_orange_33.cube", "forca": 1.0 },       // LUT 3D .cube (entrada/saída sRGB codificado), ≤ 65³
  "paleta":  { "paradas": [ {"pos":0.0,"cor":"#080520"}, {"pos":0.5,"cor":"#d92673"}, {"pos":1.0,"cor":"#ffedbf"} ] },   // alternativa ao LUT: mapa de gradiente por luminância, 2–8 paradas
  "escopo":  "tudo"                                                            // "tudo" (padrão) | "sem_texto" (reservado, ver §6)
}
```
- **Exatamente um** entre `lut` e `paleta`. A `paleta` é convertida pelo motor num `.cube` 33³ (luminância codificada → gradiente com interpolação linear) e segue o mesmo caminho do LUT.
- **`forca` (0–1):** o motor mistura o cubo com a identidade ao gerar a config (exato, sem custo no render).
- **Implementação medida (`2026-12-12_LUT_BLENDER.md`):** caminho A — config OCIO por job (cópia da do Blender + view `<view do template> + <lut>`), `scene.view_settings.view_transform` apontando para ela. Custo ≈ 0 s/quadro, igual em EEVEE e Cycles, erro ≤ 2 níveis contra a referência. O LUT entra DEPOIS do tonemap (Khronos PBR Neutral) e também colore o texto (escopo `tudo`).
- **Validação do `.cube`:** `LUT_3D_SIZE` ≤ 65, 3 floats por linha, `DOMAIN` 0–1, tamanho de arquivo ≤ 8 MB; LUT de usuário nunca vai para o Git; hash (sha1) vai ao resultado.
- **Pegadinha de processo:** o `OCIO` é lido na partida do Blender. Duas opções: (1) o worker gera a config antes e inicia o Blender com `OCIO=...`; (2) **recomendada:** o `rodar_job` se auto-reexecuta (gera a config, relança o Blender com `OCIO` e repassa o stdout `ZPROGRESS/ZLOG/ZRESULT`), transparente ao worker, usando a mesma linha de comando.

## 4. Resultado (`3dv.render_result.v0.2`, só campos novos)
```jsonc
"texto": { "aplicado": true, "fonte": "impact.ttf", "efeitos": ["warp:arc>arch>shellLower","chromatic","glitch"], "largura_rel_efetiva": 0.68,
           "folga": { "canvas_ok": true, "quadro_ok": true }, "glitch_quadros_ativos": 12, "recusado": [] },
"grade": { "aplicado": true, "tipo": "lut", "lut_sha1": "...", "forca": 1.0, "view": "Khronos PBR Neutral + teal_orange_33", "escopo": "tudo" }
```
Códigos de saída: validação do `texto`/`grade` (efeito não suportado, `.cube` inválido, fonte inexistente) = **2**; fonte/LUT ilegível no disco = **3**.

## 5. Custos medidos (EEVEE rascunho 9:16 50%, ico_tunel; Cycles do texto não medido)
- cena base 0,37–0,42 s/quadro; **+0,18 s** pela 2ª cena do texto; **+0,009 s** chromatic; **+0,013 s** glitch; **grade ≈ 0 s** (|Δ| ≤ 0,05 s). Clipe de 5 s: ≈ 90 s de render. O 1080×1920 não foi medido.
- `preview_stills`: sugiro aceitar `texto` e `grade`, com o texto no `bend` base (sem reação) ou na reação do estado (`2_kick` liga o kick), o que é barato; decisão do produto.

## 6. Decisões em aberto (precisam do dono/arquiteto)
1. Convenção `amount` (FX Lab) → unidades do motor (§2), ou só `reacao`.
2. Folga: erro × ajuste automático de `largura_rel`.
3. `escopo: "sem_texto"`: exige caminho C (view Standard + Convert Colorspace antes do texto) e perde o tonemap Khronos na parte graduada; só vale se o produto precisar de texto sem grade.
4. Fonte: quem fornece o TTF e a política de direitos; fontes do sistema só em dev.
5. Posição do texto: `layout` próprio × mapear `text.x/y` da receita.
6. Um texto ou vários (`textos[]`) e animação de entrada/saída (hoje só `janela_s`).
7. 16:9, 1080×1920 e Cycles do texto ainda sem medição.
8. Paleta com `forca` e interpolação (linear no codificado, como medido) × outra (OKLab); só a linear foi validada.

## 7. Plano de implementação (para depois da aprovação)
1. Extrair de `texto_fx.py` uma biblioteca (`texto_fx_lib.py`: warp, material, compositor, folga) sem alterar o canônico; `validar()` aceita v0.2.
2. `grade`: gerador de config OCIO por job (cache por sha1 do `.cube`) + auto-reexecução com `OCIO`.
3. `resultado` v0.2 e testes em `teste_job.py` (casos: sem texto/grade igual ao v0.1; texto inválido; LUT inválido; folga).
4. Verificação: fixture do FX Lab (18 casos) como teste de regressão do warp; A/V e custo por quadro no relatório.
