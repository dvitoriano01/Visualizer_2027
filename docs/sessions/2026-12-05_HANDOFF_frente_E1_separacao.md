# HANDOFF frente E1 — teto da separação por modelo (2026-12-05) — EXPERIMENT, só laboratório
Autorização: decisão do usuário (GENERAL_GUIDE §6, última linha): Demucs SÓ no laboratório. Nada instalado, nada baixado (`HF_HUB_OFFLINE=1`). Entrada sempre a MIX estéreo.

## Arquivos
- `scripts/audio/test_sep_common.py` (caminhos), `test_sep_run.py` (separa; cache em `lab/sep/<faixa>/{drums,bass,other,vocals}.wav`; tempos em `lab/sep/tempos.json`), `test_sep_ceiling.py` (medição) → `assets/audio/analysis/sep_ceiling_eval.json`.
- Rodar: `blender -b --factory-startup --python scripts/audio/test_sep_run.py -- [faixas]` e idem `test_sep_ceiling.py`.

## Tempo (htdemucs, CPU 12 threads, split, overlap 0,25)
~32–36 s de relógio e ~360–390 s de CPU por minuto de áudio (6 faixas: 75, 55, 289, 55, 55, ~55 s de áudio; Love Missile 150 s de relógio). Tempos completos em `lab/sep/tempos.json`.

## Resultado (média das 6 faixas; contra o stem REAL; corr/AUC)
| Canal | mix hoje | stem separado |
|---|---|---|
| baixo (30–250 Hz) | 0,58 / 0,81 | 0,82 / 0,94 |
| leads (other 300–4000) | 0,45 / 0,70 | 0,87 / 0,95 |
| voz (300–3400) | 0,43 / 0,76 | 0,87 / 0,97 |
| kick (fluxo 30–150) | 0,49 / 0,78 | 0,89 / 0,96 |
| snare (1,5–5 kHz) | 0,54 / 0,81 | 0,88 / 0,96 |
| hat (6–16 kHz) | 0,64 / 0,88 | 0,91 / 0,98 |
Lag médio do separado ≈ 0 quadro (10 ms) em todos os canais.
F1 ±50 ms (detect_drums, tuned4, vs `gt_drums_*`): mix kick 0,60 / snare 0,61 / hat 0,47; drums separado kick 0,76 / snare 0,69 / hat 0,68 (nenhum atinge 0,85 médio; Freaky 1 kick 0,29→0,85, Candy kick 0,99). Observação: o gabarito vem de NMF no stem real (D1), e o detector com params de mix não foi reajustado para stems; o ganho do separado em eventos é menor que nos envelopes.
Conclusão: o teto por modelo é muito acima do DSP no mix para envelopes de baixo/leads/voz (+0,25 a +0,45 de corr). É isso que o DSP precisa perseguir ou o produto precisa de um separador licenciável.

## Licenças (fontes oficiais; só leitura; não é parecer jurídico — a licença dos PESOS e dos DADOS não foi verificada em arquivo LICENSE, só em README/model card)
| Modelo | Código | Pesos | Dados de treino | Comercial |
|---|---|---|---|---|
| Demucs htdemucs / htdemucs_ft / mdx_extra (github.com/facebookresearch/demucs, arquivado 2025-01-01; fork github.com/adefossez/demucs) | MIT | sem licença declarada (model card huggingface.co/adefossez/htdemucs sem licença) | MUSDB18-HQ + 800 músicas extras de origem não declarada; mdx_extra inclui o teste do MUSDB | código sim; pesos INCERTO (MUSDB18 é não comercial; extras não documentadas) |
| Open-Unmix umxhq (github.com/sigsep/open-unmix-pytorch) | MIT | não declarada no README (ver Zenodo) | MUSDB18-HQ | incerto (dataset NC) |
| Open-Unmix umxl | MIT | CC BY-NC-SA 4.0 (explícito) | dados privados + extras | NÃO |
| Spleeter (github.com/deezer/spleeter) + portas ONNX | MIT | README não declara licença própria; repo todo sob MIT na prática; portas ONNX de terceiros não verificadas | privado (Deezer), não declarado | provável sim, mas não confirmado em texto; aviso de direitos autorais do material processado |
| MDX-Net / UVR (github.com/Anjok07/ultimatevocalremovergui) | MIT (GUI) | modelos treinados pela equipe UVR, sem licença/ dados declarados; MDX-Net original de Kuielab (MUSDB18-HQ) | não declarados | INCERTO |
**Recomendação para o produto:** nenhum separador pronto tem licença de pesos + dados limpa para venda. (1) Manter o DSP no mix como padrão do produto; (2) se a qualidade exigir modelo, o caminho de menor risco textual é o Spleeter (MIT, dados privados da Deezer) com consulta ao arquivo LICENSE/Deezer, aceitando qualidade inferior à do Demucs; (3) Demucs só após consulta formal (Meta/autor) sobre os pesos, ou treinar o próprio modelo em dados licenciados/sintéticos (stems do próprio produto); (4) decisão do usuário, com dupla confirmação conforme o CLAUDE.md.

## Próximos passos
1. Reajustar `detect_drums` para stem drums (params próprios) e medir o teto de F1 real; 2. medir quanto do ganho de baixo/leads/voz o DSP (`lead_env2`, vocal fusão) já recupera; 3. verificar LICENSE dos pesos Spleeter/Demucs nos arquivos oficiais e decidir.
