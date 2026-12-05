# Handoff frente B3 — envelope do baixo pela mix estéreo (2026-12-05) — EXPERIMENT

Modo econômico (Sonnet, lotes em background). Arquivos: `scripts/audio/analyser/bass.py` (novo), `test_bass_feats.py` (extrai atributos + gabarito, cache em `lab/b3/`, fora do Git), `test_bass_eval.py` (single/fuse), `test_bass_lag.py`, `test_bass_api.py`; saídas `assets/audio/analysis/bass_eval.json`, `bass_lag_eval.json`, `bass_api_eval.json`.

## Resultado
Métrica = a do B2 (corr de log-suavizados, AUC limiar 15% do p95, lag ±5), funções copiadas de `test_export_envelopes.py`; a base reproduzida bate com o B2 (0,581/0,811).

**Melhor: `bass_activity` = centro por coerência L/R (p=4) → HPSS com kernel temporal longo (61×31) → RMS 30–250 Hz.** Sem coeficientes aprendidos (não há ajuste; a escolha entre ~40 variantes é o único viés). corr/AUC médias 0,581/0,811 → **0,687/0,878** (+0,11 / +0,07), sem atingir 0,75.

| faixa | atual (corr/AUC/lag) | novo (corr/AUC/lag) |
|---|---|---|
| Sweet | 0,755/0,929/−4 | 0,787/0,920/−5 |
| Candy Shop | 0,661/0,985/−5 | 0,783/0,998/−4 |
| Freaky 1 | 0,441/0,629/−20* | 0,566/0,694/−2 |
| Love Missile | 0,523/0,796/0 | 0,657/0,916/0 |
| Mambo | 0,848/0,997/−3 | 0,810/0,997/−3 |
| Private Idaho | 0,258/0,528/0 | 0,517/0,741/+4 |
| média | 0,581/0,811 | 0,687/0,878 |
(*lag em ±20; no ±5 do B2 fica −5/−4/0/0/−3/0 vs −5/−4/−2/0/−3/+4.)

Tempo: 0,02× tempo real (1–5 s por faixa; resample a 12 kHz + STFT só até 600 Hz). Limite 0,3× folgado.

## Candidatos (teste deixa-uma-faixa-fora quando ridge)
- (a) centro por coerência: sozinho já é o ganho (c4_h61_all 0,687/0,878; p=1 0,669/0,864; mid sem máscara 0,630/0,841). Ridge sobre m/c1/c4: 0,668/0,879 (sem ganho sobre a máscara pura).
- (b) kernel HPSS longo: 31→61 melhora (mid 0,609→0,630; centro 0,659→0,687); 101 não melhora. Subtrair o kick: ridge com curva de ativação do kick (tuned6, decaimentos 5/15/40 quadros) + h61: 0,691/0,879 (+0,004 sobre a máscara pura; NÃO vale a dependência do detector).
- (c) bandas 40–200 e piso adaptativo (percentil 10 em 3 s): PIOR (40–200: −0,03; piso: −0,1 a −0,2). Sub-bandas por ridge: 0,611/0,794 (teste), sobreajusta.
- (d) ridge com tudo (13 atributos): ajuste 0,735/0,910, teste 0,631/0,853 → sobreajuste com 6 faixas.
Pare: 4 candidatos, o ganho ficou na máscara de centro + kernel longo; ridge/kick não acrescentam.

## Lag (por que varia de −5 a +4)
A correlação do envelope em função do lag é um platô largo (envelope lento), então o argmax salta entre faixas (Freaky 1 vai a −20, em curvas ainda mais planas). Medindo o lag pela taxa de SUBIDA (fluxo positivo do log-envelope) a mix da banda 30–250 Hz vs o stem dá **−1 em 5/6 faixas (−2 Love Missile; +1 Mambo)**, i.e. alinhado a ≤ 1 quadro: não há atraso real a corrigir. Corrigir pelo argmax do envelope seria ruído. Nota: o stem é quase saída do Demucs (corr 0,98–0,99 com Demucs): Freaky 1 e Private Idaho podem ter gabarito ruim; ganho relativo é o confiável.

## API
`analyser.bass.bass_activity(x_lr, sr, fps=100) -> dict(env, conf)`: `env` 0..1 (p99,5 da faixa), `conf` 0..1 = fração tonal/sustentada da energia do baixo (suavizada 0,5 s; baixa = baixo curto/percussivo, ex. Private Idaho mediana 0,36). Depende de `vocal.center_mask` (só leitura) e `lab_env` para librosa.

## Recomendação
Integrar no `music.analyse_v02`/`export.py` como `bass_env` (substitui HPSS k31 mono); manter o antigo como `bass_env_legacy` se quiser. Limite do DSP aqui ~0,69/0,88 (Demucs dá 0,82/0,94, mas a licença do separador do produto está em aberto). Freaky 1 e Private Idaho seguem fracos (0,57/0,52): escuta/gabarito independente antes de insistir.
