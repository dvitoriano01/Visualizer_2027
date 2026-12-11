# HANDOFF 2026-12-11 — Frente C (motor): `rodar_job.py` e vídeos da vitrine
Autorização do dono (12-11): escrever arquivos NOVOS em `scripts/blender/lab_tpl20/` e `scripts/audio/`; ler (só leitura) `Zentraw_2027/contracts` e `docs`.
Nada em `tpl_*`/`core_*`/`fam_*` foi alterado (CANON preservado). Sem push, sem instalação. Modelo: Sonnet; modo Normal.

## 1. Arquivos novos (tudo commitado localmente)
| Arquivo | Papel |
|---|---|
| `scripts/blender/lab_tpl20/rodar_job.py` | Ponto de entrada único: `blender -b --factory-startup --python rodar_job.py -- spec=<ABS>/spec.json`. Valida o spec (espelha o schema), analisa/reusa análise, monta o template, renderiza por `kind`, codifica, grava `result.json` e emite `ZPROGRESS/ZLOG/ZRESULT/ZERROR`. |
| `.../job_params.py` | Todos os padrões do job (códigos de saída, timeout, flags permitidas, janela `auto_drop`, folha/miniaturas, encode, câmera por família). |
| `.../job_anim.py` | Animação como FUNÇÃO (cópia parametrizada do bloco de `tpl_animar.py`, que fica intacto). Cortes de câmera por família (`lua`: principal/baixa, sem macro). |
| `scripts/audio/analisar_job.py` | Ponto de entrada de análise (reusa `run_export`/`analyser.export`, Python do Blender + `lab_env`). CLI e função `analisar(audio, saida)`. |
| `.../verifica_video.py` | Verificador de MP4: quadros/fps/tamanho, áudio (taxa, canais, duração, RMS) e **sincronia** (ver §3). |
| `.../exemplos_spec/` | Os 4 specs usados nos testes + `rodar_vitrines.sh`. |

## 2. Como o motor trata o contrato (`3dv.render_spec.v0.1` / `render_result.v0.1`)
- **Validação** manual do schema (sem `jsonschema`): campo desconhecido, tipo, faixa, enum, `^[A-Za-z0-9_-]{1,64}$`, caminhos ABSOLUTOS (espaço só gera `warn`). Erro → `ZERROR E_SPEC`, saída **2**, e grava `result.json` de erro se `saida.pasta` for utilizável.
- **Segurança:** o spec é só dado. Nada de `eval/exec`/shell com valores do spec. `template.flags` só passam se estiverem em `FLAGS_PERMITIDAS` (as demais: `ZLOG warn` e ignoradas). `template.paleta` precisa existir em `PALETAS`.
- **Saídas do processo** (testadas): 0 ok; 2 spec inválido (`formato 4x3`); 3 áudio inexistente; 5 timeout interno (`ZENTRAW_TIMEOUT_S`, padrão 4 h; testado com 12 s). **Não testados:** 4 (render) e 1 (inesperado) — o código existe.
- **`preview_stills`:** não analisa o áudio (usa os 6 estados fixos de `tpl_params.ESTADOS`), então `outputs.analysis` = `null` (a menos que o spec traga `analise.path` existente). Gera `estados/<estado>.png`, `folha_estados.png` (3 colunas) e `thumb_<estado>.jpg` (480 px). **Pergunta ao dono do contrato:** `analysis: null` em stills é aceitável?
- **`preview_clip` / `final`:** idênticos no motor (a diferença é só a prioridade na fila, do worker). Renderiza PNG por quadro (`frames/`), codifica por sequenciador VSE (H.264 CRF MEDIUM + AAC 192 kb/s, sem ffmpeg externo) e apaga `frames/` (`frames_dir: null`; `ZENTRAW_KEEP_FRAMES=1` mantém). Também grava `folha_quadros.png` (6 quadros) e 3 miniaturas `thumb_f_*.jpg` e `timings.json` (detalhe extra: mediana/máx por quadro).
- **Janela:** `{t0_s,dur_s}` ou `auto_drop` = primeiro trecho `drop` da análise, **centrado** (`AUTO_DROP_FRAC=0.5`, duração `AUTO_DROP_DUR_S=15`, pois o schema não traz duração para `auto_drop`). Sem drop detectado: início do áudio + `ZLOG warn`. `t0` é arredondado à grade de quadros, assim sinais e trilha ficam alinhados sem erro de sub-quadro.
- **Análise:** `analise.path` existente e válido (schema `3dv.audio_analysis.v0.2`) é reutilizado; senão analisa e grava em `analise.path` (se terminar em `.full.v02.json`) ou em `<saida.pasta>/analise.full.v02.json`. O leitor de sinais exige esse sufixo; outro nome é copiado.
- `marca_dagua`: implementada com faixa de texto no sequenciador (`ZENTRAW`); **não verificada visualmente** (só rodou sem erro no teste de 3 s; falhas viram `warn`).
- `midia.capa`/`midia.foto`: aceitas pelo schema, **ignoradas** pelo motor por enquanto (lua_agua não usa).

## 3. Vídeos da vitrine (C1) — evidência
`lua_agua`, faixa **TOO SWEET [SAMPLE]** (análise já em `lab/export`; direitos de publicação NÃO verificados, ver §9), janela t0=10,0 s, 15 s, 24 fps (360 quadros; drop em 13,13 s ⇒ 3,1 s de build + 11,9 s de drop), EEVEE, 50% × 24 amostras, `kind=preview_clip`.
| Arquivo | Tamanho | Resolução | Render | s/quadro | Total do job |
|---|---|---|---|---|---|
| `renders/iterations/vitrine_lua_agua_9x16.mp4` | 3,0 MB | 540×960 | 268 s | 0,745 | 280 s |
| `renders/iterations/vitrine_lua_agua_16x9.mp4` | 4,0 MB | 960×540 | 270 s | 0,749 | 281 s |
Folhas: `renders/iterations/vitrine_lua_agua_9x16_folha.png`, `..._16x9_folha.png`. Logs/resultados em `lab/jobs_teste/vitrine_*/` (fora do Git).
- Ambos: 360 quadros, 24 fps, áudio AAC 48 kHz estéreo de 15,02 s, RMS 0,36 (não silencioso) — `verifica_video.py`.
- **Cortes de câmera:** a 1ª versão usava a câmera macro no drop e a lua enchia o quadro por ~6 s (textura, sem água). Passou para câmera baixa nessa família (`job_params.CAM['por_familia']`). Os vídeos entregues são da 2ª versão.
- **Limite visual (9:16):** ~35% do quadro de cima é céu escuro vazio; heróis no terço inferior. Decisão estética do dono (não alterei o enquadramento da família).
- Primeiro quadro custa ~2,9 s (compilação de shaders); regime ~0,75 s.

## 4. Como a sincronia foi verificada (C3)
`verifica_video.py` decodifica o **áudio do MP4** (aud), isola graves (<150 Hz), calcula o envelope por quadro de vídeo, decodifica o **vídeo do MP4** (luminância média por quadro, via sequenciador) e correlaciona as subidas de energia (diferença positiva) com interpolação parabólica do pico. Independe do analisador (só vê o MP4). Convenção: positivo = vídeo depois do áudio; meta do projeto |erro| ≤ 33 ms.
| Vídeo | Atraso A/V | Correlação |
|---|---|---|
| vitrine 9:16 | +2,3 ms | 0,76 |
| vitrine 16:9 | +2,7 ms | 0,72 |
| áudio novo, `auto_drop`, 9:16 | +0,1 ms | 0,61 |
Limite honesto: mede o conjunto flash de luminância × graves do mix (kick+baixo), não só kick; correlação 0,6–0,76 é moderada (a cena tem muita luminância que não vem do kick). Não é medida de F1 do detector. Não verifiquei a olho/ouvido no player real do dono.

## 5. Áudio novo e `auto_drop` (C3)
`Turn The Lights Off [Sample].mp3` (60,1 s; **sem análise prévia**; cópia local em `lab/jobs_teste/audio/`, fora do Git): analisado pelo motor em 39,6 s (0,66× o tempo real; 49,9 s com leitura) → `auto_drop`: drop em 29,61 s ⇒ janela 22,125–37,125 s; corte de câmera no quadro 181 (drop em ~180). Renderizado 9:16 a 40% × 16 amostras: 0,46 s/quadro, job total ~225 s. Folha: `lab/jobs_teste/c3_novo/out/folha_quadros.png` (não está em `renders/`).
- 16:9 e 9:16 da lua_agua conferidos a olho nas folhas (quadros 5–95%): enquadram, notas e grade reagem, água reflete.

## 6. Tempos (C4/C5) — `result.json.timings_s` de cada job
| Job | análise | build | render | encode | s/quadro |
|---|---|---|---|---|---|
| stills 2 estados, 9:16, 25%, 8 amostras | — | 2,5 | 10,2 | 0,3 | 5,1 (inclui compilação) |
| stills 6 estados, 16:9, 40%, 16 amostras | — | 2,4 | 5,4 | — | 0,90 |
| clip 3 s teste, 9:16, 25%, 8 amostras | 0,02 | 2,5 | 22,5 | 1,7 | 0,31 |
| vitrine 9:16, 50%, 24 amostras | 0,02 | ~3 | 268 | ~9 | 0,745 |
| vitrine 16:9, 50%, 24 amostras | 0,02 | ~3 | 270 | 8,4 | 0,749 |
| áudio novo, 40%, 16 amostras | 49,9 | 3,5 | 165,5 | 6,4 | 0,46 |
Projeção (mesma config da vitrine): 30 s a 24 fps ≈ 9 min de render; a 100% de resolução (1080×1920) não foi medido. Cycles não foi testado neste motor.
Disco: F: com ~6,3 GB livres (100% cheio). Os quadros PNG de um clip de 15 s a 50% pesam ~200 MB (estimado: 360 × ~0,6 MB) e são apagados após o encode; 100% × 60 s tornaria isso um risco.

## 7. Pendências e bloqueios
1. **Dono:** avaliar visualmente os dois MP4 e as folhas (a avaliação é do dono; eu só medi). Decidir se o céu vazio do 9:16 deve ser corrigido (enquadramento por formato nesta família).
2. **Dono do contrato (sessão principal):** (a) `analysis: null` em `preview_stills` ok? (b) `auto_drop` sem duração: motor usa 15 s fixos (`AUTO_DROP_DUR_S`) — ok ou o spec deve trazer `dur_s`? (c) `frames_dir: null` nos vídeos (quadros apagados) ok? (d) variável de ambiente opcional `ZENTRAW_TIMEOUT_S` (não é campo do spec).
3. Testar saída 4 e 1; `marca_dagua` em olho; `midia.capa/foto` (ignorados).
4. Linux/container: EEVEE sem tela não verificado; `lab_env` (pacotes em `lab/site`) ainda precisa virar `requirements.txt`.
5. Mesmo cuidado de sempre: só 1–3 templates testados no motor; os outros 17 rodam no lote antigo mas não foram passados por `rodar_job.py`. Os cortes por família (`por_familia`) só têm `lua`; helice/esfera/evolução podem pedir ajuste.
6. Push dos commits locais continua pendente (só com o "sim" do dono).

## 8. Próxima tarefa que eu seguiria
Rodar `rodar_job.py` em lote nos 20 templates (`preview_stills`, 16:9 e 9:16, 6 estados) para dar à plataforma o catálogo de miniaturas e medir tempo por template; depois um `preview_clip` curto (6 s) por família para fechar os cortes de câmera por família em `job_params`.

## 9. MUDANÇA DE PRIORIDADE (sessão principal, 12-11): vitrine = T1/ANIM1 (`ico_tunel`), não a `lua_agua`
O dono não viu a `lua_agua` funcionando e pediu o template aprovado derivado do `Artifact_Ico` (T1/ANIM1; "grande salto" em 12-05). `lua_agua` segue como 2º template. Direitos autorais: **adiado** por decisão do dono (dev/teste pode usar qualquer faixa; a vitrine pública comercial exige faixa liberada — **item aberto para a abertura comercial**; a TOO SWEET e a Sweet Disposition NÃO tiveram posse/licença verificadas por mim).
**Clipes existentes (`anim1_*_1.mp4`)** — só existem `anim1_sweet_1.mp4` (8,3 MB) e `anim1_heyya_1.mp4` (7,7 MB); candy/mambo têm .blend mas não MP4. Ambos: 960×540, 30 fps, **10 s** (não 15), 16:9, Cycles 12 amostras, H.264+AAC. Medido agora com `verifica_video.py`: Sweet = 300 quadros, áudio 48 kHz estéreo 10,005 s, RMS 0,27, atraso A/V −3,2 ms (corr. 0,57) → bom. Hey Ya = atraso aparente +200 ms com correlação fraca (0,41; lag 0 só 0,15): sem prova de sincronia (o handoff ANIM1 só registrou duração/RMS do áudio; a sincronia foi validada por *escuta do usuário* na grade, não por medida no MP4). Melhor = **Sweet**. Cópia para o site: `renders/iterations/vitrine_ico_sweet_10s_16x9_existente.mp4` (8,34 MB = 7,95 MiB, sem re-render).
**Re-render 15 s** (necessário: 10 s só; 9:16 não existia): `ico_tunel` entrou no `rodar_job.py` (`job_t1.py` reaproveita os módulos 01–08 de `lab_t1_tunel` na ordem de `build_t1.py`; `T1` fica intacto; catálogo extra em `job_params.CATALOGO_EXTRA`, sem tocar `tpl_params`). Só CYCLES (EEVEE pedido → `ZLOG warn` e Cycles). Paleta/semente/flags fixas (avisa e ignora). **9:16 novo**: resolução 1080×1920 e `sensor_fit=HORIZONTAL` (mantém o campo horizontal do 16:9; túnel enquadrado, mais teto/piso) — conferido em quadros (`lab/jobs_teste/ico_stills916/`). `preview_stills` do ico_tunel usa 6 quadros da animação escolhidos por papel (calma = mínimo de energia, kick = tempo 1, caixa = contratempo, hat, baixo, drop = +0,25 s do início do drop).
| Arquivo | Tamanho | Resolução | Quadros | Render | s/quadro | Atraso A/V | Corr. |
|---|---|---|---|---|---|---|---|
| `renders/iterations/vitrine_ico_sweet_9x16.mp4` | 6,9 MB | 540×960 | 450 @30 | 486 s | 1,08 | −4,4 ms | 0,57 |
| `renders/iterations/vitrine_ico_sweet_16x9.mp4` | 7,97 MB | 960×540 | 450 @30 | 510 s | 1,13 | −4,6 ms | 0,56 |
Faixa: SWEET DISPOSITION [AUDIO TEST] EDIT (WAV copiado do S&T, só cópia; `lab/jobs_teste/audio/`, fora do Git), t0=41,233 s (drop em ~45,2 s ⇒ ~4 s de build + 11 s de drop). Config = a do ANIM1 aprovado (Cycles OptiX 12 amostras, 50%), CRF MEDIUM (o ANIM1 usava HIGH). Folhas: `vitrine_ico_sweet_{9x16,16x9}_folha.png` (quadros a 5/25/45/60/75/95%: túnel calmo → fraturas → explosão do portal no drop). Conferido a olho nas folhas; **não ouvi o som** (só medi). O teste de 3 s dava −21 ms com corr. 0,27 (curto demais para confiar); os de 15 s são os válidos.
Pendências: `ico_tunel` não aplica a camada de cinema do TPL20 (§9 do handoff 12-10) — é o T1/ANIM1 como aprovado (DOF/névoa/câmeras próprios do T1); EEVEE; `kick/snare/hat` individuais seguem desligados no T1 (grade manda, como no ANIM1); Hey Ya sem validação A/V.
