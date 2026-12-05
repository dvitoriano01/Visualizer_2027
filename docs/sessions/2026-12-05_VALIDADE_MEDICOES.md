# VALIDADE DAS MEDIÇÕES de baixo, voz e leads (VAL, 2026-12-05) — EXPERIMENTS
Só medição e documentação (nenhum `analyser/*` nem `tuned*.json` alterado). Contexto: ISSUE-2026-12-05-02 (régua não independente). Estado da exportação medido: **tuned4, `KICK_SUB=False`**, voz `v3mix`, leads `lead3all`, baixo padrão (tag `reverte_t4` em `export_envelopes_eval.json`).

## 1) Tabela de validade (corr / AUC a 10 qps, média de 6 faixas, salvo indicação)
| Canal (variante exportada) | vs stems na exportação | Treinado contra stems? | Estimativa sem contaminação | Bench sintético VOZ2 (8 mixes, verdade exata) | Bench novo VAL (4 mixes, cond. `full`) | Leitura |
|---|---|---|---|---|---|---|
| **Baixo** `bass_env` (padrão: centro L/R + HPSS 61x31, sem `kick_sub`) | 0,686 / 0,878 (Freaky 0,57; Idaho 0,52) | Não há coeficientes aprendidos; parâmetros escolhidos olhando os stems (viés pequeno) | n/d (não treina) | 0,743 / 0,918; **caso 4: 0,09** (kick/808 sub domina); BAIXO2 (kicks sintéticos, 12 casos): **0,623 / 0,883**, falso em `sem_baixo` 0,92–0,98, staccato travado no kick 0,41–0,47 | 0,69 / 0,91 (3 de 4 mixes válidas) | Número de stems **não está inflado**; o bench sintético é mais duro nos casos com 808/kick longo. Confiável só quando não há kick sub dominante |
| **Voz** `vocal_env_10` (`v3mix` = média padrão + logística v3) | 0,760 / 0,877 (Freaky 0,64; Love 0,72; Idaho 0,90) | **Sim**: padrão e v3all treinaram nas 6 faixas; `v3mix` usa `v3all` | Padrão leave-one-out 0,70/0,86 (em-amostra 0,74/0,87): **inflação ~0,04**. `v3mix_adj` (fit só Sweet/Candy/Love): 0,763/0,886 real; faixas de teste Freaky 0,649, Mambo 0,694, Idaho 0,894 | 0,766 / 0,908 (`v3mix_adj` 0,771/0,910) | 0,80 / 0,90 | Ganho do v3 sobre o padrão (+0,02) está dentro da inflação de treino; AUC ≈ 0,88–0,91 é estável nos três regimes |
| **Leads** `lead_env2_10` (`lead3all`) | 0,765 / 0,916 (Love 0,60; Sweet 0,67) | **Sim**: ridge/padrão nas 6 faixas; `lead3all` ajusta nas 6 | `lead3` (fit 3 faixas): teste Freaky 0,874, Mambo 0,883, Idaho 0,762 contra padrão 0,864/0,876/0,745 (**+0,01**, nas faixas de teste) | 0,839 / 0,936 (`lead3` 0,828/0,930) | 0,755 / 0,93 | Número bom e coerente nos dois regimes; o ganho do LEAD3 sobre o padrão é ~+0,01 honesto (o resto é treino) |

Avisos de independência (valem para TODAS as linhas):
1. O "bench com verdade exata" mistura **stems do Demucs** das mesmas 6 (+1) faixas em que voz/leads treinaram: a verdade é exata só em relação ao stem (que já é ≈ Demucs, corr 0,98 com os stems de referência) e o material de origem **não é novo**. Ele elimina o viés de arranjo e de vazamento entre fontes, mas não o de treino. Só 2 evidências realmente independentes existem hoje: BAIXO2 (kicks e baixo staccato sintéticos) e a escuta do usuário.
2. Onde o número de stems pode estar inflado: **voz (~0,04) e leads (~0,01–0,03)**, pelo treino; baixo não.
3. Os números absolutos da exportação (10 qps) e dos testes dos handoffs diferem um pouco (outro caminho de entrada/normalização): ex. leads 0,765 (exportação) × 0,803 (teste LEAD3).

## 2) Robustez no bench (VAL: 4 mixes cruzadas de 40 s, semente 7, variantes da exportação; `val_robust.py`, `val_snr.py`, `val_agg.py`)
Condições: tipo de acompanhamento (tirar uma família de cada vez) e nível do alvo (−12, −6, +6 dB sobre o nominal). SNR = potência do alvo ÷ resto da mix, na banda do canal (mediana nos blocos ligados). n = 4 mixes (3 para o baixo: numa delas o baixo sorteado é ~65 dB mais fraco que o resto na banda; excluída). Variância alta; tendência vale, decimais não.
| Nível do alvo (corr / AUC) | −12 dB | −6 dB | nominal | +6 dB |
|---|---|---|---|---|
| Voz (SNR banda ≈ −13 / −7 / −1 / +5 dB) | **0,54 / 0,76** | 0,70 / 0,84 | 0,80 / 0,90 | 0,86 / 0,92 |
| Leads (SNR ≈ −19 / −13 / −7 / −1 dB) | **0,47 / 0,82** | 0,61 / 0,89 | 0,76 / 0,93 | 0,87 / 0,96 |
| Baixo (SNR ≈ −13 / −7 / −1 / +5 dB) | **0,35 / 0,71** | 0,51 / 0,80 | 0,69 / 0,91 | 0,84 / 0,98 |
Onde a curva quebra: voz abaixo de ≈ −6 dB sobre o nominal (SNR de banda ≲ −7 dB), leads abaixo de ≈ −6 dB (SNR ≲ −12 dB), baixo já a −6 dB (SNR ≲ −7 dB: AUC cai de 0,91 a 0,80). Degradação suave, sem abismo, nos três; o baixo é o mais sensível.
| Acompanhamento (corr / AUC) | cheio | sem bateria | sem baixo | sem voz | sem other | bateria +6 dB |
|---|---|---|---|---|---|---|
| Voz | 0,80 / 0,90 | 0,83 / 0,91 | 0,87 / 0,93 | – | 0,77 / 0,89 | 0,74 / 0,86 |
| Leads | 0,76 / 0,93 | 0,77 / 0,94 | 0,76 / 0,94 | **0,94 / 0,99** | – | 0,73 / 0,93 |
| Baixo | 0,69 / 0,91 | **0,84 / 0,96** | – | 0,75 / 0,93 | 0,71 / 0,93 | 0,58 / 0,84 |
Interferentes principais: para a voz, **bateria alta e baixo** (e leads quando faltam: sem `other` a voz piora 0,80→0,77, ou seja, não há ganho em tirá-los); para os leads, **a voz** (voz +6 dB: 0,76→0,62; sem voz 0,94); para o baixo, **a bateria** (sem bateria 0,84; bateria +6 dB 0,58), em linha com o colapso do caso 4 do VOZ2.
Por SNR agrupado (todas as condições): leads sobem monotonicamente (0,52 em SNR < −12 dB → 0,95 acima de +6 dB); voz e baixo não são monotônicos nos grupos porque o SNR de banda mistura mixes diferentes (n pequeno); use as tabelas controladas acima.

## 3) Vídeos-escuta (renders locais, fora do Git)
`renders/iterations/val_Sweet.mp4` (Sweet 40–60 s) e `renders/iterations/val_Love_Missile.mp4` (Love Missile 177–197 s): 20 s, 1280x360, 24 fps, áudio da mix a −6 dB (AAC; verificado por `aud`: 20,0 s, RMS 0,159 e 0,047, não mudo). Gráfico de 3 faixas, de cima para baixo: **VOZ (laranja, `vocal_env`), LEADS (verde, `lead_env2`), BAIXO (azul, `bass_env`)**; parte já tocada em cor viva, futura apagada, cursor branco. Curvas = as da exportação atual (tuned4), normalizadas 0..1 pela exportação. Janelas escolhidas automaticamente (as três curvas ativas e variando). Script: `scripts/audio/val_video.py -- Sweet|Love_Missile [inicio_s]` (~2 min por faixa).

## 4) Conclusões
- **Pode ir a CANON após a escuta (se o ouvido e o olho concordarem):** "curva de atividade" de voz, leads e baixo com AUC de presença 0,88–0,92 (estável entre stems, bench VOZ2 e bench VAL) e erro de tempo da curva a 10 qps. Isso é o que as três medições (stems, bench, VAL) confirmam em conjunto.
- **Continua aproximação (não CANON):** os valores de correlação (0,69–0,77); a voz e os leads têm ~0,04 e 0,01–0,03 de inflação de treino; o "ganho" de VOZ3/LEAD3 sobre o padrão (+0,02/+0,01) é indistinguível do treino. Baixo com kick sub/808 e voz fraca (< −6 dB) ou leads sob voz alta são regimes fracos conhecidos.
- Regra para novas frentes: não aceitar ganho < 0,03 em corr contra stems como evidência; exigir ganho no BAIXO2/VAL sintético **e** na escuta.
- Lacuna: não há bench com fontes sintéticas puras de voz/leads (só baixo/kick). Um bench com voz sintética (formantes) e leads sintéticos daria verdade independente de fato; custo médio (~1 frente Sonnet).

## 5) Perguntas de escuta (uma linha)
Nos dois vídeos: a faixa laranja sobe e desce junto com a voz (e fica baixa onde só há instrumental)? a verde acompanha o teclado/riff sem acender com a voz? a azul acompanha o baixo e não só o bumbo?

Arquivos: `scripts/audio/val_robust.py`, `val_snr.py`, `val_agg.py`, `val_video.py`, `val_dump.py`; resultados `assets/audio/analysis/val_robust.json`, `val_snr.json`, `val_robust_agg.json`. Logs/quadros em `lab/val/` (local). Fontes dos números: `export_envelopes_eval.json` (`reverte_t4`), handoffs VOZ2/BAIXO2/BAIXO3/VOZ3/LEAD3/VOZ4 e `2026-12-05_PLACAR_DETECCAO.md`.
