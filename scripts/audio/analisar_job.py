# Ponto de entrada de ANALISE para o motor de jobs (frente C, 2026-12-11). Reaproveita scripts/audio/run_export.py + analyser.export.
# Chamado por scripts/blender/lab_tpl20/rodar_job.py (dentro do Python do Blender, via lab_env) ou como CLI:
#   blender -b --factory-startup --python scripts/audio/analisar_job.py -- <audio> <saida.full.v02.json>
# Nada de rede; nenhum peso de terceiros (DSP proprio). Saida: JSON 3dv.audio_analysis.v0.2 (formato completo, com curvas).
import sys, os, json, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lab_env  # noqa: F401  (poe lab/site no fim do sys.path; numpy do Blender manda)


def analisar(audio, saida, params_json=None):
    """Analisa `audio` e grava `saida`. Retorna (duracao_s, tempo_de_analise_s). Levanta excecao se o audio nao decodifica."""
    import librosa
    import numpy as np
    from analyser import export
    import run_export
    P = json.load(open(params_json or run_export.ROOT + 'assets/audio/bench/tuned4.json'))
    xs, sr = librosa.load(audio, sr=44100, mono=False)
    xs = xs if xs.ndim == 2 else np.vstack([xs, xs])
    if xs.shape[1] < sr:                       # menos de 1 s: nao ha o que analisar
        raise ValueError('audio curto demais (%.2f s)' % (xs.shape[1] / sr))
    x = xs.mean(0)
    t = time.time()
    J = export.export_full(x, sr, P, source=dict(filename=os.path.basename(audio), channels=2,
                           decoder='librosa(estereo; mono = media L/R)', duration_s=round(len(x) / sr, 3), sample_rate=sr), x_lr=xs)
    el = time.time() - t
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, 'w') as f:
        f.write(json.dumps(J, separators=(',', ':')))
    return len(x) / sr, el


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    dur, el = analisar(a[0], a[1])
    print('ANALISE', a[1], 'dur %.1fs analise %.1fs (%.2fx)' % (dur, el, el / dur), flush=True)
