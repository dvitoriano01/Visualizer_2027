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
X = dict(modo='razao', pesos=ROOT + '/lab/models/depth_anything_v2_vits.pth', entrada=518, mult=14, pct_lo=1, pct_hi=99, threads=8,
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
    hi = np.percentile(d, X['pct_hi'])
    if X['modo'] == 'percentil':   # iter06: o mais longe da foto vira o LONGE -> interiores ficam "longe demais"
        lo = np.percentile(d, X['pct_lo']); return np.clip((d - lo) / (hi - lo + 1e-9), 0, 1).astype(np.float32)
    # 'razao' (iter07+): trata a saida como profundidade inversa PURA (deslocamento ~0): z = PERTO * hi/d. Uma parede ao fundo
    # com 1/3 da disparidade do chao fica a ~3x PERTO; so o que a rede da ~0 (ceu, horizonte) chega ao LONGE.
    return np.clip(d / (hi + 1e-9), 0, 1).astype(np.float32)


def fundo(d, janela=21, suave=4.0):
    """Disparidade da CAMADA DE FUNDO: em cada ponto, o lado mais LONGE da vizinhanca (minimo da disparidade) e suavizado.
    Atras de cada salto de profundidade o fundo continua: quando a camada da frente e cortada na borda, aparece o fundo, nao o vazio."""
    from scipy import ndimage as ndi
    return np.clip(ndi.gaussian_filter(ndi.minimum_filter(d, janela), suave), 0, 1).astype(np.float32)


def z_de(d, perto, longe):
    """Mesma conta do Foto3D: disparidade [0,1] -> distancia."""
    return 1.0 / (d * (1.0 / perto - 1.0 / longe) + 1.0 / longe)


def calibra_perto(d, alvo, perto_min, longe):
    """PERTO por foto: escolhe a distancia do ponto mais proximo para que a MEDIANA do centro da foto fique a 'alvo' metros.
    Assim a camera anda o mesmo tanto 'dentro' de qualquer foto (sala, caverna ou paisagem), em vez de o chao colado na
    lente ditar a escala (iter07a: na sala da porta a parede ficava a ~30 m e quase nao havia paralaxe)."""
    hh, wd = d.shape; cen = float(np.median(d[int(hh * 0.3):int(hh * 0.7), int(wd * 0.3):int(wd * 0.7)]))
    return float(np.clip(alvo * max(cen, 1e-3), perto_min, longe * 0.5))   # z ~ perto/d -> mediana do centro = alvo


def fundo_cor(rgb, d, df, margem=0.04):
    """Cor da CAMADA DE FUNDO: na faixa em que a foto mostra um objeto da frente (d bem acima do fundo local), a cor e
    reconstruida a partir do fundo em volta (inpainting do 05) -> quando a camera anda, atras do objeto aparece o fundo."""
    import importlib.util
    sp = importlib.util.spec_from_file_location('ext05', os.path.join(HERE, '05_extrusor.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m.inpaint(rgb, (d - df) < margem)


def afina(d, limiar=0.04, raio=8.0, dens_a=0.12, dens_b=0.35, borra=6.0):
    """ESTRUTURAS FINAS (galhos, fios, folhagem, letreiros miudos): onde os saltos de profundidade sao DENSOS, a profundidade
    vira uma camada suave (media local). Galho fino nao tem como ganhar volume real; como camada unica ele se move junto,
    sem 'confete' de buracos. Saltos isolados (parede x corredor) continuam nitidos para o corte suave."""
    from scipy import ndimage as ndi
    g = np.hypot(ndi.sobel(d, 0), ndi.sobel(d, 1)) / 8.0
    dens = ndi.gaussian_filter((g > limiar).astype(np.float32), raio)
    w = np.clip((dens - dens_a) / (dens_b - dens_a), 0, 1); w = w * w * (3 - 2 * w)
    return (d * (1 - w) + ndi.gaussian_filter(d, borra) * w).astype(np.float32), w


def mascara_borda(d, perto, longe, janela=7, a=1.12, b=1.4):
    """Mascara de CORTE SUAVE no espaco da imagem: razao z_longe/z_perto numa janela (a IA faz a borda em rampa de varios
    pixels, entao a razao entre vizinhos da malha nunca passa do limiar). 0 = mantem, 1 = transparente (aparece o fundo)."""
    from scipy import ndimage as ndi
    r = z_de(ndi.minimum_filter(d, janela), perto, longe) / z_de(ndi.maximum_filter(d, janela), perto, longe)
    w = np.clip((r - a) / (b - a), 0, 1); return (w * w * (3 - 2 * w)).astype(np.float32)
