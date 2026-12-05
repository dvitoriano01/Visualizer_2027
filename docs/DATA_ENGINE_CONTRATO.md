# Data Engine — contrato de saída do Audio Analyser (RASCUNHO, EXPERIMENT 2026-12-04)
Contrato entre o analisador e os motores visuais (Blender/Unreal). Não é CANON até o usuário aprovar. Complementa `PARAMETROS_ANIMACAO.md` (canais `AUDIO_BANDS`).

## Princípios
- **Tudo em segundos** (float). Quem consome converte para o fps do projeto (24/25/30/60) sem reprocessar.
- **Convenção de tempo:** instante estimado do ataque, validado contra gabarito sintético exato (erro mediano −10 a +3 ms). Latências por classe ficam em `meta.latency_ms` e já estão aplicadas.
- **Duas famílias:** `events` (discretos) e `curves` (contínuas, amostradas a `curves.fps`). Valores de curva 0..1, normalizados por faixa (percentil 99,5); estratégia de normalização registrada em `meta`.
- **Toda saída diz o que NÃO sabe:** `meta.status` por detector (`experimental`/`validado`) e a métrica de validação que o sustenta.

## Esquema (JSON, `schema: "3dv.audio_analysis.v0.2"`)
```
{
 "schema": "3dv.audio_analysis.v0.2",
 "source": {"filename", "duration_s", "sample_rate", "channels", "decoder"},
 "meta": {"analyser_version", "params": {...}, "latency_ms": {"kick","snare","hat"},
          "status": {"kick": "experimental", ...}, "validation": {"kick": {"f1": 0.88, "set": "bench_sintetico_teste", "tol_ms": 50}}},
 "tempo": {"bpm": 129.0, "bpm_confidence": 0.0..1.0, "octave_alternatives": [64.5, 258.0], "beats_s": [..], "downbeats_s": [..]|null},
 "events": {"kick": [{"t": 1.234, "strength": 0.0..1.0}], "snare": [...], "hat": [...], "bass_note": [...], "lead_note": [...]},
 "curves": {"fps": 100, "energy": [...], "sub": [...], "bass": [...], "low_mid": [...], "mid": [...], "high_mid": [...], "high": [...],
           "kick_env": [...], "snare_env": [...], "hat_env": [...]}
}
```
- `strength` = pontuação do onset dividida pelo percentil 99,5 da própria curva, truncada em 1 (corrige o `strength` constante do v0.1).
- Eventos ordenados por `t`; classes podem coincidir (kick + hat no mesmo instante são dois eventos).
- Estéreo: curvas por canal em `curves_lr` (futuro); `mid`/`side` quando houver.

## Mapeamento para o Blender/Unreal
`events` → keyframes de impulso (verbos de reação) em `AUDIO_BANDS`; `curves` → propriedades keyframeadas ou textura/MPC. O motor decide ataque/decaimento; o analisador não suaviza para localizar.

## Em aberto
Formato binário (npz) para faixas longas; compressão de curvas; confiança por evento; separação `side`; notas/chroma (bass/leads) com validação.
