# ESTADO AUTÔNOMO — fonte ÚNICA para retomar após resumo de contexto ou troca de janela (2026-12-05)
**Leia isto primeiro.** Atualize a cada marco (data/hora UTC). Detalhes: `PROGRESSO_FABLE_A.md` (linhas por marco), `2026-12-05_HANDOFF_analise_musical.md`, `2026-12-05_PLANO_AUTONOMO.md`, handoffs por frente `2026-12-05_HANDOFF_frente_*.md`.

## Mandato do usuário (08:16 UTC, indo dormir)
- **Prioridade: detecção de áudio L/R (mix) em NÍVEL DE STEMS**: cada instrumento detectado com a precisão de quem tivesse os stems. Animações (T1/T2 no Blender) ficam para DEPOIS, como laboratório, quando o coordenador julgar o nível atingido.
- **≥ 6 h de trabalho** (até ≥ 14:16 UTC), **2 janelas de 5 h** autorizadas, tentar 100% de cada uma.
- **Commits a cada progresso; PUSH a cada 3 h** (autorizado pelo usuário): push 1 = 08:16 UTC (`c12bc30..fb966dc`); **push 2 ≈ 11:15 UTC; push 3 ≈ 14:15 UTC**. Antes de cada push: medir arquivos (> 50 MB nunca; mp4/.blend grandes ficam locais).
- Não perder contexto: este arquivo + memória (`mandato-autonomo-2026-12-05`, `fechar-antes-de-95`).
- **REGRA (usuário, 08:30 UTC): antes de a janela chegar a 95%, atualizar docs + handoff, agentes fecharem com commit e fazer PUSH.** Começar o fechamento a ~85%. Checar `get_usage` a cada marco.
- Limites que continuam: nada instalado; separação por modelo (Demucs etc.) só com autorização dupla (CLAUDE.md META E LIMITE); Blender só headless (MCP do Blender desconectado; reconectar é do usuário; a porta 9876 é do Space & Time).

## Metas "nível stems" (gabarito = stems Sweet + 5 faixas do usuário; escuta do usuário)
| Canal | Métrica | Hoje | Meta |
|---|---|---|---|
| kick/snare/hat | F1 ±50 ms vs onsets do stem Drums (6 faixas reais) | Sweet 0,58/0,36/0,29 (gabarito antigo circular) | ≥ 0,85 cada, erro ≤ 33 ms |
| tempo 1 | F ±70 ms | 0,965 (4 stems) + escuta 2/3 hip-hop | ≥ 0,95 + escuta |
| compasso | 3/4×4/4 | 5/5 editadas, 0/20 falso | manter |
| baixo | classe de altura por batida | 0,844 (6 faixas) | ≥ 0,85 (teto prático) |
| leads/harmonia | `lead_env` corr vs stem Other; `chord_change` AUC | chord 0,78; lead_env medindo (B2) | corr ≥ 0,7 |
| voz | `vocal_env` AUC/corr vs stem Vocals | 0,69 / 0,43 | AUC ≥ 0,85 |
| L/R | posição estéreo por instrumento | não existe | panorama por canal no contrato |

## Agentes (atualizar ao lançar/terminar)
| Frente | Modelo | Arquivos (único escritor) | Estado |
|---|---|---|---|
| Coordenador (A) | Opus | `analyser/music.py`, `notes.py`, `structure.py`, `scripts/audio/test_music*.py`, docs | ativo |
| B2 envelopes | Sonnet | `analyser/export.py`, `test_export*.py`, `assets/audio/analysis/export_*` | CONCLUÍDO (0adfc99): lag de kick/snare/hat corrigido; corr/AUC médias kick .486/.779, snare .543/.810, hat .644/.881, bass .581/.811, lead .447/.698. Fracos: lead Mambo, bass Private Idaho, kick Freaky 1. Propostas: kick por fluxo 30–150 Hz; lead por HPSS − baixo − voz |
| S cena T1 | Opus | `scripts/blender/lab_t1_tunel/**` | PAUSADO 08:25 (cena completa, sem clipes; handoff frente_S_T1) |
| S2 cena T2 | Opus | `scripts/blender/lab_t2_monolitos/**` | PAUSADO 08:20 (params/carregador; handoff frente_S2_T2) |
| D1 bateria nível stems | Opus | `analyser/onsets.py`, `pipeline.py`, `scripts/audio/test_drums*.py`, `assets/audio/bench/tuned5*.json` | CONCLUÍDO 09:12 (988348a…a89658a; handoff frente_D1_bateria): tuned5 (nmf_flux) snare/hat no mix teste 0,58/0,51→0,80/0,86; kick ~0,62 (DSP não separa kick de baixo). ALERTA: stems de referência ≈ saída do Demucs (corr 0,98–0,99) → gabaritos e o teto E1 inflados |
| V1 voz/leads | Opus | `analyser/vocal.py` (novo), `scripts/audio/test_vocal*.py` | PAUSADO 08:36 (3642873; handoff frente_V1_voz): leads pelo harmônico do side 0,78/0,91 (vs 0,45) → integrado como `lead_env2`; voz fusão 0,61/0,82 |
| L1 panorama L/R | Sonnet | `analyser/stereo.py` (novo), `test_stereo*.py`, `assets/audio/analysis/stereo_*` | CONCLUÍDO (6f929c4): pan médio estático confiável (erro ≤ 0,02; lead 0,04); curva dinâmica só como deslocamento lento (corr 0,5–0,7). API `stereo.pan_curves`, `static_summary`. A integrar no export |
| E1 separação lab | Sonnet | `test_sep*.py`, `sep_*.json`, `lab/sep/**` | CONCLUÍDO 09:08 (01cf905) |
| D2 kick × baixo | Opus | `onsets.py`, `pipeline.py`, `test_drums*.py`, `tuned6*.json` | CONCLUÍDO 09:20 (7e3d903; handoff frente_D2_kick): tuned6 = tuned5 + veto por decaimento (só candidatos fracos) + prior de grade; kick teste 0,60→0,72, bench 0,84→0,88; snare/hat iguais |

## Feito hoje (resumo; números em PROGRESSO_FABLE_A.md)
Tempo 1 0,748→0,965 (gabarito da Candy corrigido pela escuta); trava de paridade (Ja Rule 0,81→1,00); compasso automático; salvaguarda de saltos; seções com contraste espectral (15→17/35); exportação v0.2 (`music.analyse_v02`, `export.export_full`, 8 faixas em `lab/export/*.full.v02.json`); canais `chord_change` (AUC 0,78) e `vocal_env` (fraco); guarda no `onsets.compete` (Hey Ya). NEGATIVOS: kick no 1, MFCC nas seções, modos diatônicos, modulação silábica, pistas 1×3 (crash/agudos/voz/kick), peso de novidade/bateria.

## Pendências do usuário
**Separador do PRODUTO (licença: ver handoff frente_E1)**; escuta "inusitado" (8 faixas, `ESCUTA_PENDENTE.md`); formato compacto das curvas (npz/50 qps); push conforme agenda; CANON.

## Registro de horas
- 08:16 UTC: mandato recebido; push 1; cenas mandadas encerrar; plano de detecção.
- 08:20 UTC: lançados D1 (bateria nível stems, Opus) e V1 (voz/leads, Opus); S e S2 pausados com handoff. Crons da sessão: push 2 às 11:13 UTC, push 3 às 14:13 UTC, heartbeat a cada hora no minuto :47 (apagar ao fim do mandato). Pistas da cena para D1: Mambo sem hat após 3,9 s do trecho; Candy 9 kicks/10 s; Sweet sem snare antes do drop.
- ~08:40 UTC: B2 concluído (ver tabela de agentes). **Limite de uso da conta atingido**: D1 e V1 receberam ordem de fechar com commit + handoff. Ao retomar: ler os handoffs de D1/V1, integrar no `analyse_v02`/`export.py`, reexportar, push 2.
- Fila depois de D1/V1/B2: (1) coordenador integra `vocal.py` e `tuned5` no `music.analyse_v02`/`export.py` e reexporta; (2) "L/R": panorama por instrumento (posição estéreo de kick/snare/hat/baixo/voz/leads) como curva do contrato; (3) leads: melodia principal; (4) tempo 1 em hip-hop de sample (Shoop 1×3) com mais escuta.
- 08:30 UTC: **janela 2 iniciada** (0%, reset 13:30 UTC; semana 23%). D1 e V1 tinham sido cortados pelo limite (sem commit; arquivos no disco: `analyser/vocal.py`, `test_drums_align/common/gt/gt_synth.py`) e foram RETOMADOS com a mesma memória, agora com commit + handoff a cada marco. Push 2 às 11:13 UTC; o push 3 (14:13 UTC) cai DEPOIS do reset das 13:30 → fazer o fechamento + push antes de 95% desta janela (~13:00 UTC no máximo).
- 08:36 UTC: uso 12% em 5 min (alto demais; usuário pediu ritmo). **Ritmo-alvo ≈ 20%/h.** V1 mandado PAUSAR (commit + handoff `frente_V1_voz`, retomar depois); D1 (único Opus) e L1 (Sonnet) em modo econômico. Medir a cada ~15 min.
- ~09:05 UTC: **USUÁRIO autorizou (dupla confirmação) separação em stems por modelo no LAB**: "o user vai mandar áudio stereo. Vamos pegar este áudio, separa-lo em STEMS e analisa-lo internamente" → opção "Demucs no lab + checar licença". Registrado em GENERAL_GUIDE §6. Lançado E1 (Sonnet): separar as 6 faixas com `htdemucs` (CPU, cache em `lab/sep/`, fora do Git), medir envelopes/eventos nos stems separados vs reais, e levantar licenças de separadores para o produto. Coordenador integrou `lead_env2` (side harmônico) + estéreo no `export.py`/`run_export.py` (medição `estereo_v1` rodando). Uso 18% às 08:45.
- 08:53 UTC (checagem de ritmo): 23% (12% às 08:35) → ~37%/h, ACIMA do alvo (restam 77% em 4h36 → ~17%/h). Ação: D1 com rodadas em lote em background, sem acompanhar o andamento; coordenador só reage a notificações; V1 continua pausado. E1 (Sonnet) é quase só CPU. vocal_env: corrigida a deriva da taxa de quadros (hop 220 a 22,05 kHz = 100,23 qps → atraso de +5); lead_env2 medido 0,65/0,85 (vs lead_env 0,45/0,70).
- ~09:00 UTC: vocal_env após a correção: corr 0,369→0,430, AUC 0,711→0,762, lags [2,0,1,-1,0,1] (eram +5 em todas). Aguardando D1/E1.
- 09:08 UTC: **E1 CONCLUÍDO (01cf905)**, Demucs htdemucs no lab, 6 faixas, ~35 s de relógio por minuto de áudio (CPU). Envelopes vs stem real (corr/AUC), mix hoje → separado: baixo 0,58/0,81→0,82/0,94; leads 0,45/0,70→0,87/0,95; voz 0,43/0,76→0,87/0,97; kick 0,49/0,78→0,89/0,96; snare 0,54/0,81→0,88/0,96; hat 0,64/0,88→0,91/0,98. F1 de bateria ±50 ms (tuned4 SEM reajuste), mix → separado: kick 0,60→0,76, snare 0,61→0,69, hat 0,47→0,68. **Licenças (handoff frente_E1):** nenhum separador pronto tem pesos/dados com licença limpa para venda (Demucs: pesos sem licença declarada; umxl: NC; Spleeter: MIT no código, provável ok, a conferir no LICENSE). Decisão do separador do PRODUTO = usuário. D1 recebeu o pedido de um conjunto de parâmetros `tuned5_sep` para o drums separado. Uso 29% (24%/h nos últimos 15 min; só o D1 rodando).
- 09:15 UTC: **D1 CONCLUÍDO.** Gabarito novo por NMF no stem Drums (sintético: 0,945/0,942/0,963). tuned5 (`method: nmf_flux`) no mix, ajuste→teste: kick 0,64/0,60, snare 0,82/0,80, hat 0,89/0,86; erro de tempo mediano 0–5 ms. **ALERTA CRÍTICO: os stems de referência do usuário são quase idênticos à saída do Demucs** (forma de onda corr 0,98–0,99 em Sweet/Candy/Freaky/Idaho; 0,92 Love Missile; 0,72 Mambo) → gabaritos de stem herdam erros do separador e o teto do E1 está INFLADO (Demucs medido contra Demucs). Verdade independente = bench sintético (E-GMD) + escuta do usuário (`lab/escuta/<faixa>_drums_gt.wav`: grave centro = kick, médio esq. = snare, agudo dir. = hat). Coordenador ligou tuned5 na exportação (eventos; envelopes continuam do tuned4 validado pelo B2), passou estéreo ao pipeline e está reexportando as 8 faixas. Uso 31%.
- 09:15 UTC (heartbeat): uso 34%, reset 13:30; rodando D2 (Opus) + reexportação das 8 faixas (CPU). Sem lançamento novo (ritmo ~alvo). Pedidos ao usuário: escuta dos pacotes `lab/escuta/*_drums_gt.wav` (kick de Sweet/Love Missile/Mambo) e decisão do separador do produto.
- 09:22 UTC: **D2 CONCLUÍDO.** tuned6: kick mix ajuste 0,64 (neutro), teste 0,60→0,72; bench sintético 0,936→0,948 / 0,843→0,875; Candy 0,97, Idaho 0,86; Mambo 0,32, Freaky 0,42 (suspeita de percussão grave/gabarito). NEGATIVO: veto por nota do baixo (Basic Pitch marca nota no próprio kick). Diagnóstico: Love Missile/Sweet não respondem a nenhum atributo (AUC ~0,6) → provável gabarito ruim (stems ≈ Demucs). **Exportação passa a usar tuned6** (run_export); reexportação das 9 faixas reiniciada (a de tuned5 foi interrompida; matei só o Blender headless dela, PID do dia 05, o Blender do dia 04 (Space & Time) intocado). Uso 39% às 09:21 (~20%/h). Sem agente rodando; próximo da fila: escolher com base no ritmo.
