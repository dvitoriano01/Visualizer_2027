# Handoff 2026-12-12 (frente C): Grão, Raios, Pixelate, ritmo 1080×1920 e render por faixa

Sessão pedida pela principal (dono aprovou Líquido, Glow+Sombra e Scanlines). Continua `2026-12-12_HANDOFF_efeitos_fxlab_paridade.md`. Sem push.

> **REPROVADOS pelo dono (2026-12-12, relatado pela sessão principal): Pixelate ("com baixa qualidade") e Raios ("caricato e amador").** Não oferecer em template, preset ou demo; não refazer agora. O código fica (o motor ainda aceita as duas chaves da receita: quem monta o preset é que não as usa). Grão não foi comentado: segue sem aprovação.

## 1. Os 3 efeitos
| Efeito | Onde | Receita lida |
|---|---|---|
| Pixelate | compositor (nó Map UV, "Nearest"), depois de glitch/cromático | `fx.pixelate {on, size}` |
| Grão | compositor, imagem de ruído em numpy (`hash32` vetorizado, bit a bit), passo `floor(t·24)`, por último | `fx.grain {on, amount}` |
| Raios | no bitmap do texto, antes do warp (recebem warp e glow); `bolt_path` = `boltPath` do FX Lab, passo `floor(t·rate)` | `bolts {on, color, count, intensity, rate}` |

Também: `reacao.glitch.rate` e `bandas` até 32 (o schema já tinha); semente padrão da receita passou de 7 para **1337** (a do FX Lab). Duotone segue recusado.

## 2. Paridade FX Lab × Blender (`renders/iterations/fx_paridade_fxlab_blender.json`, 12 casos × 3 instantes, 512², RGBA pré-multiplicado, px ativos)
| Caso | Erro médio máx. | Erro máx. | IoU alfa mín. |
|---|---|---|---|
| Pixelate | 0,22 | 1,8 | 1,000 |
| Grão | 0,35 | 2,4 | 1,000 |
| Raios | 0,18 | 2,4 | 1,000 |
| Raios + arch + glow | 0,82 | 52 | 0,995 |
| Raios + pixelate + glitch + cromático + grão | 0,34 | 214 | 1,000 |
| Casos anteriores (líquido, cromático, glitch, glow+sombra, scanlines, combo) | ≤1,10 | ≤12,9 | ≥0,993 |

- Os máximos altos são só na **borda do quadro**: 52 = halo do glow cortado pela borda (FX Lab escurece a borda, Blender não; 0 pixels no interior); 214 = 16 pixels na última coluna onde glitch + cromático trocam de ordem. Só acontece com efeito encostado na borda (na prática, raios).
- **Ressalva dos raios:** o FX Lab desenha com o stroke do canvas 2D, que o Node não tem. A referência usa o mesmo `boltPath` e rasterização própria. Conferi essa rasterização contra o canvas real (navegador, 512²): área igual (±0,6%), IoU 0,98 no traço colorido e 0,95 no núcleo fino; a diferença é o antialias da borda (máx. ~115/255 em pixels de borda).

## 3. Demonstração (EEVEE 540×960, 3 clipes de 1,67 s; mp4 só locais em `lab/jobs_teste/demo_fx/`)
D grão 0,73 · E raios + glow no kick 0,84 · F pixelate 0,62 s/quadro. Folhas: `fx2_folha_4x3.png`, `fx2_fxlab_x_blender.png`, `fx2_closes_grao_pixelate.png` (closes feitos com pixelate 0,35, ilegível).

## 4. Regras para o editor
- **Pixelate e Raios: reprovados, não oferecer** (as linhas abaixo ficam só como registro técnico).
- **Pixelate:** `size ≤ 0,2` para texto de 2 linhas com `largura_rel` ~0,62. Com 0,35 as letras não se leem (igual no FX Lab).
- **Raios:** não entram na folga automática de `largura_rel`; são cortados na borda do canvas (como no FX Lab).
- **Grão:** em texto claro só escurece (igual no FX Lab). Sobre texto emissivo (intensidade 2,2) precisei partir de `min(cor, 1)`, senão o grão sumia (diferença entre passos 2,7 → 13/255).
- **Sugestão (não implementada):** `reacao.bolts {sinal, limiar}` para os raios só aparecerem no kick.

## 5. Achado sobre Scanlines (já aprovadas; NÃO alterei)
No vídeo elas saem mais fracas que no FX Lab: multiplico em luz linear e o texto é HDR (2,2 × 0,45 ≈ 0,99, ainda quase branco). Conta feita pelas fórmulas, não medida em quadro. Dá para corrigir como no grão; muda o visual aprovado, então depende do ok do dono.

## 6. Render por faixa e junção (protótipo)
- `ZENTRAW_FAIXA="ini:fim"` no `rodar_job.py` (aditivo, desligado por padrão): renderiza só esses quadros, grava `frames/faixa.json`, sem encode nem `result.json`.
- `junta_faixas.py -- saida=x.mp4 partes=a,b` confere cobertura/coerência e usa o mesmo `encode` do motor.
- Fase do Líquido: `fase(i) = 2π·(speed·i + ganho·Σ_{k<i} nível_k)/fps`, função só do quadro e da análise.
- Prova (`prova_faixas.py`, todos os efeitos ligados; JSON em `renders/iterations/faixas_prova_*.json`):

| | faixas × inteiro | inteiro × inteiro (controle) | quadros vizinhos |
|---|---|---|---|
| EEVEE 45 q, pior / média (/255) | 1 / 0,00002 | 1 / 0,00002 | média 7,39 |
| Cycles 8 q, pior / média (/255) | 2 / 0,0074 | 5 / 0,0073 | média 4,21 |

Nenhum quadro é idêntico byte a byte, mas a diferença das faixas é do mesmo tamanho do ruído entre duas execuções iguais.
- O que faltava aqui (result.json, progresso por parte e retomada) foi feito depois: ver §9, que **substitui** o primeiro item desta seção (pasta das partes e comando da junção).

## 7. Ritmo contínuo 1080×1920 (60 quadros)
Mesma configuração das medidas de 1 quadro (ico_tunel 9:16, 12 amostras, texto + grade), `medir_ritmo.py`, `renders/iterations/ritmo_1080x1920.json`. s/quadro contínuo inclui o preparo dos efeitos.

| Caso | s/quadro | mediana só render | 1º quadro | 60 quadros (processo inteiro) |
|---|---|---|---|---|
| EEVEE, texto padrão | 1,20 | 1,14 | 2,33 | 94 s |
| Cycles, texto padrão | 4,10 | 4,06 | 5,01 | 270 s |
| EEVEE, todos os efeitos (sem duotone) | 1,54 | 1,25 | 2,48 | 125 s |

- As medidas anteriores de 1 quadro (EEVEE 2,38 · Cycles 5,57) incluíam o custo do 1º quadro e superestimavam o ritmo.
- Com todos os efeitos: +0,34 s/quadro em EEVEE; cerca de 0,11 é render e o resto é preparo (grão e raios em numpy a cada passo).

## 8. Testes
`teste_job.py` completo depois de todas as mudanças: **189 ok, 0 falhas, 0 pulados** (inclui "schema errado" com v0.9 e o caso de efeito inválido, agora `duotone` porque `bolts` virou válido).

## 9. Render por faixa completo: estado, progresso, retomada e `result.json` (segunda rodada)
**Uso**
1. Cada parte: `ZENTRAW_FAIXA="ini:fim"` + `rodar_job.py -- spec=…`. Grava tudo em `<saida.pasta>/partes/<ini>_<fim>/` (quadros, `faixa.json`, análise, `result.json` só se a parte falhar).
2. Junção: `junta_faixas.py -- pasta=<saida.pasta> [partes=a,b] [saida=x.mp4]`. Grava o mp4, a folha, as miniaturas, `timings.json` e o `result.json` do job.
3. Situação sem abrir o Blender: `<python do Blender> faixas_lib.py <saida.pasta>`.

**Progresso:** `faixa.json` (`status` preparando/renderizando/ok/erro, `feitos`, `total`, `tentativas`, `atualizado_em`), regravado a cada quadro; no stdout, `ZPROGRESS` ganha o campo `faixa`.

**Retomada:** repetir o mesmo comando. Renderiza só o que falta ou está cortado (PNG conferido por CRC; o quadro é gravado com nome `.parcial` e renomeado). Se o pedido mudou (spec, conteúdo de áudio/receita/fonte/LUT, análise, commit ou versão do Blender), os quadros da parte são descartados. A mesma assinatura impede juntar partes de pedidos diferentes.

**Junção com problema:** saída 4, `result.json` de erro dizendo a faixa a rodar de novo. Depois do vídeo pronto os quadros das partes são apagados (`ZENTRAW_KEEP_FRAMES=1` os guarda em `<pasta>/frames`).

**Regras para o worker (frente A)**
- `timings_s` do job junto = soma das partes (tempo de máquina), não tempo de parede.
- Em máquinas diferentes: mesmo conteúdo do motor e mesmo Blender (senão a junção recusa; ver §12) e, de preferência, analisar uma vez e passar `analise.path`.
- Uma parte = um processo por pasta: não rodar a mesma faixa duas vezes ao mesmo tempo.
- O protocolo de stdout das partes (`ZFAIXA`, campo `faixa`) não está no contrato; precisa entrar em `contracts/` se o worker for usar.

**Testes:** `teste_faixas.py` (29 casos, sem Blender: bpy falso, código real do motor e da junção), chamado também pelo `teste_job.py`.

**Prova real (`prova_faixas.py`, EEVEE, 30 quadros 540×960; JSON em `renders/iterations/faixas_prova_eevee.json`, que substitui a tabela EEVEE da §6):** a 2ª parte falhou de propósito no quadro 23 (7 de 15 feitos, saída 4); o mesmo comando retomou (7 reaproveitados, 2ª tentativa); a junção gerou o mp4 e o `result.json` ok. Faixas × inteiro: pior diferença 1/255, média 0,00001; inteiro × inteiro (controle): 1/255, 0,00002; quadros vizinhos: 5,05. Não repetida em Cycles nesta rodada (o código de render da parte é o mesmo).

## 10. Lyric video: letra com janela de tempo (terceira rodada)
- `render_spec.v0.3` **proposto** (v0.2 + `textos[]`, tempos em segundos do áudio): `docs/contratos_propostos/`. Implementado no motor (`linhas_lib.py`, `texto_fx_lib.bitmaps_linhas`); o v0.2 não muda.
- Teste: `lab_tpl20/exemplos_spec/lyric_video_teste.json` (4 linhas nos downbeats, 279 quadros 540×960 EEVEE, Arc + Líquido + Glow + Sombra + Scanlines). Trocas nos quadros 57, 113 e 169 = batidas 45,23 / 47,09 / 48,95 s. 0,67 s/quadro. Folha `renders/iterations/lyric_iter01_4linhas.png`; vídeo local `lyric_iter01.mp4`. **Aguarda o dono.**
- Correção junto: a medida do texto cortava linhas longas (mais largas que o canvas na escala de medida); agora mede menor quando encosta na borda.

## 11. Vídeos de 2 a 5 minutos (quarta rodada, sem GPU)
**O que impedia**
| Item | Situação |
|---|---|
| Validação `dur_s <= 60` | limite por versão do spec: 360 s só no `v0.4` (proposto) |
| Disco: um PNG por quadro até o fim (5 min 1080p passa de 20 GB; livres ~4 GB) | render em **segmentos** de 15 s; PNGs apagados a cada segmento |
| Encode único no fim | um mp4 por segmento + áudio inteiro codificado uma vez + junção **sem reencodar** (`mp4_concat.py`) |
| Teto interno de 4 h | `max(4 h, 60 s × quadros)` |
| Falha no meio perdia tudo | retoma pelos segmentos e quadros prontos (assinatura do pedido) |
| Câmera do `ico_tunel` anda desde o último corte | acima de 60 s, nenhum plano passa de 20 s (`job_t1.py`) |
| Análise de áudio | não impede: 300 s em 132 s, pico 2,45 GB (60 s: 32 s, 0,6 GB) |
| Nomes de quadros (`f_%05d`) | não impede: vai até 99 999 |

Arquivos: `longo_lib.py`, `mp4_concat.py`, `teste_longo.py` (novos); `rodar_job.py`, `job_params.py`, `job_t1.py`, `teste_job.py` (acréscimos). Até 60 s o caminho é o de antes.

**Testado sem Blender:** `teste_longo.py` 41/0 (bpy falso; MP4 falsos e o vídeo real da letra ×3 na junção), `teste_faixas.py` 29/0; sinais do `ico_tunel` em 300 s (maior plano 10,8 s na faixa medida).

**NÃO testado (precisa do Blender):** `teste_job.py` completo; encode de segmento e do áudio 64×64 (faixa `COLOR` do sequenciador); se o mp4 juntado decodifica e sincroniza; tempo e memória de montar e animar 9000 quadros; render 1080p e Cycles; templates fora do `ico_tunel` em duração longa (`job_anim` usa `keyframe_insert` quadro a quadro).

**Próximo passo, com a GPU livre:** `ZENTRAW_SEGMENTO_S=2` + `rodar_job.py -- spec=…/exemplos_spec/longo_teste.json` (4 s a partir de 65 s, 2 segmentos) e `teste_job.py`.

## 12. Prova do vídeo longo no Blender e assinatura pelo conteúdo (quinta rodada)
**Assinatura das partes e segmentos:** deixou de usar o commit; usa o conteúdo de `job_params.MOTOR_PASTAS` (`lab_tpl20`, `lab_t1_tunel`, `lab_t2_monolitos`, `lab_t3_galeria`, `assets/tpl20`), sem testes, documentação nem a junção, lido no início do processo. Commit de documentação não descarta mais render; mudar o motor durante um job continua descartando. Partes gravadas antes desta mudança não são reaproveitadas.

**Prova (EEVEE, 960×540, 4 s a partir de 65 s de uma faixa de 367 s, 2 segmentos, `longo_teste.json`)**
| Passo | Resultado |
|---|---|
| falha forçada no quadro 90 | saída 4, segmento 1 pronto, 29 quadros guardados |
| repetir o job (refez a análise) | saída 0, reaproveitou o segmento 1 e os 29 quadros, renderizou 31 |
| controle pelo caminho antigo (um encode só) | PNGs: pior diferença 1/255 |
| vídeo juntado decodificado | 120 quadros; cada um casa com o próprio PNG (29–30 dB, igual ao controle), inclusive 60/61 |
| áudio juntado | atraso 0,0 ms contra o original (cada metade também), correlação 0,995, idêntico ao controle |
| player Chromium (painel do app) | abriu e tocou até 0:04 (som não ouvido) |

Isso substitui, no §11, o "NÃO testado" sobre encode de segmento, áudio 64×64 e decodificação. **Continua não testado:** clipe realmente acima de 60 s no Blender (montar e animar milhares de quadros), 1080p, Cycles, templates fora do `ico_tunel`.
Ritmo medido no render: ~0,45 s por quadro a 960×540; a análise (~135 s nesta faixa) se repete a cada tentativa sem `ZENTRAW_CACHE_ANALISE`.

**Suíte completa (`teste_job.py`) após esta mudança: NÃO terminou** (interrompida por ordem do dono, poucos créditos): 88 casos passaram e nenhuma falha até a interrupção. Rodar inteira antes de confiar nesta rodada.
