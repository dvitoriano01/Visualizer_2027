# Exportador CLI (frente B). EXPERIMENT 2026-12-05.
# blender -b --factory-startup --python scripts/audio/run_export.py -- <saida.json|-> <audio|pasta> [<audio> ...]
# Saida '-' => lab/export/<slug>.full.v02.json (LOCAL, ignorado pelo Git). Com uma so entrada e saida != '-', grava nessa saida. Pasta => lote.
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import librosa, numpy as np
from analyser import export
ROOT = r'F:/Projetos_2/Visualizer_2027/'; EXT = ('.wav', '.mp3', '.flac', '.ogg', '.m4a')

def slug_of(f): return ''.join(c if c.isalnum() else '_' for c in os.path.splitext(os.path.basename(f))[0])[:40].strip('_')

def run(f, out=None, P=None):
    P = P or json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))   # REVERTIDO 2026-12-05 (usuario, ISSUE-2026-12-05-02): tuned5..9 foram ajustados contra gabaritos heuristicos reprovados na escuta; escuta6 (tuned4 x tuned9): kick 2x1 e caixa 1x1 para o tuned4, que tem o filtro de posicao da caixa (pipeline automatico). tuned9 fica como EXPERIMENT.
    xs, sr = librosa.load(f, sr=44100, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); x = xs.mean(0); t0 = time.time()
    J = export.export_full(x, sr, P, source=dict(filename=os.path.basename(f), channels=2, decoder='librosa(estereo; mono = media L/R)'), x_lr=xs); el = time.time() - t0
    out = out or ROOT + 'lab/export/%s.full.v02.json' % slug_of(f); os.makedirs(os.path.dirname(out), exist_ok=True)
    s = json.dumps(J, separators=(',', ':')); open(out, 'w').write(s); return J, el, len(x) / sr, out, len(s)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out, ins = a[0], a[1:]; files = []
    for p in ins: files += [os.path.join(p, q) for q in sorted(os.listdir(p)) if q.lower().endswith(EXT)] if os.path.isdir(p) else [p]
    for f in files:
        J, el, dur, o, sz = run(f, None if (out == '-' or len(files) > 1) else out)
        print('EXPORT', slug_of(f), 'dur %.1fs  analise %.1fs (%.3fx)  %.0f KB -> %s' % (dur, el, el / dur, sz / 1024, o), flush=True)
