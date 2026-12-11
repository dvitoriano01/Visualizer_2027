# PENDÊNCIAS — lista única e viva (criada 2026-12-06; reorganizada 2026-12-07)
Regra: todo item novo entra aqui no mesmo turno em que aparece; ao concluir, mover para "Concluídas" com data e onde ficou registrado.
Status: [ ] aberto · [~] em andamento · [U] aguarda o USUÁRIO · [x] feito.

## 2026-12-10 — plano de execução autônoma (rascunho, aguarda ok): `2026-12-10_PLANO_AUTONOMO.md`
- [U] Aprovar o plano (blocos 0, A=Audio Analyser, B=3D) e o modo (Normal). F: está a 99% (7,5 GB livres).
- [U] TPL20 (12-10): decidir baixar ~25 texturas PBR CC0 (Poly Haven/ambientCG, ≤ 500 MB) ou exportar do Quixel Bridge; reconectar o Blender MCP; push (~58 commits locais). Projetos: `blender/abrir/tpl20/`. Ver `2026-12-10_HANDOFF_sessao.md` §8.

## PRIORIDADE ATUAL (usuário, 12-08) — handoff 2026-12-08
- [U] Avaliar os seis modelos em close (`13_` a `18_`, vídeos `c6_close_v3_*`) e o limite do giro (90° x 130°).
- [C] Depois do C5, com janela sobrando: trabalhar nos modelos 3D reais (pedido do usuário, 12-08).
- [U] Avaliar as 8 amostras C6 e `blender/abrir/10_projeto_9x16_e_16x9.blend`.
- [U] Push (bloqueado pelo classificador): rodar `git push origin main`.
- [~] Cenário pseudo-3D que não pareça troca de fundo (multiplano por oclusão; meta de paralaxe ≥ 0,35 com ondulação ≤ 1 px).
- [x] Amostras de vídeo em 5 cenas enviadas ao celular (12-08).
- [ ] Atualizar a documentação de novo aos 98% semanais (commit local; push só com autorização).

## 0. Aguardando o usuário (resumo)
- C5 (2026-12-08): avaliar `blender/abrir/9_projeto_9x16_e_16x9.blend`; o usuário vai refazer os ajustes manuais dele (não salvos) e pedir para incluir no script. Abertos: sombra fraca no 9:16; título (poste) e rodapé pouco legíveis no 16:9.
- [U] **C4**: avaliar quadros (`c4_iter07_ico_beco_e_capa.png`) e o vídeo `c4_iter08_video_sweet_drop.mp4`.
- [U] **T3 galeria 3D** (`t3_iter04_folha.png`): avaliar; pôr o nosso Ico no centro dela?
- [U] **Integrar na exportação**: kick2 (0,93/0,91 em EDM 4x4; GT1 geral 0,603); fase ancorada no kick; fronteira no impacto do drop.
- [U] Formato compacto das curvas (D1: npz / decimadas / binário); qualidade cinemática do ANIM1 (D3).
- [U] Audio Trigger: a Lite não analisa áudio; e-mail não chegou (instalar exige dupla confirmação).

## 1. Audio Analyser (meta: CLAUDE.md § META E LIMITE; F1 ≥ 0,85)
- [ ] **Kick em 808/trap** (KICK9): kick2 0,28/0,49, tuned4 0,45/0,54; kick2 não ouve vários 808 curtos nem sozinhos (timbre). Pulsos graves fracos de Mambo 8–23 s.
- [ ] **Caixa em EDM real**: snare2 0,36/0,30 no GT2 v1.1 (nível da régua não era a causa). Rufos: segue o piano, falsos, perdas (escuta 2026-12-07). Regra 4x4 do usuário (memória `snare-regra-4x4`); camada 1 backbeat no GT1 0,738.
- [ ] **Hat2**: GT1 0,888; GT2 v1.1 0,68/0,78. No kit Awake não detectou nenhum dos 127 chimbais.
- [ ] **BPM ×4/3** não resolvido (proposta: regra de subdivisão em `tempo.est_bpm`).
- [ ] **Oitava do BPM** (×2/÷2: Hey Ya, B-52's, dnb, trap): saída com alternativas. RECORRENTE alta.
- [ ] **Drop/build-up**: acha 12/36 (dev) e 9/14 (teste); instante com erro mediano de 13 ms.
- [ ] **Voz**: a curva dispara sem voz (média 0,49 em kits sem voz) — corrigir piso/gate.
- [ ] **Baixo notas** F1 0,43 (recall 0,58, precisão 0,33) — não é meta alta; observar.
- [ ] **Tom em Vandalism** (só a tônica 11/22) e kick dos kits Vandalism (6/16 com verdade confiável).
- [ ] **GT1 v2** com timbres reais VEH (caminho no handoff GT2 §7.8).
- [ ] **Seções em faixas longas**: poucas fronteiras; limiar adaptativo; validar NOV_K=2.
- [ ] **Frente A restos**: validar `TIMBRE_W` em faixa longa nova; modos por perfil de acordes (baixa). Não refinar baixo (0,844) nem oitava (21/24).
- [ ] **Data engine → Blender (frente B)**: ligar `music.analyse_v02` + curvas ao `build_e6.py`.
- [ ] **Reexportação v13+**: depois apagar `lab/anim1/*.tempo_overlay.json`.
- [ ] **Teto de medição**: Demucs só em P&D, com autorização de pesos. Produto = DSP próprio.

## 2. Cenários e templates
> PRIORIDADE (usuário, 2026-12-07): 3D procedural primeiro; foto como cenário é parte pequena (testes curtos).
- [U] Análise nas 9 imagens novas (teste independente, `c4_iter14_analise_9_novas.png`): tipo de cena 7/9 a olho (erra o horizonte noturno e o close de carro). Sem refinamento por ora.
- [U] **T3 animada com áudio** (`t3_iter06_toosweet_quadros.png`, vídeo `t3_iter07_video_toosweet.mp4`): avaliar reação, o breakdown e a câmera.
- [~] **C4 luz por zonas sobre foto + Ico** (EXPERIMENT; handoff 2026-12-07): vídeo em render.
- [ ] **Capa legível dentro do Ico** (hoje pequena e cortada pelas arestas) — mostrar opções em quadros.
- [ ] C4: molhado e filetes automáticos por tipo de foto (na caverna não convencem); saída 16:9; temas de cor; segundo vídeo (Hey Ya).
- [ ] **T3** (animada e a 0,83 s por quadro desde 12-07): 16:9 com laterais vazias; piso próximo preto no apagão; tema `cobalto_acido` não renderizado; instanciar barras.
- [ ] **Muitos templates de estilos diferentes** (direção do usuário, 2026-12-07).
- [ ] **Clarão de seção no Hey Ya** (A1): renderizar de novo com a fronteira nova (43,78 s; certo ≈ 43,7 s).
- [ ] **Camada de mapeamento** (ideias): attack/release, probabilidade + semente, banda e limiar por mapeamento, ouvir o que o detector ouve, deslocamento escalonado, bake esparso.
- [ ] **C3 (foto + T1)**: "parece tela de fundo" continua (iter17 ≈ iter15 para o usuário); a C4 é a nova tentativa.
- [ ] Fotos de teste com bons parâmetros (perspectiva, objetos próximos, ponto de fuga).
- [ ] Esticão na caverna mehmet / manchas nos troncos (RECORRENTE); placas soltas no neon de Tóquio.
- [ ] Créditos de licença do Depth Anything V2 Small (Apache-2.0) e reserva procedural no SaaS.
- [ ] CUDA para o PyTorch (CPU ~5 s/foto): bloqueado por disco (F: 16 GB livres); só com autorização.

## Concluídas (2026-12-06/07)
- [x] GT2 v1 (`2026-12-06_HANDOFF_frente_GT2.md`) e GT2 v1.1 (`2026-12-07_HANDOFF_frente_FINAL_ESTUDO.md`).
- [x] Kicks trap/808 reais na régua (2026-12-07).
- [x] Fase da batida no contratempo resolvida em laboratório (8→0 dev, 1→0 teste; integração em §0).
- [x] Escutas E2 (gabarito de kick e rufo validados), E2c (VDX1 e 03 no contratempo) e V1 (curva de atividade = CANON).
- [x] A1: intensidade do `section_flash` fica em 0,5.
- [x] C3 iter10–17: lente, anel de energia, rochas, 3 vídeos de validação, ANIM1 de Mambo e Candy.
- [x] Teste de luz por zonas sem o anel, com símbolo central e depois o nosso Ico (2026-12-07).
- [x] E3 chimbal respondida (2026-12-07): You & Me OK; Frontline errado; Awake com chimbal inaudível.
- [ ] **Régua de hat**: neutralizar chimbais inaudíveis na mix (Awake) e remedir hat2 (0,68/0,78 pode estar subestimado); investigar a falha no Frontline.
- [U] **PUSH** de 2026-12-07: autorizado pelo usuário, mas bloqueado pelo classificador de permissões ("Sensitive Information Leakage"); o usuário roda `git push origin main` ou ajusta a permissão.
- [U] **Vídeo C4 pronto** (`c4_iter08_video_sweet_drop.mp4`, 12 s): avaliar reação, apagão antes do drop e o Ico.
- [ ] C4: reflexo do Ico no piso parece rabisco; faixa preta fina na base do quadro.
- [U] **Capa no Ico** (`c4_iter09_capa_frente_x_dentro.png`): A = à frente (`capa_avanco=1.95 capa_raio=1.05`) ou B = dentro (`capa_avanco=0 capa_raio=1.55`).

## 8. Feedback do usuário sobre o C4 (2026-12-07) — PRIORIDADE
- [x] Mapa de reuso (`docs/MAPA_DE_REUSO.md`) e entrada no onboarding (2026-12-07).
- [U] **Cubo com a capa (C5)** entregue (`c5_iter05_beco.png`; vídeo com a faixa Too Sweet `c5_iter06_video_beco_toosweet.mp4`): avaliar. Limites vistos: relevo da foto estica nas paredes próximas; lascas ainda parecem confete; sem sombra/reflexo do cubo no chão; fonte do texto padrão.
- [~] Too Sweet: 122 kicks em 36 s a 124 BPM (~74 tempos), detector padrão somando baixo. Na animação o kick fora do tempo já reage 35% (`c5_audio.hierarquia`, 12-07); o detector segue igual.
- [x] PUSH de 2026-12-07 feito pelo usuário. (A escolha capa A/B no Ico foi substituída pelo cubo.)
- [U] **Reconhecimento da foto** (2026-12-07, `c4_analise.py`; `c4_iter12_analise_5_fotos.png`): avaliar. Erros: palmeira vira parede/teto, mar vira piso, porta ensolarada vira lâmpada, letreiros fundidos, fuga baixa em interiores; tipo de cena sem teste independente (19/21 a olho). Reconhecer objetos exigiria modelo novo (licença + dupla autorização).
- [U] **Luz da foto na cena do cubo** feita (2026-12-07, `c5_fontes.py`; `c5_iter08_fontes_da_foto.png`, vídeo `c5_iter09_video_luz_da_foto.mp4`): avaliar intensidade e escolha das fontes; testar em outras fotos.
- [x] **Estudo foto x níveis** (2026-12-07): medido e documentado.
- Acompanhamento pelo celular pedido em 12-07: enviar entregas com SendUserFile.
- [U] **Vídeo sem distorção** `c5_iter20_video_fiel.mp4` e mosaico de 14 fotos `c5_iter21_mosaico_14fotos.png`: avaliar.
- [x] Cubo desvia do assunto e luz segue a paleta (iter23). Porta no túnel feita (c3 iter24). Próximo: partículas em céu claro; fila no documento do estudo.
- [x] Estudo de níveis N0–N4 medido (12-07): N3 recomendado; corte da foto e véu do túnel corrigidos.
- [ ] Túnel: núcleo cobre o assunto da foto; remedir N3/N4 com as correções.
- [U] Avaliar `est_folha_q160.png`, vídeo `c5_iter27_video_beco.mp4` e túnel `c3_iter30_dentro_nevoa_beco.png`.
- [U] **Reel completo** (`2026-12-07_REF_reel_GPR001.md`): montar roteiro de 30 s? Precisa do PNG do logo da gravadora.
- [U] **Projeto `blender/abrir/7_projeto_9x16_e_16x9.blend`** (duas cenas): avaliar DOF intercalado no kick 1, sombra e o enquadramento 16:9. Sem render até o ok.
- [U] Avaliar a galeria 3D com as 3 câmeras (`19_galeria3d_close`) e os vídeos dos seis modelos.
- [U] Rodar `git push origin main` (muitos commits locais).
- [U] Pôr o zip "Human Base Meshes" em `assets/third_party/human_base_meshes/` (cabeça).
- [U] Avaliar os quadros do artefato (`t4c_iter07_flutua.png`, `26_artefato_flutua.blend`).
- [C] Cabeça quando o zip chegar. T4c: vídeo só com o ok; depois 16:9.
