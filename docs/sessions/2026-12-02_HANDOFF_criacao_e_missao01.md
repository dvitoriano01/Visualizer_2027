# HANDOFF 2026-12-02 — Criação do projeto e Missão 01
**Superado por `2026-12-03_HANDOFF_e6_proxima_sessao.md`** (ler aquele primeiro).

## PRÓXIMOS PASSOS
1. **Missão 01:** receber o material dos 2 vídeos (resumo do time, legendas parciais em txt, compilação de imagens) e registrar as técnicas em `docs/TECNICAS_PROCEDURAIS.md`. Salvar o material novo em `reference/video_fontes/` (fica só local, fora do Git) e as conclusões em `docs/sessions/`.
2. Decididas hoje: Unreal do laboratório = projeto PRÓPRIO (local/versão a definir); ZENTRAW paralisado (usuário envia a documentação depois); pasta vazia antiga apagada; push com autorização ou agendamento do usuário. Em aberto: local do Unreal próprio; autorização para instalar ferramentas de mídia (ffmpeg, Whisper) se o usuário quiser transcrição/quadros automáticos.
3. Primeiro commit local e configuração do `origin`; push só com o "sim".

## 0. Missão 01 — análise concluída; experimentos propostos (aguardam o "ok")
Fonte: `reference/Videos Tutoriais/Video_001_Vizibeat` e `Video_002_Vizibeat`; conclusões em `docs/TECNICAS_PROCEDURAIS.md` (T-01..T-08).
- **E1 Score engine (Blender):** JSON de partitura (`bpm`, trilhas, notas, loops) → empty `SCORE` → luzes com flash/swell; cena blockout de corredor; 88 BPM, 3 s em meia resolução. Barato.
- **E2 Runas por projeção:** padrão procedural + spot/projetor acionado por trilha de bateria.
- **E3 Câmera e stutter por notas:** marcadores de câmera gerados da partitura + quantização de tempo + strobe sincronizado.
- **E4 Fratura de texto → esqueleto/VAT:** teste de exportação para a Unreal (precisa de addon de fratura ou Geometry Nodes).
- **E5 Unreal próprio:** nível mínimo com luzes por MPC a partir de curvas pré-calculadas (baked); depois recurso nativo de notas se existir no 5.8.4.
- **E6 (vídeo 003, 2026-12-03):** esfera reativa ao grave + anel segmentado (snare abre rumo à câmera, kick fecha) + solo iluminado de vermelho, 9:16. Requer canais `kick`/`snare`. Detalhe e biblioteca de verbos em `TECNICAS_PROCEDURAIS.md` (T-09..T-13). Analisados 6 de 18 prints.
- Limites: grafos de nós ilegíveis nas montagens (pedir quadros em tela cheia dos 6 mais importantes); fim do áudio do vídeo 2 cortado.

## 1. Estado confirmado
- Criados em `F:\Projetos_2\Visualizer_2027`: `CLAUDE.md`, `.mcp.json`, `.gitignore`, `.gitattributes`, `docs/` (SECURITY, MASTER_BRIEF, GENERAL_GUIDE, CURRENT_STATE, ISSUES_AND_SOLUTIONS, PARAMETROS_ANIMACAO, PROJETOS_IRMAOS, TEMPLATES_CATALOGO, TECNICAS_PROCEDURAIS, templates/, sessions/), `notes/progress.md`, pastas vazias de trabalho.
- Projeto antigo atualizado só na documentação de ligação (ver commit local no Space & Time).
- Verificado: git, git-lfs, node, uvx existem; ffmpeg, Whisper, Python no PATH NÃO existem.

## 2. Decisões tomadas hoje (todas CANON, usuário)
Escopo do laboratório; herdar todas as regras do Space & Time; não duplicar referências antigas (novas ficam aqui); edição do projeto antigo permitida só para ligação; repositório `Visualizer_2027` criado. Detalhe em `GENERAL_GUIDE §6`.

## 3. Como o agente lê vídeo e áudio (informado ao usuário)
- Não assiste vídeo nem ouve áudio diretamente. Lê **imagens (PNG/JPG), PDF e texto**. Melhor formato de entrega: compilação de quadros em PNG/JPG (ou PDF), com o tempo (mm:ss) de cada quadro; legendas em txt; resumo do time.
- Transcrição de áudio exige ferramenta local (Whisper) ou transcrição pelo usuário; instalar exige autorização e dupla confirmação. Alternativa sem instalar: legenda/transcrição automática do próprio player (YouTube etc.) exportada em txt/srt.
- Custo: texto é barato; cada imagem consome mais (uma imagem grande ≈ centenas a poucos milhares de tokens), então preferir montagens (grade de quadros) e só os quadros decisivos.

## 4. Pendências herdadas (templates, do handoff de 02/12 do Space & Time)
Validar movimento 3 s; saída 9:16; legendas HUD reais; simbiose e variantes; texturização PBR procedural do túnel Ico; capa do single ESTACIONADA.
