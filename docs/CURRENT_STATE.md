# CURRENT STATE — Visualizer_2027 (atualizado 2026-12-08)
**Retomar pelo handoff mais recente:** `docs/sessions/2026-12-08_HANDOFF_sessao.md`; pendências em `docs/sessions/PENDENCIAS.md`.

Aqui só o resumo; o estado temporário detalhado fica no handoff.

## Situação
- **Audio Analyser:** régua independente pronta (GT1, GT2, 808/trap). Kick novo atinge a meta em EDM 4x4, mas falha em 808; caixa e chimbal abaixo da meta; nada novo integrado à exportação.
- **Cenário a partir de foto:** profundidade por Depth Anything V2 Small (CANON no produto). C3 (foto + T1) e C4 (luz por zonas + Ico), ambos EXPERIMENT.
- **C5 (cubo com a capa na foto do usuário), EXPERIMENT:** um projeto com 9:16 e 16:9, luz/sombra, DOF no kick 1. **Fraqueza central:** em 13/14 fotos a foto não se desloca (parece fundo); frente atual = cenário pseudo-3D.
- **Templates:** E6, T1, T2, T3 (EXPERIMENT); ver `TEMPLATES_CATALOGO.md`.
- **Repositório:** `dvitoriano01/Visualizer_2027` (privado); push só com o "sim" do usuário.

## Em aberto de longo prazo
- **Unreal próprio** do laboratório: local e versão a definir. **ZENTRAW**: paralisado, aguardando a documentação do usuário.
- Herdado dos templates do Space & Time: validar movimento, saída 9:16, legendas HUD reais, simbiose e variantes, PBR procedural do túnel Ico.

## Escopo autorizado
Ver `CLAUDE.md` (pastas autorizadas).

## 2026-12-08 ~06h20 (estado)
C5/C6 com 3 câmeras (principal + closes alto e baixo), 6 modelos prontos; 16:9 sem globo, textos nas bordas com sombra
suave (aprovada); 16:9 sem animação corrigido (ISSUE-2026-12-08-05). T3 3D recebeu as 3 câmeras. Detalhe:
`sessions/2026-12-08_HANDOFF_sessao.md` §5e–5h. Push pendente (o classificador bloqueou; o usuário pode rodar
`git push origin main`).

**12-08 ~10h50:** T4 cubos pronto para avaliar; cabeça aguardando a decisão da malha (handoff §5j).

**12-08 ~11h:** T4 reprovado; T4b (cubo de vidro) pronto para avaliar; cabeça esperando o zip (handoff §5j).

**12-08 ~11h20 (semana a 98%):** vale o T4c artefato (`23_artefato.blend`), aguardando o ok dos quadros; T4 e T4b reprovados; cabeça esperando o zip.

**12-08 ~12h:** artefato com fratura quadrada (`24_artefato_square.blend`) aguardando o ok; vídeo só depois.

**12-08 ~12h15:** vale `25_artefato_borda.blend` (fratura quadrada, chanfro só na borda externa); vídeo só com o ok.

**12-08 ~13h:** vale `26_artefato_flutua.blend` aguardando o ok; vídeo só depois.
