# HANDOFF — Frente S2 (T2 "Terreno de monólitos e símbolos") — 2026-12-05 — PAUSADA

**Status:** EXPERIMENT, interrompida pelo coordenador (o usuário passou a prioridade para a detecção de áudio). **Nenhum render feito.** Nada em `renders/iterations/T2_*` e nenhum `.blend`.

## O que existe (commitado localmente)
- `scripts/blender/lab_t2_monolitos/t2_params.py` — TEMAS (`indigo_magma` base; `rubro_jade` variante com paleta e FORMAS trocadas: prisma 6→3 lados, anel 8→6, anéis do artefato 7/9/12→5/6/8), PARAMS completos (terreno de placas, 14 monólitos em 2 anéis, artefato, atmosfera, câmera em órbita com 3 planos + plano de drop, reações, render) e SONGS (psycho, heyya, usher, idaho, snap [Space & Time], mambo).
- `t2_lib.py` — cópia do `t1_lib.py` (coleções, construtor de nós, `bake` por `foreach_set`); interpolação padrão LINEAR (dados por quadro; sem custo de alças).
- `t2_signals.py` — cópia adaptada do `t1_signals.py`: trecho automático pela **maior subida de energia** numa fronteira de seção/`phrase_4/8` (as faixas longas só têm `main`), "entrada forte" (drop rotulado ou essa subida) que aciona o verbo de drop, cortes `phrase_8` com fallback `phrase_4`, `chord_change` opcional, energia lenta (calmaria → névoa). Testado headless nas 6 faixas (resumo abaixo).
- `assets/textures/t2/t2_pedra_cimento_escuro.jpg` (4,2 MB) + `ORIGEM.md` — cópia de `F:\FREEPIK\IMAGENS\OVERLAYS - TEXTURES\GRUNGE\crack-dark-distressed-distress-cement.jpg` (detalhe fotográfico em projeção Box para monólitos/placas). Megascans da FAB LIBRARY descartados (atlas de cena, não tileáveis).
- `lab/export/SNAP_RHYTHM_TEST.full.v02.json` (LOCAL, `lab/` é ignorado pelo Git) — gerado de `C:\Projetos\SpaceAndTime\reference\SNAP RHYTHM TEST.wav` (191,6 s; análise 61 s). É o único JSON com `chord_change` (69 eventos) e tem seções breakdown→drop.

## Trechos escolhidos pelo carregador (10 s, 30 fps)
| chave | t0 (s) | entrada | kicks/snares/hats no trecho |
|---|---|---|---|
| psycho | 5,18 | subida de energia em 8,18 | 30/12/41 |
| heyya | 12,11 | subida em 15,11 (+0,47) | 40/10/7 |
| usher | 117,19 | drop rotulado 120,19 | 8/5/26 |
| idaho | 72,60 | subida em 75,60 | 26/7/23 |
| snap (S&T) | 19,53 | drop rotulado 22,53 | 27/21/20 (+5 trocas de acorde) |
| mambo | 6,79 | drop 9,79 | 18/4/25 |

## Desenho planejado (para retomar) — mapa canal → verbo
- **kick** → artefato `scale_punch` (mola 3,2 Hz, ζ 0,4) + luz principal pulsa; **onda de luz** no plano de magma sob as placas (`wave_r = vel·(t − t_kick)`, amplitude com queda exponencial; atributos de objeto lidos no shader).
- **snare** → ~22% das placas (sorteio por evento, raio 17 m) **saltam e inclinam** com atraso por distância (onda de choque 34 m/s), mola 2,6 Hz; a base lateral da placa acende (atributo `crack`) = "rachando".
- **hat** → símbolos **cintilam em sequência** (perseguição angular pelos monólitos, queda 85 ms).
- **baixo** (`bass_env` + `bass_midi`) → monólitos **sobem/descem** do chão (mola lenta 0,85 Hz), peso por classe de altura da nota; luz grave magenta sob o artefato.
- **leads** (`lead_env`, `leads_chroma`) → cor dos símbolos = média da paleta de 12 classes ponderada pelo chroma^2,5; brilho pelo `lead_env`.
- **chord_change** → rotação suave da paleta (passo 3, 0,6 s); ausente → paleta fixa.
- **downbeat** → empurrão de dolly; **phrase_8/4** → corte entre 3 órbitas (chaves extras em sub-quadros no corte para o motion blur não borrar entre planos).
- **entrada/drop** → 46 fragmentos do artefato explodem (×2,6 m) e voltam (mola 0,75 Hz) + plano de drop (24 mm, órbita rápida).
- **calmaria/breakdown** → densidade da névoa volumétrica sobe quando a energia lenta cai.
- Geometria: placas de Voronoi por recorte de semiplanos com fenda uniforme (deslocar o semiplano em gap/2), sementes com distância mínima crescente com o raio; monólitos com glifos próprios gravados por Boolean (aplicar via `new_from_object` do avaliado, sem contexto) e tira emissiva recuada no sulco, filha do monólito; artefato = coração icosaédrico emissivo + casca de 20 painéis triangulares com frestas (raios de luz na névoa) + 3 anéis poligonais com LED interno + fragmentos (casco convexo).
- Render: Cycles OptiX, 16 spp + denoise nas prévias, volume homogêneo (rápido), motion blur 0,5, DOF no artefato, compositor do T1 (Bloom/Lens/vinheta) e tira de áudio no VSE (copiar as funções de `lab_t1_tunel/08_render_pos.py` para a pasta do T2).

## Próximos passos (ordem)
1. Escrever `01_terreno.py`, `02_monolitos.py`, `03_artefato.py`, `04_atmosfera.py`, `05_camera.py`, `06_reacoes.py`, `07_render_pos.py`, `build_t2.py`, `render_t2.py` (folha de quadros) e `render_t2_video.py` conforme o desenho acima.
2. Prévia de quadros-chave 960×540 (checar GPU livre antes: o agente S usa a mesma RTX 4060) → `T2_iter01.png`.
3. Clipes de 10 s com áudio: psycho, heyya, usher, idaho, snap; variante `rubro_jade` com uma delas; 1 final 1080p (se passar de ~15 min, renderizar em duas metades).
4. Seção "T2" em `docs/TEMPLATES_CATALOGO.md` só quando houver render.

## Problemas/observações
- Os JSON antigos (8 faixas) não têm `chord_change`; reexportar com `run_export.py` para ganhar o canal (custo ~0,3× a duração).
- `music.sections` das faixas longas é quase todo `main` → a escolha de trecho por subida de energia é necessária (feita no carregador).
