# HANDOFF 2026-12-04 (noite) — Audio Analyser (EXPERIMENT)
Modo: Normal, sem subagentes. Uso ao fim do bloco: ver mensagem final. Complementa o handoff E6 de 2026-12-03 (E6 não foi tocado hoje).

## Estado (com evidência)
- **BPM/batida:** estimador por comb (`tempo_test.py`) 5/5 exatos nas referências e 15/16 dentro de ~0,5 BPM do MixMeister; beat tracking por DP (`beat_track.py`) ~0,1 BPM em 11 faixas. Divergência: Psycho Killer (nós 128,8 × MixMeister 123,7), precisa de ouvido.
- **Detector de bateria novo** (`scripts/audio/analyser/`: `dsp.py`, `onsets.py`): superflux por banda (kick 35–120 Hz, snare 1,5–5,5 kHz, hat 8–16 kHz), limiar adaptativo (mediana+k·MAD) com piso global, competição entre classes (`r`). Parâmetros em `assets/audio/bench/tuned2.json` (ajustados SÓ no treino).
- **Benchmark sintético com gabarito exato** (`synth_bench.py`, 6 padrões × 4 níveis de acompanhamento = 24 arquivos, semente fixa; wavs locais, JSON no Git). Treino: four_floor, breakbeat, synco. Teste: house16, trap, dnb. F1 (tol ±50 ms): treino kick 0,945 / snare 0,772 / hat 0,881; **teste kick 0,879 / snare 0,741 / hat 0,981**. Erro de tempo mediano: kick −10, snare +1, hat +2,5 ms. Processa a ~0,035× a duração.
- **Sweet real** (mix × stems; gabarito AINDA circular): antigo F1 kick 0,55 / snare 0,32 / hat 0,00 → novo 0,58 / 0,36 / 0,21 (hat: recall 0,75, precisão 0,12). Erro de tempo −23 ms → +7–10 ms.
- **Avaliador** `eval_onsets.py` (pareamento 1-1, F1, fp/min, erro, confusão) + `midi_reader.py` + `test_eval.py` (passa).

## Descoberta importante (ISSUE-2026-12-04-01)
O gabarito de stems tinha viés de ~−50 ms (marcava o INÍCIO da janela e ainda recuava ao vale). Corrigido em `stem_analyzer.py` (tempo = centro da janela, sem recuo; `sweet_stems_analysis.json` regenerado). O "+30 ms de atraso" do detector antigo era em boa parte esse viés. Sempre validar convenção de tempo contra gabarito sintético exato.

## Resultados NEGATIVOS (não repetir)
- Snare por média geométrica de 5 sub-bandas (ruído de banda larga): pior (F1 teste 0,57 × 0,74). Revertido.
- Passo de busca de BPM 0,05 em vez de 0,25 não melhorou (limite é a resolução do envelope, 10 ms).
- v0.1 do Time IA: kick 0 eventos (ver `AUDIO_ANALYSER_REVISAO_v01.md`).

## Limites e riscos
- Benchmark sintético é fácil (sons limpos, sem reverb/sidechain); ótimo para regressão e calibração, NÃO prova desempenho em música. A validação real depende de gabarito independente (MIDI GMD/E-GMD ou anotação manual; a escuta dos cliques do Time está pendente).
- Snare ainda fraco: FP vindos de kick (337) e FN em dnb/synco. Kick: FN em trap (84, kicks próximos) e FP vindos do snare (111). Hat: FP vindos de kick (410).
- Tuning foi grade grossa (3×4×3×4); não otimizar mais em cima de sintético.

## Próximos passos
1. Ouvir cliques (Sweet, Candy Shop, Blue Monday) e devolver anotações; transformar em gabarito real.
2. Baixar subconjunto MIDI do GMD/E-GMD (precisa links + autorização) e montar misturas controladas (bateria sintetizada pelo MIDI + stems da Sweet).
3. Melhorar snare/kick: features de tonalidade vs ruído (flatness/ZCR no ataque), uso da grade de batidas como prior, decaimento (DrumScript como referência de ideia, sem copiar).
4. Contrato de saída: `docs/DATA_ENGINE_CONTRATO.md` (rascunho) → exportador JSON v0.2.
5. Unificar BPM/beat no pacote `analyser/` (hoje `tempo_test.py`/`beat_track.py` usam `exec`).
6. E6: ligar o novo detector à cena (pendências do handoff de 2026-12-03 seguem).

## Como reproduzir
`blender -b --factory-startup --python scripts/audio/synth_bench.py -- "<stems Sweet>" <saida>`; `bench_run.py -- <pasta bench>`; `tune2.py -- <bench> <saida.json>`; `real_check.py -- <mix> <stems_analysis.json> <params.json>`.

## ATUALIZAÇÃO (fim da noite) — LER
- **Meta e limite registrados no CLAUDE.md/MASTER_BRIEF (CANON):** detectar para animar; NÃO perseguir stem limpo/máxima precisão; critério ≤33 ms e F1 ≥ 0,85. Demucs/PyTorch: instalado e **removido**; nada mais instalado.
- **Competição assimétrica** (`rmat`, `tune3.py`, params em `assets/audio/bench/tuned4.json`): treino sintético kick/snare/hat 0,945/0,772/0,878; teste sintético 0,886/0,741/0,960; Sweet real 0,583/0,356/0,286 (hat subiu de 0,21; kick/snare iguais).
- **ISSUE-2026-12-04-02 — o gabarito real da Sweet descarta snares coincidentes com kick e hats coincidentes com kick/snare** (`stem_analyzer.py` filtra por proximidade). Logo, os "falsos positivos do snare/hat em cima de kicks" que medimos na Sweet NÃO provam vazamento: podem ser eventos reais coincidentes. **Não ajustar mais limiares contra o gabarito real da Sweet.** Só a escuta dos cliques / MIDI (GMD/E-GMD) / anotação manual destravam a validação real.
- Próximo passo de maior valor: gabarito independente (anotação por escuta ou MIDI + misturas controladas). Depois, análise musical (baixo/notas, leads/acordes, estrutura) e contrato Data Engine.
