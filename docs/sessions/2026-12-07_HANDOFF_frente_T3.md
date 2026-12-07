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
