# Handoff 2026-12-12 (frente C): Grão, Raios, Pixelate, ritmo 1080×1920 e render por faixa

Sessão pedida pela principal (dono aprovou Líquido, Glow+Sombra e Scanlines). Continua `2026-12-12_HANDOFF_efeitos_fxlab_paridade.md`. Sem push.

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
- Falta para produção: repartir o `result.json`/progresso, retomar parte que falhou, e definir se a análise é calculada uma vez e compartilhada (`ZENTRAW_CACHE_ANALISE`).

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
