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
