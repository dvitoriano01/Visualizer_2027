# Handoff 22/12/2026: encaixe dos templates de capa da Zentraw no motor (EXPERIMENT)
Autorização do dono (21/12, Zentraw E114): a sessão principal da Zentraw escreve aqui, só em arquivos novos, para os filmes saírem do `rodar_job.py`. Push só com o "sim" dele. Padrão completo: `Zentraw_2027/docs/plataforma/20_PADRAO_DO_FILME.md`.

**Reaproveitado:** `t1_signals.Signals` e `t1_params` (importados, não copiados); os 7 canais do `AUDIO_BANDS`; as 3 câmeras de `job_anim`.
**Novo, em `scripts/blender/lab_tpl20/`:**
| Arquivo | O que faz |
|---|---|
| `capa_lib.py` | todos os sinais do Audio Analyser (22 canais: 7 básicos e 15 extras, com voz, melodia, seis faixas, frase, seção, acorde e nota do baixo), batida pela grade como no `ico_tunel`, e `confere_grade` (corrige a meia batida da Freaky 1) |
| `capa_cortes.py` | política única de cortes: 2 ou 3 rápidos na subida, principal 7,5 s ou mais depois do drop, troca em fim de frase; 16x9 com poucas trocas |
| `teste_capa.py` | sem Blender e sem render, nas 12 análises de `lab/export`: 700 ok, 0 falhas (4 partes em paralelo, 11 s) |

**Nada existente foi alterado** e nenhum template usa estes arquivos ainda. Não provado em imagem.
**Falta:** ligar ao serviço (ganchos em `rodar_job.py`, à espera do dono), `fam_capa_espiral.py`, e as linhas destes arquivos no `MAPA_DE_REUSO.md` (arquivo existente, fora da autorização).
**Para a frente C:** o defeito da meia batida está no rastreador; os outros templates com aquela faixa continuam atrasados.

## Audio Analyser: o que está parado (conferido em 22/12)
- O serviço analisa com `tuned4` (`job_params.ANALISE_PARAMS`): bumbo com F1 0,39 a 0,43 no GT2, porque o baixo vira bumbo.
- `kick2` (0,93 / 0,91), `snare2` (rufos 0,70 / 0,73) e `hat2` (0,60 / 0,75 contra 0,46 / 0,63) estão em `analyser/` e **não entram na exportação**. O handoff `2026-12-06_HANDOFF_frente_GT2.md` manda esperar a escuta E2 do dono antes de integrar.
- A meia batida da Freaky 1 é do tipo já medido no GT2 (fase no contratempo em 8 de 36).
