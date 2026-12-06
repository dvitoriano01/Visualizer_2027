# C3 / 09 — PROFUNDIDADE POR IA LOCAL: Depth Anything V2 SMALL (Apache-2.0). P&D, autorizado pelo usuario com dupla
# confirmacao (2026-12-06 ~01:45Z, "Confirmo"). Roda 100% local, na CPU (PyTorch 2.15+cpu do lab/site); nenhuma imagem sai.
# Codigo: lab/models/Depth-Anything-V2 (git clone oficial, sem alteracao). Pesos: lab/models/depth_anything_v2_vits.pth
#   sha256 715fade13be8f229f8a70cc02066f656f2423a59effd0579197bbf57860e1378 (confere com o publicado no Hugging Face).
# O repositorio importa cv2 e torchvision so para o pre-processamento dele: aqui o pre-processamento e proprio (torch puro)
# e esses dois modulos entram como STUBS vazios (nada instalado a mais).
# Saida: disparidade relativa [0,1] (1 = perto), linha 0 = BAIXO (convencao do C1), na resolucao de trabalho.
import os, sys, types, importlib.util, numpy as np
ROOT = 'F:/Projetos_2/Visualizer_2027'
sys.path.append(ROOT + '/lab/site'); sys.path.append(ROOT + '/lab/models/Depth-Anything-V2')
HERE = os.path.dirname(os.path.abspath(__file__))
X = dict(pesos=ROOT + '/lab/models/depth_anything_v2_vits.pth', entrada=518, mult=14, pct_lo=1, pct_hi=99, threads=8,
         media=(0.485, 0.456, 0.406), desvio=(0.229, 0.224, 0.225), cfg=dict(encoder='vits', features=64, out_channels=[48, 96, 192, 384]))
_MODELO = None


def _stubs():
    if 'cv2' not in sys.modules:   # so as constantes usadas como valor padrao na definicao das classes do repositorio
        cv = types.ModuleType('cv2'); cv.INTER_AREA, cv.INTER_CUBIC, cv.INTER_NEAREST, cv.COLOR_BGR2RGB = 3, 2, 0, 4; sys.modules['cv2'] = cv
    if 'torchvision' not in sys.modules:
        tv = types.ModuleType('torchvision'); tr = types.ModuleType('torchvision.transforms')
        class Compose:   # noqa: E306
            def __init__(self, t): self.t = t
            def __call__(self, x):
                for f in self.t: x = f(x)
                return x
        tr.Compose = Compose; tv.transforms = tr; sys.modules['torchvision'] = tv; sys.modules['torchvision.transforms'] = tr


def modelo():
    global _MODELO
    if _MODELO is None:
        _stubs(); import torch
        from depth_anything_v2.dpt import DepthAnythingV2
        torch.set_num_threads(X['threads']); m = DepthAnythingV2(**X['cfg'])
        m.load_state_dict(torch.load(X['pesos'], map_location='cpu', weights_only=True)); m.eval(); _MODELO = m
    return _MODELO


def ia_disparity(rgb):
    """rgb HxWx3 [0,1], linha 0 = BAIXO -> disparidade HxW [0,1], 1 = perto."""
    import torch, torch.nn.functional as F
    H, W = rgb.shape[:2]; img = np.ascontiguousarray(rgb[::-1])   # a rede quer linha 0 = CIMA
    s = X['entrada'] / min(H, W); h = max(X['mult'], int(round(H * s / X['mult'])) * X['mult']); w = max(X['mult'], int(round(W * s / X['mult'])) * X['mult'])
    t = torch.from_numpy(img).permute(2, 0, 1)[None].float(); t = F.interpolate(t, (h, w), mode='bicubic', align_corners=False).clamp(0, 1)
    t = (t - torch.tensor(X['media'])[None, :, None, None]) / torch.tensor(X['desvio'])[None, :, None, None]
    with torch.no_grad(): d = modelo()(t)                          # (1, h, w): profundidade INVERSA relativa (maior = perto)
    d = F.interpolate(d[:, None], (H, W), mode='bilinear', align_corners=False)[0, 0].numpy()[::-1]
    lo, hi = np.percentile(d, X['pct_lo']), np.percentile(d, X['pct_hi'])
    return np.clip((d - lo) / (hi - lo + 1e-9), 0, 1).astype(np.float32)
