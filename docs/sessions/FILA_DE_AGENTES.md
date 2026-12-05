# FILA DE AGENTES (reabastecer a cada entrega) — criada 2026-12-05
Regras: ler `CLAUDE.md` (inclui seção META E LIMITE do Audio Analyser) e `docs/sessions/2026-12-04_HANDOFF_audio_analyser.md` antes de qualquer coisa. Commit a cada marco (~15 pontos de janela). Um escritor por conjunto de arquivos. Não instalar nada novo nem baixar pesos sem autorização do usuário. Python: `blender -b --factory-startup --python <script>` + `import lab_env`. Disco: F: ~5,9 GB livres.

## A — ANÁLISE MUSICAL (Opus alto, em vez do Fable indisponível; sessão nova; maior complexidade)  [arquivos: scripts/audio/analyser/music.py, notes.py, structure.py + testes]
Meta: baixo (notas/altura), leads/acordes (chroma + tonalidade), estrutura (frases de 4/8/16 compassos, tempo 1, drops/breakdowns) a partir da MIX L/R. Usar Basic Pitch ONNX (já instalado) com filtro de oitava/harmônicos, librosa como referência. Validar contra os stems da Sweet (`assets/audio/sweet_stems_analysis.json`, bass_chroma/leads_chroma) e BPMs conhecidos; saída no contrato `docs/DATA_ENGINE_CONTRATO.md`. Critério: baixo F1 de notas (±50 ms, mir_eval) e chroma-acerto; frases coerentes com 16 compassos na Sweet. Parar ao atingir o "bom o bastante para animar".
## B — DATA ENGINE + BLENDER (Sonnet) [arquivos: scripts/audio/analyser/export.py, scripts/blender/e6_sphere_ring/*]
Exportador JSON v0.2 (eventos + curvas, segundos) a partir de `analyser.pipeline.analyse`; ligar ao `build_e6.py` no lugar do `sweet_disposition_kicksnare.json`; renderizar trecho de 10 s com áudio e comparar iter anterior. Critério: cena E6 reage aos eventos novos; vídeo com áudio em `renders/iterations/`.
## C — ROBUSTEZ DO RITMO (Sonnet) [arquivos: scripts/audio/analyser/tempo.py, grid.py, onsets.py (só aqui) + bench]
(1) comparar nosso beat/onset com librosa nas 21 faixas com BPM conhecido; (2) oitava do BPM (saída com alternativas ×2/÷2); (3) reto × tercina automático; (4) tempo 1 do compasso (junto com A: combinar fase por frase; coordenar via handoff). Critério: tabela de erro de BPM, F1 por classe no bench.
## D — BENCHMARK REAL (Sonnet, depende do usuário)  [arquivos: scripts/audio/eval_*.py, assets/audio/annot/]
Quando o usuário trouxer anotações da escuta dos cliques ou MIDI (GMD/E-GMD): montar gabarito independente, misturas controladas (bateria MIDI + stems), recalcular F1 em música real.
## E — TETO DE MEDIÇÃO (só com autorização de download de pesos)
Demucs como limite superior (nunca produto). Antes: pedir ao usuário nome/origem/tamanho dos pesos e a licença.
