# HANDOFF — frente MEL1 (melodia principal dos leads) — 2026-12-05
Status: **EXPERIMENT, resultado NEGATIVO.** Nenhuma ideia superou a base (chroma CQT do mid harmônico, `vocal.lead_activity['chroma']`). Não integrar.

## Método
- Gabarito: stem Other (`gt_oth_chroma`, cache v2), 6 faixas, mesma seleção de `test_vocal_leads.chroma_score` (Other ativo + pico claro), a 10 qps.
- Métricas: acerto da classe dominante; F1 de mudança de nota (±1 quadro a 10 qps = ±100 ms). Parâmetros escolhidos em deixa-uma-faixa-fora.
- (a) salience harmônica (6 harmônicos, peso 0,8^(h-1), |STFT|^0,5 do mid harmônico, 98–1397 Hz de f0, 2 sub-bins/semitom) + Viterbi de altura (custo de salto λ·semitons); (af) salience dobrada em 12 classes + Viterbi 12; (b) chroma CQT base + média temporal + Viterbi 12 (penaliza saltos); (fus) média geométrica CQT × salience dobrada + Viterbi.

## Resultado (acerto da dominante; teste = deixa-uma-fora)
| faixa | base 0,58 | (a) | (af) | (b) | (fus) |
|---|---|---|---|---|---|
| Sweet | 0,47 | 0,28 | 0,30 | 0,45 | 0,40 |
| Candy | 0,77 | 0,68 | 0,46 | 0,79 | 0,77 |
| Freaky 1 | 0,62 | 0,69 | 0,70 | 0,63 | 0,70 |
| Love Missile | 0,52 | 0,38 | 0,28 | 0,50 | 0,40 |
| Mambo | 0,59 | 0,51 | 0,34 | 0,60 | 0,56 |
| Idaho | 0,50 | 0,44 | 0,42 | 0,49 | 0,51 |
| **média** | **0,577** | 0,494 | 0,416 | 0,575 | 0,557 |
F1 de mudança (média): base 0,69; (a) 0,52; (af) 0,44; (b) 0,60; (fus) 0,52. (a) sem Viterbi: acerto 0,41. O Viterbi ajuda a salience (0,41 → 0,49) mas ela fica abaixo do CQT. A suavização (b) reduz o F1 porque o gabarito (stem ~Demucs, argmax por quadro) é ruidoso e "muda" muito; mudanças reais curtas são engolidas. Escolhas de λ na borda inferior da grade em (a)/(af) (menos penalidade = melhor): indica que o limite é a qualidade do espectro do mid, não a continuidade.
- Ressalva: stems de referência ≈ Demucs; só o ganho relativo vale. Nenhum ganho relativo positivo foi obtido.

## Custo e API
- Salience: ~0,07× tempo real (19,7 s p/ 289 s) + CQT igual; Viterbi desprezível. `melody.lead_melody(x_lr, sr, fps=25) -> dict(pc, conf, midi_or_none)` existe (método a) mas é NEGATIVO; recomendação: manter `lead_activity['chroma'].argmax` (acerto ~0,58, top-3 ~0,86) para a animação, com histerese simples no consumidor.
- Caminho provável de ganho (não testado, fora do escopo DSP): separação de fontes (stem Other) → melodia; exige autorização/licença já tratadas em E1.

## Arquivos
`scripts/audio/analyser/melody.py`, `scripts/audio/test_melody.py` (cache em `lab/mel/`, fora do Git), `assets/audio/analysis/melody_eval.json`.
