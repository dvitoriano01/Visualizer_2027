# TPL20 - cabos tecnicos e texturas PBR (12-10) - EXPERIMENT

## Decisao de escopo (coordenador, 12-10)
Tech Cables / Texture Wrangler **so se necessarios**. Ordem: (1) texturas, (2) cabos procedurais, (3) integrar e provar. O procedural chegou ao nivel
(provas abaixo), entao **nenhum addon e usado nem na autoria**. Licencas: ambos GPL-3.0-or-later (manifesto), gratuitos; nada instalado/baixado.

## Tech Cables - o que foi testado (10 min, headless)
- `addon_utils.enable('bl_ext.blender_org.tech_cables', default_set=False, persistent=False)` funciona SEM --factory-startup
  (repositorio de extensoes do usuario) e registra `bpy.ops.tech_cables.*` e as props `Object.tc_system/tc_cable/tc_box`.
- Modelo do addon (lido em ops.py/system.py): ele **cobre uma MALHA hospedeira** com faixas de cabo (nao liga ponto A a B). Fluxo: objeto malha ativo ->
  `preset(preset='SCIFI', target='ALL')` -> `generate` (so exige modo OBJECT, nao precisa de area 3D) -> cabos = filhos do objeto (`system.cables_of`) ->
  `bake` move-os para a colecao "Baked Cables" sem propriedades. Saida opcional so splines (`tc_system.output='SPLINES'`).
- Resultado no teste: cilindro hospedeiro com os padroes gerou 0 cabos ("No room found": `branch_only=0.3` exige trechos em forma de galho;
  baixar para 0 e/ou `branch_size`). `bake` so passa no poll se houver cabos. **Nao concluido** (parado pela ordem do coordenador). Quem quiser retomar:
  `tc_system.branch_only=0`, `tc_system.count`, `tc_system.style.radius/length`, depois `generate` e `bake`; salvar so malhas como ativo.

## core_cabos.py (nosso, procedural, sem addon)
- 7 conjuntos: `feixe_teto` (suspenso, caimento por vao, pendurais, LED de cabo), `parede_corredor` (3 feixes com caimento entre suportes),
  `bandeja` (trilhos+travessas metalicos com 14 cabos), `ponte_torres` (3 feixes, caimento grande), `descida_plateia` (feixes verticais com laco no piso),
  `chicote_piso` (S rente ao chao com derivacao), `coluna` (vertical com LED). Eixo longo = Y.
- Geometria: polilinha com bevel -> malha; feixe = empacotamento em aneis com torcao e jitter; abracadeiras e conectores em bmesh (1 objeto por feixe);
  fio de LED em N segmentos, cada um com `K.led_seq` (corre pela fase `onda`). Materiais: `mat_borracha` (PVC preto, cor por cabo via Object Info Random,
  rugosidade 0,28-0,58 por ruido, microrelevo, coat fino) e `mat_metal` (= `core_texturas.metal_sujo`, fallback `K.metal_escovado`).
- Autoria: `blender -b --factory-startup --python scripts/blender/lab_tpl20/teste_cabos_texturas.py -- modo=conjuntos gerar=1` grava
  `assets/tpl20/cabos/<nome>.blend` (malhas + materiais simples; **1,6 MB os 7**, 130-330 KB cada). Runtime: `core_cabos.cabos(nome, loc, rot, esc, semente_material, comp=None, led=None)`
  usa o ativo se existir e `comp/led` forem padrao; senao monta na hora (fallback). Trocar `semente_material` muda as cores sem editar o ativo.
- Provas: `renders/iterations/tpl20_cabos_<conjunto>.png` (7). O caminho "ativo" foi provado so na bandeja (`ativo=1`).

## core_texturas.py
- `pbr_de_pasta(nome, pasta, escala, pasta2, tinta, ...)`: Principled por sufixo (BaseColor/Roughness/Normal/Displacement/AO/Metallic), projecao BOX no espaco do
  objeto (sem UV), 2 amostras por mapa (escala x0,43 e rotacao 31 graus) misturadas por ruido contra repeticao, 2o conjunto misturado por ruido.
- `rocha_lib` (seixos Megascans x paleta do tema x estratos macro x poeira), `metal_sujo` (escovado/sujeira/riscos Freepik), `concreto`. Todos caem no procedural
  se faltar arquivo. Preparo (reduz a 2K, torna periodico): `blender -b --factory-startup --python core_texturas.py -- preparar` (17 MB, `assets/third_party/tpl20/texturas/`, fora do Git).
- Origem, licenca e mapas que faltam: `assets/third_party/tpl20/ORIGENS.md`. Limites reais: great-rocks-coast e tutorial-10a sao atlas de cena (nao tileaveis) -> so macro/variacao;
  River Rocks traz so 1 JPG (normal/rugosidade derivados da luminancia); so a casca de palmeira e um PBR completo tileavel (mas e casca, nao rocha).

## Integracao (flags no spec, catalogo intocado)
- `spec['cabos']` (bool ou dict): fam_aneis (feixes no teto, chicote no piso, bandeja + descida no palco), fam_corredor (**default LIGADO**: feixes no teto, cabos de parede, chicote no piso; `cabos=False` desliga).
- `spec['textura_rocha']`: fam_planeta troca `CP.rocha` por `rocha_lib` (default desligado).
- Prova: `teste_cabos_texturas.py -- modo=um id=<id> cabos=0|1 textura_rocha=0|1 png=...` e `modo=folha`. Folha: `renders/iterations/tpl20_cabos_antes_depois.png`
  (esq. antes, dir. depois; aneis_ciano, corredor_violeta, planeta_ambar; 16:9, 50%, 32 amostras, 6_drop). Custo: +0,3-0,5 s por quadro.
- Veredito: corredor = melhora clara (ligado por padrao; conferido tambem em corredor_circuito e corredor_verde); aneis = melhora discreta (cabos de 2,2x so aparecem nas laterais; desligado);
  planeta = rocha com mais contraste/detalhe mas ganho pequeno a 50% (desligado; avaliar a 100% antes de ligar).

## Pedidos ao nucleo / nao verificado
- tpl_params: registrar as flags `cabos`/`textura_rocha` por id quando aprovadas (hoje so override no teste e default no corredor).
- Nao verificado: animacao (tpl_animar) com cabos (LEDs de cabo usam os mesmos drivers do nucleo, sem teste), 9:16, Cycles, planeta a 100%, ativos nos demais conjuntos pelo caminho "ativo".
