# TPL20 — refino das hélices (helice_dna, helice_fita) — 2026-12-10 — EXPERIMENT

Arquivos editados: `scripts/blender/lab_tpl20/fam_helice.py`, `core_helice.py` (núcleo, params, build e animar intocados).
Provas (renders/iterations, EEVEE 32 amostras, 50%): `tpl20_helice_dna_calma/drop.png`, `tpl20_helice_fita_calma/drop.png`,
`tpl20_helice_dna_drop_9x16.png`, `tpl20_helice_fita_drop_9x16.png`, `tpl20_helice_fita_6estados.png`, `tpl20_helice_animacao_prova.png`
(3 quadros do REEL_GPR001 t0=20 s, 4 s: DNA em cima, fita embaixo).

## Antes -> depois
| Item | Antes | Depois |
|---|---|---|
| Contas (DNA) | 58 pares, 0,31 m, transmissão 0,2 => crescente escuro | 72 pares, ~0,5 m (variação de tamanho, 12% maiores), SEM transmissão: base tingida + subsurface leve + verniz, rugosidade variável por conta (atributo `var`) + ruído, emissão interna (núcleo + halo de borda) |
| Densidade DNA | 3,6 voltas, 22 m, esparsa | 5,5 voltas, 24 m, R 2,3: dupla hélice densa e legível |
| Ligações | degraus metálicos finos | bastões LED coloridos por fio (estouram na CAIXA), nó central pérola, espinha cromada, traços finos cruzados a cada 2 pares |
| Brilho que corre | 16 fatias de material por fio (degraus, 32+ materiais) | pulso contínuo calculado em nós por `tpos` do vértice + driver `onda` (2 pulsos por hélice); só 4 materiais |
| Fita | perfil fino, LED central, sem espelho | fita LARGA (2,3 m de largura x 0,32 de espessura) em nó de trevo real, perfil de 8 pontos: faces em CROMO, bordas emissivas bicolores (luz/alt), bevel 3 segmentos com arestas vivas marcadas |
| Ambiente | mundo uniforme escuro (metal sem o que refletir) | `mundo_estudio`: manchas de "luz de palco" + horizonte, visíveis SÓ para raios glossy (câmera, luz difusa e névoa veem fundo escuro) |
| Cena | feixes quase invisíveis, câmera alta | feixes 150–220 kW (visíveis), névoa mais densa, luz de área ao fundo (recorta a plateia), câmera a 1,25 m, plateia a partir de y=3,5 (faixa de chão molhado visível), bloom do Glare ajustado só nesta família |
| 9:16 | só drop provado, DNA | provado nos dois; fita com escala 0,65, DNA 0,62 |

## Mapa canal -> verbo (estados bem diferentes)
- kick: torção (shape key `torce`) + soco de escala; caixa: bastões/traços (DNA) e bordas (fita) estouram; hat: metade dos feixes; baixo: fumaça sobe + névoa (+ borda da fita); onda: pulso corre; drop: abre/desenrola + contas soltas + tudo acende.

## Medido
- Montagem 0,7 s (DNA, ~200 k faces) ; render 960x540 32 amostras 3–4 s/quadro (7 s o drop da fita); animação 40%: 1,3–1,8 s/quadro (primeiro quadro 3,5 s).
- Animação testada com `tpl_animar` (REEL_GPR001): os 3 quadros mudam (pulso, torção, câmera) nos dois.

## Limites (honestos)
- Contas DNA ainda parecem esferas lisas iluminadas; o "vidro" é sugerido (verniz + emissão), sem refração real: de perto/4K precisa de Cycles para ficar fotográfico. Não testado Cycles.
- Fita: no calma/kick/caixa/hat/baixo os estados diferem pouco entre si (brilho/torção sutis); o drop é a única mudança grande. Névoa roxa ainda uniforme.
- Reflexo da hélice no chão molhado praticamente não aparece (câmera baixa vê só a faixa do primeiro plano); aparece o das luzes/celulares.
- DNA no drop corta levemente nas laterais em 16:9. Escalas 9:16 por tentativa (sem medida de enquadramento por script).
- Sugestão ao núcleo (não feita): `render_setup` expor Glare (hoje alterado via `_bloom` em `fam_helice`).
