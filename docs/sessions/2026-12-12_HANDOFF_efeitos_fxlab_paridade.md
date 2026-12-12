# Handoff: paridade FX Lab x Blender e 3 efeitos novos (Liquido, Glow+Sombra, Scanlines) — 2026-12-12

Frente C (motor). Referencia do FX Lab: `labs/fx-lab/docs/04_EFEITOS_E_FORMULAS.md` §1–§5 e `core/cpu-pipeline.mjs` (somente leitura). Tudo aditivo; sem push.

## 0) Validacao do que ja existia (chromatic e glitch)
`scripts/blender/lab_tpl20/gerar_referencia_fx.mjs` roda `renderCPU` em Node sobre o MESMO bitmap do texto (RGBA8 cru) e grava o sha1 do nucleo (`cpu-pipeline.mjs fd3f3c05…`, `warp.mjs 09582849…`, `recipe.mjs b551bd4b…`). `paridade_fx.py` renderiza o mesmo caso no Blender (shader + compositor, view Raw, canvas inteiro 512x512) e compara em RGBA pre-multiplicado, 3 instantes (t = 0,37 / 1,13 / 2,9). Resultado: `renders/iterations/fx_paridade_fxlab_blender.json`.
- As versoes ANTERIORES do chromatic e do glitch eram aproximacoes (chromatic: distancia em fracao da largura, subpixel; glitch: 6 faixas, `RandomState`). **Alinhadas a formula do FX Lab:** chromatic `c = round(amount*30*u)` (inteiro, R de x-c, B de x+c, alfa = max), glitch com 28 faixas (`ceil(b*H/28)` nas bordas), `hash32` bit a bit (5 valores conferidos contra o JS), passo `floor(t*rate)`, `prob = amount*0,6`, `maxShift = amount*120*u`, `round` do JS. `u = canvas_px/1000`.
- Efeito colateral: com amount 0,4 o chromatic agora vale c = 6 px (540 px de canvas) em vez de ~2 px da conversao antiga; o glitch passa a 28 faixas. Visual mais forte, igual ao do FX Lab.
- Convencao de pixel: o FX Lab usa indice de pixel (sem +0,5) no mapeamento do warp. Era a causa de erro medio de 1,8–2,8/255 (max 70) no liquido/arch; com `e['conv']` (meio pixel no destino e na fonte) caiu para ≤0,22/255 (max 2,4).

| Caso (3 t cada) | Erro medio (RGBA, px ativos) | Erro max | IoU alfa |
|---|---|---|---|
| liquido (arc bend 0, amp 0,7) | ≤0,23 | 2,3 | ≥0,9998 |
| liquido + arch | ≤0,23 | 2,4 | ≥0,9999 |
| chromatic (amount 0,5 → c=8) | ≤0,13 | 1,9 | 1,0000 |
| glitch (amount 0,5, 28 faixas) | ≤0,21 | 2,0 | 1,0000 |
| glow+sombra (pulse 0,6) | ≤1,10 | 12,9 | ≥0,9934 |
| scanlines (0,45, periodo 6) | ≤0,53 | 2,2 | 0,9999 |
| combo (glow+glitch+chromatic+scan) | ≤1,06 | 9,8 | ≥0,9957 |
Tolerancia aceita (proposta pelo principal): erro medio ≤3/255 e IoU ≥0,98. Todos passam com folga. O erro do glow (max 12,9) vem de FX Lab usar 3 caixas e o Blender uma gaussiana (`Blur` Gaussian, sigma = Size/3,03 medido em `lab/fx_parity/probe_blur.py`), na borda do halo; o do FX Lab GPU ja difere ate 11/255 da CPU.
Divergencias documentadas: (1) no video a mistura glow/sombra/camadas acontece em luz linear de cena (cores do hex convertidas `^2,2`), no FX Lab em sRGB codificado; na paridade foi usada a view Raw para comparar a matematica pura. (2) FX Lab limita os efeitos ao canvas; no Blender glow/glitch/chromatic nao sao cortados pelo canvas (so o shader do warp e o liquido, que atuam no plano do canvas).

## 1) Efeitos novos
- **Liquido** (`warp.liquid.amp/freq/speed`): no mesmo shader do warp, aditivo a (sx,sy) apos H/V e arcos (`texto_fx_lib.cadeia_warp`, nos `liq_amp`/`liq_fase`), formula do §1. A fase e acumulada por quadro (`2π∫(speed + ganho·kick)dt`), entao a velocidade pode reagir ao kick sem salto de fase.
- **Glow + Sombra** (`glow`, `shadow`, com `pulse`/`speed`): `texto_fx_efeitos.CompFX`, blur do alfa no compositor, camada do §2, mesma ordem (depois do warp, antes de glitch/chromatic/scanlines). Raio e ganho escalam com `pf = 1 + pulse*0,5*sin(2π speed t)`.
- **Scanlines** (`fx.scanlines`): multiplicador por linha (imagem gerada) em RGB e alfa, `m = 1 − amount*(0,5+0,5cos(2πy/period))`, y relativo ao topo do canvas.
- Fora desta rodada: Grao (proxima), Duotone (redundante com a grade; a receita com duotone/grain/pixelate/bolts continua sendo recusada com saida 2).
- **Proposta de campos ADITIVOS em `texto.reacao`** (a sessao principal altera o schema depois; o motor ja aceita): `glow: {sinal: kick|caixa|hat|baixo, ganho: -2..2}` (soma ao `pf`, ex.: ganho 0,9 faz o halo respirar +90% no kick) e `liquid: {sinal, ganho: 0..4}` (soma a `speed`). Opcional: `reacao.glitch.rate` (1..30, hoje 10 fixo) e subir `bandas` de 1..16 para 1..32 (o padrao FX Lab e 28; sem `reacao` o motor usa 28).

## 2) Demonstracao (ico_tunel, 9:16 540x960, EEVEE rascunho, 3 clipes de 1,67 s = 5 s de musica; Cycles nao rodado)
`lab/jobs_teste/demo_fx/<A_liquido|B_glow_sombra|C_scanlines>/*.mp4` (locais, fora do Git). Clipes separados porque o contrato tem UM `texto` por video e os efeitos sao da receita (nao por trecho).
| Clipe | Efeito | s/quadro (EEVEE) |
|---|---|---|
| A | Liquido (amp 0,6, freq 2,5, speed 0,6 + 2,5·kick) | 0,62 |
| B | Glow ciano + sombra, glow reage ao kick (ganho 0,9) | 0,65 |
| C | Scanlines 0,55 periodo 6 | 0,62 |
Referencia: texto+glitch+chromatic ja custava ~0,64 s/quadro; os efeitos novos somam ≈0 a +0,03 s sobre o custo do texto (o custo fixo e a 2a cena + compositor).
Folhas: `renders/iterations/fx_novos_folha_4x3.png` (4 instantes x 3 efeitos) e `renders/iterations/fx_novos_fxlab_x_blender.png` (colunas: FX Lab | Blender | diferenca x8; liquido+arch, glow+sombra, scanlines, combo, t = 1,13 s).

## 3) Regras para o editor (quebras observadas)
- Glow com ganho ≥ 2 e cor saturada (ex.: ciano) cobre a cor do proprio texto e perde a leitura: manter `gain ≤ 1,6` ou texto mais claro que o glow; halo grande + sombra reduz a `largura_rel` pela folga automatica.
- Liquido com `amp` alto desloca a amostragem ate `amp*0,05` do canvas e pode cortar o texto na borda do plano; a folga automatica ja reserva essa margem (`margem_fx`), mas `amp > 0,6` com `freq ≥ 6` deforma as letras ate ficarem ilegiveis: limitar a editor `amp ≤ 0,6` e `freq ≤ 4`.
- Scanlines com periodo pequeno (2–3 px) em quadros 540 px geram moire/banding no H.264; usar periodo ≥ 4 px (`period*u`, u = canvas/1000, entao em 1080 px o dobro).
- Glitch e chromatic aumentados passam do canvas (nao ha corte) e entram na folga de `largura_rel` (por isso `largura_rel_efetiva` pode ficar menor que a pedida).
- A reacao so existe em `ico_tunel` (texto so nesse template).

## 4) Arquivos novos/alterados (scripts/blender/lab_tpl20/)
`texto_fx_efeitos.py` (hash32, `CompFX`, scanlines), `texto_fx_lib.py` (`params_fx`, `cfg_compfx`, `margem_fx`, liquido no shader e na funcao pura, validacao de glow/shadow/liquid/scanlines, `reacao.glow/liquid`), `paridade_fx.py`, `gerar_referencia_fx.mjs`, `demo_fx.py`, `teste_job.py` (casos novos + paridade como regressao), `lab/fx_parity/probe_blur.py`.

## 5) Testes
`teste_job.py`: 175 ok / 1 falha na rodada completa (os 104 antigos + os v0.2 seguem verdes, incluindo "schema errado"). A falha era o caso de subprocesso `v02_texto_invalido`, que usava `glow` como efeito invalido (agora valido); trocado por `bolts` (mesmo caminho de validacao que o caso unitario `texto: efeito nao suportado (bolts)`, verde). Nao re-rodei a suite inteira apos essa troca. Casos novos: validacao de glow/shadow/liquid/scanlines/reacao, hash32 bit a bit, chromatic/glitch no padrao FX Lab, e a PARIDADE FX Lab x Blender como regressao (erro medio ≤3/255, IoU ≥0,98, 7 casos x 3 instantes).
