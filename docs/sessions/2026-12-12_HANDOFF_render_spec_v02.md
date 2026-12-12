# Handoff: render_spec v0.2 implementado no motor (texto + grade) — 2026-12-12

Frente C (motor). Contrato: `Zentraw_2027/contracts/render_spec.v0.2.schema.json` (+ §10 do README). Tudo aditivo: spec v0.1 segue igual e devolve result v0.1.

## O que mudou (scripts/blender/lab_tpl20/)
| Arquivo | Papel |
|---|---|
| `job_params.py` | `SCHEMA_SPEC_V02`, `SCHEMA_RESULT_V02` |
| `rodar_job.py` | `validar()` aceita v0.1 e v0.2 (v0.2 libera `texto`/`grade`, valida a forma); `preparar_texto_grade()` (arquivos: saida 3; conteudo: saida 2); `aplica_grade()`; `reexec_se_grade()` (auto-reexecucao com `OCIO`); hook `TX.quadro_i()` antes de cada render (clip e stills); result v0.2 com `texto` e `grade` (null quando ausentes) |
| `texto_fx_lib.py` (novo) | biblioteca extraida do experimento (warp, bitmap, materiais, `Comp` com `reusar_grupo`), `normaliza_texto()` (valida receita FX Lab + conversoes amount->dist_rel/max_rel) e `TextoVideo` (folga automatica de `largura_rel`, passo x0,95, piso 50%; erro `texto_fora_do_quadro` se nem o minimo cabe) |
| `texto_fx.py` | experimento, agora importa da lib (fidelidade FX Lab segue ok: erro de ponto 1,95e-3, IoU >= 0,992) |
| `grade_ocio.py` (novo) | validacao de `.cube` (3D, <=65, DOMAIN 0..1, <=8 MB), paleta -> cubo 33^3 (luminancia, interpolacao linear no sRGB codificado), `forca` mistura com identidade, config OCIO por job em `lab/ocio_cache/<sha1[:20]>/` (cache por sha1; luts/filmic/icc do Blender copiados uma vez em `_base/`, search_path RELATIVO por causa do `C:\`), views `<view> + grade` |
| `exemplos_spec/texto_grade_v02.spec.json`, `receita_midnight_city.json` | spec v0.2 do exemplo com caminhos locais |

## Decisoes de implementacao
- Texto so no `ico_tunel` (familia `ico_t1`) nesta onda; outros templates => saida 2 `E_SPEC`. Receita `text.x/y/size` ignorada (registrada em `texto.ignorado`).
- `amount` do FX Lab: chromatic `dist_rel = amount*0,01`, glitch `max_rel = amount*0,175` (amount 0,4 = valores do experimento 0,004 / 0,07).
- Grade: a view do template ganha o sufixo ` + grade` (Khronos => `Khronos PBR Neutral + grade`); LUT depois do view transform (caminho A medido, igual ao numpy). Auto-reexecucao: se `OCIO` nao aponta para a config do job, o motor relanca o mesmo comando com `OCIO` e `ZENTRAW_REEXEC=1`, stdout herdado.
- Dir. de dados do Blender: `bpy.utils.system_resource('DATAFILES')` (resource_path('SYSTEM') apontava para ProgramData e quebrou).
- `teste_job.py`: o caso antigo 'schema errado' usava v0.2 como schema invalido; trocado para v0.9 (v0.2 agora e valido).

## Testes (teste_job.py)
159 ok / 0 falhas esperadas (104 antigos + 55 novos: v0.2 sem texto/grade valido e identico ao v0.1 no quadro, texto invalido, efeito nao suportado, fonte inexistente (3), receita inexistente (3), `.cube` invalido (2) / inexistente (3), lut+paleta juntos (2), folga e `texto_fora_do_quadro`, conversoes amount, grade real com cache por sha1 e quadro diferente do sem grade, fixture do FX Lab (18 casos) como regressao). Na rodada completa a unica falha foi o caso antigo "schema errado" (usava v0.2), corrigido para v0.9 depois; os demais casos passaram.

## Render real de 5 s (ico_tunel, spec `exemplos_spec/texto_grade_v02.spec.json`)
Sweet Disposition t0=42,733 s, 540x960, 30 fps, CYCLES 12 amostras, texto Arc->Arch->ShellLower (1,67 s / 3,33 s) + reacao kick/caixa + LUT teal-orange, `rodar_job.py` com auto-reexecucao.
- Exit 0, 150 quadros, **1,77 s/quadro** (render 265 s, encode 10 s), A/V **-9,8 ms** (meta 33 ms), 12 quadros com glitch, `largura_rel` efetiva = pedida 0,68 (0 passos), folga ok, view `Khronos PBR Neutral + grade`.
- Arquivos em `renders/iterations/render_spec_v02_texto_grade_{9x16.mp4,folha.png,result.json,verifica.json}` (mp4 local, fora do Git).

## Quadros unicos (CYCLES 12 amostras, 1 quadro, com texto + grade; tempo de render do quadro, inclui compilacao de shader do 1o quadro)
| Formato | Motor | Tempo | Folga |
|---|---|---|---|
| 1080x1920 | Cycles | 5,57 s | ok (0,68) |
| 1920x1080 | Cycles | 5,50 s | ok (0,68) |
| 960x540 | Cycles | 2,88 s | ok |
| 1080x1920 | EEVEE | 2,38 s | ok |
Texto em Cycles funciona (compositor e grade iguais). Obs.: `largura_rel` e relativa a LARGURA do quadro; em 16:9 o texto fica grande e o 2o verso sobe no artefato central (cabe, mas o layout deve ser por formato: o Zentraw deve mandar `centro_y`/`largura_rel` proprios para 16:9). `renders/iterations/render_spec_v02_cycles_16x9_1080p.png`.

## Pendencias
- Texto so no ico_tunel (demais templates: saida 2). `janela_s` implementada (esconde o plano), nao medida em video. `escopo: sem_texto` fora do beta (schema aceita so "tudo").
- Nao medido: qualidade pos-H.264 da grade; paleta real em video (so testada por unidade).
