# Handoff 2026-12-11 (6ª rodada) — TextFX nativo no Blender: "MIDNIGHT CITY" sobre o ico_tunel (frente C)

Experimento autorizado pelo dono (via sessão principal). Arquivos novos; CANON intocado (`rodar_job.py` e `job_t1.py` usados como biblioteca). Referências lidas (somente leitura): `docs/plataforma/12_TEXTFX_E_VIDEO.md` §2, 5, 6, `Text_Fx/05_Eixos...txt` e o worker de `warp-pro-editor_V5`. Sem push.

## O que foi feito
`scripts/blender/lab_tpl20/texto_fx.py` + parâmetros em JSON `exemplos_spec/texto_fx_midnight_city.json` (nada solto no código):
`blender -b --factory-startup --python texto_fx.py -- spec=<json> [modo=render|bench|fidelidade]`.
- **Texto:** "MIDNIGHT / CITY", fonte **Impact (`C:/Windows/Fonts/impact.ttf`, do Windows)**, renderizado a um bitmap 1024² (Workbench plano, RGB=1, alfa = forma) = a "imagem de origem" do warp.
- **Arc** (`{"type":"arc","bend":0.22,"h":0,"v":0,"orientation":"horizontal"}` + `audio:{sinal:kick,ganho:0.28}`): **inverse mapping no shader**, nós Math sobre o UV do plano do texto, fórmula da capa `sy = ny - bend*(1 - nx²)` com `nx = 2u-1`, `ny = 1-2v` (y para baixo, como no canvas), orientação (troca de eixos), H/V (`nx/(1-ny*h*0.5)`, `ny/(1-nx*v*0.5)`) e amostragem bilinear (Image Texture linear, extensão CLIP). Escolhi o shader em vez de Geometry Nodes porque é literalmente o mesmo algoritmo (por pixel, sem depender da densidade da malha) e é o que a capa faz; GN deslocaria vértices (aproximação, precisa de subdivisão).
- **Chromatic** (compositor): R deslocado +d, B −d, G fixo; alfa = máximo dos três; `d = 0,004·L + 0,022·L·kick` (L = largura em px).
- **Glitch** (compositor): 6 faixas horizontais (Crop com alfa + Translate), deslocamento por faixa sorteado com semente fixa por quadro (`seed*100003+quadro`), só quando a **caixa** passa de 0,35; 60% das faixas por disparo; máx 7% da largura.
- O texto vive numa 2ª cena ortográfica (fundo transparente) lida pelo compositor da cena do `ico_tunel` (Render Layers de outra cena) e composta com Alpha Over. Ordem: warp → glitch → chromatic → sobre a cena.
- **Folga (bounding box):** o script calcula (referência numpy) o texto deformado no pior `bend` (0,22–0,50) e confere (a) que não encosta na borda do canvas e (b) que cabe no quadro com glitch+chromatic máximos; falha = aviso no `result`. Resultado: ok (x ∈ [−0,93, 0,94], y ∈ [−1,43, −0,24] de ±1 / ±1,78).

## Evidência
- **MP4:** `renders/iterations/texto_fx_midnight_city_9x16.mp4` (5 s, 150 quadros, 30 fps, 540×960, EEVEE 8 spp, 2,7 MB, H.264/yuv420p/AAC, faststart), janela `{auto_drop:true,dur_s:5}` do Sweet (t0=42,73 s). **A/V: −8,1 ms** (corr 0,63).
- **Folha antes/depois:** `renders/iterations/texto_fx_midnight_city_antes_depois.png` (5 quadros: calma, kick, caixa, meio, fim; linha de cima = só a cena, de baixo = com texto). Glitch ativo em 12 de 150 quadros.
- **Fidelidade vs capa (teste de imagem de referência):** shader do Blender × referência numpy da mesma fórmula JS (bilinear), canvas 512²: erro médio de alfa **0,0027–0,0032**, IoU **0,995–0,998**, centro de massa deslocado ≤ **0,04 px**, em 4 casos (bend +0,45, −0,30, H/V = 0,4/−0,3, vertical). `renders/iterations/texto_fx_fidelidade.json`.
- **Tempo por quadro (mediana, quadros de pico, 540×960):** só cena 0,406 s → **+texto+arc 0,585 s (+0,179)** → +chromatic 0,594 (**+0,009**) → +glitch 0,607 (**+0,013**). Render completo: **0,598 s/quadro**, 89,6 s para 150 quadros (+9,2 s de encode). `texto_fx_bench.json`.

## A rota nativa do Blender é viável para o Art Studio? (5 linhas)
1. **Fidelidade:** sim; a fórmula roda idêntica (IoU > 0,995, desvio < 0,05 px) e orientação, H e V entram como na capa; Arch PRO/Shell exigem só outra cadeia de Math (seno/cosseno) no mesmo shader.
2. **Performance:** barata onde importa: chromatic +9 ms e glitch +13 ms por quadro; o custo de +0,18 s é a 2ª cena (EEVEE re-renderiza o texto cada quadro) e dá para cortar (texto na mesma cena, ou calcular o plano em resolução menor).
3. **Determinismo e áudio:** quadro a quadro com semente fixa; kick/caixa lidos da mesma análise do motor, sem runtime extra no worker.
4. **Difícil/frágil:** a API do compositor mudou no Blender 5.x (`compositing_node_group`, `NodeGroupOutput`, Math só como `ShaderNodeMath`), então o script é amarrado à 5.2; glitch por faixas exige N× Crop+Translate; letra a letra e morph precisam de outro caminho (GN/shape keys); o `bend` por Python a cada quadro é simples, mas não é "animação nativa" editável.
5. **Paridade real com a capa:** aqui o bitmap do texto vem do Blender (métrica da fonte difere do navegador); para identidade total, a capa deve **exportar o PNG não deformado** e o Blender só aplicar o warp.

## Pendências
Arch PRO e Shell (só o Arc foi feito); texto sobre fundo com DOF/profundidade; versão em 16:9; fidelidade contra a **capa real** (PNG do Art Studio); otimizar a 2ª cena; teste automatizado do `texto_fx.py` (só medições manuais).
