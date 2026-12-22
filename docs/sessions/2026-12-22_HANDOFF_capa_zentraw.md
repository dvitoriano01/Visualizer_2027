# Handoff 22/12/2026: encaixe dos templates de capa da Zentraw no motor (EXPERIMENT)
Autorização do dono (21/12, Zentraw E114): a sessão principal da Zentraw escreve aqui, só em arquivos novos, para os filmes saírem do `rodar_job.py`. Push só com o "sim" dele. Padrão completo: `Zentraw_2027/docs/plataforma/20_PADRAO_DO_FILME.md`.

**Reaproveitado:** `t1_signals.Signals` e `t1_params` (importados, não copiados); os 7 canais do `AUDIO_BANDS`; as 3 câmeras de `job_anim`.
**Novo, em `scripts/blender/lab_tpl20/`:**
| Arquivo | O que faz |
|---|---|
| `capa_lib.py` | canais pela grade (batida, tempos 2 e 4), como no `ico_tunel`, e `confere_grade` (corrige a meia batida da Freaky 1) |
| `capa_cortes.py` | política única de cortes: 2 ou 3 rápidos na subida, principal 7,5 s ou mais depois do drop, troca em fim de frase; 16x9 com poucas trocas |
| `teste_capa.py` | sem Blender e sem render, nas 12 análises de `lab/export`: 649 ok, 0 falhas |

**Nada existente foi alterado** e nenhum template usa estes arquivos ainda. Não provado em imagem.
**Falta:** ligar ao serviço (ganchos em `rodar_job.py`, à espera do dono), `fam_capa_espiral.py`, e as linhas destes arquivos no `MAPA_DE_REUSO.md` (arquivo existente, fora da autorização).
**Para a frente C:** o defeito da meia batida está no rastreador; os outros templates com aquela faixa continuam atrasados.
