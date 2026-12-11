# TPL20 — artefato_alien v2 (2026-12-10, EXPERIMENT)

Pedido: crítica do usuário (12-10) ao T4c ("cubo com 4 cubos e fragmentos não se parece com a referência"): cubão
FRAGMENTADO EM CUBOS MENORES; no drop "explode" CONTIDAMENTE, vários cubos flutuando e girando, sutis, reagindo ao
áudio e VOLTANDO À ORIGEM. Histórico lido: `2026-12-08_PEDIDO_cabeca_e_cubos.md` (pedra/vidro opaco, cubinhos de
tamanhos diferentes, chanfro reto só nas arestas externas do cubão, luz interna pulsando, drop abre sem explodir).

## O que as referências mostram de cubos (técnica, não estética) — lido ANTES de modelar
1. ref_3: um cubo único feito de centenas de peças pequenas e alongadas de tamanhos variados, relevo irregular na face.
2. ref_3/ref_5: luz vindo de DENTRO, vazando pelas fendas entre as peças (a luz é o desenho, não as arestas).
3. ref_5: blocos de vários tamanhos encaixados, alguns salientes; pequenos fragmentos-cubo soltos flutuando ao redor.
4. ref_5: brilho quente no núcleo/base, material fosco-vítreo opaco, chão escuro com reflexo; fundo preto simples.
5. ref_2/ref_4: (cubo de fio de luz / painéis de vidro) — não usados; o pedido corrigido é pedra/vidro sólido opaco.

## Antes -> depois
| | antes (T4c refino 12-10, REPROVADO) | depois (v2) |
|---|---|---|
| Herói | cubo grade 8 + 4 satélites girando + 8 blocos de fratura | UM cubão de **373 cubinhos** (4 tamanhos: 4/3/2/1 células, grade 12), casca encaixada |
| Material | pedra verde/roxa com veios emissivos | pedra/vidro fosco OPACO cinza dessaturado (rugosidade com ruído, verniz leve) |
| Luz interna | cubo emissivo grande | núcleo branco-quente + **brilho nas frestas** (emissão = (1-AO)², pulsa com o núcleo) |
| Chanfro | 12 arestas | 12 arestas da silhueta só (peças de aresta cortadas); demais sem chanfro |
| Drop | 8 blocos abrem | dispersão limitada por cubinho (0,08–0,70 × lado, maioria perto do mínimo), gira e flutua, VOLTA |
| Cena | grade LED, 3 feixes, faíscas, glitch | piso molhado discreto, névoa baixa, contraluz fria fraca, chave suave; nada mais |

## Como funciona (arquivos)
- `scripts/blender/lab_tpl20/core_artefato.py` (novo): `ART` (todos os parâmetros), `divide()` (generaliza
  build_t4c.divide para 4 tamanhos), `pedra()`, `artefato()`, `_reacoes()`, `nucleo()`. Reusa `E.cubo` e
  `E.chanfra_cubao` de core_evolucao.
- `fam_evolucao.py`: `_t4c` refeito (só ambiente + chamadas); `REACOES['t4c']` reduzido a névoa/contraluz.
- Cada cubinho: `pos = origem + k²·a + b²·deriva + e·(D·dir + F·sin(frame·w+φ)) [+ h·tremor·sin] [+ c²·saída]`;
  `giro = e·(e·G + F·sin) [+ c²·Gc]`. `e` = envelope de drop da sua CASCA (5 cascas, objeto `Art_Ctrl`,
  `env_j = 1-(1-max(0,drop-lim_j)/(1-lim_j))³`). Tudo é função do valor ATUAL dos canais: **sem integral**;
  canais em zero -> origem exata (custom prop `org` em cada cubinho para medir). Drivers são "simple expression"
  (< 256 caracteres; funcionam headless e ao reabrir o .blend sem autoexec).
- Verbos: kick = respiro radial curto (0,035 L); baixo = deriva lenta (0,025 L); hat = tremor fino (45 % dos cubos,
  0,006 L); caixa = 12 % dos cubos giram até 28° e saem meia peça; drop = dispersão por cascas (cantos/arestas e
  pequenos soltam antes), giro atrasado (e²) até 40°, flutuação suave.

## Provas (renders/iterations, Cycles 96 amostras, 50 %)
- `tpl20_artefato_alien_calma.png`, `_drop.png`, `_estados.png` (1_calma..6_drop, 3×2), `_9x16.png` (calma | drop).
- `tpl20_artefato_alien_ciclo.png`: `tpl_animar` TOO_SWEET__SAMPLE t0=9 seg=10 avanco=1.5; quadros
  112 (caixa) / 124 (calma antes) / 127 (impacto do drop, 13,2 s) / 133 / 142 / 154 / 172 / 205 (de volta).
- Medição final (desvio da origem, L = lado do cubão): q124 0,000 L | q126 (pico) média 0,23 L, máx 0,75 L,
  giro máx 49° | q142 0,15 L | q154 0,07 L | q172 0,03 L | q205 0,017 L (máx 0,06) | q240 0,010 L (máx 0,018,
  só baixo/kick do trecho). Retorno visual ~2,5 s após o impacto.
- Tempo: montagem 0,5 s; quadro 16:9 50 % Cycles 96: 10–22 s (drop mais caro); 9:16 ~22 s.

## Limites / o que continua fraco
- **Subida do drop em 1 quadro**: o canal `drop` do analisador é impulso (salto 0->1). Suavizar a subida exige um
  canal de envelope com ataque no `tpl_animar` (pedido de núcleo; não editei).
- Durante a seção de drop o `baixo` fica alto (~0,7): o cubo fica levemente "respirando" (~0,02–0,03 L) até o
  baixo cair; volta exato quando os canais zeram.
- Hat (tremor fino) não aparece em quadro parado (estado 4 = calma); só em vídeo.
- Brilho das frestas é uniforme (parece grade de luz em calma); pode-se variar por peça ou reduzir `fresta_ganho`.
- Em 9:16 o herói fica pequeno no quadro (câmera 17 m / 40 mm); ajustar se o usuário pedir.
- Vídeo não renderizado (só quadros, conforme regra).
