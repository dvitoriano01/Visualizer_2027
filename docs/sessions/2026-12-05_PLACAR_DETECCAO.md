# PLACAR GERAL DA DETECÇÃO L/R (mix) — 2026-12-05, atualizado ao fim da tarde (QA2)

Status: **EXPERIMENTS** (nada aqui é CANON). Só documentação; nenhum código alterado. Versão da manhã (QA1, ~10:20 UTC) resumida na seção "Manhã" no fim. Fontes: `2026-12-05_ESTADO_AUTONOMO.md` (entradas de 13:00 UTC em diante) e handoffs `2026-12-05_HANDOFF_frente_{FE2,VOZ2,QUAL1,KICK3,KICK4,BAIXO2,SNARE1,BAIXO3,VOZ3,LEAD3,KICK5,VOZ4}.md`.

## Ressalvas (ler primeiro)
- **Verdade usada** em cada linha: **stems ≈ Demucs** (os stems do usuário são quase saída do Demucs: corr 0,98–0,99; gabaritos derivados herdam os erros do separador), **bench sintético** (verdade exata; confiável) ou **escuta** do usuário.
- **O 0,80 da CAIXA não é confiável (SNARE1):** o gabarito v1 da caixa está inflado em 5/6 faixas (1,9–3,4 eventos/s, sem backbeat; só Candy plausível). O gabarito v2 (bench solo 0,972) ainda não foi validado por escuta.
- **Gabarito v1 do KICK era ruim** (escuta do usuário: "o click toca várias notas"; Sweet 72 kicks em 15 s). Desde 14:01 a medição usa o **gabarito v2** (intervalo mediano ≈ batida, 0 intervalos < 90 ms), ainda **sem escuta de confirmação** (`lab/escuta3`).
- A grade de batida (metrônomo) foi validada por escuta do usuário.

**Integrado na exportação hoje:** tuned9 (kick: tuned8 logístico com dcen + 2º modelo para 808 em regra OU), BAIXO3 `kick_sub` com salvaguarda mono, VOZ3 `v3mix`, LEAD3 `lead3all`, FE2 (FrontEnd + recorte em frequência antes do HPSS).
**NEGATIVOS da tarde (não integrados):** tuned10 caixa (`snare_lr`, LOFO 0,16, sobreajuste), KICK5 periodicidade (teste 0,818→0,812, bench cai), VOZ4 vibrato/jitter de f0 (teste 0,740→0,694/0,626; v4mix +0,005 otimista, reprova em Mambo), tuned8_grid (teste 0,86 mas bench 0,92/0,90; escolher seria olhar o teste).

## Placar atual por canal (exportação com `ENV_TUNED=tuned9`, tag `lead3_t9`, verificado pelo coordenador; envelopes a 10 qps, corr/AUC vs stem, média de 6 faixas)
Legenda de status: **atingido**, **abaixo**, **BLOQUEADO por escuta**, **NEGATIVO** (tentativa refutada; fica o estado anterior).

| Canal | Número atual | Meta | Verdade usada | Status |
|---|---|---|---|---|
| **Kick** (F1 ±50 ms, vs gabarito v2) | ajuste 0,837; teste 0,818; bench sintético 0,969/0,919; 808 longo (validação) 0,54; erro de tempo mediano ~1 ms | F1 ≥ 0,85; tempo ≤ 33 ms | gabarito v2 (≈ Demucs + regras de pico grave/clique/90 ms; sem escuta) + bench sintético | **abaixo** no mix (0,82–0,84); **atingido** no bench e no tempo; v2 **BLOQUEADO por escuta** (`lab/escuta3`); Mambo 0,71 (seção 10–22 s ambígua, KICK5; `lab/escuta5`); 808 só sintético |
| **Caixa** | 0,80 (gabarito v1) **não confiável**; vs v2: tuned9 não medido como alvo, tuned10 0,38/0,37 | F1 ≥ 0,85 | gabarito v1 inflado (SNARE1); v2 sem escuta | **BLOQUEADO por escuta** (`lab/escuta4`); tuned10 **NEGATIVO** |
| **Hat** | ajuste 0,89; teste 0,86; bench 0,875/0,988 (da manhã; inalterado) | F1 ≥ 0,85 | gabarito NMF do stem (mesma origem do v1; não auditado como a caixa) + bench | **atingido** (confiança média) |
| **Baixo** `bass_env` | 0,705/0,888 (Sweet 0,788, Candy 0,788, Freaky 0,643, Love Missile 0,663, Mambo 0,816, Idaho 0,532); bench novo 0,623→0,729; VOZ2 0,743→0,797 | corr ≥ 0,7; AUC ≥ 0,85 | stem ≈ Demucs + bench sintético (baixo×kick) | **atingido** (corr 0,705 no limite; Idaho 0,53 fraco); ganho depende do kick bom (tuned9) |
| **Baixo** classe de altura por batida | 0,844 (da manhã; tonalidade 5/6) | ≥ 0,85 | consenso pYIN/CQT/Basic Pitch no stem + rótulos do usuário | **atingido** (teto prático) |
| **Voz** `vocal_env_10` | 0,760/0,877 (Sweet 0,81, Candy 0,80, Freaky 0,64, Love Missile 0,72, Mambo 0,70, Idaho 0,90); VOZ2 bench 0,771 sem contaminação 0,763 | AUC ≥ 0,85 | stem ≈ Demucs + bench sintético VOZ2 | **atingido** (AUC); Freaky 0,64 fraco; v3mix treinou nas 6 faixas (estimativa sem contaminação 0,763); VOZ4 **NEGATIVO** |
| **Leads** `lead_env2_10` | 0,765/0,916 (Sweet 0,669, Candy 0,857, Freaky 0,846, Love Missile 0,598, Mambo 0,856, Idaho 0,766); estimativa sem contaminação +0,011; VOZ2 leads 0,839 | corr ≥ 0,7 | stem "Other" ≈ Demucs + bench VOZ2 | **atingido** (Love Missile e Sweet abaixo de 0,7) |
| **Leads** chroma (classe de altura/quadro) | top-1 0,577, top-3 0,861 (da manhã); MEL1 (melodia Viterbi) 0,49–0,575 | sem meta numérica | stem Other ≈ Demucs | **NEGATIVO** (MEL1); fica o chroma CQT do mid como cor/harmonia |
| **Tempo 1** (downbeat) | F 0,965 (4 faixas); hip-hop de sample 2/3 | ≥ 0,95 | stems + escuta do usuário (Sweet, Blue Monday, Candy altas) | **atingido**; Shoop 1×3 = limite; `lab/escuta2/04–07` pendentes |
| **Compasso 3/4 × 4/4** | 5/5 editadas; 0/20 alarme falso | manter | edição conhecida | **atingido** (sem faixa real em 3/4) |
| **Acordes / seções / pan** | chord_change AUC 0,78; fronteiras 22/35 (precisão 0,42); pan médio erro ≤ 0,02 (todos da manhã, sem mudança) | — | stems ≈ Demucs | acordes e seções **abaixo**/perto; pan **atingido** (confiança média/baixa) |
| **Custo da exportação** | **0,31–0,36× tempo real** (era 1,40× de manhã) | ≤ 0,7× | medido | **atingido** (FE2; métricas iguais) |

## Pendências que dependem de ESCUTA (detalhe e formato de resposta em `2026-12-05_ESCUTAS_PENDENTES.md`)
Kick v2 (3 faixas), tempo 1 inusitado (4), caixa A × B (3), Mambo kick A × B. Cada resposta desbloqueia a validade do gabarito e, portanto, o fechamento do kick e da caixa.

## Manhã (QA1, ~10:20 UTC; resumo)
- Bateria tuned6: kick ajuste 0,64 / teste 0,72 (hoje sabido inflado/ruim pelo gabarito v1); caixa 0,82/0,80 (gabarito v1, não confiável); hat 0,89/0,86; erro de tempo 0–5 ms.
- Baixo: bass_env 0,686/0,878 (B3); classe de altura 0,844; tonalidade 5/6.
- Voz 0,508/0,826 na exportação (era log duplo na medida; INT1 corrigiu para 0,74/0,87); leads `lead_env2` 0,652/0,847.
- Tempo 1 0,965; compasso 5/5 e 0/20; seções 22/35; pan ≤ 0,02; acordes AUC 0,78.
- Ressalva da manhã que permanece: quase todo gabarito vem de stems ≈ Demucs; verdade independente = bench sintético + escuta.
