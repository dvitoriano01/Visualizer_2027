# HANDOFF 2026-12-03 (noite) — E6 com música real + riffs; continuar em 2026-12-04
Supera `2026-12-03_HANDOFF_e6_proxima_sessao.md` (histórico). Modo: **Normal**, sem subagentes.

## PRÓXIMOS PASSOS (ler primeiro)
1. **Confirmar com o usuário a sincronia ouvida.** O usuário abriu o .blend e estava mudo: a tira de som não era salva na cena (corrigido: `blender/E6_SphereRing_02_sweet.blend` agora traz a tira `Musica` com `assets/audio/sweet_clip_30s_300f.wav`). Tocar no Blender (Espaço) e ouvir o MP4. Ajustar kick/snare/riffs conforme o retorno (`DK`, `RDEC`, `riff_lift`, `riff_scale`).
2. **Testar o nó nativo `Sample Sound Frequencies`** (Blender 5.2, Geometry Nodes; `GeometryNodeSampleSoundFrequencies` confirmado) como alternativa ao detector em Python. Sound Nodes Lite (addon): só com autorização e dupla confirmação.
3. **Explorar o Unreal próprio** `F:\UNREAL 5.8\Visualizer_3d` (Third Person, compilando; usuário o designou projeto do laboratório): nível mínimo com `MPC_Audio`. Plugins de áudio vistos (leitura): AudioSynesthesia (beta), Harmonix (experimental), Metasound, MetasoundExperimental, TechAudioTools, Niagara; Note Sequence/Motion Graph/Stutter ainda a localizar em Harmonix/TechAudioTools.
4. **Verbos `fracture`/`disperse`**, variantes de segmento e temas; depois E2/E3.
5. Ajuste fino do snare (`BUCKET_DELAY`/`SDEC`); outro trecho se o usuário preferir (arg `CLIP_START`).
6. Apagar `F:\Projetos_2\Visualizer` (vazia) quando a sessão que a segura fechar. Prints em tela cheia dos grafos (autorizado; custa imagens).
7. **Push pendente** (ver Armadilhas).

## Estado confirmado (evidência)
- `scripts/audio/detect_kick_snare.py` (numpy no Python do Blender; nada instalado) → `assets/audio/sweet_disposition_kicksnare.json` (246 kicks, 163 snares em 121,6 s).
- `build_e6.py` aceita a fonte `sweet`: `-- <saida.blend> sweet <inicio_s> <n_frames>`; novos canais `riff_pc0..11` (leads do Space & Time, só leitura). `render_video_audio.py` renderiza MP4 com áudio.
- Música escolhida pelo usuário: `C:\Projetos\SpaceAndTime\reference\SWEET DISPOSITION [AUDIO TEST].wav` (mais marcada; os riffs de teclado dão ótimo sync).
- Build: `blender -b --factory-startup --python scripts/blender/e6_sphere_ring/build_e6.py -- F:/Projetos_2/Visualizer_2027/blender/E6_SphereRing_02_sweet.blend sweet 30 300`
- Render: `blender -b blender/E6_SphereRing_02_sweet.blend --python scripts/blender/e6_sphere_ring/render_video_audio.py -- <mp4 ABSOLUTO> 50 "<wav>" 30.0`

## Decisões do usuário (2026-12-03, CANON)
Música real (Sweet Disposition); leitura de `Engine\Plugins` do UE 5.8 autorizada; Unreal próprio em `F:\UNREAL 5.8\Visualizer_3d`; push autorizado; prints em tela cheia autorizados; mídia no celular só quando pedir ("ACC celular").

## Armadilhas
ISSUE-2026-12-03-05/06/07 em `ISSUES_AND_SOLUTIONS.md`. O classificador de permissões negou `git push` nesta sessão. Se negar de novo, o usuário roda: `git -C F:\Projetos_2\Visualizer_2027 push -u origin main`.
