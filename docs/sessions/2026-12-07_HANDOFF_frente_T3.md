# HANDOFF 2026-12-07 — Frente T3: galeria 3D de luz por zonas (EXPERIMENT)

## O que é
Template 3D nosso (hard-surface): nave de pórticos chanfrados, piso molhado, suporte central para capa/logo/foto. A geometria não se mexe; a reação é só de luz, por grupos separados em profundidade, ligados ao empty `AUDIO_BANDS` (`kick, caixa, hat, baixo, drop, base`) por drivers simples. Referência em `reference/luz_por_elemento_2026-12-07/` usada só como técnica.

## Como rodar
`blender.exe -b --factory-startup --python scripts/blender/lab_t3_galeria/build_t3.py -- --iter N [--formato 16x9] [--capa <img>] [--tema cobalto_acido] [--escala 0.5] [--engine CYCLES]`
Cena salva em `blender/lab_t3_galeria.blend` (local, fora do Git). Parâmetros: `t3_params.py`. Os 6 estados são os quadros 1–6 do `.blend`.

## Iterações (diferenças antes de cada correção)

### iter01 (blockout + luz) — o que faltou
1. Lamelas (kick) continuam acesas nos estados hat/baixo (0,05–0,15 já aparece): os grupos não ficam independentes. Corrigir: resposta quadrática nos drivers.
2. Breakdown quase preto: a arquitetura precisa continuar legível. Subir o ambiente.
3. Baixo quase invisível: a placa e a coluna central tampam o fundo. Subir a placa (centro da tela), trocar a coluna por dois montantes laterais e reforçar a abside/névoa.
4. Caixa: só os contornos; faltam névoa e banho colorido no meio.

### iter02 — grupos já independentes; o que falta (passo de detalhe)
1. Arquitetura lisa: faces dos pórticos, bordas do piso e teto sem escala. Adicionar placas com parafusos, grelhas laterais, meios-fios e treliças.
2. Abside é um plano chapado: trocar por barras horizontais escalonadas.
3. Sem halo nas luzes: adicionar bloom no compositor (parâmetro).
4. Lamelas todas iguais: variar o comprimento para dar silhueta facetada. Breakdown: piso próximo sumido, subir um pouco o ambiente.

### iter03 — detalhe e bloom ok; ajuste final
1. Breakdown: metade de baixo preta. Dar mais luz ao piso a partir do próprio elemento central (`simbolo_w`).
2. Validar `--capa` com uma foto e o formato 16:9 (um quadro só), depois os 6 quadros em 1080x1920.

### iter04 — entrega (EEVEE, 64 amostras, 1080x1920)
- Folha: `renders/iterations/t3_iter04_folha.png` (linha 1: breakdown, kick, caixa; linha 2: hat, baixo, drop).
- Quadros: `renders/iterations/t3_iter04_<estado>.png`. Teste 16:9 + capa do usuário: `t3_iter04_16x9_6_drop.png` (ambos funcionaram).

## Grupos e canais (`t3_params.py`)
| Grupo | Zona | Canais (driver) | O que acende |
|---|---|---|---|
| laterais | perto/meio | kick² + 0,35 drop | lamelas horizontais nas laterais |
| meio | meio | caixa² + 0,25 drop | contorno dos pórticos + névoa na cor de destaque |
| filetes | teto | hat² + 0,20 drop | travessas finas e marcas no piso |
| fundo | fundo | baixo² + 0,15 drop | abside escalonada + névoa |
| linhas | frente ao fundo | drop | fios longitudinais |
| simbolo | centro | 0,30 base + 0,45 kick + 0,40 drop | capa e a luz que sai dela |
| ambiente | geral | base | preenchimento neutro mínimo |

Temas: `ultravioleta` (padrão) e `cobalto_acido` (`--tema`, ainda não renderizado).

## Limites (honestos)
- Só quadros estáticos; falta ligar as curvas do analisador ao `AUDIO_BANDS` (hoje há keyframes dos 6 estados nos quadros 1–6). A resposta quadrática precisa ser conferida com envelopes reais.
- Sem Cycles: emissores + luzes de área somariam luz em dobro; exigiria recalibrar.
- Custo: ~11 s por quadro 1080x1920 (RTX local, 64 amostras): ~16 h para 3 min a 30 fps. Falta medir com 16–32 amostras.
- Breakdown: o piso próximo fica praticamente preto.
- Em 16:9 sobram faixas laterais escuras e sem interesse.
- A placa esconde parte do teto distante (hat) e a névoa/bloom lava um pouco a capa.
- Barras de luz têm uma malha cada (instanciar antes de levar ao tempo real; sem LODs).
- Canal `leads` não existe neste template.

## Próximos passos
Usuário avaliar a folha; animar 10 s com um JSON de áudio real; instanciar barras; decidir sobre o 16:9.

## iter05–07 — animada com a Too Sweet (foco 3D procedural)
`t3_audio_video.py` (novo): canais de `c5_audio` -> `AUDIO_BANDS` por quadro + câmera que avança (empurra no drop).
Build: `build_t3.py -- --capa reference/capas/GPR001_too_sweet.png --blend lab/c5/t3_toosweet.blend`; depois
`blender -b lab/c5/t3_toosweet.blend --python t3_audio_video.py -- <mp4|folha.png>`. Folha `t3_iter06_toosweet_quadros.png`,
vídeo `t3_iter07_video_toosweet.mp4`. EEVEE 540×960, 24 amostras: 0,83 s/quadro no vídeo (199 s para 240 quadros; 3 min ≈ 75 min; antes estimado 16 h em 1080×1920, 64 amostras).
Falta: 16:9, tema `cobalto_acido`, instanciar barras, 1080×1920 na versão aprovada.
