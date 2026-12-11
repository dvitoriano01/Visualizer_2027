# TPL20 - camada global de realismo (12-10) - EXPERIMENT

Critica do usuario: "nivel newbie, nada cinematico, luzes saturadas/irrealistas". Solucao: `scripts/blender/lab_tpl20/core_realismo.py`, `aplicar(spec, cam)`,
chamada por build_tpl/tpl_animar APOS a familia montar e ANTES de `K.cinema`. Global e nao invasiva (percorre `bpy.data`); nao edita familias nem `tpl_params`.
Desligar: `TPL_REALISMO=0` (tudo) ou `TPL_REALISMO_PARTES=amb,des,luz` (so essas); `TPL_VIEW=<nome>` forca o view. Parametros: dict `REALISMO` no topo do
modulo, sobrescrevivel por `C.P['realismo']={...}`; `C.P['view']` tem prioridade sobre o view do modulo. Tudo falha em silencio.

## O que faz
1. **Ambiente** (`amb`): panorama JPG (Freepik, 4K, `assets/third_party/tpl20/hdri/`, origem em `ORIGENS.md`) como luz de preenchimento/reflexo em forca 0,30-0,55;
   Light Path > Is Camera Ray escolhe o fundo ORIGINAL (ceu, estrelas) para a camera, entao o panorama nunca aparece. Mantem os nos do mundo (a neblina global
   do cinema se liga depois no mesmo 'World Output'). Rotacao pela semente. Mapa: aneis=tunel_neon, corredor/helice/evolucao=sala_futurista, galeria_agua=agua_futurista,
   planeta=ceu_estrelado, lua=lua, esfera=cidade_cyber. LIMITE: sao fotos LDR e nao equirretangulares exatos; so reflexo suave. Em corredor (casca fechada) quase nao entra luz.
2. **Desgaste** (`des`): em todo Principled NAO emissivo (pula `protegido`=1, vidro/agua, volumes, materiais que ja tem imagem como cabos): rugosidade += poeira (sujeira_a) +
   riscos (riscos) + marcas de dedo (sujeira_b); cor x (1 - 0,30 poeira + 0,35 risco + 0,45 borda); borda = AO invertida x poeira; Bump (escovado p/ metal, concreto p/ resto) encadeado
   no Normal existente. Mascaras = as 5 de `texturas/mascaras` (Freepik grunge), triplanar no espaco do objeto, escala compensada pela maior escala dos objetos que usam o material.
   Parametro `desgaste` (1.0) multiplica tudo. `rocha_lib=True` (DESLIGADO por padrao, sem evidencia a 50%) troca planeta*/rocha/basalto por `core_texturas.rocha_lib`.
3. **Luz** (`luz`): emissao e luzes misturadas com branco (24% emissao, 18% luz/neblina; frio p/ ciano-azul, quase neutro p/ violeta, quente p/ ambar); Emission Strength x0,75 com teto 14
   (driver reescrito `min(teto, k*(expr))`); luzes x0,80 com teto 900 W (sol 4), area x1,5 de tamanho, spots `spot_blend>=0,4`, raio de sombra minimo 0,15; gradiente de +-10% na emissao
   (ruido no espaco do objeto, multiplica a cor, nao mexe no driver); bloom x0,80 (`C.P['bloom']`); view transform por `P['view']`.
4. **Neblina** (relato, nao aplicado): ver proposta abaixo.

## Evidencia (Cycles 96 amostras, 50%, estado 6_drop)
Folha final com exposicao e fog 1,0: `tpl20_realismo_final.png` (antes | depois: aneis, corredor, monolitos, helice, lua). Folhas `tpl20_realismo_a.png` e `_b.png` (view agx_punchy sem compensacao de exposicao) (esquerda = TPL_REALISMO=0, direita = com camada; linhas de CIMA para BAIXO: a = aneis_ciano, corredor_violeta,
planeta_azul*, lua_agua; b = monolitos_fog, galeria_agua*, esfera_olho, helice_fita). `*` = ver "Problemas". Extras: `tpl20_realismo_views.png` (neutral | AgX | AgX Punchy),
`tpl20_realismo_fog.png` (fog 2,5 | 1,0), `tpl20_realismo_c.png` (planeta/galeria com cinema=0, antes | depois).
- **View**: Khronos PBR Neutral mantem violeta/ciano chapados e nucleos coloridos; AgX branqueia os nucleos e da roll-off de filme (corredor e monolitos claramente mais fotograficos).
  Punchy ~ AgX com sombras mais fundas. AgX sozinho rende mais ESCURO (visto em planeta/galeria com cinema=0): por isso `agx_punchy` leva +0,6 EV de exposicao (conferencia final abaixo).
- **Emissao/luz**: nucleos de LED mais brancos, halo menos neon; esfera_olho/monolitos/helice perdem a "lavagem" saturada. Melhor em corredor_violeta, monolitos_fog, helice_fita, aneis_ciano.
- **Desgaste**: visivel em esfera_olho (esclera/iris com variacao, menos plastica) e em casca/piso; nos corredores/aneis e discreto a 50% (nao verificado a 100%).
- **Neblina**: fog_mult 1,0 em vez de 2,5 devolve contraste e profundidade em corredor_violeta, aneis_ciano e monolitos_fog (comparacao direta, mesma cena). PROPOSTA: corredor 1,0; aneis 1,0;
  evolucao/monolitos 1,0; demais NAO MEDIDO (sugiro 1,5 ate medir). Galeria_agua nao pode ser julgada com o cinema atual (render preto).
- Piorou/ponto de atencao: lua_agua perde brilho da lua e vira mais teal escuro com AgX+bloom menor (compensado pela exposicao; reavaliar); planeta ficou mais escuro com AgX sem compensar.

## Problemas encontrados FORA do meu escopo (relatar)
- `tpl_core.cinema` (commit a32b5cb, outro agente): com ele `planeta_azul` e `galeria_agua` renderizam PRETOS tambem com TPL_REALISMO=0 (com `cinema=0` renderizam normal). Provavel causa: neblina
  global/volume no World Output ou foco/DOF nesses mundos. Verificar.
- A mesma camada de cinema adiciona poeira (esferas emissivas forca 5) e DOF f/1,8: esfera_olho fica borrada.

## Limites / nao verificado
- Animacao (tpl_animar) com a camada: so o caminho de montagem e identico; nao renderizei animacao. 9:16 e 100% de resolucao nao testados. Motor EEVEE: nos novos (AO, Light Path) funcionam so em Cycles.
- Custo: +0 a 1,5 s de montagem; render sem mudanca perceptivel de tempo.
