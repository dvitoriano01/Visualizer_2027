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

## ATUALIZAÇÃO 2 — grade métrica 4/4 (pedido do usuário: 4x4/2x2, 4/8/16 compassos, tercinas, "empurrar" instrumento para a métrica)
Código: `analyser/tempo.py` (BPM comb + batidas por DP; `BEAT_OFFSET_S`=+30 ms calibrado no sintético), `analyser/grid.py` (subdivisões 16avos/tercinas/32avos, fase do compasso, frases 4/8/16, snap, perfil por posição), `analyser/pipeline.py` + `run_pipeline.py` (saída: bpm, batidas, eventos com `bar_pos16`). Testes: `grid_bench.py`, `grid_bench2.py`, `real_grid.py`.
Medido (sintético exato, treino→teste):
- **Batidas:** BPM exato em 4/6 padrões; dnb (170) e trap (140) saem na METADE (oitava; grade a meio tempo ainda serve). Offset de batida −30 ms, constante (±3) → corrigido.
- **Snap ("empurrar" t para a grade):** quase nenhum ganho no sintético (eventos já têm ~4 ms de erro); tolerância larga (50 ms) ou tercinas PIORAM (kick 0,886→0,814). Manter tol ≤30 ms, α≤0,7, e só como refinamento; o valor real deve aparecer em música com detector mais ruidoso (não medido).
- **Música real (7 faixas, acaso ≈0,4–0,6):** eventos na grade de 16avos: kick 0,64–0,94, snare 0,96–1,00, hat 0,51–1,00. FPs de kick estão mais fora da grade que os acertos (ex.: Sweet 0,79 × 0,97). Estilos pop-eletrônico são fortemente "gradeados" → a lógica de métrica é válida.
- **Perfil por posição no compasso (aprendido da própria faixa, θ no treino):** snare +0,05 F1 no TESTE (0,741→0,792); kick sem ganho; hat piora (−0,05). **Aplicado só ao snare** (`SNARE_THETA`=0.5).
- **Limite conhecido:** `bar_phase` só separa tempo par×ímpar (confiança 0); distinguir tempo 1×3 exige pista de frase (4/8/16 compassos, `grid.phrases`, ainda NÃO validado) ou acento de baixo. Tercina: grade implementada, sem teste em música com tercinas (shuffle/swing).
Próximos: (1) resolver tempo 1 via frases/energia e validar com a Sweet (BPM 129, 75 s = ~16 compassos) e Blue Monday; (2) detecção automática reto×tercina (qual grade explica melhor os eventos); (3) oitava do BPM (saída com alternativas ×2/÷2); (4) análise musical: baixo/notas, leads, estrutura.

## ATUALIZAÇÃO 3 — ambiente, disco e bibliotecas (2026-12-05)
- **Python do Analyser hoje:** só o Python 3.13 embutido do Blender 5.2 (numpy + `aud`). Nenhum pacote externo no Windows. Python do sistema não existe.
- **WSL:** Ubuntu-22.04 (WSL2), Python 3.10.12 SEM pip, nenhuma lib de áudio/ML, sem ffmpeg; 24 núcleos, 15 GB RAM, GPU RTX 4060. O "952 GB livre" do `df` no WSL é o tamanho virtual do `ext4.vhdx`; o espaço real é o do disco que o hospeda (C:).
- **Discos (2026-12-05):** C: 476 GB total, **21 GB livres**; F: **~7 GB livres** (usuário vai liberar mais). Medir antes de qualquer download; StemGMD completo (>1 TB) não cabe; só subconjuntos.
- **Autorizado pelo usuário (2026-12-05, após duas confirmações anteriores):** instalar em F: numpy, PyTorch, librosa e Demucs, num diretório isolado (`lab/site`, ignorado pelo Git), usando o Python do Blender com `pip --target`. Uso PERMITIDO: laboratório/medição e referência de algoritmos. **Demucs NÃO entra no produto** (pesos com licença incerta/provável NC; meta CANON é detectar, não entregar stem limpo).
- **Laboratório instalado (2026-12-05), em `lab/site` (1,2 GB; F: ficou com ~5,9 GB livres; ignorado pelo Git; `--no-cache-dir`):** librosa 1.0.1, scipy 1.18, numba 0.68, soundfile 0.14, torch 2.15 (CPU), torchaudio 2.11, demucs 4.1.0, onnxruntime 1.32, basic-pitch (ONNX, **sem TensorFlow**; modelo `saved_models/icassp_2022/nmp.onnx` vem no pacote), resampy, pretty_midi, mir_eval. Uso: `import lab_env` (scripts/audio/lab_env.py) no Python do Blender; pacotes entram no fim do `sys.path` (numpy 2.3.4 do Blender manda). Smoke test: librosa carrega MP3; Basic Pitch ONNX transcreve 75 s do stem de baixo em 1,8 s (289 notas, com oitavas/harmônicos espúrios: precisa filtro). Licenças: Demucs código MIT, **pesos incertos/NC** (pesos ainda NÃO baixados); Basic Pitch Apache-2.0; librosa ISC. Nenhum peso do Demucs foi baixado.

## ATUALIZAÇÃO 4 — datasets e pesos baixados (2026-12-05, autorizado pelo usuário em chat; F: ~23 GB livres)
- **GMD só-MIDI** (`groove-v1.0.0-midionly.zip`, 3,11 MB) e **E-GMD só-MIDI** (`e-gmd-v1.0.0-midi.zip`, 103 MB; 164 MB extraído), de `storage.googleapis.com/magentadata/...`, CC BY 4.0 (Google/Magenta). SHA256 conferidos com os publicados. Em `reference/datasets/` (**ignorado pelo Git**). Áudio dos datasets NÃO baixado (GMD 4,76 GB; E-GMD 90 GB). `midi_reader.py` lê esses MIDI; conferir o mapa de notas (CSV de cada dataset) antes de virar gabarito.
- **Demucs `htdemucs`** (81 MB, Hugging Face, safetensors) em `lab/hf` (ignorado). Fontes: drums/bass/other/vocals, 44,1 kHz. **Licença dos pesos incerta (provável NC): uso só em laboratório/teto de medição; NUNCA no produto.** Variáveis: `TORCH_HOME=lab/torch`, `HF_HOME=lab/hf`.
- **Stems de referência** (5 músicas, tom/BPM/afinação nos títulos): `assets/audio/analysis/ref_stems_manifest.json`.

## ATUALIZAÇÃO 5 — índice do estado (2026-12-05, manhã) — LER PRIMEIRO EM SESSÃO NOVA
**Pacote `scripts/audio/analyser/`:** `dsp.py` (STFT em blocos, superflux, limiar local, picos), `onsets.py` (kick/snare/hat; parâmetros em `assets/audio/bench/tuned4.json`; competição assimétrica `rmat`), `tempo.py` (BPM comb + batidas DP, `BEAT_OFFSET_S`=0,030), `grid.py` (subdivisões, fase, perfil por posição, snap), `pipeline.py` (+ perfil só no snare), e da frente A (Opus): `music.py`, `notes.py`, `structure.py` (baixo via Basic Pitch ONNX, tom, tempo 1 local por Viterbi, frases, seções). Testes e benchmarks em `scripts/audio/*` (ver `FILA_DE_AGENTES.md` e `PROGRESSO_FABLE_A.md`). Avaliação: `eval_onsets.py` (+`midi_reader.py`, `test_eval.py`).
**Números-chave (honestos):** benchmark sintético exato, teste: kick 0,886 / snare 0,741 (0,792 com perfil) / hat 0,96; Sweet real (gabarito circular, NÃO ajustar contra ele): 0,58 / 0,36 / 0,29. BPM: 15/16 dentro de ~0,5 do MixMeister; beat DP ~0,1. Frente A (detalhe e métricas por trava em `PROGRESSO_FABLE_A.md`): tempo 1 da Sweet F 0,00→1,00; baixo: altura por batida 0,859→0,910; seções 0,70→0,90; Sweet = Si menor, 128,91 BPM, drop no compasso 24.
**Estado de operação:** Opus 5.5 alto na sessão "Audio Analyser - 05 12 2026" (`local_14204554-e4c1-466b-841b-88aa3a9deef6`); monitor Sonnet a cada ~20 min (cron de sessão `9a3e2dcc`, log em `notes/monitor_fable.log`; morre se a sessão fechar). Janela 5 h reseta 08:30Z; créditos extras desativados; semana 13% em 2026-12-05 ~01:50.
**Pendências do USUÁRIO:** (1) ouvir os cliques (Sweet, Candy Shop, Blue Monday) e anotar acertos/atrasos/faltas; (2) BPM de convenção (Mambo 74 × 148); (3) confirmar se mantém o Opus a 100% da janela; (4) liberar espaço/WSL se quiser CUDA; (5) push dos novos commits (o agente é bloqueado).
**Próximos passos:** frente D (gabarito independente): misturas controladas com bateria MIDI (E-GMD/GMD; extração em andamento em `reference/datasets/`: E-GMD ~29 mil MIDI) + stems; mapa de notas MIDI→classe a conferir no CSV de cada dataset. Frente E (teto Demucs `htdemucs` já baixado): medir kick/snare/hat/baixo com e sem separação nas 5 músicas com stems (`assets/audio/analysis/ref_stems_manifest.json`) — só medição. Frente B: exportador JSON v0.2 + E6 no Blender. Frente C: oitava do BPM/tercinas/librosa.
**Regras de sessão nova:** ler `CLAUDE.md` (inclui META E LIMITE do Audio Analyser), este handoff, `FILA_DE_AGENTES.md`; Python = `blender -b --factory-startup --python` + `import lab_env`; nada de `python -`; um escritor por conjunto de arquivos; commit a cada marco; não commitar o que o agente da frente A está editando.
**Nota GMD (2026-12-05):** `groove-v1.0.0-midionly.zip` (3,26 MB) não abre no `Expand-Archive`/.NET (0 entradas lidas; extração deixou 0 `.mid`). E-GMD (29.368 MIDI, 107 MB) está extraído e basta para a frente D; reabrir o GMD só se necessário (tentar `tar -xf` do Windows ou novo download com SHA256 e autorização).
