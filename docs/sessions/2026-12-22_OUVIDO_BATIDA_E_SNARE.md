# Batida pelo bumbo e snare pela regra do dono (22/12/2026, frente das capas da Zentraw, E119)
Status: **EXPERIMENT**, ligado só na biblioteca das famílias `capa_*` (`capa_lib.sinais(..., audio=...)`). Nenhum template existente nem o `rodar_job.py` mudou. Falta a escuta do dono.

## O que é novo (tudo em `scripts/blender/lab_tpl20/`)
| Arquivo | Faz |
|---|---|
| `capa_batida.py` | Usa o `kick2` e, com andamento constante, ajusta **uma grade reta** aos bumbos. Sem reta, usa a `fase_kick.local_shift` de 07/12. Bumbo escasso ou irregular: não muda nada. Refaz tempo 1, frases e seções com `analyser.structure` |
| `capa_caixa.py` | Snare e clap, camada 1. Frequência: o que a batida tem a mais que as vizinhas em três faixas agudas, **depois** do estalo do bumbo. Decide pela constância, não pelo tamanho. Posição: lado do contratempo, sempre em cima da grade. Sem bumbo por perto, silêncio |
| `capa_lib.ouve` | Junta os dois e guarda o resultado na pasta do job |
| `teste_ouvido.py`, `ouvido_escuta.py` | Testes e escuta numerada |

## Medidas (gabarito GT2; o conjunto de teste foi medido depois de fixar os valores)
| O quê | Antes | `local_shift` | Agora |
|---|---|---|---|
| Batida: músicas com 90% ou mais das batidas certas, desenvolvimento | 14 de 36 | 14 de 36 | **35 de 36** |
| Idem, teste | 7 de 14 | 8 de 14 | **13 de 14** |
| Tempo 1: músicas com 90% ou mais certo (50) | 13 | — | **32** |
| Tempo 1, F1 desenvolvimento / teste | 0,47 / 0,48 | — | **0,74 / 0,68** |
| Snare e clap, F1 desenvolvimento / teste (sem viradas e rufos) | 0,36 / 0,27 (`tuned4`) | — | **0,86 / 0,83** |

Marcar sempre os tempos 2 e 4, como a biblioteca fazia, dava 0,55 / 0,64.

**Banco GT1 (nunca usado para ajustar; grade e bumbo do gabarito):** drum and bass 0,93; pop 0,92; house 0,79; bateria tocada (GMD) 0,54; **trap 0,25, não serve**.

**Músicas reais (11):** Blue Monday, Sweet, Hey Ya e Psycho Killer, aprovadas de ouvido em 05/12, não mudam. Na Freaky 1 a grade anda meia batida na música inteira; do drop em diante coincide com a correção que o volume tinha achado por outro caminho (diferença de até 0,03 batida).

## Achados
1. **`confere_grade` (correção pelo volume) estraga grade certa** em montagens: 14 para 12 de 36 e 7 para 5 de 14. Passa a valer só quando não há bumbo claro.
2. **Para a frente C:** o defeito da Freaky 1 (grade meia batida fora) é do rastreador da exportação, que anda sozinho nos trechos sem bumbo. `capa_batida.acerta` pode servir a todos os templates; não foi ligado neles.
3. O gabarito GT2 tem andamento constante por construção, o que favorece a grade reta. Em música com andamento que varia ela não entra.

## Limites
- Trap e bateria tocada: snare fraco. Viradas, rufos e contratempos (camada 2) não foram tocados.
- Tempo 1 ainda erra em 18 de 50 (quase sempre por 2 tempos, o que não troca o lado do snare).

## Escuta do dono (22/12)
Respostas: 1A e 2B, a batida nova nas duas; snares 3 a 7 ok. No 5 (Blue Monday), "entrou só depois, mas está certa": fica a tarefa de fazer o snare entrar desde o começo.
