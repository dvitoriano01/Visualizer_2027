# Relatório para o Time IA — Audio Analyser (Visualizer_2027, 2026-12-04, EXPERIMENT)
Tudo foi medido localmente, sem instalar nada (Python embutido do Blender: `aud` + numpy). Scripts em `scripts/audio/`, resultados em `assets/audio/`.

## 1. v0.1 do time (revisão e medição)
Na mix de Sweet Disposition (75 s), gabarito = stems, tolerância ±50 ms: o v0.1 gerou 242 eventos (kick 0, hat 0). Recall de qualquer evento: kick 0,19, snare 0,24, hat 0,02. Rotulado: kick F 0,00, snare F 0,06, hat F 0,00. Erro de tempo ≈ −30 a −40 ms. Nas 4 faixas de referência e na Sweet: 1 kick e 2 hats entre ~840 eventos. Os 11 defeitos estão em `docs/AUDIO_ANALYSER_REVISAO_v01.md` (regra de centroide impossível em mix, rótulo por nível absoluto, onset único de banda cheia, `strength` sempre 1,0, suavização de 60 ms antes do pico, limiar global, falta de BPM/estéreo/notas).
Ressalva: o gabarito vem do nosso detector sobre os stems (~20 ms de incerteza) e a porta numpy não aplica o filtro `prominence` do `find_peaks`.

## 2. Nosso detector atual (kick/snare por banda, limiar local)
Na mesma mix: kick F 0,48 (recall 0,42, precisão 0,57), snare F 0,25. Melhor que o v0.1, mas longe de "precisão de stems". Hat ainda não detectado.

## 3. BPM e batida (resultado mais sólido)
Estimador por comb de autocorrelação (múltiplos 1–4 do período + prior suave em 120 BPM, sem ajuste sobre os dados): 5/5 exatos em Sweet + 4 referências (BPMs informados); nas 16 músicas novas, 15/16 dentro de ~0,5 BPM do MixMeister (muitas a ≤0,25). Rastreador de batida por programação dinâmica (estilo Ellis) com regressão do tempo × índice de batida: nas 11 faixas avaliadas, diferença típica ≤0,1 BPM (pior caso 0,18, fora o Psycho Killer). Única divergência real: Psycho Killer (nós ~128,8 estável × MixMeister 123,7) — pode ser erro de um dos dois; precisa de conferência auditiva. Hey Ya e Private Idaho: meio-tempo/dobro (tratar como equivalentes). Processamento: ~9 s por faixa completa (só onsets/BPM).

## 4. O que o time precisa trazer
1. Código de referência (só leitura): Beat Analyser (classificação kick/snare/hat, baixo/acordes/melodia; esclarecer Rust beatcore × madmom), DrumScript (features e regras), Audio Viz (bandas log, suavização, integração Blender), trechos de madmom/librosa (onset, beat, tempo).
2. Gabarito de eventos: stems/MIDI de bateria, ou anotação manual de kick/snare em 20–30 s por faixa (podemos gerar áudio com cliques para conferir de ouvido).
3. Licenças já levantadas (MIT, Apache 2.0) e dúvidas (Essentia comercial).
4. Decisões de produto: formatos de entrada, duração máxima, orçamento de tempo, fps de saída fixo.
5. Autorização do Denys (dupla confirmação) para instalar numpy/scipy/librosa/soundfile num Python de laboratório — hoje não instalado.
