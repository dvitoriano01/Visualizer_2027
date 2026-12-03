# HANDOFF 2026-12-03 — E6 validado; próxima sessão (2026-12-04)
Supera `2026-12-02_HANDOFF_criacao_e_missao01.md` (mantido para histórico). Modo de ritmo: **Normal**; esta sessão rodou sem subagentes.

## PRÓXIMOS PASSOS (o agente lê isto primeiro)
1. **Ouvir a sincronia do E6** (critério ainda aberto): gerar uma trilha de clique WAV (kick grave + snare ruidoso, 128 BPM, mesma partitura de `scripts/blender/e6_sphere_ring/build_e6.py`) e juntar ao MP4 (som no VSE do Blender ou mux). Entregar `E6_iter05.mp4` COM áudio. Perguntar ao usuário se prefere música real no lugar.
2. **Detector próprio de kick/snare (sem instalar nada):** WAV com o módulo `wave` + numpy usando o Python embutido do Blender; fluxo espectral por banda (kick ~30–120 Hz, snare ~1,5–5 kHz com rajada de ruído) → JSON `kick`/`snare`. Validar no WAV de teste do Space & Time (`C:\Projetos\SpaceAndTime\reference\SNAP RHYTHM TEST.wav`, só leitura). Demucs/stems só com autorização e dupla confirmação.
3. **Ajuste fino do E6:** o último grupo da onda do snare ainda ~50% aberto quando o kick bate (frame 29); testar `BUCKET_DELAY` 1 e/ou `SDEC` menor; comparar iter05 × iter04.
4. **Combinar verbos (ideia do usuário):** acrescentar `fracture` e `disperse` ao anel (segmentos quebram em pedaços e se dispersam em refrões/drops) e variantes de segmento (placas, cubos, cristais, glifos) e de tema, mantendo tudo agnóstico de mundo. Depois E2/E3 de `TECNICAS_PROCEDURAIS.md`.
5. **Push** (aguarda o usuário): bloqueado pelo classificador de permissões; há commits locais não enviados. Regra: `git push origin main` com "sim" do usuário ou agendamento dele; só ele altera regras de permissão. Se ele rodar sozinho: `git -C F:\Projetos_2\Visualizer_2027 push -u origin main`.

## 1. Estado confirmado (com evidência)
- Projeto Visualizer_2027 criado, regras herdadas, documentação raiz e espelho no Space & Time (`docs/PROJETOS_IRMAOS.md` nos dois lados). Git local com LFS; remoto `dvitoriano01/Visualizer_2027` vazio.
- Estudos de vídeos de terceiros (Vizibeat 001, 002, 003) em `docs/TECNICAS_PROCEDURAIS.md` (T-01..T-13, biblioteca de verbos de reação). Princípio CANON: referências de terceiros = inspiração de técnica, nunca cópia de visual; implementação agnóstica de mundo/história.
- **E6 (núcleo esférico + anel segmentado + solo, 9:16):** 4 iterações, mecânica validada com partitura sintética a 128 BPM. Arquivos: `renders/iterations/E6_iter01..04.png`, `E6_iter04.mp4` (3 s, 540×960, sem áudio), `blender/E6_SphereRing_01.blend`, `blender/e6_gatilhos_score.json`, scripts em `scripts/blender/e6_sphere_ring/` (`build_e6.py`, `render_e6.py`, `render_video.py`), diário em `notes/progress.md`.
- Usuário relatou não achar o `.blend` na pasta; confirmado em disco (569 KB) e aberto no Explorador (`reveal_path`). Se persistir, verificar se a sessão dele aponta para `F:\Projetos_2\Visualizer_2027` e não para a antiga `Visualizer`.

## 2. Decisões
- **Tomadas (CANON, usuário):** Unreal PRÓPRIO do laboratório (local/versão a definir); ZENTRAW paralisado (usuário envia a documentação quando for a hora); pasta antiga vazia pode ser apagada; push com autorização ou agendamento do usuário; referências de terceiros são só inspiração de técnica.
- **Respondidas pelo usuário em 2026-12-03 (manhã) — CANON:** (a) usar MÚSICA REAL (faltou indicar qual arquivo); (b) leitura de `C:\Program Files\Epic Games\UE_5.8\Engine\Plugins` AUTORIZADA (só leitura); (c) Unreal próprio criado: `F:\UNREAL 5.8\Visualizer_3d` (Third Person, compilando); (d) push AUTORIZADO, mas o classificador de permissões negou o `git push` nesta sessão (regra de permissão é do usuário); (e) abrir prints em tela cheia AUTORIZADO. Novas ferramentas indicadas: nó nativo **Sample Sound Frequencies** (Blender 5.2, confirmado `GeometryNodeSampleSoundFrequencies`) e addon **Sound Nodes Lite** (instalar só com autorização e dupla confirmação).
- **Plugins UE 5.8 relevantes (leitura, 2026-12-03):** AudioSynesthesia (beta, analisadores offline), Harmonix (experimental; MIDI/Metasound musical), Metasound, MetasoundExperimental, TechAudioTools, Niagara. Note Sequence/Motion Graph/Stutter ainda a localizar.
- **Em aberto (histórico, ver acima):** (a) música real ou trilha de clique para a sincronia; (b) autorizar leitura de `C:\Program Files\Epic Games\UE_5.8\Engine\Plugins` para verificar Note Sequence/Motion Graph/Stutter; (c) local e versão do Unreal próprio; (d) liberar regra de permissão para `git push`; (e) abrir quadros em tela cheia dos grafos de nós (V2 prints 10, 11, 17, 18; V1 prints 17, 18) e os 12 prints não abertos do vídeo 003 (custo de imagem).

## 3. Pendências priorizadas
1. Sincronia ouvida do E6. 2. Detector kick/snare próprio. 3. Ajuste fino da onda do snare. 4. `fracture`/`disperse`, variantes e temas. 5. Push. 6. Unreal próprio e verificação de recursos. 7. Apagar `F:\Projetos_2\Visualizer` (vazia; estava em uso por outro processo, apagar após fechar a sessão que a mantém aberta). 8. Migração dos 3 templates do Space & Time só quando o usuário pedir.

## 4. Plano
Fase A (amanhã, início): itens 1–3 do E6 → portão: enviar `E6_iter05.mp4` com áudio ao usuário e esperar o "ok". Fase B: verbos `fracture`/`disperse` + variantes. Fase C: Unreal próprio (nível mínimo com MPC) após autorizações.

## 5. Armadilhas (detalhes em `ISSUES_AND_SOLUTIONS.md`)
- ISSUE-2026-12-03-01: variáveis de driver devem ter o mesmo nome da expressão. -02: no Blender 5.2 o glare do compositor usa o socket `Type` (padrão Streaks; usar `Bloom`). -03: onsets do Space & Time não separam kick/snare. -04: o Blender aberto na porta 9876 é do Space & Time (`Artifact_Ico.blend`): NÃO alterar; rodar headless.
- O render escreve no caminho absoluto passado; caminho relativo cai em `C:\renders`.

## 6. Como retomar tecnicamente
- Executável: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` (5.2.1 LTS).
- Reconstruir: `blender -b --factory-startup --python scripts/blender/e6_sphere_ring/build_e6.py -- <saida.blend> [score|audio]`.
- Quadros-chave (montagem 3 colunas): `blender -b blender/E6_SphereRing_01.blend --python scripts/blender/e6_sphere_ring/render_e6.py -- <pasta ABSOLUTA> <percentual> 12,15,19,23,29,33 <nome.png>`.
- Vídeo: `blender -b blender/E6_SphereRing_01.blend --python scripts/blender/e6_sphere_ring/render_video.py -- <saida.mp4 ABSOLUTO> 50 1 90`.
- Parâmetros: `PARAMS`/`THEME` no topo de `build_e6.py` (e custom props em `E6_Params`). Frames dos gatilhos: kicks 1, 29, 50, 57, 85, 106, 113; snares 15, 43, 71, 99.
- Antes de cada correção, registrar diferenças em `notes/progress.md` (regra do ciclo).

## 7. Regras recentes do usuário
Referências de terceiros = só inspiração de técnica para qualquer mundo/história (2026-12-03); herdar todas as regras do Space & Time (modos de ritmo, teto do Opus, custo de tokens, imagens no desktop, push só com autorização); projetos conhecem um ao outro, cada um com sua competência; referências antigas não se duplicam; Unreal próprio; ZENTRAW pausado; combinar fratura, abertura e dispersão com o que já fazemos.
