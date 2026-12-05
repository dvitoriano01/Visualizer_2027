# PERF1: perfil da exportação completa (`export_full`), só medição

EXPERIMENT, 2026-12-05. Nenhum código do analisador foi alterado. Script: `scripts/audio/test_perf_export.py` (wrappers de monkeypatch só no script). Saídas locais (fora do Git): `lab/perf1/perf_stages.json`, `perf_calls.json`, `cprofile_top.txt`, `run.log`.

Faixa: B-52s, Private Idaho (Remix), 245,0 s, estéreo 44,1 kHz, `tuned6`. CPU: 24 núcleos lógicos, mas todo o código roda em 1 thread.
Resultado: **342,4 s = 1,40× tempo real** (com wrappers) e 342,0 s com cProfile. O overhead da instrumentação é desprezível. Reproduz o 1,25–1,43× já observado.

## 1. Achado principal

**79% do tempo é a mediana do HPSS.** `scipy.ndimage.rank_filter` (a mediana 2D dentro de `librosa.decompose.hpss`) soma 234,6 s (69%) em 40 chamadas. `softmask` do próprio HPSS soma mais 32,3 s (9,5%). Os 20 HPSS somam 270 s inclusivos; os outros ~72 s são STFT, CQT, Basic Pitch, NMF e o resto.

STFT, resample, CQT e Basic Pitch NÃO são o problema:

| Primitiva | Chamadas | Tempo |
|---|---|---|
| HPSS espectral (`decompose.hpss`) | 20 | 270,1 s (inclui `effects.harmonic` 2×, que contém HPSS: 29,4 s) |
| STFT librosa | 16 | 7,9 s |
| STFT numpy (`dsp.stft_mag`) | 7 | 6,6 s |
| `chroma_cqt` (CQT interna) | 3 (+1 `cqt` direta) | 5,7 s (+0,15 s) |
| Basic Pitch (`bp_posteriors`) | 1 | 3,7 s |
| ISTFT | 4 (6 no cProfile, que vê as 2 internas de `effects.harmonic`) | 3,0 s |
| Resample | 5 | 0,66 s |

## 2. Tempo por etapa (inclusivo / próprio)

| Etapa | n | incl. s | próprio s | % |
|---|---|---|---|---|
| `vocal._lean` (voz + leads, atributos) | 1 | 151,6 | 151,6 | 44% |
| `export._stereo` (`stereo.pan_curves`) | 1 | 54,2 | 54,2 | 16% |
| `export._lead_side` (lead_env2 legado) | 1 | 37,6 | 35,9 | 11% |
| `music.analyse_v02` (tudo de bateria + música) | 1 | 42,3 | 0,2 | 12% |
| ...`music.analyse_music` | 1 | 29,2 | 0,3 | |
| ......`music.leads_chroma` | 1 | 16,7 | 16,7 | 4,9% |
| ......`notes.transcribe_bass` (inclui Basic Pitch 3,7 s) | 1 | 7,2 | 7,2 | 2,1% |
| ......`structure.analyse_structure` | 1 | 4,9 | 0,2 | 1,4% |
| ...`pipeline.analyse` (eventos de bateria) | 1 | 10,4 | 0,1 | 3,0% |
| ......`onsets.detect_drums` | 1 | 7,8 | 5,3 | |
| ...`tempo.track` | **3** | 7,6 | 7,6 | 2,2% |
| `vocal.lead_activity` (re-calcula o chroma) | 1 | 16,4 | 16,4 | 4,8% |
| `onsets.curves` (envelopes de bateria) | 1 | 4,6 | 4,6 | 1,3% |
| `bass.bass_activity` | 1 | 4,6 | 4,6 | 1,3% |
| `export._spec` (STFT 2048, hop 441) | 3 | 2,3 | 2,3 | 0,7% |
| `export_full`: HPSS direto da faixa mono (bass_env legado + lead_env) | 1 | 29,6 | | 8,6% |

As linhas aninhadas (...) são partes de `music.analyse_v02`. `vocal.vocal_activity` mostra 0 s porque só lê o `_F` já pronto.

## 3. Os 5 maiores custos

1. **`vocal._lean`: 151,6 s (44%).** `two_stage` roda 3× (sinais m, c1, s): em cada uma, HPSS de 2049×12249 com n_fft 4096 (29,1–29,7 s) e HPSS de 257×42202 (7,3–7,5 s). Soma 111 s. Mais 2 HPSS de 1025×12249 (15,7 s com margin 2; 14,6 s da `l_base`).
2. **`export._stereo`: 54,2 s.** 6 HPSS recortados por banda (0,1 / 3,0 / 6,4 / 12,2 / 5,1 / 6,1 s = 32,9 s), mais `agg`/`_accumulate` ~9 s. A saída é a 10 qps, mas o cálculo é a hop 512 (86 qps).
3. **`export._lead_side`: 37,6 s**, HPSS de 1025×24498 (35,3 s). Com `x_lr` presente, o resultado vira só `lead_env2_legacy`: custa 11% para um campo legado.
4. **HPSS direto em `export_full`: 29,6 s** (mono 44,1 kHz, hop 441), para `bass_env_legacy` e `lead_env`.
5. **Chroma harmônico duplicado: 16,7 s + 16,4 s.** `music.leads_chroma` e `vocal.lead_activity` fazem a mesma coisa: resample para 22,05 kHz, `effects.harmonic(margin=2)` (HPSS 14 s) e `chroma_cqt(hop 512, fmin C3, 5 oitavas)`. Mesmo sinal, mesmos parâmetros.

## 4. Chamadas repetidas

| Item | Chamadas e parâmetros | Observação |
|---|---|---|
| `tempo.track` | **3×** (STFT 2048, hop 441, 0,8 s cada). `music.analyse_v02` (l.151), `pipeline.analyse` (l.13) e `onsets.detect_drums` (l.160, `from .tempo import track`) | 2 são duplicatas puras: −5,1 s |
| `stft_mag(n 2048, hop 220)` | 2×: `detect_drums` e `onsets.curves` (1,6 s cada) | compartilhável: −1,6 s |
| `stft_mag(2048, hop 441)` | 3× em `tempo.track` + `librosa.stft(2048, 441)` 3× em `_spec` | mesmos parâmetros |
| STFT 2048, hop 441, 22,05 kHz | mid/L/R em `_lean` e `vocal` | compartilhável |
| Resample para 22,05 kHz | 5×: `vocal.prep` (2 canais), `beat_features`, `transcribe_bass`, `leads_chroma` (mono), + 12 kHz em `bass` | só 0,66 s, mas é o gancho do front-end |
| `effects.harmonic` (margin 2) | 2×, mesmo sinal mid 22,05 kHz | −16,4 s (`lead_activity`) |
| HPSS do side (`aS`, margin 2) | `_lean` (22,05 kHz, 15,7 s) e `_lead_side` (44,1 kHz, 35,3 s) | mesmo conceito, taxas diferentes |
| HPSS do mid/mono (kernel 31, margin 1) | `_lean.l_base` (50 qps), `export_full` (100 qps), `leads_chroma` (outro margin) | não idênticos: taxa de quadros diferente |
| `two_stage` | 3×, com a mesma configuração, em sinais diferentes (m, c1, s) | independentes, mas caras |
| CQT | `structure.beat_features` (chroma C2 6 oitavas + CQT C1 36 bins) e 2× chroma harmônico | custo baixo (5,7 s) |
| `onsets.nmf_kl_fixed` | 1× (1,8 s) | ok |

STFT librosa 16×, numpy 7×, ISTFT 4×, resample 5×, `chroma_cqt` 3×, `cqt` 1×, HPSS 20×, Basic Pitch 1× (3,7 s dos 7,2 s de `transcribe_bass`).

## 5. Arquitetura proposta: front-end compartilhado

### 5.1 Objeto

`analyser/frontend.py` (novo), classe `FrontEnd(x_lr, sr)` com cache preguiçoso (cada produto é calculado na primeira vez que alguém o pede, chave = parâmetros):

- `fe.xs(sr_t)` -> estéreo reamostrado (22,05 kHz; 12 kHz do baixo) e `fe.mono(sr_t)` / `fe.mid(sr_t)` (mesmo sinal para `leads_chroma` e `_lean`).
- `fe.stft(canal, sr_t, n_fft, hop)` -> complexo; `fe.mag(...)` -> módulo (`canal` em L, R, mid, side, mono). Substitui `_spec`, `stft_mag` e os `librosa.stft` repetidos.
- `fe.hpss(canal, sr_t, n_fft, hop, kernel, margin, mask, fmax)` -> (H, P) com **recorte em frequência** (`fmax`), que é o principal ganho (seção 5.3).
- `fe.harm_chroma()` -> (yh, chroma_cqt C3, hop 512), calculado uma vez para `leads_chroma` e `lead_activity`.
- `fe.tempo()` -> resultado único de `tempo.track`.
- `fe.kicks`, etc., ficam fora: são resultados, não front-end.

### 5.2 Compatibilidade das APIs (as atuais continuam valendo)

Regra: cada função ganha um parâmetro opcional `fe=None`; com `None` cria um `FrontEnd` privado e se comporta como hoje. A exportação passa um único `fe` a todos.

| Função | Mudança |
|---|---|
| `export.export_full(x, sr, params, source, x_lr)` | cria `fe`; passa a `analyse_v02`, `_lean`, `bass`, `stereo`, `onsets.curves`. Troca `_spec`/HPSS direto por `fe`. `_lead_side` só roda se pedido (flag `legacy=False`) |
| `music.analyse_v02(..., _F=None)` | novo `fe=None`; passa a `pipeline.analyse`, `T.track`, `analyse_music` |
| `music.analyse_music`, `leads_chroma(x, sr, beats, ..., fe=None)` | usa `fe.harm_chroma()` |
| `structure.analyse_structure/beat_features(..., fe=None)` | usa `fe.xs(22050)` e `fe.mag` |
| `notes.transcribe_bass(x, sr, ..., fe=None)` | usa o resample 22,05 kHz do `fe` |
| `pipeline.analyse`, `onsets.detect_drums/curves(..., fe=None)` | STFT 2048/220 via `fe`; `tempo` via `fe.tempo()` |
| `tempo.track(x, sr, fe=None)` | STFT via `fe`; memoização por `fe` |
| `vocal._lean`, `vocal_activity`, `lead_activity` | `_F` já existe (INT1); adicionar `fe=None`; `lead_activity` usa `fe.harm_chroma()` |
| `bass.bass_activity(x_lr, sr, ..., fe=None)` | STFT 12 kHz via `fe` (barato: 0,5 s) |
| `stereo.pan_curves(x_lr, sr, ..., fe=None)` | STFT via `fe` |

### 5.3 Ganho estimado por item (números do perfil, tempo inclusivo desta rodada)

| # | Item | Ganho estimado | Tipo de risco |
|---|---|---|---|
| 1 | `_lead_side` só quando pedido (com `x_lr` o resultado só vira `lead_env2_legacy`) | **−37,6 s** | muda o conteúdo de um campo legado (ou fica opcional) |
| 2 | Chroma harmônico compartilhado (`leads_chroma` + `lead_activity`) | **−16,4 s** | nenhum se o sinal for idêntico (conferir float32 × float64) |
| 3 | **Recorte em frequência antes de todo HPSS** (todas as bandas usadas ≤ 4 kHz): `fmax` ≈ 4,2 kHz | **≈ −120 s** (ver abaixo) | em-banda igual (a mediana é local: ±15 bins); no `two_stage` o resíduo ressintetizado muda levemente fora da banda |
| 4 | `tempo.track` 1× em vez de 3× | −5,1 s | nenhum |
| 5 | STFT 2048/220 e 2048/441 compartilhados | −1,6 a −3 s | nenhum |
| 6 | Stereo: HPSS a ~21 qps (hop 2048) em vez de 86 qps, saída é 10 qps | ≈ −25 s | **muda resultado**, revalidar vs stems (corr 0,5–0,7) |
| 7 | Paralelismo entre ramos independentes (voz/leads, stereo, bateria, baixo/música) e entre as 3 `two_stage` | só tempo de relógio; ver 5.4 | `rank_filter` solta o GIL? Verificar. Senão, ProcessPool |

Detalhe do item 3 (fração de bins mantida: 4,2 kHz sobre o Nyquist, mais 15 bins de margem do kernel):
- `export_full` HPSS mono 44,1 kHz (29,6 s): 20% dos bins -> ≈ −23,7 s.
- `_lean`: `Hs` 15,7 s e `l_base` 14,6 s a 38% -> ≈ −18,7 s; `two_stage` 3× (29,6 s a 37% + 7,5 s a 43%) -> ≈ −68 s. Subtotal ≈ −87 s.
- `leads_chroma` HPSS (14,1 s, que já fica uma só vez depois do item 2) a 40% -> ≈ −8,5 s.
- `stereo` já recorta por banda; o `softmask` e `rank_filter` aqui ficam como hoje.
- Total ≈ −120 s. O `softmask` (32 s no total) também encolhe junto.

**Soma dos itens 1–5: de 342 s para ≈ 160 s (≈ 0,65× tempo real; ganho ≈ 2,1×).** Com o item 6: ≈ 135 s (≈ 0,55×). Os custos que sobram: stereo ≈ 54 s (≈ 29 s com o item 6), bateria + tempo + estrutura + notas ≈ 45 s, STFT/CQT/resto ≈ 25 s, `two_stage` ≈ 40 s.

### 5.4 Tempo de relógio (produto em nuvem)

Os ramos são independentes depois do front-end: `_lean` (+ voz/leads), `stereo`, bateria+música, baixo. Com 4 ramos em paralelo e as 3 `two_stage` repartidas, o limite é o ramo mais longo (≈ 45–55 s após os itens 1–5), isto é **≈ 0,2× tempo real em 4+ núcleos** (estimativa, não medida). Custo de CPU total igual ao da linha anterior, então é uma troca de tempo por núcleos. No Blender embutido, ProcessPool tem restrições (verificar antes). Se `rank_filter` liberar o GIL, ThreadPool basta.

## 6. Ordem de implementação (cada passo valida com o placar e com diff dos JSON)

1. **Memo de `tempo.track` + STFT 2048/220 e 2048/441** (itens 4–5): trivial, resultado idêntico bit a bit.
2. **Chroma harmônico compartilhado** (item 2): conferir `np.allclose` do chroma de `leads_chroma` e de `lead_activity`; ganho 16 s.
3. **`_lead_side` opcional** (item 1): decidir com o usuário se `lead_env2_legacy` ainda é usado; se sim, derivar do `Hs` de `_lean` (22,05 kHz, 50 qps, interpolar).
4. **`fmax` no HPSS** (item 3): comparar HPSS recortado × completo na banda (esperado `allclose` em-banda) e, para `two_stage`, rodar o placar de voz/leads (corr/AUC no teste deixa-uma-fora) para garantir ≥ ao atual. É o passo de maior ganho e o de maior cuidado.
5. **`FrontEnd` formal** (STFT/resample em cache, parâmetro `fe`): consolidação, ganho pequeno por si só, mas é o gancho para o paralelismo.
6. **Stereo a hop maior** (item 6): só com revalidação e aprovação, pois muda o resultado.
7. **Paralelismo por ramo** e medição em 4+ núcleos.

Medir cada passo com `test_perf_export.py` (mesma faixa) e registrar o ganho real × estimado aqui.

## 7. Riscos

- Em-banda igual, mas o `two_stage` ressintetiza o resíduo (ISTFT): se recortar o estágio 1, o resíduo perde o conteúdo > 4 kHz e o estágio 2 muda levemente; se o `fmax` entrar só depois da máscara, o ganho do estágio 1 cai. Alternativa segura: recortar só a mediana e aplicar a máscara no espectro completo (ganho menor, ~60% do estimado).
- As features dos modelos fixos de voz/leads (ridge/logística) foram calibradas com a saída atual; qualquer mudança numérica pode degradar um pouco. Conferir com o placar antes de integrar.
- A duplicação do chroma presume o mesmo sinal: `leads_chroma` usa `x` = média L/R em float64 resampleada; `lead_activity` usa `(y0+y1)/2` reamostrado em float32. Diferença numérica pequena, mas medir.
- `fe` guarda espectros grandes (um STFT 4096×12249 complexo ≈ 200 MB; vários canais passam de 1 GB numa faixa de 4 min): definir o que fica em cache (mid e side 22,05 kHz sim; L/R de 44,1 kHz não) e liberar a memória a cada etapa. Faixas longas (7+ min) agravam.
- Paralelismo: o Python embutido do Blender e o `multiprocessing` no Windows exigem cuidado (spawn); o produto em nuvem não terá essa limitação.
- Medição de uma única faixa (Idaho, 245 s) e uma única máquina; o custo do HPSS escala com o tamanho do espectro, então os ganhos relativos devem valer para as outras faixas (as 8 anteriores ficaram em 1,25–1,43×).
- Esta medição não inclui carga/decodificação do MP3 nem escrita do JSON (~0,2 s de decodificação, serialização desprezível).
