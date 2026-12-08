# HANDOFF 2026-12-08 — LER PRIMEIRO NA RETOMADA
Junto com `docs/MAPA_DE_REUSO.md`, `PENDENCIAS.md` e `2026-12-07_HANDOFF_frente_C5.md` (histórico iter01–65).
O handoff `2026-12-07_HANDOFF_sessao.md` fica como histórico.

## 1. Pedido vigente (usuário, 12-08 ~01h35 local, pelo celular)
- Depois de ajustar, **ver o MESMO template em outras cenas, com amostras de vídeo**, para saber se combina com qualquer
  imagem e, principalmente, **como é a nossa transformação da foto do usuário em cenário pseudo-3D**.
- **Refinar essa transformação com os nossos estudos, para que não pareça que só trocamos o fundo** ("isso qualquer site
  faz"). Qualidade cinemática. "VAMOS EM BUSCA DA PERFEIÇÃO".
- "Acc pelo celular": enviar amostras com SendUserFile.
- Janela de 5 h renovada; **ir até 100% da janela semanal** (92% no início; renova 2026-12-08 18:00Z = 15h local).
- Documentação obrigatória atualizada agora (este arquivo) e **de novo aos 98% semanais**. **PUSH autorizado agora**
  (vale uma vez; o fechamento dos 98% faz commit local e pede o push).

## 2. Regras vigentes do template (todas do usuário)
| Tema | Regra |
|---|---|
| Cubo | centralizado por padrão; opções acima / centro / abaixo; capa real nas faces; ~10% menor; chega do fundo |
| Foto | **nunca distorce** (retas continuam retas) |
| Legendas | estáticas; 9:16 com faixa escura cobrindo todo o rodapé; 16:9 sem faixa, nas extremidades, fontes -20% |
| Câmera | tremor / pitch / yaw de mão; cinema |
| Luz | luz e sombra explícitas no chão e objetos; sombra centrada e proporcional ao cubo; a luz nasce da foto |
| Desfoque | só Depth of Field da câmera; ciclo no kick 1: fundo, nítido, cubo+legendas, nítido; 1 s cada |
| Saídas | 9:16 e 16:9 no MESMO projeto (também PNG) |
| Vídeo | antes só após aprovar o .blend; **agora o usuário pediu amostras** em outras cenas |
| Arquivos | nunca sobrescrever .blend que o usuário tenha aberto (`Get-Process blender`) |
| Ajustes manuais | o usuário NÃO salvou os dele; vai refazer e pedir para incluir no script |

## 3. Como rodar
```
BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
blender -b --factory-startup --python scripts/blender/lab_c5_cubo_capa/build_c5.py -- iter=N tag=projeto roteiro=1
  musica=REEL_GPR001 wav=F:/Projetos_2/Visualizer_2027/lab/ref/gpr001/audio.wav t0=0 seg=30.0 modo=ambos quadros=340
  pct=40 spp=24 salvar=F:/Projetos_2/Visualizer_2027/blender/abrir/<N>_projeto_9x16_e_16x9.blend
```
Outros args: `foto= foto_h= capa= posicao= formatos=9x16,16x9 artista= titulo= texto1= texto2= desfoque=`.
Vídeo: `blender -b <cena.blend> --python .../render_reel.py -- <saida.mp4> <pasta_quadros> [cena=9x16_Reels] [pct=] [spp=]
[de=] [ate=] [wav=] [musica=] [t0=]`. Um render por comando (ISSUE-2026-12-07-06). Fotos de teste: `assets/images` (30).
Projeto vigente: `blender/abrir/9_projeto_9x16_e_16x9.blend` (cenas `9x16_Reels`, `16x9_YouTube`; julgar em Rendered).

## 4. Estado do template C5 (EXPERIMENT)
Módulos em `scripts/blender/lab_c5_cubo_capa/`: `build_c5` (orquestra os dois formatos), `c5_params` (todos os valores),
`c5_cenario` (foto 3D), `c5_receita` (tipo de cena + porta contra deformação), `c5_planos`, `c5_assunto`, `c5_fontes`
(luzes da própria foto), `c5_cubo`, `c5_particulas`, `c5_texto`, `c5_roteiro` (atos), `c5_cinema` (entrada e câmera de
mão), `c5_lente` (DOF; legendas no plano do cubo), `c5_sombra` (poça + sombra), `render_reel` (vídeo e transições).
Medido (quadro 340): sombra 1,01 (16:9) e 0,87 (9:16) da largura do cubo, centrada, escurece ~59%.

## 5. Diagnóstico honesto da transformação da foto (base do próximo trabalho)
- **Hoje, em 13 de 14 fotos, o cenário está no modo FIEL: a foto não se desloca.** Só zoom e panorâmica. É, na prática,
  um fundo; o volume vem do cubo, das partículas e da luz.
- Medido no estudo (`2026-12-07_ESTUDO_FOTO_NIVEIS.md`): paralaxe N0 (plana) 0,15 x N1 (foto 3D) 0,13 x N3 (com cubo) 0,52.
- Por que ficou assim: deslocar a malha contínua da profundidade entorta retas (postes, grades) e dá aspecto "derretido"
  (iter09–20; caixa de planos ainda inclinava 5,5 px). O usuário reprovou todas.
- **Caminho a testar (sem modelo novo):** multiplano a partir da profundidade que já temos (Depth Anything V2 Small):
  cortar SÓ nas bordas de oclusão reais; cada camada é rígida (plana, não entorta); preencher o que fica atrás
  (`09.fundo` / `05.inpaint`); chão como plano 3D de verdade; relevo de LUZ por normais sem mover vértice; névoa,
  poeira e feixes ENTRE as camadas (oclusão = prova de profundidade); câmera com truck/dolly que revele a paralaxe.
- Critério de pronto: paralaxe dentro da foto claramente acima da plana (alvo ≥ 0,35) com ondulação p90 ≤ 1 px.
- Segmentação por modelo continua fora (licença + dupla autorização).

## 5b. C6 FEITO (12-08, ~02h, EXPERIMENT, aguardando o usuário)
- `scripts/blender/lab_c6_multiplano/c6_camadas.py`: chão por RANSAC (plano exato), cartões rígidos só com salto de
  profundidade no contorno, recorte por filtro guiado, fundo suave refeito por textura espelhada, medida de paralaxe.
- Ligado ao C5 (`CENA multiplano=1`; `multiplano=0` não existe como argumento: mudar em params). Porta: o maior
  movimento (`multi_fol`) com ondulação do fundo p90 ≤ 2 px e paralaxe dos cartões ≤ 75 px. A paralaxe é compensada
  depois que a lente afasta a foto (`seguidor(..., ganho=)`). Câmera em pernas de 7,7 s (`CAM poses`, Catmull-Rom).
- Sombra no multiplano: o ponto desce na tela até o chão ficar a ≤ 1,8x a distância do cubo; penumbra mais aberta.
- Paralaxe medida (9:16 / 16:9, px numa tela de 1080): beco 25/39, praia 63/60, néon 37/22, caverna 45/47,
  carro 63/22, rua 26/6. Antes: 0 em 13/14 fotos.
- Projetos de teste: `lab/c6/<tag>.blend` (roteiro=1, 30 s). Amostras: `renders/iterations/c6_amostra_<tag>_9x16.mp4`
  (quadros 170–409, 540×960). Decomposição: `c6_iter03_camadas.png`; cenas: `c6_iter04_tres_cenas.png`.
- Limites: chão não detectado em caverna, praia e galpão; fundo refeito é textura espelhada (aparece se o movimento
  crescer); rua 16:9 quase sem paralaxe; faixa do rodapé 9:16 encobre parte da sombra; o `9_projeto` do usuário é anterior.

## 5c. Entregas (12-08, até ~05h) e retomada
- Enviadas ao celular: 9:16 de beco, praia, néon, carro e caverna; 16:9 de beco, praia e caverna (8 s, 540p).
  Aguardando a avaliação do usuário.
- Projeto para abrir: `blender/abrir/10_projeto_9x16_e_16x9.blend` (beco com o cenário C6; o 9 é o anterior).
- Depois das amostras verticais: sombra com penumbra 0,24 e cartões menores que 1,2% descartados (vale para o 16:9).
- Vistos nos vídeos e ainda abertos: sombra geométrica demais em piso claro (carro) ou discreta atrás do rodapé 9:16;
  no 16:9, poste cobre o fim do título e o rodapé some em chão claro; partículas viram riscos nos impactos.
- Render: `blender -b lab/c6/<tag>.blend --python .../render_reel.py -- <mp4> <pasta> cena=... pct=50 spp=24 de=170 ate=409`
  (~13 min por vídeo de 8 s). Montagem de cena: `build_c5.py ... foto= tag= roteiro=1 seg=30.0 modo=blend salvar=`.
- PUSH: bloqueado pelo classificador em 12-08 01h35; o usuário pode rodar `git push origin main`.

## 5d. TRÊS CÂMERAS (pedido do usuário, 12-08 ~05h30) — EXPERIMENT, aguardando
Pedido: no beco e na caverna, mais duas câmeras (alta olhando para baixo e baixa olhando para cima, na diagonal), foco
no objeto, girando em sentidos opostos, fundo levemente desfocado; 3 câmeras intercaladas; textos fixos.
- `c5_cameras.py` + `PLANOS` em params (`ligado`, `compassos=2`, ângulos, `borrao`, `giro_cubo=0.3`). Câmeras
  `C5_Camera`, `_alta` (+29°, esq->dir), `_baixa` (-25°, dir->esq), trocadas por marcadores na linha do tempo (cortes
  no tempo 1). Foto, sombra e legendas acompanham a câmera ativa; o fundo só desliza e sobe/desce o horizonte; o giro
  do próprio cubo cai a 30% nos planos novos para o giro da câmera aparecer.
- Projetos: `blender/abrir/11_beco_3cameras.blend` e `12_caverna_3cameras.blend` (9:16 e 16:9).
- Planos no Reel de 30 s: principal 1-269, alta 270-385, baixa 386-501, principal 502-619, alta 620-732, principal 733-900.

## 5e. AJUSTES DAS 3 CÂMERAS (usuário, 12-08 ~04h15) — ver `2026-12-08_PEDIDO_cameras_ajustes.md`
- **Correção:** o usuário NÃO quer tirar o desfoque das legendas: `LENTE ciclo=('fundo','','frente','')` restaurado (eu havia
  tirado por conta própria). Nas câmeras novas: só o desfoque leve e constante do fundo.
- **As duas câmeras novas são CLOSE no objeto** (usuário, ~04h40: o zoom de 1,35x era tímido). `PLANOS close=(1.00, 0.66)`:
  parte da tela que a silhueta do cubo ocupa (percentil 90; 9:16 largura, 16:9 altura), medida nas peças visíveis; cubo
  apontado no centro; legendas compensadas (mesmo tamanho) e logo à frente da quina mais próxima; arg `close=`.
- O ciclo do kick 1 anda só nos compassos da câmera principal (nas novas o desfoque do fundo é constante e leve).
- Giro em níveis (`PLANOS nivel/niveis`, arg `giro=1|2|3`: 50°, 90°, 130° em volta do cubo). Nada de 180°. Medido: 0% de
  borda de foto aparecendo em 90° e 130°, sem deformação nos quadros; padrão 90° (a 130° o beco acaba numa parede escura).
- Projetos: `blender/abrir/13_beco_close.blend` e `14_caverna_close.blend` (os 11 e 12 são anteriores). Vídeos:
  `renders/iterations/c6_close_<nome>_<formato>.mp4` (quadros 250–529).
- 16:9 "sem animação": defeito do `render_reel.py` (ISSUE-2026-12-08-05); os 16:9 enviados antes estavam parados.

## 5f. LAYOUT 16:9 (usuário, 12-08 ~04h45)
- 16:9: **sem o globo wireframe**; rodapé bem no pé e cabeçalho bem no alto (`c5_texto.DEITADO globo=0, margem=0.015`),
  para dar área livre. Close do 16:9 subiu para 0,72. O 9:16 não mudou (mantém globo).
- Aberto: nos closes do beco o rodapé some sobre o chão claro.

## 5g. SEIS MODELOS (12-08, ~05h30) — EXPERIMENT, aguardando
- **Sombra suave nas letras do 16:9 APROVADA** pelo usuário (`DEITADO sombra=1`, `SOMBRA_TXT`).
- Capa menos lavada nos closes: `capa_verniz=0.12, capa_rough=0.5, capa_spec=0.2` (antes 0,6 de verniz).
- Projetos (9:16 e 16:9, 3 câmeras em close): `blender/abrir/13_beco`, `14_caverna`, `15_praia`, `16_neon`, `17_carro`,
  `18_rua` (`*_close.blend`). Bordas medidas: 0% em tudo, salvo praia 16:9 principal (folga de poucos px, invisível).
- Vídeos: `renders/iterations/c6_close_v3_<modelo>_<formato>.mp4` (quadros 250–529).
- Próximo (usuário): havendo janela semanal, trabalhar nos **modelos 3D reais** (`MAPA_DE_REUSO`).

## 5h. 3D REAL: câmeras em close na galeria T3 (12-08, ~06h20) — EXPERIMENT, aguardando
- `scripts/blender/lab_t3_galeria/t3_cameras.py`; ligar com `t3_audio_video.py ... cameras=1` (cortes no tempo 1). Placa
  com a capa real; close alto e baixo girando 44° (acima disso a coluna do 1º pórtico encobre a capa).
- Projeto: `blender/abrir/19_galeria3d_close.blend` (só 9:16, 8 s; sem legendas/HUD). Folha: `t3_iter09_cameras_close.png`.
- Montar: `build_t3.py -- --capa <capa> --blend lab/c5/t3_capa_real.blend` e depois `t3_audio_video.py -- <png|mp4>
  cameras=1 blend=<saida.blend>`.
- **Feito depois (~07h):** legendas do C5 (`t3_legendas.py`, `legendas=1`) e 16:9 (`20_galeria3d_close_16x9.blend`; câmera
  alta mais baixa no deitado para a viga não cruzar a capa). Vídeos `renders/iterations/t3_close_9x16.mp4` / `_16x9`.
- Falta no T3: trecho de 30 s com o roteiro e o cubo no lugar da placa (se o usuário quiser); a câmera alta é escura
  antes do drop.
- **Retomada:** nada renderizando. Aguardando o usuário avaliar os vídeos `c6_close_v3_*` (6 modelos) e `t3_close_*`.
- T3 (~08h): luz de apoio presa à câmera alta (`CAMS preench alta=1100`), folha `t3_iter11_apoio.png`. Os `.blend` 19/20 e
  os vídeos `t3_close_*` entregues são ANTERIORES a essa luz (regerar se o usuário aprovar).

## 5i. Quatro fotos novas (~09h): 4/4 montam sem borda aparecendo (`c6_close_iter04_fotos_novas_a/_b.png`). Falha vista:
texto do 16:9 some sobre fundo muito claro (rocha iluminada), mesmo com a sombra; partícula passa na frente do rodapé.

## 5j. CABEÇA + CUBOS (ver `2026-12-08_PEDIDO_cabeca_e_cubos.md`)
- **T4 (mistura de cubos): REPROVADO** ("ficou muito confuso"). Não retomar essa linha sem pedido.
- **T4b (caixa de vidro com fio de luz): REPROVADO** (leitura errada da referência).
- **T4c ARTEFATO (EXPERIMENT, aguardando avaliação dos quadros):** `lab_t4_cubos/build_t4c.py` ->
  `blender/abrir/23_artefato.blend`. Pedra vítrea quase opaca, 158 cubinhos de 3 tamanhos, chanfro reto (1 segmento),
  núcleo quente logo atrás das frestas (encolhe quando abre), mini artefatos como satélites, drop abre sem explodir.
  Montar: `blender -b lab/c5/t3_capa_real.blend --python build_t4c.py -- salvar=<blend>`. Vídeo (só com o ok):
  `render_reel.py ... pct=50 spp=32 cortes=0 t0=5.0` com o TOO SWEET [SAMPLE]. Falta: vídeo e 16:9.
- **Vale agora:** `blender/abrir/26_artefato_flutua.blend` (`chanfra_cubao` corta as 12 arestas do cubo grande; drop:
  8 blocos por 1,3 s e depois fragmentos aleatórios girando, `T['frag']`/`T['solto']`). Antes: `25_artefato_borda.blend` (chanfro só nos cubos das arestas). Antes: `24_artefato_square.blend` (fratura em 8 blocos quadrados, 310 cubinhos;
  `divide(..., corte)`); o 23 é a versão anterior, de fratura espalhada. Aguardando o ok dos quadros.
- **CABEÇA: esperando o zip "Human Base Meshes"** que o usuário vai pôr em `assets/third_party/human_base_meshes/`
  (blender.org pede verificação humana; não contornar). Depois: abrir com --disable-autoexec, usar a cabeça feminina na
  galeria T3; boca/olhos fechados na calma, abrem no drop; mostrar quadros antes de empilhar efeitos.

## 6. Abertos
- Sombra discreta no 9:16 (metade de baixo atrás da faixa do rodapé). Pergunta ao usuário ainda sem resposta.
- 16:9: brilho de poste cobre o fim do título; "Groove Paradise Records" quase some. Foto em retrato no 16:9 é recorte.
- Galpão: poça de luz quase não aparece. Logo PNG da gravadora nunca foi enviado.
- Áudio (parado nesta frente): kick 808, caixa/chimbal abaixo da meta, nada novo integrado à exportação.

## 7. Git, locais e uso
- Fora do Git (locais): `blender/abrir/`, `lab/`, capas e áudios em `reference/`, `Time IA/`, vários `.blend` e PNGs soltos
  em `blender/` e `renders/iterations/` (decisão de limpeza é do usuário; não apagar).
- `renders/iterations/est_medidas.json` aparece modificado (remedição do estudo).
- Heartbeat horário na sessão (cron). Uso no início: semanal 92%, 5 h 5%.
