# TPL20 — famílias HÉLICE e EVOLUÇÃO (2026-12-10) — EXPERIMENT

Rodar: `blender -b --factory-startup --python scripts/blender/lab_tpl20/build_tpl.py -- id=<id> formato=16x9|9x16 estado=<1_calma..6_drop> png=<abs.png> pct=50 amostras=32`.
Nada do núcleo (`tpl_core`, `tpl_params`, `build_tpl`, `fam_aneis`) nem dos `lab_t*` foi editado.

## Arquivos novos
| Arquivo | Papel |
|---|---|
| `lab_tpl20/core_helice.py` | material `conta` (vidro denso, emissão interna por Layer Weight, rugosidade por ruído, verniz, microrelevo); `Montador` (uma malha + shape keys `abre`/`torce` com driver); `plateia` (silhuetas instanciadas, ~30% com celular); `spot` (feixes); `fumaca` (volume com ruído que cresce para cima) |
| `lab_tpl20/fam_helice.py` | `helice_dna` (dupla hélice de contas + degraus metálicos) e `helice_fita` (fita em nó de trevo, perfil retangular com faixa LED nas duas faces, bevel). `GEO` e `REACAO` em dict |
| `lab_tpl20/core_evolucao.py` | `carrega` (executa os módulos antigos sem copiar), `agua` (lâmina com reflexo + light probe plano, ondulação por driver), `feixe`, `fita_led` (LED sequencial), `faiscas` (escala 0 fora do drop), `glitch` (dispersão cromática no compositor pelo drop); **cópias** de `build_t4c.py` (`pedra`, `cubo`, `chanfra_cubao`, `divide`, `artefato`) com origem marcada |
| `lab_tpl20/fam_evolucao.py` | despacha por `spec['base']`; `REACOES` = mapa canal → verbo diferente por template |

## Mapa canal → verbo
| Template | kick | caixa | hat | baixo | onda | drop |
|---|---|---|---|---|---|---|
| helice_dna / fita | torção (shape key) + soco de escala | — | metade dos feixes | fumaça sobe + névoa | brilho corre pela hélice | abre/desenrola + contas soltas + feixes |
| galeria_agua (T3) | água ondula + laterais (T3) | feixes do teto + meio (T3) | filetes (T3) | fundo (T3) | LED na borda da água | faíscas + glitch + linhas |
| tunel_runico (T1) | onda de escala nos anéis + núcleo | fragmentos do portal | runas | luz grave, núcleo sobe, água | LED corre anel a anel | portal explode + faíscas + glitch |
| monolitos_fog (T2) | magma pulsa + núcleo | feixes | glifos | monólitos SOBEM + névoa | glifos em sequência pelo anel | casca de 20 painéis explode + faíscas |
| artefato_alien (T4c) | veios A + luz | satélites pulsam | veios C + feixes | veios B | grade do chão corre para fora | 8 blocos ABREM + faíscas + glitch |

## Reuso
- T3: `01_arquitetura`, `02_simbolo` (capa local `reference/capas/GPR001_too_sweet.png`; sem ela, marca provisória), `03_luzes` executados como estão. O `04_camera_render` foi trocado pelo `render_setup` do TPL20 + câmera equivalente (mesma posição/shift).
- T1: `01`–`06` executados como estão (tema com a paleta trocada); `07_reacoes` (keyframes por análise) foi **reimplementado por drivers** sobre os mesmos props (`glow`, `heat`, `sep`) e as mesmas forças de `t1_params`.
- T2: só existiam params/lib/signals (handoff S2_T2). A cena foi montada aqui a partir do `mono_layout`, artefato e cores de `t2_params` (versão simplificada: placas em grade, sem Voronoi/glifos por Boolean).
- T4c: `build_t4c.py` é script de execução direta (precisa do `.blend` local e do C5): funções copiadas; ambiente = galeria do T3 sem o suporte da capa, tema `cobalto_acido`; câmera do T4c (az −12°, el 19°, 50 mm).

## Provas (renders/iterations, 960×540 ou 540×960, EEVEE 32 amostras)
`tpl20_<id>_calma.png` e `tpl20_<id>_drop.png` para os 6; `tpl20_helice_dna_drop_9x16.png`, `tpl20_helice_fita_drop_9x16.png`.
Tempo por quadro (50%): 3–13 s na hélice; 3–21 s nas evoluções (montagem 0,1–1 s).

## Limites honestos
- Só quadros parados por estado; **animação/vídeo não verificados** (drivers dão a reação, mas não há envelope/mola: a suavização fica a cargo do sinal no AUDIO_BANDS).
- `artefato_alien` e `galeria_agua` no drop ficam carregados (lamelas do T3 muito claras): risco de "cena cheia".
- `monolitos_fog`: herói pequeno no quadro; o anel de pedra em primeiro plano pesa; placas em grade (não Voronoi).
- Contas da DNA mostram um crescente escuro (refração do EEVEE); não resolvido.
- 9:16 só provado na hélice; o `glitch` (driver em nó do compositor) funcionou no render, não testado em vídeo.

## Mudanças sugeridas no núcleo (não feitas)
- `tpl_core.luz` aceitar `SPOT` (abertura/blend) — hoje duplicado em `core_helice.spot` e `core_evolucao.feixe`.
- `render_setup` expor um gancho para nós extras do compositor (o glitch procura o Glare/Output pelo tipo).
- `K.driver` testa canais por substring (`'base' in expr`): funciona, mas é frágil para nomes futuros.
