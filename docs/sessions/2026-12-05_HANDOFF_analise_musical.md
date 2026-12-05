# HANDOFF 2026-12-05 — Frente A: ANÁLISE MUSICAL do Audio Analyser (EXPERIMENT)
Agente: Opus 5.5, esforço alto, sem subagentes (brief `BRIEF_FABLE_A_analise_musical.md`). Progresso linha a linha: `PROGRESSO_FABLE_A.md`.
Tudo a partir da MIX L/R; stems só como gabarito. Nada instalado, nenhum peso baixado, Demucs não usado.

## Código novo (só os arquivos autorizados)
- `analyser/structure.py` — tempo 1 do compasso (pistas: troca de chroma geral e do baixo, kick×snare, novidade de energia; pesadas pela separabilidade de cada pista na faixa), rastreamento LOCAL por Viterbi (eps 0,03) com trava (só vale se a fase dominante concordar com a global), frases 4/8/16 (picos de novidade por compasso, grade hierárquica), seções main/breakdown/build/drop.
- `analyser/notes.py` — Basic Pitch ONNX sobre array (sem arquivo), decodificador do baixo (voz mais grave MIDI 24–55, supressão de harmônico, filtro de kick por CONTEXTO), preenchimento com a nota mais grave do Basic Pitch padrão, altura por batida.
- `analyser/music.py` — oitava do BPM (dobra se snare em ≥ 75% das batidas e kick em ≤ 60%; nunca divide), chroma de leads (HPSS + CQT a partir de C3), tonalidade (perfis Krumhansl-Kessler, leads + baixo), afinação (A4 em Hz), `analyse_music(x, sr, tempo, grid, drums)` → contrato v0.2 (ver `DATA_ENGINE_CONTRATO.md`).
- Testes: `test_music_gt.py` (gabarito Sweet), `test_music_gt_multi.py` (gabarito de 5 faixas com stems do usuário), `test_music_structure.py`, `test_music_bass.py`, `test_music_tempo_key.py`, `test_music_multi.py`, `test_music_listen.py` (integração + pacote de escuta + figura). Resultados em `assets/audio/analysis/` (`*_gt*.json`, `music_*_eval.json`).

## Gabaritos (como foram feitos — ler antes de confiar)
- **Sweet:** batidas = cliques do stem Metronome (SEM acento). Tempo 1 = fase com mais troca de chroma em Bass+Leads (0,40 × ≤ 0,12); conferido pelo drop (baixo+voz entram na batida 97 = tempo 1). A faixa tem **40 compassos** (não 16). Seções pelos stems: breakdown 8–15, build 16–23, drop 24.
- **Peculiaridade:** na Sweet o acento médio da BATERIA cai nos tempos 1 e 3 (gabarito antigo `sweet_stems_analysis.json` põe "snares" no 1/3); a pista kick/snare aponta a fase errada nessa faixa → por isso a base (`grid.bar_phase`) errava 1×3.
- **5 faixas do usuário** (`reference/Audio Reference/Stems`, 2026-12-05): stems Bass/Drums/Other/Vocals alinhados à mix (lag 0, correlação 0,999–1,000); tom/BPM/afinação = rótulo do separador no nome da pasta. Tempo 1 confiável (margem ≥ 0,15) em Candy Shop (0,23, ambíguo 3×2), Mambo, Private Idaho; Freaky 1 e Love Missile têm harmonia quase estática (margem 0,01–0,04) → fora da métrica.
- **Altura do baixo por batida** = consenso ≥ 2/3 (pYIN, CQT grave, Basic Pitch) no stem. NEGATIVO: o pYIN sozinho fragmenta notas; F1 nota-a-nota não serve para baixo pulsante.

## Números (base → novo; tudo reproduzível pelos scripts acima)
| Trava | Métrica | Base | Novo |
|---|---|---|---|
| Tempo 1 | Sweet F (±70 ms) | 0,00 | **1,00** (estável; 0 saltos) |
| Tempo 1 | 4 faixas c/ gabarito confiável, F médio | 0,00 | **0,748** (Sweet 1,00, Mambo 1,00, Idaho 0,99, Candy 0,00) |
| Tempo 1 | Sweet editada (cortes de 1–3 batidas) | global 0,33/0,63/0,45 | 0,33/0,94/0,79 c/ trava (0,96/0,94/0,79 sem trava, mas sem trava as reais caem a 0,58) |
| Frases/seções | Sweet: fronteiras 16 e 24 exatas; rótulo por compasso | — | **0,90**; drop erro 0 compasso |
| Baixo | Sweet altura/batida (todas c/ baixo) | 0,859 | **0,974** (c/ preenchimento) |
| Baixo | 6 faixas, média | 0,828 | **0,844** |
| Leads | Sweet chroma vs stem Leads: cosseno / argmax | 0,803 / 0,26 | 0,833 / 0,46 |
| Tonalidade | 6 faixas c/ rótulo | 3 exatas | **4 exatas** + 2 paralelas (Candy F#m→F#, Freaky Dm→D) |
| Afinação | erro médio vs rótulo | — | 2,05 Hz (Mambo −7 Hz) |
| Oitava BPM | bench sintético (24) / faixas reais (17) | 16/24 / 15/17 | **21/24** / 15/17 (sem dobro falso; rótulo nas alternativas 16/17) |

## Resultados NEGATIVOS (não repetir)
1. Metrônomo do stem não tem acento → não dá tempo 1.
2. F1 de notas do baixo (±50 ms) mede fatiamento de 16 avos, não música: teto no stem limpo 0,39.
3. Chroma CQT grave na MIX = sempre G (kick ~49 Hz).
4. Limiar do decodificador do baixo é um penhasco: 0,18 derruba a altura de 0,96 para 0,68.
5. "Snare no contratempo" para detectar meio-tempo: o rastreador alinha as batidas nos snares do dnb (0,05–0,13). Usar snare/batida.
6. Viterbi local com escala consistente e sem trava: saltos espúrios em faixas reais (Mambo 6 saltos, F 0,34).
7. Chroma completo somado na tonalidade não corrige a confusão maior×menor.

## Limites
- Seções em faixas LONGAS (4–7 min): limiar relativo ao maior pico gera poucas fronteiras (Private Idaho: 3) e quase tudo "main". Precisa de limiar adaptativo por janela.
- Tempo 1 em hip-hop (Candy Shop) falha; gabarito também ambíguo.
- Tonalidade: maior×menor paralela em 2/6. Afinação: estimador do librosa satura perto de ±16 cents (436 Hz em duas faixas).
- Tudo validado em 6 faixas (1 com gabarito forte de estrutura). Parâmetros escolhidos a priori, exceto eps/trava, limiar do baixo e regra de oitava (vistos nestes dados → risco de sobreajuste).

## Ponto de ligação proposto (sem mudar `pipeline.py`)
`r = pipeline.analyse(x, sr, params); tr = tempo.track(x, sr); m = music.analyse_music(x, sr, tr, None, {c: [{'t':e['t'],'strength':e['strength']} for e in r['events'][c]] for c in r['events']})` e juntar `m['tempo']`, `m['events']`, `m['curves']`, `m['music']` ao JSON v0.2 (exportador da frente B). Custo: ~0,2× a duração (Basic Pitch 4 s/75 s; HPSS é o mais caro em faixas longas).

## Escuta pendente (usuário)
`lab/escuta/*_cliques.wav` (LOCAL, não versionado): mix −6 dB + clique forte no TEMPO 1, fraco nas outras batidas, bip agudo a cada frase de 8 compassos. Ouvir Sweet e Blue Monday e dizer se o tempo 1 e as frases batem. Figuras: `renders/iterations/music_*_timeline.svg`.

## Próximos passos (fila)
1. Seções em faixas longas: limiar adaptativo JÁ aplicado (Private Idaho recall/precisão 0,00 → 0,31; Love Missile 0,54/0,47 → 0,54/0,44; Sweet igual; `test_music_sections_long.py`). Próximo: pistas de instrumentação/timbre por compasso (não só energia e chroma).
2. Tonalidade maior×menor (perfil de 3ª ponderado por baixo; testar perfis Temperley) — medir nas 6.
3. Tempo 1 em hip-hop (Candy Shop): pista de kick no 1 com stems de bateria como gabarito.
4. Ligar `analyse_music` ao exportador (frente B) e à cena (E6).

## ATUALIZAÇÃO (fim do bloco) — validação humana
- **Escuta do usuário:** cliques do tempo 1 e bips de frase "perfeitamente encaixados" na Sweet e no Blue Monday → `assets/audio/analysis/escuta_usuario.json`. Blue Monday passa a ser faixa VALIDADA para tempo 1/frases.
- **Tonalidades verificadas pelo usuário:** Freaky 1 = Ré MAIOR (Beatport; o rótulo do separador "D minor" estava errado — nosso detector acertava); Candy Shop = Fá# frígio (família menor; nosso "F# major" erra o modo); Blue Monday = Dó maior / Ré dórico (nosso "D minor" acerta o centro dórico). Tonalidade agora **5/6 exatas** (base 2/6). Lição: rótulos do separador são úteis mas falham; preferir fonte verificada (`key_verified` nos gt_*.json).

## Continuação (2026-12-05, 2º bloco — Opus 5.5, esforço alto, brief `BRIEF_A2_continuacao_analise_musical.md`)
Sem subagentes, nada instalado. Base fixada por `test_music_multi.py`: tempo 1 0,748 (4 faixas), baixo 0,844, tonalidade 5/6, oitava 5/6 (6/6 nas alternativas), afinação 2,05 Hz — idêntica ao fim do 1º bloco.

| Fila | Resultado (base → novo) | Script |
|---|---|---|
| (2) Tempo 1 hip-hop (Candy) | Diagnóstico pelo stem Drums: o GABARITO da Candy põe o tempo 1 em cima do SNARE (snare 0,90 nas posições 0/2 do gabarito; kick 0,87/0,89 nas 1/3). Na MIX, baixo + novidade + bateria apontam a posição 1 (= nosso resultado); só a troca de chroma geral aponta a 0. Com o nosso tempo 1, snare nos 16 avos 4/12 e kick em 1, 2&, 3, 3a (padrão hip-hop coerente). **Se a escuta confirmar "A", tempo 1 médio 0,748 → ~1,00 sem mudar código.** | `test_music_downbeat_drums.py`, `test_music_downbeat_cues.py`, `test_music_listen_ab.py` |
| (3) Integração frente B | `music.to_v02` / `music.analyse_v02` (pipeline.py intocado); `bar_pos16` pelo tempo 1 novo; `leads_chroma` a 25 qps; Blue Monday 7,5 min = 1,24 MB; 0,15–0,17× tempo real; checagens OK nas 7 faixas. Ver `DATA_ENGINE_CONTRATO.md` § Exportação. | `test_music_export.py` (JSON em `lab/export/`, LOCAL) |
| (4) Seções longas | Contraste espectral por compasso (`structure.TIMBRE_W=0,25`, `TIMBRE_DIMS='contrast'`): fronteiras 15/35 → 17/35 (Idaho 0,31 → 0,44; Mambo 0,50 → 1,00; Love Missile 0,54 → 0,46; Sweet 0,90 igual; Freaky igual). Ganho pequeno, escolhido entre 7 variantes nos mesmos dados (risco de sobreajuste); reverter = `TIMBRE_W=0`. | `test_music_sections_timbre.py`, `test_music_sections_long.py` |
| (5) Modos | 7 modelos diatônicos sobre a tônica estimada: 2/7 (Candy frígio ✓, Blue Monday dórico ✓; erra Sweet/Idaho→dórico, Freaky→lídio, Mambo/Love Missile→frígio). NÃO adotado. | `test_music_modes.py` |

**NEGATIVOS novos (não repetir):** (8) "kick no tempo 1" não separa 1 de 3 (Candy 0,87/0,89, Idaho 0,85/0,83, Sweet 0,61/0,62); (9) MFCC por compasso nas seções derruba o Love Missile (0,54 → 0,23); (10) modelos de modo sobre o perfil de leads+baixo: perfil dominado pela tônica, 2/7.
**Lição:** gabarito de tempo 1 por "troca de chroma nos stems" falha quando a harmonia antecipa (Candy); exigir concordância com a bateria do stem (tempo 1 não cai em snare de backbeat) ao montar gabaritos.

**Escuta da Candy (FEITA):** usuário confirmou A "com certeza" (versão `_so1`: bip só no tempo 1; os cliques forte/fraco 1,5/1 kHz não eram distinguíveis → usar sempre `--so1` em escutas). `gt_Candy_Shop.json` corrigido; **tempo 1 em 4 faixas: 0,748 → 0,965** (Candy 0,00 → 0,87 — o resto é alinhamento de batida, não fase). Meta "bom o bastante" do tempo 1 atingida nas faixas com gabarito → parar de refinar.
**Escuta pendente (usuário):** `lab/escuta/{Salt…Shoop, Usher…Yeah, Ja_Rule…Wonder}_cliques.wav` (trecho 0:30–1:30; Ja Rule teve 1 salto de fase) → "certo" ou "adiantado/atrasado 1 tempo". Ao receber: gravar em `escuta_usuario.json`, corrigir `gt_Candy_Shop.json` (downbeats) se for A/B e rodar `test_music_multi.py`.

**Próximos (fila A, em ordem):** (A1) escuta das 3 de hip-hop (refazer com bip só no tempo 1, `--so1`); (A2) se hip-hop falhar na escuta: pista de backbeat "snare nunca no 1" com veto forte quando a separação kick/snare for clara; (A3) frente B consome `music.analyse_v02` no `export.py` e na E6; (A4) seções: validar `TIMBRE_W` em faixas NOVAS antes de promover (anotar fronteiras por escuta numa faixa longa); (A5) modos: só com perfil de acordes (não de notas) e mais rótulos verificados — prioridade baixa.

### Atualização (escuta hip-hop, 07:45)
Escuta (bip só no tempo 1, trechos 0:30–1:30): Yeah OK; Ja Rule com salto espúrio aos 47 s; Shoop "atrasado". Gabarito: `gt_escuta_hiphop.json`. **Trava de paridade** (`structure.PARITY_SEP=0,8`: com kick/snare bem separados, o rastreamento local só salta 2 tempos): Ja Rule 0,81 → 1,00, sem mudar nenhuma outra faixa (stems 0,965; Blue Monday e Yeah 1,00). NEGATIVOS: eps 0,01/0,003 não remove o salto; peso da bateria 1,0 derruba a Sweet para 0,66. **Shoop pendente:** a bateria indica que "atrasado" é meio compasso (2 tempos), não 1; nova escuta A/B/C enviada (`lab/escuta/Salt__N_Pepa___Shoop__Mi_tempo1_{A,B,C}_so1.wav`; A = −1 batida, B = ±2, C = +1). Ao receber: corrigir `gt_escuta_hiphop.json` e rodar `test_music_downbeat_variants.py`.
**Shoop (escuta A/B/C → B):** erro de meio compasso (1×3). Na posição certa só a novidade de energia acerta, e com separabilidade 0,06; a harmonia antecipa (tempo 2) e o baixo troca no 3. Pesos maiores de novidade quebram o Usher/Idaho (NEGATIVO). **Limite registrado:** 1×3 em hip-hop baseado em sample. Estado do tempo 1: stems 0,965 (4 faixas), escuta 2/3 no hip-hop + Blue Monday e Sweet perfeitos. Pistas de crash/agudos/ataque de voz/kick MEDIDAS (`test_music_downbeat_1x3.py`): nenhuma separa 1 de 3 em todas as 8 faixas (4–6/8) → NEGATIVO. Próximo só com mais gabarito de escuta.
