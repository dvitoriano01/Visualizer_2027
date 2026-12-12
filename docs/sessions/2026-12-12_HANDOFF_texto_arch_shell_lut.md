# Handoff — Arch/Shell, LUT no Blender e proposta render_spec v0.2 (frente C, 2026-12-12)

Pedido da principal, 3 passos, commit local por passo, sem push, Zentraw_2027 só leitura, template "olho" intocado.

## 1. Arch PRO e Shell Lower/Upper (commit `951f3f3`)
- `texto_fx.py` v3: `warp_ponto`, referência numpy e cadeia de nós do shader cobrem os códigos 1–6 do `warpFast` (arch, arc, arcLower, arcUpper, shellLower, shellUpper; perfis pro/v4; h, v, vertical). Efeito novo `warp` com `trechos` (alterna o tipo por intervalo; o kick liga o bend em todos).
- Fixture `exemplos_spec/warp_fixture_fxlab.json` (gerada por `gerar_fixture_warp.mjs`): **18 casos** (Arc 6, Arch 4, Arc Lower 1, Arc Upper 1, Shell Lower 3, Shell Upper 3; todos os pedidos com H/V e vertical). `modo=fidelidade`: erro de ponto máx **1,95e-3** (quantização half-float do buffer; função pura 5e-10), **pior IoU 0,9933** shader×FX Lab, centro de massa ≤ 0,06 px — dentro da tolerância do Arc (3e-3, IoU ≥ 0,99). `fidelidade_fxlab.json` com `ok: true`.
- Render único de 5 s Arc→Arch→Shell Lower (1,67 s cada): `renders/iterations/texto_fx_warps_9x16.mp4` (local), 0,624 s/quadro, A/V −10,1 ms, folga canvas e quadro ok (reduzi `largura_rel` para 0,68 porque o Arch alarga e o Shell abre em leque: a 0,74 o Arch passava de 1,0 em x). Folha: `texto_fx_warps_antes_depois.png`.

## 2. LUT no Blender (commit `94e616a`) — ver `2026-12-12_LUT_BLENDER.md`
Veredito: **config OCIO por job com view `<view> + <lut>` (LUT depois do tonemap)**: custo ≈ 0, igual em EEVEE e Cycles, erro ≤ 2 níveis contra o `.cube` aplicado em numpy. Look e Convert Colorspace do compositor ficam antes do tonemap (resultado diferente com Khronos); Color Ramp serve para paleta de 3 cores (MAE 0,3); numpy custa 0,29 s (540×960) / 1,21 s (1080×1920) por quadro. Armadilha: `search_path` do OCIO quebra com `C:\`; usar caminhos relativos.

## 3. Proposta render_spec v0.2 — `2026-12-12_PROPOSTA_RENDER_SPEC_V02.md` (sem commit de código no motor; `rodar_job.py` canônico intocado)
`texto` (receita FX Lab + fonte TTF + layout + reação kick/caixa) e `grade` (LUT/paleta). 8 decisões em aberto listadas no doc.

## Pendências / não verificado
- Cycles do texto (2ª cena é sempre EEVEE), 16:9, 1080×1920, banding pós-H.264, escopo `sem_texto`, efeitos do FX Lab não suportados (glow, shadow, bolts, pixelate, duotone, scanlines, grain, liquid, flag, wave, bulge).
- Convenção `amount` do FX Lab → unidades do motor é sugestão a calibrar.
- Usar `grade` no motor exige `OCIO` na partida do Blender (auto-reexecução proposta).
