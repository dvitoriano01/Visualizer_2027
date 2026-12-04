# Audio Analyser — revisão do protótipo v0.1 do Time IA (2026-12-04, EXPERIMENT)
Arquivo revisado: `Time IA/scripts/3d_visualizer_audio_analyser_v0_1.py` (não alterado). Evidência: `scripts/audio/review_v01_port.py` (porta fiel em numpy; scipy/soundfile NÃO estão instalados aqui) rodada na mix de Sweet Disposition (EDIT, 75 s) contra o gabarito dos stems (`assets/audio/sweet_stems_analysis.json`, tolerância ±50 ms).

## Resultado medido
242 eventos: kick 0, snare 66, hat 0, other 176. Recall do kick 0,19 (qualquer evento), snare 0,24, hat 0,02. Rotulado: kick 0,00; snare 0,05 (F 0,06); hat 0,00. Erro de tempo sistemático ≈ −30 a −40 ms.
Ressalva: o gabarito vem do nosso detector sobre os stems (~20 ms de incerteza) e a porta não implementa o filtro de `prominence` do `find_peaks`.

## Bugs e fraquezas (por gravidade)
1. **Rótulo de kick inalcançável em mix completa:** exige centroide < 220 Hz do QUADRO inteiro; numa mix o centroide fica em kHz. Kick = 0 evento.
2. **Features absolutas, não de variação:** `low/mid/high_ratio` são médias de magnitude sobre regiões de larguras diferentes (6 × 225 × 475 bins) e dominadas pela inclinação espectral; baixo contínuo e leads contaminam o rótulo. Deve-se classificar pelo DELTA por banda no instante do onset.
3. **Um só onset de banda cheia:** kick + hat simultâneos viram 1 evento com 1 rótulo; `distance` de 80 ms funde hats rápidos. Precisa de onsets por banda, independentes.
4. **Fluxo sobre espectro normalizado pela soma:** remove o nível; ruído em trechos silenciosos vira onset e um kick forte numa mix densa muda pouco. Usar fluxo de magnitude log/mel por banda (com whitening).
5. **Suavização de 60 ms antes do pico:** borra o ataque (dezenas de ms de erro). Não suavizar para localizar; suavizar só a curva contínua.
6. **Limiar global (percentil 88):** perde eventos em seções calmas, dispara demais em drops. Usar limiar adaptativo local (média + k·desvio em janela deslizante).
7. **`strength` sempre 1,0:** `normalize_01` é chamado com array de 1 elemento (percentil dele mesmo). Normalizar sobre a série inteira.
8. **Tempo:** timestamps no centro da janela de 46 ms, sem compensar latência do ataque nem delay de decodificação do MP3; `duration_seconds` é inexato (usa nº de quadros); sem reamostragem para o fps da cena (24/30/60).
9. **Faltam:** BPM e grade de batidas, notas/chroma de baixo e leads, separação kick×baixo (sub_bass/bass respondem ao kick; proxy de baixo = energia), estéreo (mid/side perdido ao fazer mono), avaliação (F-measure, confusão, tempo).
10. **Saída pesada:** JSON indentado com ~100 valores/s × ~15 sinais; usar compacto/binário (npz) e taxa de saída ajustável.
11. **Dependências:** scipy e soundfile exigem instalação (não autorizada); a arquitetura deve permitir backend só-numpy.

## O que aproveitar
Separação em duas saídas (contínuos × eventos), schema versionado, config em dataclass, JSON+CSV, e o aviso de que rótulos são heurísticos.
