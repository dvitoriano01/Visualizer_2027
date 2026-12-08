# HANDOFF 2026-12-07 — Frente C5: cubo aceso com a capa real dentro da foto 3D (EXPERIMENT)
Pedido (usuário, 12-07): o C4 ficou estático e sem profundidade; o Ico não sustenta capa. Quer a foto como cenário 3D com
MOVIMENTO e PROFUNDIDADE (o que o C3/Foto3D já tinha) e, no centro, um CUBO ACESO com a capa real do single nas faces
(exemplos do usuário em `reference/cubo_capa_usuario/`: moldura metálica com bordas acesas, flutua e gira, ilumina o ambiente,
partículas em vários planos, chão com relevo, texto discreto na base). 9:16, tudo por script, áudio por canais.

## O que reaproveitei / o que é novo
| Parte | Reaproveitado (origem) | Novo no C5 |
|---|---|---|
| Foto 3D | `lab_c1_cenario_img/07_foto3d_gn.py` (`add_foto3d`), `09` (IA: `ia_disparity`, `afina`, `calibra_perto`, `fundo`, `fundo_cor`), `08.depth_cues` (relevo), `01.save_gray`: importados, sem cópia | encadeamento copiado de `c3_dentro.py` (l. 73-111) **sem depender do .blend do T1**; lente da foto calculada para cobrir o 9:16 |
| Movimento | seguidor 90%/30% do `c3_dentro` (iter17); dolly reto (ref. Mambo); lente 32 mm | órbita curta em volta do cubo, pedestal, empurrão no drop, tremor mínimo no kick |
| Cubo | receita de `ST/template_cube/02_cube_hero.py` (aresta metálica por WIREFRAME, fio emissivo, luz pontual central) | UM cubo; capa em quads com UV 0..1 por face (de pé nas laterais); moldura FORA da arte; filetes acesos; capas sem sombra (a luz sai pelas faces) |
| Luz | joelho do clarão do drop (`c3_dentro`); ideia da cor viva da capa (`c4_luz.vivida`, reescrita: não importo a pasta do C4) | luz de contorno só no cubo (light linking) |
| Partículas | ideia de `ST/bust/04_audio_fx.py` (nuvem GN com entradas de áudio) | GN 5.2: lascas metálicas instanciadas, órbita lenta, sinais por um Empty (`C5_Sinais`) |
| Texto | ideia do `ST/tpl_common/hud.py` (preso à câmera) | 2 linhas na base do 9:16, parâmetros |
| Áudio | `t1_signals.Signals` + `t1_params.PARAMS` (envelopes) | canais kick, caixa, hat, baixo, drop (impacto) -> chaves por quadro |

## Arquivos (`scripts/blender/lab_c5_cubo_capa/`)
`c5_params.py` (FOTO, CAPA, TEXTOS, TEMA, CENA, CAM, CUBO, LUZ, PART, AUDIO, RENDER) · `c5_audio.py` · `c5_camera.py` · `c5_cubo.py` ·
`c5_particulas.py` · `c5_cenario.py` · `c5_texto.py` · `build_c5.py` (reconstrói do zero; folha + .blend em `lab/c5/`).
Rodar: `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python F:/Projetos_2/Visualizer_2027/scripts/blender/lab_c5_cubo_capa/build_c5.py -- iter=N tag=beco [foto=...] [capa=...] [texto1=...] [texto2=...] [quadros=...] [pct=50] [spp=24]`

## Mapa de reações (áudio Sweet, 40–48 s; drop em +5,23 s = quadro ~158)
| Canal | Verbo |
|---|---|
| kick | soco de escala do cubo (3,5%), +luz do centro, tremor mínimo da câmera |
| caixa | flash dos filetes em volta da capa |
| hat | brilho das lascas (partículas) |
| baixo | luz do centro (ilumina o beco), fio da silhueta, empurrão radial das partículas |
| drop | clarão no impacto (com joelho), giro extra do cubo, câmera empurra para dentro, partículas abrem |

## Iterações
### iter01 (`renders/iterations/c5_iter01_beco.png`) — 3,3–3,8 s/quadro a 50% (540×960), 24 spp, GPU; build 11 s
Funcionou de primeira: profundidade e movimento voltaram (a câmera entra no beco, a parede da direita passa perto), capa
legível nas faces, sem estourar o branco, luz rosada da capa nas paredes, partículas em vários planos.
Diferenças encontradas -> correção (iter02):
1. Cubo no MEIO do quadro e, no fim do dolly, grande demais: o texto cruza a base do cubo (quadro 232). -> câmera mira 0,62 m abaixo do cubo (cubo no terço de cima, como no exemplo) e distância final 6,5 -> 7,2 m.

### iter02 (`c5_iter02_beco.png`) — 3,3–3,8 s/quadro
Cubo no terço de cima e texto livre. Diferenças -> correção (iter03):
1. No fim do dolly um objeto perto da foto (lixeiras à direita) fica enorme e borrado (a câmera chega a ~0,5 m dele). -> `perto_min_rel` 0,22 -> 0,35 (o mais perto da foto fica a 3,4 m).
2. O cubo parece "colado": as bordas acesas não têm halo, a luz quase não aparece no chão. -> glare BLOOM no compositor (limiar 1, força 0,35) e luz do centro 600 -> 900 W (+ baixo 900 -> 1300, kick 700 -> 800).
3. Nenhum quadro no IMPACTO do drop. -> quadros 12, 70, 130, **160**, 196, 236.

### iter03 (`c5_iter03_beco.png`) — 3,3–4,8 s/quadro
Capa nítida e de pé nas duas faces visíveis (créditos e "TOO SWEET" legíveis no quadro 196 a 540×960), moldura só nas bordas,
branco sem estourar; drop (160) com clarão rosa e partículas abrindo. Diferenças -> correção (iter04):
1. As lascas parecem confete de papel rosa (emissão alta e chapada), não metal: brigam com a capa. -> emissão 0,4 -> 0,06, hat 6 -> 2,5, metal mais claro e polido (rough 0,3 -> 0,18): passam a refletir a luz do cubo.
2. Conferir com uma segunda foto (pedido): `pexels-lukas-rodriguez-1845331-17848588.jpg`.

### iter04 (`c5_iter04_beco.png`, `c5_iter04_foto2.png`) — 3,3–4,9 s/quadro
Lascas passaram a ler como metal escuro (refletem a luz rosa do cubo). Segunda foto (rua com faixa "STOP") funcionou sem
ajuste (lente da foto recalculada 40,8 mm, centro girado 3,1/6,0 graus). Diferença -> correção (iter05):
1. Texto sobre chão claro/faixas da rua perde leitura. -> faixa escura em degradê atrás do texto (`C5_Texto_Base`, opacidade 0,55, presa à câmera).

### iter05 (`c5_iter05_beco.png`, `c5_iter05_foto2.png`) + vídeo `c5_iter05_video_beco_sweet.mp4`
Folha final para avaliação; vídeo de 8 s (Sweet 40–48 s, drop em +5,23 s) a 540×960, 24 spp: 240 quadros em 844 s (3,52 s/quadro), 3,2 MB. Áudio conferido com `aud.Sound`: 384000 amostras a 48 kHz = 8,0 s (o campo `length` devolve amostras, não segundos).

## Limites honestos
- A foto continua sendo um relevo 2.5D (IA Small): objetos muito perto esticam quando a câmera entra; contido com `perto_min_rel` 0,35 e seguidor 30% no avanço.
- A luz do cubo ilumina paredes e chão pelo material da foto (difuso + bump), mas não há reconhecimento de fontes de luz da foto (fila: análise da foto).
- O chão "com relevo" é o da própria foto (sem chão 3D nosso); sem sombra/reflexo do cubo no chão perceptível.
- Áudio de teste = Sweet; a faixa da capa (Too Sweet) não foi localizada nas pastas autorizadas.
- kick/caixa individuais usados com ganho moderado (o detector ainda não passou a meta; a grade não foi usada aqui).
- Texto em fonte padrão do Blender (Bfont); fonte da marca é parâmetro a definir. Layout do texto em `c5_texto.LAYOUT/BASE` (mover para params na próxima).
- Tempo: build ~11 s (IA de profundidade incluída); 3,3–5,3 s/quadro a 540×960/24 spp na GPU (OptiX).

## Próximos passos
1. Avaliação do usuário (folha iter05 + vídeo). 2. Resolução cheia 1080×1920 só na versão aprovada. 3. Análise da foto -> luzes por grupo. 4. Fonte do texto e tema por parâmetro.

### iter06 (`c5_iter06_beco.png`, `c5_iter06_video_beco_toosweet.mp4`) — faixa da própria capa
O usuário indicou `reference/Audio Reference/TOO SWEET [SAMPLE].mp3` (substitui o limite "não localizada" acima). Análise
em `lab/export/TOO_SWEET__SAMPLE.full.v02.json` (124 BPM, drop 13,13 s); `c5_params.AUDIO` passou a apontar para ela
(trecho 7,9–15,9 s, drop em +5,23 s). 240 quadros em 836 s (3,48 s/quadro); áudio de 8 s dentro do mp4. Sincronia ainda
não conferida de ouvido. O detector padrão marcou 122 kicks em ~74 tempos (baixo somado ao kick).

### iter07–09 — luz a partir do reconhecimento da foto (pedido 1 do usuário)
`c5_fontes.py`: lê `lab/c5/<foto>_plano.json` (roda `c4_analise.py` se faltar), acha cada fonte na malha da Foto3D por raio da
câmera da foto e cria uma luz que segue a foto; canal do plano -> sinal (kick, caixa, hat). Parâmetros em `c5_params.FONTES`.
Prova: `c5_fontes_folha.py -- <png>` -> `c5_iter08_fontes_da_foto.png` (nenhum | kick | caixa | hat), beco, 11 luzes.
Vídeo: `c5_iter09_video_luz_da_foto.mp4` (Too Sweet; lascas com menos brilho). Limites: erros da análise passam para a cena;
fontes atrás do cubo ficam escondidas; testado só no beco (a segunda foto não foi refeita com as fontes).

### iter10–18 — distorção da foto (reclamação principal do usuário)
Causas achadas: bump + especular das nossas luzes sobre malha irregular ("plástico derretido"); relevo tirado da textura;
profundidade da IA não plana (cerca e barris ondulando no drop). Medidas: `estudo_retas.py` (13 retas) enganou (0,00 px com
imagem torta); `estudo_ondula.py` (resíduo de homografia local, px em 1080x1920) é a que acompanha o olho.
Tentativas: sem bump/brilho (`TEMA foto bump=0`, `CENA spec=0`) -> planos por partes (`c5_planos.planifica`, abandonado) ->
caixa de planos (`c5_planos.caixa`; região circulada 26,6 -> 5,5 px, ainda inclinava postes). Todas reprovadas.

### iter19–21 — modo FIEL e porta medida
A foto acompanha a translação da câmera (fol=1) e o movimento vem de zoom de lente + panorâmica parcial (homografias):
0,00 px. `c5_receita.py` classifica a cena (pleno/médio/contido) e `porta()` só mantém paralaxe se p90 <= 1 px e <= 1% das
janelas > 3 px. Em 14 fotos: 1 paralaxe (praia), 13 fiel. Vídeo `c5_iter20_video_fiel.mp4` (aguarda avaliação).
Preço: sem paralaxe dentro da foto; volume vem do cubo, partículas e luz. Recuperar volume = recorte de objetos em camadas
(modelo de segmentação: licença + dupla autorização do usuário).

### iter22–23 — refino por foto (`c5_assunto.py`, parâmetros em `c5_params.ASSUNTO`)
- Assunto: saliência sem modelo (cor que destoa + detalhe, peso no meio). O cubo escolhe altura (0,27 a 0,60 da tela) e
  escala (0,90 / 0,78 / 0,66) cobrindo menos o assunto, com custo por encolher e por sair do padrão.
- Luz: só a luz que tinge a foto se adapta (cena neutra -> quase branca; colorida -> 35% do matiz da foto); moldura e
  partículas seguem a cor da capa.
- Cena de teste: `estudo_receitas.sh` (`ITER=NN bash ...`), mosaico `c5_iter23_mosaico_14fotos.png`.
- Limites: o tamanho máximo do cubo caiu de 1,0 para 0,90 em todas as fotos, inclusive o beco; a pegada do cubo é uma
  estimativa fixa (não mede a projeção real); partículas escuras parecem sujeira em céu claro; a face lateral repete a capa.
  Só quadros do drop conferidos; sem vídeo com o refino.

### iter25–26 — fagulhas e área útil medida
- Fundo claro (luminância do alto da foto): partículas menores e acesas (`ASSUNTO claro/fagulha_*`). Antes/depois em
  `c5_iter25_particulas_antes_depois.png` (3 fotos).
- `c5_assunto.cabe`: projeta os 8 cantos do cubo ao longo do clipe (zoom, kick, drop) e encolhe se sair da área útil.
  Em 2 fotos testadas o cubo já cabia (x 0,16–0,84; y 0,07–0,44), perto da estimativa (0,66 x 0,36).

### Hierarquia do kick na animação (`c5_audio.hierarquia`, `AUDIO['kick_grade']`)
Em trecho 4x4 (kick em ≥ 60% dos tempos do drop), ataque a mais de 2 quadros do tempo reage com 35% da força; em batida
quebrada nada muda. É escolha de ANIMAÇÃO: o detector não foi ajustado e não há medida de acerto (ISSUE-2026-12-05-02).
Too Sweet 7,9–15,9 s: 10 ataques, 3 fora da grade, todos antes do drop. Falta ver e ouvir em vídeo.

### iter28–29 — enquadramento no modo fiel (achado do estudo)
No drop só ~73% da largura aparecia. Lente começa em 0,91x e o zoom ficou 0,12/0,10/0,08 (`CENA zoom_fiel`): ~93% no
início e ~80% no drop; sem borda preta em carro e rua. Partículas 1600 -> 1100 e fagulha só a partir de luminância 0,24
(em foto escura pareciam confete).

### iter31 — posição escolhida pelo usuário + cabeçalho
Pedido do usuário: cubo CENTRALIZADO por padrão, com opção `posicao=acima|centro|abaixo` (`POSICAO` em `c5_params`);
a detecção do assunto fica como `posicao=auto`. Cabeçalho do Reel (`artista=`, `titulo=`, `CABECALHO`). Prova
`c5_iter31_posicoes.png`. Projetos prontos para abrir: `blender/abrir/` (local, fora do Git).

### iter35 — ajustes do usuário em `1_cubo_com_capa`
Fio externo do cubo desligado (`CUBO fio=False`); estrela do cabeçalho gira devagar no horário (30°/s); globo em arame
(icosfera nossa, 42 nós) girando 360° no rodapé (`c5_texto.GLOBO`); rodapé subiu para abrir espaço. Versão para abrir:
`blender/abrir/1_cubo_com_capa_v2.blend` (a original ficou intacta, o usuário a tinha aberta com mudanças não salvas).
Imagem de banco de imagens enviada como referência não foi usada: só a ideia (esfera de arestas e nós).

### iter37–39 — desfoque do cenário e formato 16:9 (pedido do usuário)
- `c5_desfoque.py` (`DESFOQUE base=0.88 foco=0.85`, arg `desfoque=0..1`): só a foto borra (mistura com cópia borrada);
  abre o foco nos impactos. `render_reel.py` desfoca o quadro todo nos cortes e no meio dos trechos.
- `formato=16x9`: cabeçalho e rodapé viram grupos presos às bordas (`c5_texto.formato`), capa/cartões menores, cubo
  x0,72, partículas x0,65. As fontes de luz da foto passam a usar o recorte do plano (9:16) em qualquer formato.
- Projetos: `blender/abrir/4_reel_9x16.blend` e `4_reel_16x9.blend`.

### iter41–54 — câmera de cinema, sombra explícita e desfoque só no fundo (pedidos do usuário, noite de 12-07)
Pedidos: tremor/pitch/yaw com textos estáticos; cubo vindo de trás e 10% menor; luz e sombra explícitas no chão;
desfoque bom, só no FUNDO, ligado ao kick 1 e durando 1 s; **nenhum render de vídeo até o .blend estar aprovado**.
- `c5_cinema.py`: câmera de mão (`MAO`), tremor no impacto/kick, desfoque de movimento; cubo chega do fundo da foto
  (`CUBO entrada_m/entrada_s`, distância limitada por raio na foto). Cubo ~11% menor na tela (`escala_fixa=0.72`).
- `c5_sombra.py` (`SOMBRA`): refletor que acompanha o cubo, com molde invisível (shadow linking), joga poça de luz e
  sombra no que está logo abaixo. Chão (normal para cima) = sombra recortada; superfície de frente (carro) = difusa.
  Luz interna do cubo reduzida para não lavar a sombra; foto com emissão 0,22.
- `c5_lente.py` (`LENTE`) **substitui** `c5_desfoque.py`: padrão nítido; no kick do tempo 1 a cada 4 compassos
  (7,0 / 14,8 / 22,5 s no Reel) o FUNDO ganha bokeh oval por 1 s, calculado pela profundidade (no máximo ~45% da foto).
  `a_cada=1` liga em todo compasso; `desfoque=0` desliga.
- Tentativa descartada no caminho: profundidade de campo real da câmera (desfoca também o primeiro plano).
- Faixas escuras atrás de cabeçalho e rodapé (legibilidade no 16:9). `render_reel.py`: sem borrão de zoom nem desfoque
  do quadro inteiro (ficam vazamento de luz e clarão), com grão e vinheta.
- Projetos: `blender/abrir/5_cine_9x16.blend` e `5_cine_16x9.blend`. Quadros: `renders/iterations/c5_iter52_reel.png`,
  `c5_iter54_reel_h.png`. Sem vídeo, a pedido.
- A conferir tocando no Blender: força do tremor, ritmo do desfoque e a sombra durante o giro.

### iter55–56 — sombra em outras fotos (heartbeat 23h40)
- A faixa do rodapé aumentada para o 16:9 encobria a sombra no 9:16: agora o retrato usa `BASE_RETRATO` (faixa baixa).
- Sombra/poça visível em beco, carro (`pexels-cicero...`) e lua (recortada, forte sobre a água). **Limite:** no galpão
  (`pexels-harsh...`), já cheio de feixes de luz, a poça quase não se destaca. Força por refletância do chão foi testada
  e descartada (o chão do galpão reflete mais que o do beco). Prova `c5_iter56_sombra_3fotos.png`.

### iter58–60 — um projeto, dois formatos; profundidade de campo da câmera (usuário, 12-08 ~00h)
Pedidos: sombra menor e centralizada; **usar só o Depth of Field**; 16:9 **no mesmo projeto** (o app entrega YouTube e
Reels juntos, além de PNG); ciclo no kick 1: fundo desfocado -> nítido -> cubo+legendas desfocados -> nítido -> repete;
**não enviar render, só o link do .blend**.
- `blender/abrir/6_projeto_9x16_e_16x9.blend`: cenas `9x16_Reels` e `16x9_YouTube` (menu de cena no alto do Blender).
  Compartilhados: cubo, partículas, luzes do cubo e animação. Por cena: câmera, foto 3D, legendas, sombra, brilho.
  `formatos=9x16,16x9` (padrão os dois); `foto_h=` para usar outra foto no 16:9; `render_reel.py ... cena=<nome>`
  (parâmetro novo, ainda não renderizado).
- `c5_lente.py` reescrito: DOF da câmera; legendas no plano do cubo (por isso a foto 3D é afastada em torno da câmera,
  sem mudar a imagem, com cópia da luz do cubo só para ela). O bokeh por textura foi removido. `LENTE ciclo=`.
- 16:9: a câmera abre a lente (o cubo é o mesmo) e a foto sobe no quadro (`CENA sobe_h`) para o chão aparecer.
  **Limite:** foto em retrato no 16:9 é um recorte; com foto horizontal (`foto_h=`) fica melhor.
- Sombra: centrada (a luz gira com a câmera) e menor (`SOMBRA molde=0.72`).
- A conferir pelo usuário no Blender, de preferência em *Rendered*; a prévia de material pode divergir.

### iter61–62 — layout por formato (usuário, 12-08)
Globo 20% menor nos dois; 9:16: faixa do rodapé de lado a lado até a borda. 16:9: legendas nas extremidades (margem
segura ~5,5%), fontes -20%, cubo -10% (lente), capa -20%, sem faixa (`c5_texto.DEITADO`, `ASSUNTO horizontal`).
Projeto vigente: `blender/abrir/7_projeto_9x16_e_16x9.blend`. Visto nos quadros: sem a faixa, o rodapé do 16:9 perde
leitura quando passa sobre a poça de luz.

## iter63–65 (2026-12-08): sombra proporcional ao cubo
Pedido: sombra muito pequena e luz estranha (visto no 16:9 em tamanho cheio). Causa: molde de tamanho fixo, sem contar
que o chão fica 1,5–1,6x mais longe que o cubo. Agora `c5_sombra` calcula o molde por formato (`SOMBRA['tamanho']` =
alvo relativo ao cubo na tela), poça mais larga e de borda suave. Medido no quadro 340 (render com e sem o molde):
largura 0,6 → 1,01 (16:9) e 0,87 (9:16) do cubo, centrada, escurece ~59%. No 9:16 ainda lê fraca a olho (a parte de
baixo cai atrás da faixa do rodapé). No 16:9 o brilho de um poste cobre o fim do título.
Projeto vigente: `blender/abrir/9_projeto_9x16_e_16x9.blend`.
