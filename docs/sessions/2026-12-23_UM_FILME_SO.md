# Um filme só: cortes e Espiral sem formato (Zentraw E122, 23/12/2026)

Status: EXPERIMENT. Autorizado pelo dono em 23/12 ("Pode alterar"), só commit local.

**Regra do dono:** Reels e YouTube são "um só e o mesmo, que só se difere pela configuração de formato de camera", com uma estrutura procedural que funcione "com QUALQUER audio com a mesma precisão". A câmera troca a cada 16 tempos.

## O que mudou
| Arquivo | Antes | Agora |
|---|---|---|
| `lab_tpl20/capa_cortes.py` | Uma tabela por formato, em segundos | `plano(m, abre)`: uma política, contada em tempos a partir do drop. Não recebe o formato |
| `lab_tpl20/fam_capa_espiral.py` | Plano `desce` e andada da câmera só em 16:9 | Iguais nos dois. O formato só escolhe a linha de `PLANTAS` (lugar das peças e lente) |
| `lab_tpl20/fam_capa_espiral.py` | A agulha pousava num plano aberto | Plano `toque`: o filme abre em close e a agulha pousa nele |
| `lab_tpl20/teste_capa.py` | Conferia cada tabela separada | Confere os 16 tempos em 12 músicas e em 400 inventadas |
| `lab_tpl20/teste_um_filme.py` | Não existia | Compara os dois formatos: cortes, planos, canais e caminho da câmera; confere o close no pouso |

## Como a política conta
- Trocas a 16, 32, 48... tempos do drop, para trás e para a frente. Pedaço com menos de 8 tempos se junta ao vizinho, então um plano vai no máximo a uns 24 tempos.
- Subida: cortes a 7, 5 e 3 tempos do drop; sem espaço para pelo menos 2, nenhum.
- Abertura num momento do template (`abre`): fica nele até o primeiro compasso, 4 tempos ou mais depois do momento.
- **Música rápida conta 16 tempos de verdade** (dono, 23/12): a 167 BPM a câmera troca a cada 5,8 s. A primeira versão contava pela metade e dava 11,5 s; ele recusou: "vão deixar a musica sem dinamica".
- **Música lenta, abaixo de 80 BPM, conta em dobro:** a 70 BPM a troca vem a cada 6,9 s, e não 13,7 s. Escolha da sessão, a confirmar com o dono. Se o analisador ler uma música lenta em dobro, a contagem segue a leitura dele.

## Para um template novo
1. O formato aparece uma vez no arquivo, em `PLANTAS[ctx.formato]`. O teste falha se aparecer em outro lugar.
2. O momento obrigatório do template entra em `abre` e ganha a sua conferência em `teste_um_filme.py`.
3. Rodar os dois testes, em partes ao mesmo tempo (`parte=1/4` a `4/4`).

## O que os testes não provam
Se a batida, o drop ou o snare foram ouvidos certos: isso é do analisador, e trap e bateria tocada seguem fracos (Zentraw `docs/areas/audio.md` §3). O teste de formato usa uma geometria simplificada do disco; a da cena real é conferida nos quadros.

## Um .blend por projeto (dono, 23/12)
`projeto_lib.py`, chamado por `rodar_job.py` em todas as famílias. Cada formato é uma cena do mesmo arquivo; refazer um formato troca só a cena dele. O motor guarda em `<nome>_arquivos/motor.json` como deixou o arquivo: se alguém o salvou depois, a próxima montagem abre `_v2` em vez de apagar a edição.
- Vídeo sempre salva. Quadro solto de teste só com `ZENTRAW_PROJETO=<caminho .blend>`. `ZENTRAW_PROJETO=0` desliga.
- Sem a variável, o arquivo fica na pasta do job, que o worker apaga ao terminar: música de cliente não sobra.
- Teste: `teste_projeto.py` (12). `projeto_lib.confere(arquivo)` abre um projeto e lista os defeitos.
