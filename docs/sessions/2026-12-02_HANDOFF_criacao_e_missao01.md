# HANDOFF 2026-12-02 — Criação do projeto e Missão 01

## PRÓXIMOS PASSOS
1. **Missão 01:** receber o material dos 2 vídeos (resumo do time, legendas parciais em txt, compilação de imagens) e registrar as técnicas em `docs/TECNICAS_PROCEDURAIS.md`. Salvar o material novo em `reference/video_fontes/` (fica só local, fora do Git) e as conclusões em `docs/sessions/`.
2. Decididas hoje: Unreal do laboratório = projeto PRÓPRIO (local/versão a definir); ZENTRAW paralisado (usuário envia a documentação depois); pasta vazia antiga apagada; push com autorização ou agendamento do usuário. Em aberto: local do Unreal próprio; autorização para instalar ferramentas de mídia (ffmpeg, Whisper) se o usuário quiser transcrição/quadros automáticos.
3. Primeiro commit local e configuração do `origin`; push só com o "sim".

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
