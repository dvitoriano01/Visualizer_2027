# TPL20 - familias LUA (3) e ESFERA (2) - 2026-12-10 (EXPERIMENT)
Arquivos novos (nucleo e catalogo intocados): `scripts/blender/lab_tpl20/fam_lua.py`, `core_lua.py`, `fam_esfera.py`, `core_esfera.py`.
Rodar: `blender -b --factory-startup --python scripts/blender/lab_tpl20/build_tpl.py -- id=<lua_grade|lua_agua|lua_nuvens|esfera_olho|esfera_cristal> formato=16x9|9x16 estado=1_calma..6_drop png=<abs> pct=50 amostras=32`.
Tudo procedural; nada copiado de biblioteca (F:\FAB LIBRARY / F:\FREEPIK nao usados). Refs 7-10 so como tecnica.

## Reaproveitado (K.* do tpl_core)
`K.pbr/metal_escovado/emissivo/led_seq/neblina/luz/camera/mundo/driver/grupo/caixa/malha/obj/estado`, contrato de canais e bloom Khronos de `render_setup`. `core_lua.nd/mt/vnode/ramp/mp_range` (mini-construtor de nos) e reusado em `core_esfera`.

## Novo - LUA (gatilho -> verbo -> elemento)
- Lua R=25 m (esfera 192x96): crateras em 3 escalas (Voronoi -> perfil bacia+borda -> Bump), mares, rugosidade variavel, emissao por veios + halo de Fresnel; luz-chave de ponto (sem especular) + area na pista = a lua e a luz principal. Halo billboard radial. Lua gira devagar (driver de frame).
- Terreno: malha 161x250, centro plano + montanhas (ridge noise) + cordilheira; **shape key 'baixo'** = relevo sobe/ondula. Grade de neon no shader (linhas finas e grossas, largura cresce com a distancia p/ nao fazer moire); **kick = anel circular** (raio = fase `onda`, eco a 60%); baixo aquece o chao.
- Notas 3D (seminima, colcheia, dupla) em 3 grupos (caixa/hat/kick), limiar aleatorio por objeto (`Object Info Random`): nem todas acendem juntas; flutuam por driver de frame; nao cobrem a lua. Pauta curva de 5 tubos (caixa).
- Ceu estrelado procedural (Voronoi no vetor de direcao), neblina baixa reativa.
- `lua_agua`: lago central com agua IOR 1,33, rug. 0,03, ondas + aneis (Wave) empurrados pelo kick; reflexo real (raytracing) de lua, notas e pauta. `lua_nuvens`: 4 caixas de volume (ruido fractal + envelope, anisotropia 0,55), lua atras = contraluz.
- Spec: `raio_lua, lua_x, lua_z, notas, paleta_notas, amp_relevo, dens_nuvem, agua, nuvens`.

## Novo - ESFERA
- Casca hard-surface: cubo-esfera 22x22/face, modulos 3x3 com altura e material em comum, inset + extrusao por quadro, bevel, abertura circular (olho/cristal). Modulos emissivos agrupados por longitude em 8 `led_seq` (a **onda** corre ao redor). Sem anel de costura: o globo interno aparece pelas frestas.
- **Shape keys**: 'abre' (modulos deslizam para fora no drop, sem explodir) e 'respira' (baixo).
- `esfera_olho`: globo com esclera (veias), iris por fibras radiais (2 ruidos em coordenadas polares), pupila que **dilata no kick/drop**, coat de cornea, relevo; olhar vaga (drivers).
- `esfera_cristal`: 34 cristais prismaticos de vidro (transmissao, IOR 1,5) irradiando de um nucleo, luzes de faceta + ponto interno (caixa/heroi).
- Plateia: ~1000 silhuetas (3 variantes de cabeca), ~30% com braco e celular; tela com cintilacao por objeto/quadro e hat acendendo mais telas; fumaca volumetrica com grumos (baixo/drop adensam), 4 feixes SPOT (caixa).
- Spec: `raio, p_celular, paleta, semente, cristal`.

## Tempo por quadro (EEVEE, 32 amostras, 960x540, GPU do usuario)
Montagem 2 s (lua) / 0,8 s (esfera). Render: lua 2,5-3 s (agua 7 s; nuvens 4 s), esfera 4-5 s. Outliers vistos: 10 s (lua calma, 1a vez) e 45 s (um quadro hat, sem repeticao: provavel cache/disco).

## Provas
`renders/iterations/tpl20_<id>_calma.png`, `..._drop.png` (5 templates), `tpl20_lua_9x16.png` (lua_nuvens), `tpl20_esfera_9x16.png` (esfera_olho).

## Limites honestos
- Estados 2-5 so conferidos em folha de contato descartada (lua_grade e esfera_olho); lua_agua/nuvens/cristal: so calma e drop. 9:16 de lua_grade/agua e cristal: nao verificado (lua_nuvens e olho sim).
- Animacao em movimento NAO verificada (so quadros parados; drivers de frame, rotacao e dolly nao testados em sequencia).
- Crateras da lua: legiveis a 100%, mas ainda "pinturas" de relevo (Bump), sem silhueta de cratera. Montanhas ao fundo mostram aliasing de linhas em 50%.
- Plateia: silhuetas simples (cabeca+ombros), repeticao visivel de perto; bracos finos. Esclera do olho ainda lisa. Cristais pouco contrastados (cluster legivel, nao "joia").
- Nao testado com audio real nem Cycles; EEVEE Next com raytracing em Blender 5.2.1.
## Mudancas sugeridas ao nucleo (nao feitas)
1. `K.luz`: parametro `spec_fator` e suporte a SPOT (spot_size/blend) - hoje ajusto `o.data` depois.
2. `render_setup`: `volumetric_end` configuravel por familia (hoje reescrevo `scene.eevee` no build).
3. `K.driver` com variavel `frame` oficial e `K.mundo` com ceu procedural (estrelas) reutilizavel.
