# Templates de capa no `rodar_job.py` (22/12/2026)

**Status:** EXPERIMENT. Autorizado pelo dono em 22/12 ("SIM" aos ganchos no `rodar_job.py`, à marca "feito com Zentraw" e ao envio deste repositório). Zentraw: E114, E118, P4. Primeira família: Espiral, filme aprovado pelo dono em dezembro, portado do laboratório da Zentraw.

## O que entrou
| Arquivo | Papel |
|---|---|
| `capa_motor.py` | Porta das famílias `capa_*`: catálogo, dados do lançamento, montagem, acabamento da capa sobre o quadro |
| `capa_pecas.py` | O que as capas têm a mais que `tpl_core.py`: palco, câmeras com poucas chaves e um alvo, letra sólida, medidas da foto, modos Calmo, Padrão e Intenso. Desde 23/12 luz, poeira, brilho, malha, material e canais são os do `tpl_core.py` |
| `fam_capa_espiral.py` | A cena e o roteiro da Espiral, com três câmeras, em 9:16 e 16:9 |
| `teste_capa_motor.py` | Testes sem render |

**Template de capa novo = uma linha em `CATALOGO` e um arquivo `fam_capa_<id>.py`.** Não precisa mexer no `rodar_job.py`.

## O que mudou em arquivo que já existia
- `rodar_job.py`: catálogo inclui as capas; `midia.kit` aceito só nelas; montagem própria; acabamento depois do quadro; projeto `.blend` salvo no `final`; marca presa pela direita, para o texto maior caber em 9:16.
- `job_params.py`: texto da marca, "feito com Zentraw".

## O pedido
Igual ao de sempre, com `template.id = "capa_espiral"`, `motor = "CYCLES"` e, em `midia`, `foto` (PNG recortado, com alfa) e `kit` (pasta do kit visual da capa: `manifesto.json` e um PNG por camada, no mesmo formato do vídeo). `template.flags.modo`: `calmo`, `padrao` ou `intenso`. Faltou arquivo: `E_MIDIA`. Kit de outro formato: `E_SPEC`.

A peça do braço (`assets/capas/pecas/braco.blend`) é local e não vai para o Git.
