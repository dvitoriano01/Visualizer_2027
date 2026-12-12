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
