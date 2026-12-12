# PROPOSTA: `3dv.render_spec.v0.4` (vídeos de 2 a 5 minutos)

Frente C, 2026-12-12. Schema: `render_spec.v0.4.proposta.schema.json`. **`contracts/` não foi tocado**; quem move é a sessão principal.

## O que muda
- `janela.dur_s` passa a aceitar até **360 s** (antes 60). É a única diferença em relação à proposta v0.3, que já inclui `textos[]`.
- v0.1, v0.2 e v0.3 continuam limitados a 60 s no motor.
- `render_result` não muda (`v0.2`): mesmos campos; `frames.count` pode passar de 10 000.
- Faixa inteira: `{"t0_s": 0, "dur_s": 360}`. O motor corta no fim do áudio.

## O que o editor e o worker precisam saber
- **Tempo de parede:** cresce com o número de quadros (5 min a 30 fps = 9000 quadros). O worker não pode ter um tempo limite fixo curto. O teto interno do motor vira `max(4 h, 60 s × quadros)`; `ZENTRAW_TIMEOUT_S` continua mandando.
- **Retomada:** repetir o mesmo job na mesma `saida.pasta` reaproveita os segmentos prontos em `<pasta>/segmentos/`. O worker não deve limpar a pasta antes de repetir.
- **Disco:** o motor confere o espaço livre antes de cada segmento e falha com `E_RENDER` ("disco insuficiente"). Estimativa folgada para 1080p30, 5 min: ~3,1 GB livres.
- **Áudio:** a análise de 5 min leva ~130 s de CPU e ~2,5 GB de RAM (medido). Vale passar `analise.path` ou usar `ZENTRAW_CACHE_ANALISE` para não refazer a cada tentativa.
- **Letra (`textos[]`):** o limite de 200 linhas continua; cada linha distinta vira uma imagem de 1024×1024 na memória.
- **Progresso:** `ZPROGRESS rendering` conta os quadros do vídeo todo, inclusive os retomados.

## Não resolvido
- O render por faixa (`ZENTRAW_FAIXA` + `junta_faixas.py`, várias máquinas) ainda junta a partir dos PNGs; para vídeo longo em 1080p isso não cabe no disco daqui. Se for preciso distribuir, a junção passa a usar segmentos (`mp4_concat.py` já serve).
