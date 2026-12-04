# HANDOFF 2026-12-03 (noite) — E6 com música real + riffs; continuar em 2026-12-04
Supera `2026-12-03_HANDOFF_e6_proxima_sessao.md` (histórico). Modo: **Normal**, sem subagentes.

## ATUALIZAÇÃO DE FIM DE SESSÃO (2026-12-03, noite) — LER PRIMEIRO
**Estado do E6 (EXPERIMENT):** cena atual `blender/E6_SphereRing_04_rock.blend` (trecho 30–40 s, com tira de som). Build: `build_e6.py -- <saida.blend> sweet 30 300`. Cena da música inteira (movimento ANTIGO, desatualizada): `E6_SphereRing_03_sweet_full.blend` (3647 quadros); para a versão nova usar `sweet 0 3647`.
- **Anel mudou duas vezes por pedido do usuário:** (1) de "vem da câmera para o centro" para "empurrado do centro para fora"; (2) a mola oscilante virou "cordão/colar" e foi REJEITADA: o usuário quer **pedras soltas e independentes**, comportamento próximo ao anterior (impulso com decaimento), só que do centro para fora. Implementado (iter09/10): por pedra, atraso 0–7 quadros, amplitude, peso kick×snare, direção radial + desvio 3D, giro de tumble, deriva ociosa; retorno quase criticamente amortecido (`SPRING_HZ`=1.7, `SPRING_ZETA`=0.80); `push_radial`=2.0.
- **Material:** rocha de asteroide procedural (4 variantes facetadas, instâncias) + veios de energia (voronoi, cor `hot`) cujo brilho segue `push_env`; `energy_base`=0.12, `energy_gain`=7.
- **Evidências:** `renders/iterations/E6_iter07.png`, `E6_iter08.png`, `E6_iter09.png`, `E6_iter10.png`; vídeos `E6_iter05_sweet.mp4`, `E6_iter08_rock.mp4`, `E6_iter10_solto.mp4` (10 s, com áudio verificado por `aud`).
- **Pendente do usuário (perguntar logo):** o afastamento ainda sai do quadro nas bordas (quadro ~36)? retorno rápido/lento? Aprovando, renderizar a música inteira (~25 min a 50%, tarefa em segundo plano; ~3647 quadros) e entregar. Sincronia ouvida (kick/snare/riffs) ainda NÃO confirmada pelo usuário.
- **Regras novas:** música real => a tira de som deve ser GRAVADA na cena (como no Space & Time); mídia no celular só quando o usuário pedir ("ACC celular"); arquivos de áudio completos ficam só locais (`.gitignore`: `assets/audio/sweet_clip_*.wav`).
- **Push:** continua bloqueado pelo classificador de permissões (negado 3×). 5+ commits locais sem push. Usuário roda: `git -C F:\Projetos_2\Visualizer_2027 push -u origin main` ou libera a regra para `git push origin main`.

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
