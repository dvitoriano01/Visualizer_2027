# HANDOFF 2026-12-10 — LER PRIMEIRO NA RETOMADA
Junto com `docs/MAPA_DE_REUSO.md` (seção TPL20), `PENDENCIAS.md` e `2026-12-10_PLANO_AUTONOMO.md`. O handoff de 12-08 vale para C5/C6/T3/T4c.

## 1. Pedido vigente (usuário, 12-10 ~16h, pelo celular)
- Foco: **evolução dos templates 3D**; variar reações com áudios diferentes; criar **pelo menos 20 templates realistas** (nada de
  aparência plástica/amadora), **automatizáveis e refeitos headless no SaaS**, reaproveitando nossa biblioteca e códigos.
- Recursos pedidos: **água, fog, caos, LEDs reativos e sequenciais**, mesclados com reações no ambiente.
- Referências (12 imagens, locais em `reference/templates_20/`, ignorado pelo Git): túnel de anéis, corredor de LEDs, corredor de
  circuitos, 3 planetas alienígenas, lua + grade + notas (3), olho-esfera LED sobre plateia, mão e hélice holográficas.
  Regra CANON 12-03: só TÉCNICA; elementos, paleta e cenário são nossos.
- "UTILIZE NOSSA BIBLIOTECA" (FAB, Megascans, Freepik, nossos scripts) e "CONFIRA BLENDER CONECTADO".
- Modo: Normal com agentes (usuário pediu administrar agentes). Janela de 5 h em ~7% no início; semanal 1%.

## 2. Estado do Blender MCP
- `blender` (stdio, `uvx blender-mcp`) está **failed / Connection closed** nesta sessão; o Blender 5.2.1 do usuário (sem arquivo,
  aberto 16:10) ouve na porta 9876. Tudo aqui roda **headless** (`blender -b --factory-startup`), sem depender do MCP.
  Reconectar o MCP é ação do usuário (painel de MCP/conectores do app) ou autorização expressa para eu reconectar.

## 3. Fábrica TPL20 (EXPERIMENT) — `scripts/blender/lab_tpl20/`
- `tpl_params.py`: catálogo dos 20 templates (id, família, paleta, semente, flags), PALETAS, canais (kick, caixa, hat, baixo, drop, base,
  **onda**), GRUPOS e ESTADOS. Tudo trocável aqui.
- `tpl_core.py`: materiais PBR (metal escovado, painel, **piso molhado com poças**, água, emissivo reativo), `led_seq`/`expr_onda`
  (LED sequencial pela fase do compasso), `neblina` (volume reativo), `luz` (driver), `camera`, `render_setup` (EEVEE + raytracing +
  bloom; CYCLES opcional), `estado`.
- `build_tpl.py` (um template, estado, PNG/.blend) e `tpl_animar.py` (anima com a ANÁLISE de qualquer áudio de `lab/export`; trocar o
  áudio não muda cena nem material; câmera de cinema com dolly, tremor, empurrão no drop; salva .blend).
- Família feita por mim: `fam_aneis.py` (3 templates: ciano, magenta, âmbar). Quadros: `renders/iterations/tpl20_iter03/04/05_*.png`.
  Medido: ~2,6 s por quadro 960×540 a 32 amostras; ~1 s a 40% em animação.
- Contrato de família: `fam_<familia>.py` com `build(spec, formato) -> camera`. Quem adiciona família não mexe no núcleo.
- Entregues pelos agentes (12-10, só QUADROS PARADOS calma e drop; nenhuma animação verificada por eles): corredor+planeta, lua+esfera,
  hélice+evolução. Docs: `2026-12-10_TPL20_corredor_planeta.md`, `_lua_esfera.md`, `_helice_evolucao.md`. Folhas de comparação:
  `renders/iterations/tpl20_iter06/07/08_*.png`. Catálogo = 20 renderizando.
- **Avaliação minha (olhando as folhas):** BONS: corredores (violeta, circuito), lua_grade, lua_agua (melhor), tunel_runico, aneis.
  FRACOS: planetas (picos de poucos polígonos, planeta azul listrado artificial), esfera_cristal, helice_fita (fita fina), helice_dna
  (esparsa), esfera_olho (esclera lisa/laranja cartunesca), evoluções galeria_agua/artefato_alien (drop confuso), monolitos_fog (herói pequeno).
- Lote headless: `rodar_lote.sh <slug> <t0> <seg> <formato> todos` anima os 20 com a análise de um áudio e grava quadros em
  `lab/tpl20/lote/<slug>/` (resumo OK/FALHA). Resultado: ver §6.
- Uso: o agente Opus passou do teto (19 pontos contra 15). Janela de 5 h em 41% após os 3 agentes (12-10 ~16h50).

## 4. Limites conhecidos do TPL20 (aneis)
- As 3 variantes de anéis diferem só por paleta/semente/qtde: faltam variações estruturais (raio, raios, palco, água).
- O palco do fundo ainda é pequeno e escuro; falta HUD/legendas e saída 9:16 testada; sem partículas/poeira; sem vídeo ainda.
- Biblioteca (FAB/Freepik) ainda NÃO usada: preferência por procedural; usar só com registro de origem e licença.

## 5. Próximos (autônomo)
1. Integrar os relatórios dos 3 agentes; medir tempo por quadro e 9:16 de cada família.
2. Variações de REAÇÃO por template (mapa canal→verbo em `tpl_params`), testando 3 áudios (Sweet, Hey Ya, Mambo).
3. Vídeo curto com som (render_video_audio.py) só dos aprovados nos quadros; depois HUD/legendas (reuso `t3_legendas`/`c5_texto`).
4. Rotina headless única (`rodar_todos.py`) para o SaaS: lote de 20 × áudio × formato.

## 6. Lote headless (12-10 ~17h) — RESULTADO
`bash scripts/blender/lab_tpl20/rodar_lote.sh REEL_GPR001 20 4 16x9 todos`: **20/20 templates animam com a análise do REEL (4 s, quadros 8/60/116, 25%, 16
amostras) e renderizam sem erro, ~8–13 s por template** (montagem + animação + 3 quadros; log por template em `lab/tpl20/lote/`).
Prova visual de que a animação muda no tempo: `renders/iterations/tpl20_iter09_lote_animado_prova.png` (lua_agua e helice_dna, quadro 8 x 116: notas, grade,
hélice e câmera mudam). Só 2 dos 20 foram conferidos a olho; os outros 18 têm só "arquivo gerado" (conteúdo não verificado).
Não testado: mais de 1 áudio, 9:16 em lote, vídeo com som, Cycles, duração de 30 s.

## 7. Bibliotecas, addons e agentes (12-10 ~21h30; o usuário NÃO consegue interagir hoje: coordenação autônoma)
- Addons: Tech Cables 1.5.2 e Texture Wrangler 1.1.0 instalados no Blender do usuário (extensions.blender.org, **GPL-3.0-or-later**, gratuitos; manifesto
  verificado), mas **desligados** nas preferências; headless liga-se só na sessão (`addon_utils.enable(..., persistent=False)`, sem `--factory-startup`).
  **Regra do usuário: usar SÓ SE NECESSÁRIO.** O SaaS não depende de addon: bake na autoria, ativo em `assets/tpl20/`.
- Texturas (PRIORIDADE do usuário): em disco só há 1 conjunto PBR completo (`palm_bark_tiildgqu_4k`), 3 packs Megascans com texturas embutidas de glTF
  (canais empacotados), 1 JPG de rocha, Freepik OVERLAYS (grunge/vidro/metal, máscaras) e os 121 pacotes Quixel Bridge em formato Unreal
  (`.uasset`, 15 GB, ilegíveis fora do Unreal). Lacuna: faltam conjuntos PBR completos de rocha, concreto, metal sujo. Biblioteca `physicallybased`
  = valores físicos, não texturas; "User Library" do Blender (`Documents\Blender\Assets`) não existe em disco.
- Agentes ativos: cabos+texturas (Sonnet, `core_cabos/core_texturas`), evoluções T1–T4c (Opus, `fam_evolucao/core_evolucao`).
- Entregues e commitados: planetas (refino), hélices (refino), esferas (refino). Folhas `tpl20_iter10/11/12_*.png`.
- Avaliação minha das esferas: cristal agora tem facetas prismáticas legíveis; olho ainda lê como bola laranja brilhante (plástico) e a plateia é de bastões.

## 8. Fechamento da rodada TPL20 (12-10 ~22h)
- **Lotes headless (`rodar_lote.sh`)**: 20/20 OK com REEL 16:9 (4 s), 20/20 OK com Mambo 16:9 e 20/20 OK com REEL 9:16 (≤ 14 s por template; 3 quadros cada).
  Conferidos a olho só 3 quadros 9:16 (corredor_violeta, esfera_olho, planeta_azul: enquadram e leem bem) e 2 templates 16:9 animados; o resto é "arquivo gerado".
- **Projetos abríveis**: `blender/abrir/tpl20/<id>.blend` (20, estado drop, 16:9, estáticos; fora do Git).
- **Módulos novos**: `core_cabos.py` (7 conjuntos, procedural; ativos em `assets/tpl20/cabos/`; flag `cabos` LIGADA por padrão só no corredor),
  `core_texturas.py` (`pbr_de_pasta`, `rocha_lib`, `metal_sujo`, `concreto`; texturas 2K em `assets/third_party/tpl20/texturas/`, origem em `ORIGENS.md`).
  Tech Cables só liga headless e cobre malha hospedeira (não liga A a B): receita no doc; Texture Wrangler não usado.
- **Estado dos 20 (minha leitura das folhas)**: bons = aneis×3, corredores×3, lua×3, tunel_runico, helice_fita, planeta_ambar/azul, galeria_agua,
  artefato_alien, monolitos_fog; razoáveis = planeta_rosa, helice_dna, esfera_cristal; fraco = esfera_olho (bola laranja brilhante, plateia de bastões).
- **Pendências TPL20**: texturas PBR completas (decisão do usuário: baixar ~25 conjuntos CC0 de Poly Haven/ambientCG, ≤ 500 MB, ou exportar do Quixel Bridge);
  flags `cabos`/`textura_rocha` registrar em `tpl_params`; esfera_olho (córnea de vidro, esclera, plateia com forma humana); reações do artefato_alien;
  monolitos_fog monocromático; drop animado em vídeo (trecho com drop); Cycles; vídeo com som; HUD/legendas; núcleo (SPOT, `volumetric_end`, `K.driver` por palavra inteira);
  push (≈ 58 commits locais); reconectar o Blender MCP; decidir uso do physicallybased (valores físicos).
- **Uso**: ~5 agentes Sonnet + 2 Opus no dia, vários acima do teto de 12 a 15 pontos; janela de 5 h ~43% e semanal ~10% no último indicador.

## 9. Camada de cinema (12-10 noite, pedido do usuario: lente, DOF, cinematica; referencia = projeto aprovado)
- **Projeto aprovado achado**: S&T `blender/Artifact_Ico.blend` (usuario 12-01: tunel, nevoa e cameras "perfeitos"; render `renders/iterations/artifact_ico_004.png`; scripts `scripts/blender/artifact/03_camera.py`, `01_tunnel.py`).
  Tecnica: DOF com foco no objeto (f/1.1-1.8, 7 laminas), 4 cameras com cortes nas batidas, soco de zoom no beat, flutuacao organica, glow + dispersao 0.025, nevoa global (aniso 0.35), pontos de luz flutuando. Tambem aprovados: ANIM1/T1 tunel (2026-12-05, "grande salto"), cubo C5.
- **Implementado** (`tpl_core.cinema`, `tpl_animar`): DOF no heroi (empty `foco_heroi`, 7 laminas, f/1.8), Cycles (indireta, volume, denoise), nevoa global + nevoa local com ruido e altura, poeira de bokeh (3 camadas com deriva), bloom, dispersao 0.022, barril 0.012, vinheta, grade fria/quente.
  Animacao: soco de lente no kick/drop, 3 cameras (principal, baixa f/2.2, macro tele f/4) com cortes nos tempos 1 (min. 3,5 s) e corte para a macro no drop (`cortes=0` desliga; `cinema=0` desliga tudo). Parametros: `P['lente']`.
- Prova: `renders/iterations/tpl20_iter15_cortes_dof_aneis.png`. Cycles ~10-30 s por quadro (antes EEVEE ~3 s).
- Pendente: ajustar `foco` por familia (rings usa o palco no chao), render do 9:16 com cortes, aplicar nos 20 em lote, fog_mult por familia (agente de realismo reporta), video com som.

## 10. Rodada 2026-12-11 — pessoas, luz e lente real
- **Bug de luz corrigido:** `core_realismo._luz_luzes` capava TODA luz em 900 W (inclusive feixes calibrados a 40 m, 6e5 W) porque `l.energy` era 0 (potencia vem de driver). Agora o teto so vale para luzes com ganho <= 5e3 W (le o driver). Esfera/helice voltaram a ter feixes e nevoa iluminada.
- **Plateia (esfera/helice):** `K.penumbra` (escurece fileiras proximas por Y de mundo), contraluz de area atras da plateia (`contraluz_plateia`, spec['contraluz']), desfoque POR LENTE (nao Gaussian): esfera f/0.1 e helice f/0.5; `configura_lente` usa "grande formato" (sensor e lente x2, mesmo enquadramento) quando f<0.5. Compositor com blur por profundidade ficou desligado (`L['blur_plateia']=0`, so por opcao).
- **Exposicao por template:** `ev=` em `tpl_params.TEMPLATES` (galeria_agua 0.8, monolitos_fog 0.5, planeta_ambar 0.4).
- Soco de lente no kick agora proporcional a lente.
- Provas: `renders/iterations/tpl20_iter18_lote_A/B.png`, `iter19_lente_real.png`, `iter20_helice_lente.png`.
- **Pendente:** push (negado pelo classificador; usuario roda `git push origin main`); galeria_agua ainda escura; monolitos_fog enquadramento ruim no corte; esfera: pontas das ultimas fileiras ainda "espinhosas"; lote 2o audio e 9:16 nao reexecutados com a camada nova; animacao (proxima fase).
