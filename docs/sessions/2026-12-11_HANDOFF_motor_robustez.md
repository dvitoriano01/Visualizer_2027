# Handoff 2026-12-11 (2ª rodada) — Motor: robustez, EEVEE do ico_tunel, miniaturas de catálogo (frente C)

Complementa `2026-12-11_HANDOFF_rodar_job.md`. Nada de `tpl_*`/`core_*`/`fam_*` foi alterado. Sem push.

## 1. Robustez do `rodar_job.py` (commit 1277469)
- `teste_job.py` (roda sob Blender): **70 casos, 0 falhas** — ~52 de `validar()`, 12 por subprocesso (saída 2: formato/JSON quebrado/não-objeto/template ou paleta inexistente/janela além do áudio; 3: áudio ausente/corrompido/análise de schema errado; 4: render simulado; 5: timeout; 1: erro inesperado simulado), `result.json` conferido contra `contracts/README.md` §3 e um teste de encode+faststart+inspeção em CPU.
- Falhas: `result.json` de erro completo (template, motor, fps, tempos parciais) + `ZERROR` + `os._exit(code)`.
- Injeção de falha só para teste: `ZENTRAW_FALHA_SIMULADA=render|inesperado`; `ZENTRAW_TIMEOUT_S` (padrão 4 h → saída 5).
- MP4 abre em player e na web: `mp4_util.faststart` (moov antes de mdat, offsets stco/co64 corrigidos) + `inspeciona` exige `avc1` + `yuv420p` (+ `mp4a`); senão `E_ENCODE` (saída 4). Verificado: H.264 High 100 level 3.1, yuv420p, AAC. Decodificação idêntica antes/depois do faststart (450 quadros, mesmo RMS e sincronia).
- Os 5 MP4s de `renders/iterations/vitrine_*` foram remuxados.

## 2. EEVEE para `ico_tunel` (rascunho) — viável
Implementado em `job_t1.setup_eevee` + `job_params.EEVEE_T1` (raytracing, motion blur, volumétricos 64 amostras/tile 4). `rodar_job.py` não força mais Cycles para este template.
| 540×960, 30 fps, Sweet | s/quadro |
|---|---|
| Cycles 50% / 12 spp (vitrine) | 1,08 |
| EEVEE 24 spp, vol 128/tile 2 | 0,70 |
| EEVEE 8 spp, vol 128/tile 2 | 0,49 |
| **EEVEE 8 spp, vol 64/tile 4 (adotado)** | **0,36** |
Raytracing e motion blur quase não pesam (0,44–0,45 s ligados/desligados); o custo vem dos volumétricos e do compositor.
Job completo `ico_rascunho_sweet_9x16` (15 s, 450 quadros): saída 0, 7,2 MB, faststart ok, render 167 s, encode 27 s, **total 197 s (3,3 min)**, atraso A/V −4,7 ms (corr 0,56). ≈ 2,9× mais rápido que Cycles.
Diferenças vs Cycles (vistas na folha): sombras do piso mais duras/escuras, poeira mais brilhante, piso mais granulado a 8 spp. Serve como **rascunho/preview**; a entrega final continua em Cycles.
Arquivos: `renders/iterations/vitrine_ico_rascunho_eevee_9x16.mp4` (+ `_folha.png`).

## 3. Miniaturas de catálogo (`preview_stills`, 9:16, EEVEE 50%, 16 spp, 6 estados)
`lab_tpl20/rodar_catalogo.sh [formato pct amostras]` (sequencial, GPU única) + `catalogo_folha.py`. **21/21 jobs com saída 0** (20 de `tpl_params` + `ico_tunel`), **385 s no total** (6,4 min).
- Por quadro: mediana 1,71 s; mín 0,77 (ico_tunel); máx 4,61 (esfera_olho). Jobs de 12 a 35 s cada (inclui build e compilação de shader no 1º).
- Folhas: `renders/iterations/catalogo_9x16_kick.png` e `catalogo_9x16_drop.png` (grade 7×3, ordem alfabética por id); tempos: `renders/iterations/catalogo_9x16_tempos.tsv`. Miniaturas individuais (6 estados cada): `lab/jobs_teste/catalogo/9x16/<id>/out/thumb_*.jpg` (local, 163 MB, fora do Git).
- Pela folha do drop, todos enquadram bem em 9:16. Mais fracos: `artefato_alien` (pequeno e escuro), `monolitos_fog` (herói pouco legível). Mais fortes: aneis×3, corredores×3, galeria_agua, tunel_runico, planetas, ico_tunel.
- `ico_tunel` em stills exige análise de áudio (estados por papel via `job_t1.quadros_por_estado`), os outros usam estados fixos.

## 4. Perguntas de contrato em aberto (para a sessão principal)
`analysis: null` em `preview_stills` é aceitável? `auto_drop` com duração fixa de 15 s ok? `frames_dir: null` em vídeos ok? Variável opcional `ZENTRAW_TIMEOUT_S` ok?

## 5. Pendências
Hey Ya A/V não validado (correlação 0,41); `ico_tunel` sem a camada de cinema do TPL20; `marca_dagua` sem verificação visual; `midia.capa/foto` ignorados; EEVEE headless em Linux/contêiner não testado; `lab_env` → `requirements.txt`; a maioria dos 20 templates nunca rodou como vídeo pelo `rodar_job.py` (só stills); dono avalia os vídeos; direitos das faixas adiados para abertura comercial.
