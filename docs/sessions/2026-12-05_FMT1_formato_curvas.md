# FMT1 — formato das curvas de exportação (medição + proposta)

Status: **EXPERIMENT**. Só medição; o exportador NÃO foi alterado. **Decisão final: do usuário.**
Scripts: `scripts/audio/test_fmt1.py` (medição), `scripts/audio/test_fmt1_tab.py` (tabela). Resultados brutos: `lab/fmt1/fmt1_resultados.json`.
Amostra: 10 arquivos `lab/export/*.full.v02.json` (o pedido dizia 9), 2050 s de áudio no total, 12–18 curvas por arquivo. Blue Monday tem 449 s (6,5 MB).

## Formatos medidos
- **(a)** JSON atual (tudo a 100 qps).
- **(b)** JSON com curvas "lentas" a 50 qps (x[::2], 3 casas), `kick/snare/hat_env`, `bass_midi`, `bass_active` e `vocal_active` a 100 qps.
- **(c)** JSON só com metadados + eventos (+ stereo etc.) e as curvas num `.npz` (float16; discretas em uint8). Variantes: sem compressão e `savez_compressed`.
- **(d)** (extra) binário simples float16 (layout abaixo). **(e)** (extra) = (c) comprimido com as lentas a 50 qps.

## Resultados (soma das 10 faixas; KB/s = por segundo de áudio)
| Formato | Tamanho total | KB/s | Erro máx. | Erro médio | Leitura Python (Blue Monday, 449 s) |
|---|---|---|---|---|---|
| (a) JSON atual | 28,7 MB | 14,0 | 0 | 0 | 290 ms |
| (b) JSON 50/100 qps | 20,1 MB (−30%) | 9,8 | **0,51** | 0,0079 | 199 ms |
| (c) JSON meta + npz float16 | 12,2 MB (−57%) | 6,0 | 0,00024 | 0,00005 | 30 ms |
| (c') idem, npz comprimido | 8,4 MB (−71%) | 4,1 | 0,00024 | 0,00005 | 41 ms |
| (d) JSON meta + .bin float16 | 10,2 MB (−65%); 7,6 MB com gzip | 5,0 / 3,7 | 0,00024 | 0,00005 | (np.frombuffer; ~igual ao npz) |
| (e) npz comprimido, lentas a 50 qps | 6,6 MB (−77%) | 3,2 | 0,51 | 0,0066 | ~40 ms |

Por faixa (a / b / c / c'): Blue Monday 6,55 / 4,58 / 2,83 / 1,93 MB; Hey Ya 5,30 / 3,70 / 2,29 / 1,57; Psycho Killer 4,51 / 3,15 / 1,94 / 1,36; Private Idaho 3,58 / 2,50 / 1,54 / 1,08; Usher 3,49 / 2,39 / 1,42 / 0,93; Sweet 1,09 / 0,76 / 0,47 / 0,33; samples de ~55 s ≈ 0,8 / 0,54 / 0,33 / 0,23.

## Achados
1. **(b) não é "quase sem perda".** Em Blue Monday, reamostrando de volta a 100 qps (decimar por pegar 1 de cada 2 + interpolação linear; média de pares foi pior, erro médio ~1,5×): `energy` erro máx. 0,21, `sub` 0,35, `low_mid` 0,36, `high_mid` 0,30 (p99 ≈ 0,1–0,2). As **bandas são rápidas** (carregam transientes), não lentas. Só `vocal_env`, `lead_env2`, `vocal_conf`, `bass_conf` e `bass_env` toleram 50 qps (erro máx. ≤ 0,19; maioria ≤ 0,05). Para `kick/snare/hat_env` o mesmo teste dá máx. 0,76–1,0 (o motivo de ficarem a 100).
2. **Sub-100 qps só deve valer para um subconjunto:** `vocal_env, vocal_conf, lead_env2(_legacy), bass_conf, bass_env, lead_env`. Bandas e `energy` ficam a 100 qps. Ganho de (b) refeito assim seria bem menor que 30% — não compensa o custo de complexidade.
3. **float16 é virtualmente sem perda** para curvas 0..1 (erro máx. 2,4e-4, médio 5e-5; bem abaixo de 1/255). `bass_midi` (0..127) vai em float16 sem problema (inteiros ≤ 2048 exatos) ou uint8.
4. **O ganho vem do binário, não da reamostragem:** (c') corta 71% e lê ~7× mais rápido que JSON (30–41 ms vs 290 ms em 7,5 min).
5. `leads_chroma` (25 qps, 12 colunas) entra no npz como matriz (n,12) float16.

## Facilidade de leitura
- **Blender:** `np.load` funciona (numpy embutido, confirmado no Blender 5.2 headless); `json` para meta. (c)/(c') triviais.
- **Unreal:** não lê npz nem float16 nativamente em Python do editor sem pacote; o jeito simples é **binário cru** (d) via `FFileHelper::LoadFileToArray` / Python `struct` / `numpy` no editor (numpy do Unreal Python só com plugin). JSON (a) continua lendo por `FJsonObject` mas pesa e é lento.

## Layout binário proposto (`<nome>.curves.bin`, little-endian) — opcional, serve ao Unreal
```
offset 0   char[4]  "FMT1"
4          u32      versao (1)
8          u32      n_curvas
12         u32      n_amostras (a fps)
16         f32      fps (100.0)
20         u32      dtype (0 = float16, 1 = uint8, 2 = float32)
24         n_curvas x { char[24] nome (ASCIIZ, pad 0) ; u32 fps_curva (100 / 25 / 10); u32 n_amostras_curva }
...        dados: curva k contigua, n_amostras_curva x dtype (mesma ordem do cabecalho)
```
Metadados/eventos continuam no `.json` ao lado (`curves: {file: "x.curves.bin"|"x.curves.npz", names:[...]}`). float16 -> float32 no Unreal: conversao simples (`FFloat16`). Tamanho ≈ (d): 5,0 KB/s sem compressão; **o arquivo .json do Unreal pode ser servido por gzip/zip sem mudar o layout**.

## Recomendação
1. **Adotar (c'/d): meta+eventos em JSON; curvas em `.npz` comprimido float16 a 100 qps** (Blender/Python/render headless) e, só se o Unreal for consumir direto, também emitir o `.bin` acima. Redução de ~71% (4,1 KB/s; 7,5 min ≈ 1,9 MB) e leitura ~7× mais rápida, **sem perda perceptível** (erro máx. 2,4e-4).
2. **Não adotar (b) como está.** Se quiser reduzir mais (e), restringir os 50 qps às curvas realmente lentas (item 2 dos achados); ganho adicional ~20% sobre (c'), a validar.
3. Manter o JSON completo (a) como opção `--json-full` (depuração, ferramentas web, diff).

## O que muda no contrato (se aprovado)
- `schema` sobe para `v0.3` (ou `v0.2.1`): `curves` vira um ponteiro `{ "file": "<nome>.curves.npz", "fps": 100, "leads_chroma_fps": 25, "dtype": "float16", "names": [...], "n": N }`; nomes e semântica das curvas inalterados; `bass_midi/bass_active/vocal_active` em uint8/float16.
- Exportador (`analyser/export.py`, não tocado aqui): `export_full(..., curves_format="json"|"npz"|"bin")`, padrão `npz`; leitor de referência `load_v02(path)` que devolve o mesmo dict de antes (compatibilidade para Blender/testes).
- Regras: JSON e npz do mesmo `source.filename` são um par (mesmo nome-base); `meta.curves_norm` continua no JSON.
- Pendente de decisão do usuário: (1) npz comprimido vs sem compressão (4,1 vs 6,0 KB/s; leitura +11 ms); (2) emitir `.bin` para o Unreal agora ou só quando o Unreal do Visualizer existir; (3) permitir 50 qps nas curvas lentas.
