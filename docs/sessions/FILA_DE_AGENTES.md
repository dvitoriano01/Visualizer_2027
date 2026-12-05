# FILA DE AGENTES (reabastecer a cada entrega) — criada 2026-12-05
Regras: ler `CLAUDE.md` (inclui seção META E LIMITE do Audio Analyser) e `docs/sessions/2026-12-04_HANDOFF_audio_analyser.md` antes de qualquer coisa. Commit a cada marco (~15 pontos de janela). Um escritor por conjunto de arquivos. Não instalar nada novo nem baixar pesos sem autorização do usuário. Python: `blender -b --factory-startup --python <script>` + `import lab_env`. Disco: F: ~5,9 GB livres.

## A — ANÁLISE MUSICAL (Opus alto, em vez do Fable indisponível; sessão nova; maior complexidade)  [arquivos: scripts/audio/analyser/music.py, notes.py, structure.py + testes]
Meta: baixo (notas/altura), leads/acordes (chroma + tonalidade), estrutura (frases de 4/8/16 compassos, tempo 1, drops/breakdowns) a partir da MIX L/R. Usar Basic Pitch ONNX (já instalado) com filtro de oitava/harmônicos, librosa como referência. Validar contra os stems da Sweet (`assets/audio/sweet_stems_analysis.json`, bass_chroma/leads_chroma) e BPMs conhecidos; saída no contrato `docs/DATA_ENGINE_CONTRATO.md`. Critério: baixo F1 de notas (±50 ms, mir_eval) e chroma-acerto; frases coerentes com 16 compassos na Sweet. Parar ao atingir o "bom o bastante para animar".
**Estado 2026-12-05 (Opus, 2º bloco):** ver `2026-12-05_HANDOFF_analise_musical.md` § Continuação. Feito: exportação `music.analyse_v02`/`to_v02` (v0.2), seções com contraste espectral (15/35 → 17/35), diagnóstico da Candy (gabarito no snare). Fila: (A1) Candy CONFIRMADA pelo usuário (tempo 1 0,748 → 0,965); falta a escuta das 3 de hip-hop (refazer com bip só no tempo 1); (A2) só se a escuta mostrar falha em hip-hop: veto de backbeat no tempo 1; (A4) validar `TIMBRE_W` em faixa longa NOVA anotada por escuta; (A5) modos por perfil de acordes (baixa). NÃO refinar baixo (0,844) nem oitava (21/24).
## B — DATA ENGINE + BLENDER (Sonnet) [arquivos: scripts/audio/analyser/export.py, scripts/blender/e6_sphere_ring/*]
Exportador JSON v0.2 (eventos + curvas, segundos): usar `music.analyse_v02(x, sr, params, source)` (frente A, já junta bateria + tempo/tempo 1 + baixo + leads + seções) e acrescentar as curvas de energia/bandas/`*_env`; tamanho: ~2,7 KB/s sem as bandas (avaliar npz para faixas longas); ligar ao `build_e6.py` no lugar do `sweet_disposition_kicksnare.json`; renderizar trecho de 10 s com áudio e comparar iter anterior. Critério: cena E6 reage aos eventos novos; vídeo com áudio em `renders/iterations/`.
## C — ROBUSTEZ DO RITMO (Sonnet) [arquivos: scripts/audio/analyser/tempo.py, grid.py, onsets.py (só aqui) + bench]
(1) comparar nosso beat/onset com librosa nas 21 faixas com BPM conhecido; (2) oitava do BPM (saída com alternativas ×2/÷2); (3) reto × tercina automático; (4) tempo 1 do compasso (junto com A: combinar fase por frase; coordenar via handoff). Critério: tabela de erro de BPM, F1 por classe no bench.
## D — BENCHMARK REAL (Sonnet, depende do usuário)  [arquivos: scripts/audio/eval_*.py, assets/audio/annot/]
Quando o usuário trouxer anotações da escuta dos cliques ou MIDI (GMD/E-GMD): montar gabarito independente, misturas controladas (bateria MIDI + stems), recalcular F1 em música real.
## E — TETO DE MEDIÇÃO (só com autorização de download de pesos)
Demucs como limite superior (nunca produto). Antes: pedir ao usuário nome/origem/tamanho dos pesos e a licença.

## (HISTÓRICO, encerrado) RODANDO 2026-12-05 manhã (modo ACELERADO, plano em `2026-12-05_PLANO_AUTONOMO.md`)
- **B (Sonnet):** `analyser/export.py` + `run_export.py` + `test_export.py`; curvas de bandas, `kick/snare/hat_env`, `bass_env`, `lead_env`; `lab/export/<slug>.full.v02.json` de 8 faixas. Handoff: `2026-12-05_HANDOFF_frente_B_export.md`.
- **S (Opus):** template T1 "Túnel rúnico fraturado" (`scripts/blender/lab_t1_tunel/`), Cycles cinematográfico, 5 canais → 5 verbos, clipes de 10 s com áudio. Handoff: `2026-12-05_HANDOFF_frente_S_T1.md`.
- **A (coordenador Opus):** escuta "inusitado", compasso 3/4×4/4, `vocal_env`, confiança/fallback.
- **Próximos na fila (lançar quando um terminar):** (S2, Opus) template T2 "Terreno de polígonos + monólitos de símbolos" com câmera em travelling e outra família de verbos; (B2, Sonnet) render em lote: mesma cena × 5 músicas (prova da regra de ouro) + tabela de tempo de render; (A2, Sonnet) comparação com librosa/madmom-free nas 21 faixas de BPM conhecido (frente C, só medição).
- **(08:35Z) S2 (Opus) RODANDO:** template T2 "Terreno de monólitos e símbolos" (`scripts/blender/lab_t2_monolitos/`), ≥ 4 músicas diferentes do T1 + 1 áudio do Space & Time + variante de tema; texturas das bibliotecas permitidas com origem registrada; GPU compartilhada com S (checar `Get-Process blender`). Handoff: `2026-12-05_HANDOFF_frente_S2_T2.md`.
- **B2 (Sonnet) RODANDO:** validação dos envelopes vs stems + correção de defasagem em `export.py`.
- Fila depois: (S3, Opus) T3 "Cristais/polígonos em queda + túnel de luz" com outra família de verbos; (B3, Sonnet) reexportar as 8 faixas com `chord_change` + `vocal_env` (passar o estéreo `x_lr`) e o formato que o usuário escolher.

## FILA PARA A PRÓXIMA SESSÃO (atualizada 2026-12-05 ~16:15 UTC; detalhe no handoff `2026-12-05_HANDOFF_autonomo_deteccao.md` § FECHAMENTO)
1. (coordenador) Aplicar as respostas de `2026-12-05_ESCUTAS_PENDENTES.md`.
2. (Sonnet) KICK6: pulso grave sem ataque — só se a escuta5 confirmar bumbo em Mambo 8–23 s.
3. (Sonnet) SNARE2: refazer a caixa com o gabarito escolhido pela escuta4.
4. (Sonnet) LEAD4 Love Missile / VOZ5 Freaky (atributos novos, sempre com estimativa sem contaminação).
5. (Opus) mais gabaritos independentes (bench sintético com acompanhamento real) para reduzir o sobreajuste de 3 faixas.
