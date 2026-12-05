"""D1 (EXPERIMENT): utilidades comuns dos testes de bateria em nivel de stems. Faixas reais (mix + stem Drums), divisao
ajuste/teste FIXADA antes de qualquer medicao (2026-12-05), carregador estereo e alinhamento mix x stem.
Uso: importado por test_drums_*.py (rodar via blender -b --factory-startup --python <script> -- ...)."""
import os, json, glob
import numpy as np, aud

ROOT = 'F:/Projetos_2/Visualizer_2027'
ANA = ROOT + '/assets/audio/analysis'
SR = 44100
SWEET_DIR = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT'
# divisao fixada ANTES de medir: ajuste (3) / teste (3)
SPLIT = {'Sweet': 'ajuste', 'Candy_Shop': 'ajuste', 'Love_Missile': 'ajuste', 'Freaky_1': 'teste', 'Mambo': 'teste', 'Private_Idaho': 'teste'}
ORDER = ['Sweet', 'Candy_Shop', 'Love_Missile', 'Freaky_1', 'Mambo', 'Private_Idaho']

def track_paths(name):
    if name == 'Sweet':
        return SWEET_DIR + '/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', glob.glob(SWEET_DIR + '/Drums-*.mp3')[0]
    g = json.load(open(f'{ANA}/gt_{name}.json', encoding='utf-8'))
    d = ROOT + '/reference/Audio Reference/Stems/' + g['stems']
    return g['mix'], [f for f in glob.glob(d + '/*.mp3') if '-Drums-' in os.path.basename(f)][0]

def load(path, stereo=False):
    x = aud.Sound(path).resample(SR, False).data().astype(np.float32)
    if x.ndim == 1: x = x[:, None]
    if stereo: return x if x.shape[1] >= 2 else np.repeat(x, 2, 1)
    return x.mean(1)

def env(x, hop=441):
    n = len(x) // hop; e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    return np.maximum(np.diff(np.log(e), prepend=np.log(e[0])), 0)

def lag_ms(mix, stem, max_ms=300):
    """Defasagem (ms) do stem em relacao a mix pela correlacao dos fluxos de energia (10 ms) + refino em amostras do agudo."""
    a, b = env(mix), env(stem); n = min(len(a), len(b)); a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean(); m = max_ms // 10
    c = [np.dot(a[max(0, k):n + min(0, k)], b[max(0, -k):n - max(0, k)]) for k in range(-m, m + 1)]
    return (int(np.argmax(c)) - m) * 10.0, float(max(c) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
