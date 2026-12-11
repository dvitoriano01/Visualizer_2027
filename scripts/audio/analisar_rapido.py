# Analise RAPIDA para preview (frente C, 2026-12-11). Mesmo DSP e mesmos parametros do analisar_job.py, mas MONO (x_lr=None):
# pula estereo/pan, voz v3 e atividade de baixo por coerencia L/R (os trechos mais caros). Mantem batidas, tempo, compasso, secoes
# (inclui 'drop'), kick/snare/hat, notas e curvas de banda. NAO altera analyser/ (CANON). Uso como CLI:
#   blender -b --factory-startup --python scripts/audio/analisar_rapido.py -- <audio> <saida.full.v02.json>
import sys, os, json, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lab_env  # noqa: F401


def analisar(audio, saida, params_json=None):
    """Retorna (duracao_s, tempo_de_analise_s). Levanta excecao se o audio nao decodifica ou tem < 1 s."""
    import librosa
    import numpy as np
    from analyser import export
    import run_export
    P = json.load(open(params_json or run_export.ROOT + 'assets/audio/bench/tuned4.json'))
    xs, sr = librosa.load(audio, sr=44100, mono=False)
    xs = xs if xs.ndim == 2 else np.vstack([xs, xs])
    if xs.shape[1] < sr:
        raise ValueError('audio curto demais (%.2f s)' % (xs.shape[1] / sr))
    x = xs.mean(0)
    t = time.time()
    J = export.export_full(x, sr, P, source=dict(filename=os.path.basename(audio), channels=2,
                           decoder='librosa(mono = media L/R) [analise RAPIDA: sem estereo/voz v3]', duration_s=round(len(x) / sr, 3), sample_rate=sr), x_lr=None)
    el = time.time() - t
    J['meta']['analise_modo'] = 'rapida_mono'
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, 'w') as f:
        f.write(json.dumps(J, separators=(',', ':')))
    return len(x) / sr, el


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    dur, el = analisar(a[0], a[1])
    print('ANALISE_RAPIDA', a[1], 'dur %.1fs analise %.1fs (%.2fx)' % (dur, el, el / dur), flush=True)
