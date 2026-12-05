# BRIEF — Frente A, CONTINUAÇÃO (análise musical), 2026-12-05
Cole na sessão nova (Opus 5.5, esforço alto, pasta `F:\Projetos_2\Visualizer_2027`): "Leia e execute `docs/sessions/BRIEF_A2_continuacao_analise_musical.md`."

## Antes de tudo
1. Ler `CLAUDE.md`, `docs/SECURITY.md`, **`docs/sessions/2026-12-05_HANDOFF_analise_musical.md`** (estado, números, NEGATIVOS, limites), `docs/DATA_ENGINE_CONTRATO.md` e o fim de `PROGRESSO_FABLE_A.md`.
2. NÃO reler código inteiro: os módulos são `scripts/audio/analyser/structure.py`, `notes.py`, `music.py`; os testes `scripts/audio/test_music_*.py` reproduzem todos os números. Rodar `test_music_multi.py` (~4 min) para fixar a BASE desta sessão.
3. `get_usage` no início; uma linha em `PROGRESSO_FABLE_A.md` a cada ~10 pontos de janela (mesmo formato; informar modelo/esforço).

## Regras herdadas (iguais ao brief original)
Só MIX como entrada; stems só gabarito (Sweet + 5 em `reference/Audio Reference/Stems`, gabaritos em `assets/audio/analysis/gt_*.json`; rótulos de tom/BPM/afinação do separador são úteis mas imperfeitos). Arquivos editáveis: `analyser/music.py`, `notes.py`, `structure.py`, `scripts/audio/test_music*.py`, `assets/audio/analysis/`, docs. Não editar `onsets.py`, `tempo.py`, `grid.py`, `pipeline.py`, `scripts/blender/`. Sem instalar nada, sem pesos, sem subagentes, sem `/loop` curto. Commit local a cada marco; push só com "sim" do usuário. Freios: 20 pontos sem linha de progresso → parar; 85% da janela → fechar (handoff + fila). "Bom o bastante para animar" atingido → parar de refinar e seguir.

## Fila (nesta ordem)
1. **Escuta: FEITA** (Sweet e Blue Monday perfeitos; `escuta_usuario.json`). Opcional: gerar 2–3 faixas de escuta curtas de outros gêneros (hip-hop, groove) para o usuário validar o tempo 1 onde falhamos (Candy Shop).
2. **Tempo 1 em hip-hop/groove (Candy Shop = 0).** Pista nova: kick no tempo 1 com o stem Drums como gabarito; medir nas 4 faixas confiáveis sem piorar Sweet/Mambo/Idaho (média atual 0,748).
3. **Integração com a frente B:** função de exportação `music → JSON v0.2` sem mudar `pipeline.py` (ponto de ligação no handoff); checar tamanho das curvas em faixas longas (proposta: `leads_chroma` a 25 qps).
4. **Seções em faixas longas** (Idaho 0,31; Love Missile 0,54/0,44): pistas de instrumentação/timbre por compasso (MFCC/contraste espectral), `test_music_sections_long.py`.
5. **Modos (frígio/dórico):** rótulos já verificados (Freaky = D major, Candy = F# frígio). Só a Candy erra (frígio lido como maior); avaliar perfil de modos só se houver tempo — prioridade baixa.
NÃO refinar mais o baixo (0,844; teto prático perto) nem a oitava (21/24, sem dobro falso), salvo se uma medição nova mostrar regressão.

## Entrega
Handoff do dia atualizado (seção nova "Continuação"), `FILA_DE_AGENTES.md` reabastecida, relatório curto com números base → novo, negativos e uma linha de uso (modo, janela, reset, recomendação).
