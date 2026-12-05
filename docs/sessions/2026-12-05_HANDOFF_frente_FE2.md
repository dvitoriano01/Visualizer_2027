# HANDOFF frente FE2: exportação ≤ 0,7× tempo real (EXPERIMENT, 2026-12-05)

Base: `2026-12-05_PERF1_perfil_exportacao.md` (perfil) e `2026-12-05_HANDOFF_frente_FE1.md` (1,40× → 1,20×). Modo econômico: rodadas em lote e em background; logs locais em `lab/fe2/` (fora do Git).
Medição de tempo: `test_perf_export.py --noprof --out=lab/fe2/pN/` (Private Idaho, 245 s; rodou junto com outros processos, então há ruído de ±5%). O JSON exportado de cada passo fica em `lab/fe2/pN/export.json` e é comparado campo a campo com `test_perf_diff.py`.
Trava de qualidade: `test_export_envelopes.py -- fe2_pN` (6 faixas) e `test_perf_envcmp.py -- fe1_p3 fe2_pN`, que compara com a base (queda média ≤ 0,005 e ≤ 0,02 em cada faixa).

## Passo 1: recorte em frequência antes do HPSS
- `analyser/frontend.py` (novo): `hpss_crop(S, sr, fmax, ...)` roda a mediana só em `S[:kb]`, com kb = 1º bin ≥ fmax + kperc//2 + 1, e devolve no formato completo (zeros acima). Como a mediana vertical é local (±kperc//2 bins) e a horizontal não mistura bins, todo bin ≤ fmax sai **idêntico**. `frontend.CROP = False` desliga tudo (A/B).
- Aplicado em `export` (HPSS mono, fmax 4 kHz; `_lead_side` também), `vocal._lean` (Hs e l_base, 4 kHz; `two_stage` com fmax1 = 4 kHz e fmax2 = 3,4 kHz: acima do recorte as máscaras valem 0, então o resíduo do estágio 1 vira um passa-baixa), chroma harmônico (`frontend.harmonic`, fmax 5 kHz) em `music.leads_chroma` e `vocal.lead_activity`.
- Conferência no trecho 60–120 s (`test_perf_crop.py`): HPSS da exportação, Hs, l_base e H1 idênticos (erro 0); `v_2s_*` com erro relativo máximo de 1e-4 (4,0, 4,4 e 5 kHz dão o mesmo erro: ele vem do vazamento espectral, não do recorte); chroma com erro máximo de 3e-4 e argmax 100% igual.
- **Tempo: 301 s (1,23×, base sem recorte rodando em paralelo) → 172,5 s (0,704×).** `_lean` 152 → 68 s.
- **Métricas: `fe2_p1` = `fe1_p3` em todas as chaves e faixas (queda 0,0000).** O RTF no teste das 6 faixas caiu de 1,13–1,19 para 0,65–0,69. No diff do JSON da Idaho, só 4 campos mudam: `leads_chroma` (só nos 6 quadros das bordas, o 1º e os 5 últimos: corr 0,9997), `vocal_env` (±0,001 de arredondamento), `key.margin` (0,121 → 0,122) e `key.profile` (±2e-4). Tom, acordes, seções, eventos e as outras curvas ficam iguais.

## Passo 2: `FrontEnd(x_lr, sr, x=None)` (API)
- Cache preguiçoso por parâmetros: `xs(sr_t)` (estéreo float32 reamostrado), `mono(sr_t)`, `sig(nome, sr_t)` ('x', 'mono', 'L', 'R', 'mid', 'side'), `stft`, `mag`, `hpss(nome, sr_t, n_fft, hop, kernel, margin, fmax, mask)`, `harm_chroma(sr_t, hop)`, `tempo()`, `drop(*tipos)` (libera a memória dos STFT/HPSS).
- `fe=None` opcional, com as APIs antigas mantidas: `export.export_full(..., fe=None)`, `music.analyse_v02/analyse_music/leads_chroma(..., fe=None)`, `vocal._lean/vocal_activity/lead_activity(..., fe=None)`, `bass.bass_activity(..., fe=None)`, `stereo.pan_curves(..., fe=None)`. `_sh` (FE1) continua aceito. `onsets.py`, `pipeline.py` e `tempo.py` não mudaram (o memo do FE1 em `tempo.track` já evita as repetições).
- A exportação cria um `fe` por faixa: o espectro mono, o HPSS, o chroma harmônico (que antes passava por `_sh`), os reamostrados de 22,05/12 kHz e a STFT L/R do estéreo vêm dele, e `drop()` é chamado depois do bloco mono e do estéreo.
- **Tempo: 172,8 s (0,705×), igual ao do passo 1**: depois do FE1 quase não sobra trabalho repetido; o `FrontEnd` é o gancho para paralelizar. **JSON idêntico ao do passo 1 (0 diferenças).**
- Commit dos passos 1–2 juntos (os dois foram medidos em separado; o código do passo 3 entrou no mesmo arquivo com `FAST_MEDIAN = False`).
