# PLANO AUTÔNOMO — 2026-12-05 (usuário dormindo; autorizado a seguir sozinho, inclusive na janela de 5 h seguinte)
Pedido do usuário (resumo): chegar a um analisador **nível Pro** (qualquer áudio) e a uma animação que **reaja natural e diferentemente a 4–5 instrumentos/ritmos**, praticando com as nossas refs em cenas 3D no Blender: geometrias misturadas, polígonos, túneis, terrenos, luzes, runas, símbolos, MESHES FRATURADOS e **máximo realismo cinematográfico**. "Recuperar o tempo perdido."

**Modo: ACELERADO** (pedido: "muito crédito"): coordenador Opus (sessão principal) + 1 agente Opus (cena) + 1 agente Sonnet (exportador). Teto: fechar com handoff ao chegar a ~90% da 2ª janela de 5 h. Sem push (o "sim" vale uma vez; aguarda o usuário). Nada instalado. Blender só headless (`-b --factory-startup`); a sessão na porta 9876 é do Space & Time e o MCP do Blender não conectou nesta sessão.

## Contrato de canais por instrumento (meta "4–5 instrumentos")
Cada instrumento = eventos (ataques) + envelope contínuo 0..1 a 100 qps, no JSON v0.2 (`DATA_ENGINE_CONTRATO.md`):
| Canal | Eventos | Curva | Origem |
|---|---|---|---|
| kick | `events.kick` | `curves.kick_env` | onsets (bateria) |
| snare | `events.snare` | `curves.snare_env` | onsets |
| hat | `events.hat` | `curves.hat_env` | onsets |
| baixo | `events.bass_note` (midi) | `curves.bass_env`, `bass_midi`, `bass_active` | notes.py + banda 30–250 Hz harmônica |
| leads/harmonia | — | `curves.lead_env`, `leads_chroma` (25 qps) | HPSS harmônico 300 Hz–4 kHz |
| voz | — | `curves.vocal_env` (EXPERIMENT) | a criar (frente A) |
| estrutura | `downbeat`, `phrase_4/8/16` | `music.sections` (drop/breakdown/build) | structure.py |
Cena consome o que existir e sintetiza envelope a partir dos eventos se a curva faltar (ataque/decaimento por canal).

## Frentes (um escritor por conjunto de arquivos)
- **A — analisador (coordenador, Opus):** `analyser/music.py`, `notes.py`, `structure.py`, `scripts/audio/test_music*.py`. Fila: (1) pacote de escuta "inusitado" (refs ainda não ouvidas, bip só no tempo 1) para o usuário; (2) detecção de COMPASSO (3/4 × 4/4; gabarito por edição controlada da Sweet: corta 1 batida por compasso); (3) `lead_env`/`vocal_env`; (4) confiança + fallback (sem tempo 1 confiável → animar só por batida).
- **B — exportador (Sonnet):** `analyser/export.py`, `scripts/audio/run_export.py`, `scripts/audio/test_export*.py`. Brief abaixo.
- **S — cena cinematográfica (Opus):** `scripts/blender/lab_t1_*/**`, `blender/lab_t1_*`, `renders/iterations/T1_*`. Brief abaixo.

## Brief B (exportador)
Ver o prompt do agente (copiado em `FILA_DE_AGENTES.md` § B). Saída: `lab/export/<slug>.full.v02.json` para Sweet, Blue Monday, Candy Shop, Usher Yeah, Mambo, Private Idaho, Psycho Killer, Hey Ya.

## Brief S (cena)
Ver o prompt do agente (copiado em `FILA_DE_AGENTES.md` § S). Template novo "T1 — Túnel/Terreno rúnico fraturado", Cycles (OptiX, RTX 4060), cinematográfico, mapeamento de 5 canais, clipes de 10 s com áudio de 2–3 músicas diferentes.

## Registro
Progresso em `PROGRESSO_FABLE_A.md` (frente A) e em `notes/progress.md` (cena). Cada agente escreve um handoff curto em `docs/sessions/2026-12-05_HANDOFF_<frente>.md` ao terminar.

## ESTADO (atualizado pelo coordenador, ~08:05Z, janela 74%, reset 08:30Z)
**Feito (frente A, coordenador):** compasso automático 3/4×4/4 (`structure.meter_estimate`, folga 0,3: 3/4 editadas 5/5, alarme falso 0/20 refs; `tempo.meter` no contrato); salvaguarda de saltos (`JUMP_MAX_PER_BAR=0,4` → `tempo.downbeat_fallback`); guarda no `onsets.compete` (Hey Ya quebrava); `music.vocal_env` (mid−side harmônico; corr 0,43/AUC 0,69 vs stems, FRACO) via `analyse_v02(x_lr=)`; trava de paridade (Ja Rule 0,81→1,00); pacote de escuta "inusitado" (8 faixas) enviado ao celular, ver `ESCUTA_PENDENTE.md`.
**Feito (B, Sonnet):** `export.py`/`run_export.py`/`test_export.py`; 8 faixas `lab/export/*.full.v02.json` (12 curvas novas). Tamanho ~9,6 KB/s (Blue Monday 4,3 MB) → decisão de formato (npz float16 ou 50 qps nas curvas lentas) ABERTA para o usuário.
**Rodando:** S (Opus) cena T1; B2 (Sonnet) validação de envelopes vs stems (+ correção de defasagem em `export.py`).
**Próximos do coordenador:** passar `x_lr` (estéreo) no `export.py` quando B2 terminar (vocal_env); rodar `test_music_multi.py` para garantir que meter/fallback não regrediram; revisar renders do T1; lançar S2 (T2 terreno/monólitos, Opus) quando S terminar.
**Decisões abertas para o usuário:** formato compacto das curvas; promover algo a CANON; push dos commits locais; separação de fontes por modelo para a VOZ (o DSP chega a AUC 0,69 — META E LIMITE exige medição + autorização dupla).
