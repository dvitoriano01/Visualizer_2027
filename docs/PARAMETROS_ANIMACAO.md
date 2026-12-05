# PARÂMETROS ANIMÁVEIS E CONTRATO DE SINAIS DE ÁUDIO

Atualizar a cada parâmetro novo. Nomes iguais no Blender (propriedades custom + drivers) e na Unreal (Material Parameter Collection / Blueprint). Nenhum valor solto no código: tudo exposto.

## 1. Contrato de sinais de áudio (herdado dos templates, a consolidar)
Fonte: `tpl_common/00_setup.py` (Space & Time). Um JSON de análise (`audio_env.json`: `frames`, `fps`, `beats[]` e canais por frame) vira o controlador **`AUDIO_BANDS`** (empty com propriedades keyframeadas, interpolação linear). O canal `beat` é derivado dos índices de `beats` (pulso 1.0 com decaimento ×0,86 por frame).

| Canal | Papel sugerido | Observação |
|---|---|---|
| `bass_s` | GRAVE | suavizado |
| `mid_s`, `spin_mid` | MÉDIOS | `spin_mid` = integral para giro |
| `high_s`, `spin_high` | AGUDOS | idem |
| `energy` | energia global | por percentil |
| `beat` | pulso rítmico | derivado de `beats` |
| `travel` | integral da energia | deslocamento acumulado |

**Canais PROPOSTOS (EXPERIMENT, vídeo 003):** `kick` (onset do grave, envelope com ataque instantâneo e queda curta) e `snare` (onset em médio-agudo, envelope próprio). Necessários para reações distintas (ver T-10 em `TECNICAS_PROCEDURAIS.md`). Ainda não existem nos JSON atuais; requerem detecção de onset por banda.

Regras: (1) trocar o áudio = regenerar o JSON, nunca editar a cena; (2) cada efeito escolhe o canal do seu papel; (3) integrais (giro, viagem) evitam saltos quando a energia muda; (4) tudo calibrado por percentil, não por valor absoluto.
Pendente: documentar a lista completa e as faixas reais de cada canal a partir de `assets/audio/*.json` do Space & Time.

## 2. Parâmetros por template
Preencher conforme cada template for migrado/criado (ver `TEMPLATES_CATALOGO.md`). Tabela modelo:

| Parâmetro | Onde | Faixa | Efeito |
|---|---|---|---|
| (exemplo) `HUD_Gain` | empty de controle do HUD | 0–1 | intensidade da camada HUD |
| `react.<canal>` (T1, EXPERIMENT ANIM1) | `scripts/blender/lab_t1_tunel/t1_params.py` | 0–1 | ganho por reação (batida, tempo 1, frase, seção, contratempo, high, baixo, leads, voz, sub, energia; kick/snare/hat individuais = 0). Mapa completo: `docs/sessions/2026-12-05_HANDOFF_frente_ANIM1.md` |

**Canais novos no controlador `AUDIO_BANDS` do T1 (ANIM1):** `beat`, `downbeat`, `bar_phase` (0..1 entre tempos 1), `backbeat` (tempos 2 e 4 da grade), `phrase`, `section_gain`, `energy`, `sub`, `bass_s`, `mid_s`, `high_s`, `bass_env`, `lead_env`, `vocal_env` (keyframes lineares por quadro). Batida e tempo 1 vêm da grade validada por escuta; kick/snare individuais não alimentam o verbo principal.

## 3. Parâmetros herdados do Core (referência)
Core, aros, Fonte e piso LED do Space & Time: `C:\Projetos\SpaceAndTime\docs\PARAMETROS_ANIMACAO.md` (`ARMOR_*`, `BFLY_*`, `RING_Spin_*`, `LED_*`, `ROW_*`, `Piso_LED_*`, `BaseLED_*`, `Anel_*`...). Não duplicar aqui; linkar.
