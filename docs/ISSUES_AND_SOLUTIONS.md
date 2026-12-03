# ISSUES AND SOLUTIONS — Visualizer_2027

Formato: `ISSUE-AAAA-MM-DD-NN — título` · sintoma · causa · solução · status · evidência. Registrar bugs, dificuldades e soluções ao fim de cada sessão. Armadilhas herdadas do Space & Time: `C:\Projetos\SpaceAndTime\docs\ISSUES_AND_SOLUTIONS.md`.

## Herdadas dos templates audio-reativos (origem: handoff Space & Time 2026-12-02)
- **ISSUE-2026-12-02-01 — Volume Scatter do mundo escurece tudo no EEVEE Next.** Sintoma: cena inteira fica escura ao ligar neblina volumétrica no World. Solução: não usar Volume Scatter no World como neblina geral; usar céu por **coordenada Object** e neblina local. Status: solução em uso (Lattice). Fonte: `template_lattice/build_lattice.py`.
- **ISSUE-2026-12-02-02 — Render em lote com caminho relativo grava em `C:\renders`.** Solução: passar caminho ABSOLUTO ao script (`render_still.py -- <ABSOLUTO.png> <frame>`); apagar a pasta vazia criada. Status: contornado.
- **ISSUE-2026-12-02-03 — Ferramentas de mídia ausentes.** Sintoma: não é possível extrair quadros de vídeo nem transcrever áudio localmente (sem ffmpeg, Whisper, Python no PATH). Solução: usar o material já preparado pelo time (imagens, txt, resumo) ou pedir autorização para instalar. Status: aberto, depende do usuário.
