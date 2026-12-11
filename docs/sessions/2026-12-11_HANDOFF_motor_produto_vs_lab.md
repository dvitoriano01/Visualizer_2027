# Handoff 2026-12-11 (5ª rodada) — Contrato atualizado, drop por salto de energia e "produto hoje vs lab" (frente C)

Complementa `2026-12-11_HANDOFF_faixa_nova.md`. Sem push; `tpl_*/core_*/fam_*` e `scripts/audio/analyser/` intactos. Contrato lido de `F:\Projetos_2\Zentraw_2027\contracts` (commit 6c57a6d; só `janela` e `analise` mudaram frente ao schema anterior).

## 1. O que mudou no `rodar_job.py`
- `janela` aceita `"auto_drop"`, `{t0_s,dur_s}` e **`{"auto_drop":true,"dur_s":N}`** (0 < N ≤ 60; `auto_drop` precisa ser `true`; sem `t0_s`). Duração: `dur_s` do spec > `ZENTRAW_AUTO_DROP_DUR_S` (agora só padrão quando `dur_s` não vem) > 15 s (`AUTO_DROP_DUR_S`).
- `analise: null` aceito (= analisar); `{"path": null}` continua valendo.
- **Drop pelo maior salto de energia:** com 2 ou mais seções rotuladas `drop`, vence a de maior razão energia(4 s depois)/energia(4 s antes) da curva `energy` da análise (`salto_energia`, `escolher_drop`, `job_params.DROP_JANELA_S`). Com um só drop: comportamento idêntico ao anterior. Empate ou sem curva: o primeiro. Antes menor que 0,5 s de dados → piso de 5% do pico. O log diz qual foi escolhido e o salto.
- Opcionais por ambiente (fora do contrato): `ZENTRAW_ANALISE_RAPIDA=1`, `ZENTRAW_CACHE_ANALISE=<pasta>`, `ZENTRAW_AUTO_DROP_DUR_S`, `ZENTRAW_TIMEOUT_S`, `ZENTRAW_KEEP_FRAMES=1`.

## 2. Testes (`teste_job.py`): **104 ok, 0 falhas** (eram 70)
Novos: validação de `janela {auto_drop,dur_s}` (8 casos, válidos e inválidos), `analise` null/`path` null; `escolher_drop` (3 candidatos, ordem invertida, um só, nenhum, empate, sem curva), `salto_energia`; `escolher_janela` (dur_s > env > padrão, centragem, `dur_s=60`, janela fixa); subprocessos com áudio curto: `analise` null + modo rápido + cache (miss → grava, hit → "reaproveitada do cache", modo completo não reaproveita o rápido), `{auto_drop,dur_s=2}` no job real (48 quadros a 24 fps), stills sem cache e sem janela, equivalência rápida×completa (kicks e seções).
Não coberto: validação formal contra o JSON Schema (sem biblioteca de schema no Python do Blender; o `validar()` espelha à mão e foi conferido contra o diff do schema).

## 3. O que o motor ENTREGA ao produto hoje
Rodando headless no Blender 5.2 (`blender -b --factory-startup --python rodar_job.py -- spec=<ABS>/spec.json`), por contrato `3dv.render_spec.v0.1` → `result.json` `3dv.render_result.v0.1`, protocolo `ZPROGRESS/ZLOG/ZRESULT/ZERROR`, saídas 0–5 (todas exercitadas em teste):
- **Templates:** 20 do TPL20 + `ico_tunel` (T1/ANIM1). Escolha de paleta/flags por dados do spec.
- **`preview_stills`:** 6 estados + folha + miniaturas JPG; catálogo 9:16 dos 21 rodou 21/21 (385 s no total).
- **`preview_clip`:** MP4 H.264+AAC, yuv420p, faststart, A/V com |erro| ≤ 6 ms em 16 vídeos medidos; 9:16 e 16:9; EEVEE (todos os templates; `ico_tunel` rascunho 0,37 s/quadro) e Cycles (`ico_tunel`).
- **Áudio qualquer:** analisa sozinho (completa ~0,37× o tempo real; rápida ~0,15×), cache de análise, `auto_drop` com `dur_s`.
- Erros: `result.json` completo com código, mensagem e tempos parciais; limpeza de quadros; timeout interno.
- Medido: faixa de 4,5 min, clipe de 8 s EEVEE em 103 s e Cycles em 312 s (540×960).

## 4. O que ainda é SÓ LAB (não entregue ao produto)
1. **`final` = `preview_clip`:** o `kind: final` roda como clipe, sem pós-processo de entrega. O schema limita `dur_s` a 60 s, então **faixa inteira (3–4 min) não é possível por um job**; seriam ~5400 quadros a 30 fps (~1,6 h só de render em Cycles 540×960) e o disco do F: tem ~6 GB livres (PNGs intermediários de 1080×1920 não cabem). Falta definir: render em pedaços + concatenação, ou PNG→vídeo em streaming.
2. **Resolução cheia nunca medida:** tudo foi medido a 50% (540×960). 1080×1920 em Cycles deve custar ~4× por quadro; sem medição.
3. **Só uma máquina, Windows, uma GPU:** sem contêiner/Linux; EEVEE headless em servidor sem GPU não testado; sem fila/concorrência (1 render por vez).
4. **Qualidade/animação:** `planeta_azul` quase estático, `lua_agua` com pouco movimento em 9:16, 12 dos 20 templates nunca renderizaram vídeo pelo motor, `artefato_alien`/`monolitos_fog` pouco legíveis; `ico_tunel` sem a camada de cinema do TPL20.
5. **Análise:** kick do Hey Ya ruim (2011 eventos), `bass_env`/`lead_env2` só com a análise completa; "drop" = rótulo da análise (faixas sem drop real dependem de heurística); sem validação com várias faixas novas além de "Wonderful".
6. **Contrato não suportado:** `midia.capa/foto` ignorados; `marca_dagua` sem verificação visual; `estados` só afeta stills; `fps` livre (24/30 testados); sem `resultado.parcial` por quadro (só `ZPROGRESS`).
7. **Dependências locais:** `lab_env` (pacotes em `lab/site`, fora do Git) → falta `requirements.txt`; áudio sem decodificador próprio fora do librosa/aud; nenhuma checagem de licença das faixas (adiada pelo dono).
8. **Verificação A/V:** correlação luminância×grave (0,4–0,76), não F1 de detecção; atraso medido é do pipeline, não da análise.

## 5. Próximos passos sugeridos
(a) `final` em pedaços + concatenação (ou limite explícito no produto); (b) medir 1080×1920; (c) rodar vídeo dos 12 templates restantes e decidir o catálogo; (d) `requirements.txt` do ambiente de análise.
