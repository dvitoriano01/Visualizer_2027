# PLANO DE EXECUÇÃO AUTÔNOMA — 2026-12-10 (RASCUNHO, aguarda o "ok" do usuário)
Origem: onboarding de 12-10 + pendências de 12-01 a 12-10 (`PENDENCIAS.md`, `FILA_DE_AGENTES.md`, handoff 12-08, ESCUTAS, ISSUES).
Janela de 5 h renovada (1%), semanal 0% (renova 2026-12-15 18:00Z). Modo proposto: **Normal** (1 Opus por vez, demais Sonnet).
Regras fixas: nada de gabarito heurístico (ISSUE-2026-12-05-02); nada de instalar/baixar; E: só leitura; commit a cada marco;
push só com "sim"; vídeo só com ok do `.blend`/quadros; nunca sobrescrever `.blend` aberto pelo usuário.

## BLOCO 0 — Higiene (Sonnet/Haiku, ~15 min, antes de tudo)
- 0.1 F: está a 99% (7,7 GB livres): medir `lab/`, `blender/abrir/`, `renders/` e LISTAR candidatos a limpeza (não apagar; decisão do usuário).
- 0.2 `est_medidas.json` modificado: commitar a remedição do estudo.
- 0.3 Medir arquivos grandes dos 38 commits locais (`git lfs push --dry-run`) para preparar o push (pedir "sim" ao fim do bloco).
- 0.4 Conferir se `assets/third_party/human_base_meshes/` continua vazia (zip da cabeça ainda não chegou).

## BLOCO A — AUDIO ANALYSER (prioridade pedida; só autônomo, sem escuta do usuário)
Régua = GT1/GT2 v1.1/fe808 (verdade por construção). Meta: F1 ≥ 0,85 ou parar ("bom o bastante").
- **A1 KICK9 (Opus, maior complexidade):** kick invariante ao timbre (808/trap, FULL MIX Vandalism). Hoje kick2 0,28/0,49; tuned4 0,45/0,54.
  Atributos (subida < 150 Hz normalizada pela cauda) treinados no fe808 treino, escolhidos na validação, teste uma vez; combinar recall do tuned4 + precisão do kick2.
  Critério: fe808 teste ≥ 0,70 sem regredir GT1 geral (0,603) e GT2 kick (0,93/0,91 em EDM 4x4).
- **A2 BPM (Sonnet):** regra de subdivisão no `tempo.est_bpm` (autocorrelação T/2, T/4) para ×4/3 + saída com alternativas ×2/÷2 (RECORRENTE alta). Régua: 24 mixes do produtor + GT2 + 21 faixas de BPM conhecido; sem regressão.
- **A3 CAIXA (Sonnet→Opus se travar):** camada 1 backbeat (frequência + posição relativa ao kick, regra do usuário) + camada 2 fills/ghosts/rolls; medir no GT1 e GT2 v1.1 (hoje 0,30–0,36 em EDM real).
- **A4 HAT (Sonnet):** neutralizar chimbal inaudível na régua (Awake), remedir hat2; investigar Frontline (22 de 32); meta 0,85.
- **A5 TEMPO 1 / "UM" (Opus):** escolha do downbeat em `structure` (0,55–0,60 com batida em fase); pistas: bateria vs baixo vs frase.
- **A6 DROP/BUILD-UP (Sonnet):** recall 12/36 dev e 9/14 teste; integrar `snap` da fronteira só depois da escuta (A1 do usuário: Hey Ya 43,78 s).
- **A7 VOZ-GATE (Sonnet):** piso/gate da curva de voz (média 0,49 em kits sem voz).
- **A8 Música (Opus, baixa):** baixo notas (F1 0,43), tom em Vandalism, seções em faixas longas (limiar adaptativo, validar NOV_K=2), `TIMBRE_W` em faixa longa. Não refinar baixo 0,844 nem oitava 21/24.
- **A9 Integração na exportação (Sonnet, SÓ após OK de escuta):** kick2/fase ancorada/`snap`, formato compacto das curvas (npz?), reexportar v13+ e apagar `lab/anim1/*.tempo_overlay.json`.
- **A10 Data engine → Blender (Sonnet):** `music.analyse_v02` + curvas no `build_e6.py` e nos templates C5/T3 (pode rodar em paralelo, outros arquivos).
- **A11 Evolução nova (Opus):** contrato de dados v1.0 (`DATA_ENGINE_CONTRATO.md`), camada de mapeamento (attack/release, probabilidade+semente, banda/limiar por mapeamento, ouvir o que o detector ouve, bake esparso), perfil de exportação.
- **A12 Teto de medição:** Demucs só P&D e só com autorização dupla (NÃO iniciar).

## BLOCO B — 3D / ANIMAÇÃO (3D procedural primeiro; foto é parte pequena)
- **B1 T4c artefato:** vídeo e 16:9 SÓ após ok dos quadros (`26_artefato_flutua.blend`) — [U].
- **B2 T3 galeria 3D:** trecho de 30 s com roteiro e opção cubo no lugar da placa; 16:9 com laterais vazias; piso preto no apagão; instanciar barras; tema `cobalto_acido`; regerar `19`/`20` com a luz de apoio.
- **B3 Cabeça:** bloqueada pelo zip "Human Base Meshes" ([U]); alternativa sem aguardar: **cabeça procedural** (esfera deformada + boca/olhos em quadros picotados) como protótipo — propor ao usuário antes.
- **B4 C5/C6 falhas abertas:** sombra discreta no 9:16, texto some em fundo claro (16:9), partícula sobre o rodapé, logo da gravadora (falta PNG), galpão sem poça de luz.
- **B5 C4 restos:** capa legível no Ico, reflexo rabisco, molhado por tipo de foto, 16:9, temas de cor.
- **B6 Muitos templates de estilos diferentes** (direção do usuário): após B2, 1 template novo por ciclo, sempre com `AUDIO_BANDS`.
- **B7 Créditos/licença Depth Anything V2 Small** (Apache-2.0) + reserva procedural no SaaS — documentar (Haiku).

## BLOCO C — Só do USUÁRIO (listar, não executar)
Avaliar: 6 modelos close (`13_`–`18_`, vídeos `c6_close_v3_*`), giro 90°×130°, `19_galeria3d_close`, `26_artefato_flutua`, amostras C6/`10_projeto`, `c5_iter05/06`, vídeo `c4_iter08`, `t3_iter04/06/07`.
Responder: E3 (hat) já respondida; D1 formato curvas; D3 ANIM1; A1 novo (clarão 43,78 s); BPM 74×148.
Entregar: zip Human Base Meshes; PNG do logo da gravadora; autorizar CUDA/pesos (disco); `git push origin main` (38 commits).

## ORDEM SUGERIDA (modo Normal, 1 Opus por vez)
1. Bloco 0 (Sonnet/Haiku). 2. A1 KICK9 (Opus) em paralelo com A2 BPM (Sonnet) e A10 (Sonnet, arquivos diferentes). 3. A5 "UM" (Opus). 4. A3, A4, A7 (Sonnet). 5. A8/A11 (Opus). 6. B2, B4, B5 nas folgas. Heartbeat horário; fechar docs/handoff/commit aos 95% da janela.
