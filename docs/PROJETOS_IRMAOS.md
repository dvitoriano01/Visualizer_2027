# PROJETOS IRMÃOS — quem faz o quê (2026-12-02)

Um projeto deve saber do outro, mas cada um com a sua competência. Este arquivo existe nos dois lados (aqui e em `C:\Projetos\SpaceAndTime\docs\PROJETOS_IRMAOS.md`). Se divergirem, corrigir os dois no mesmo bloco de trabalho.

| | Visualizer_2027 | Space & Time | ZENTRAW |
|---|---|---|---|
| **Papel** | Laboratório de animação procedural e análise de espectro; fonte dos templates e técnicas | Álbum, mundo Chronopolis, Core, Fonte, vídeos do álbum | HUB de mídias híbridas para artistas; hospeda o Gerador de 3D Visualizers |
| **Pasta** | `F:\Projetos_2\Visualizer_2027`; Unreal PRÓPRIO a criar | `C:\Projetos\SpaceAndTime`; Unreal em `F:\UNREAL 5.8\SpaceAndTime` | a informar; **paralisado**, o usuário enviará a documentação |
| **Repositório** | `dvitoriano01/Visualizer_2027` (privado) | `SpaceAndTime_Claude` (projeto) e `SpaceAndTime_Denys` (Unreal, só o leve) | a informar |
| **Competência** | Técnicas, templates parametrizados, contrato de sinais de áudio | Canon visual e narrativo, mundo, personagens/objetos do álbum | Produto, usuários, plataforma, render em nuvem |
| **Regras** | `CLAUDE.md` próprio (herda as do Space & Time) | `CLAUDE.md` próprio | a definir |

## Fluxo entre os projetos
- **Visualizer_2027 → Space & Time:** técnicas e templates validados aqui podem ser adotados nas animações do álbum (ex.: reatividade do Core, Fonte, HUD). A adoção é pedida pelo usuário e feita no Space & Time, que mantém a sua autoridade sobre o canon visual.
- **Visualizer_2027 → ZENTRAW:** o contrato de parâmetros (`PARAMETROS_ANIMACAO.md`) e os scripts de build parametrizados são a base do Gerador de 3D Visualizers. Parametrização e render headless são requisitos.
- **Space & Time → Visualizer_2027:** os 3 templates iniciais (Holograma, Cubo, Lattice), as lições de EEVEE e a análise de áudio nasceram lá. Continuam lá até o usuário pedir migração; referenciar por caminho, sem duplicar.

## O que NÃO se faz
- Não duplicar referências antigas; não mover arquivos entre projetos sem pedido (só copiar, registrando a origem).
- Não alterar o canon do Space & Time a partir daqui.
- Não ler nem escrever no ZENTRAW sem o usuário informar e autorizar o caminho.
- Não enviar nada a terceiros sem autorização (ver `SECURITY.md`).

## Pontos de ligação úteis (Space & Time, somente leitura daqui)
- Regras e Canon: `C:\Projetos\SpaceAndTime\CLAUDE.md`, `docs\MASTER_BRIEF.md`.
- Templates atuais: `scripts\blender\tpl_common\`, `template_face\`, `template_cube\`, `template_lattice\`; handoff `docs\sessions\2026-12-02_HANDOFF_templates_audioreativos.md`.
- Áudio e análise: `assets\audio\*.json`, `docs\sessions\2026-11-27_AUDIO_*.md`, `docs\PARAMETROS_ANIMACAO.md`.
- Pipeline Blender→Unreal: `docs\unreal\01_pipeline_blender_unreal.md`, `28_fonte_sweet_edit_pipeline.md`.
- Padrão de ângulos: `docs\sessions\2026-11-26_PADRAO_TRANSFERIDOR.md`.
