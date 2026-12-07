# C4 — LUZ POR ZONAS: a foto vira um cenario 3D (profundidade do 09) e cada grupo de luz reage a um canal de audio.
# A cena nao se mexe: so a luz. Simbolo central (capa/logo/foto do usuario) DENTRO da imagem, iluminando em volta.
# As luzes vem do PLANO do c4_analise.py (fontes reais e superficies detectadas na foto); nada fixo na tela.
# Uso: blender -b --factory-startup --python c4_luz.py -- <pasta_saida> [foto=img] [plano=<json>] [mostra_simbolo=0] [chave=valor ...]
import os, sys, importlib.util, numpy as np, bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from c4_params import P, TEMA, ESTADOS, ICO, ROOT
sys.path.append(ROOT + '/lab/site')
from scipy import ndimage as ndi


def carrega(path):
    """-> HxWx3 float, linha 0 = CIMA, valores sRGB."""
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def salva(path, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new('s', w, h, alpha=True)
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(rgb[::-1], 0, 1)
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def ajusta(img, H, W, ordem=1):
    z = (H / img.shape[0], W / img.shape[1]) + (1,) * (img.ndim - 2)
    return ndi.zoom(img, z, order=ordem, mode='nearest', grid_mode=True)


def recorta(img, W, H):
    h, w = img.shape[:2]
    s = max(W / w, H / h)
    g = ajusta(img, max(H, int(round(h * s))), max(W, int(round(w * s))))
    y, x = (g.shape[0] - H) // 2, (g.shape[1] - W) // 2
    return np.clip(g[y:y + H, x:x + W], 0, 1)


def profundidade(rgb):
    cache = ROOT + '/lab/c4/depth_%s_%dx%d.npy' % (os.path.splitext(os.path.basename(P['foto']))[0], rgb.shape[1], rgb.shape[0])
    if os.path.exists(cache):
        return np.load(cache)
    sp = importlib.util.spec_from_file_location('ia09', os.path.join(HERE, '..', 'lab_c1_cenario_img', '09_profundidade_ia.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    d = m.ia_disparity(np.ascontiguousarray(rgb[::-1]))[::-1].copy()
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.save(cache, d)
    return d


class Cena:
    """Geometria em meia resolucao: posicao, normal, albedo e mascara de piso."""

    def __init__(self, rgb):
        self.H, self.W = P['altura'] // 2, P['largura'] // 2
        H, W = self.H, self.W
        self.memo = {}
        self.rgb, self.plano = rgb, None
        d = profundidade(rgb)
        d = ajusta(d, H, W)
        perto, longe = P['perto'], P['longe']
        self.z = 1.0 / (d * (1 / perto - 1 / longe) + 1 / longe)
        self.f = P['lente'] * W
        u, v = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
        self.cx, self.cy = W / 2, H / 2
        self.ray = np.stack([(u - self.cx) / self.f, (self.cy - v) / self.f, np.ones_like(u)], -1).astype(np.float32)
        self.pos = self.ray * self.z[..., None]
        zs = ndi.gaussian_filter(self.z, 2.0)
        ps = self.ray * zs[..., None]
        n = np.cross(np.gradient(ps, axis=1), np.gradient(ps, axis=0))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        n *= -np.sign((n * self.ray).sum(-1, keepdims=True) + 1e-9)   # voltada para a camera
        self.n = n.astype(np.float32)
        self.piso = np.clip((n[..., 1] - 0.65) / 0.25, 0, 1) * (self.pos[..., 1] < 0)
        self.piso = ndi.gaussian_filter(self.piso.astype(np.float32), 1.5)
        lin = ajusta(rgb, H, W) ** 2.2
        cinza = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        ilum = ndi.gaussian_filter(cinza, 45)
        self.albedo = np.clip(0.13 * (0.7 * cinza[..., None] + 0.3 * lin) / (0.07 + 0.5 * ilum[..., None]), 0, 0.5)
        self.cinza = cinza
        self.lampadas = np.clip((cinza - 0.35) / 0.4, 0, 1)
        rng = np.random.default_rng(7)
        r = ndi.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), (7, 22))
        r /= r.std()
        self.poca = np.clip(0.55 + 0.6 * r, 0.12, 1.0)

    def projeta(self, p):
        z = np.maximum(p[..., 2], 0.1)
        return self.cx + p[..., 0] * self.f / z, self.cy - p[..., 1] * self.f / z

    def na_parede(self, fx, fy, folga=0.35):
        """ponto sobre a superficie vista em (fx, fy), um pouco a frente dela."""
        x, y = int(fx * (self.W - 1)), int(fy * (self.H - 1))
        z = float(np.median(self.z[max(0, y - 6):y + 7, max(0, x - 6):x + 7]))
        return self.ponto(fx, fy, max(P["perto"] * 0.9, z - folga))

    def ponto(self, fx, fy, z):
        """ponto 3D que aparece na fracao (fx, fy) da tela, a distancia z."""
        return np.array([(fx * self.W - self.cx) / self.f * z, (self.cy - fy * self.H) / self.f * z, z], np.float32)

    def sombra(self, luz):
        """sombra em espaco de tela: marcha do ponto ate a luz e testa a profundidade."""
        n = P['sombra_passos']
        vis = np.ones(self.z.shape, np.float32)
        d = luz - self.pos
        for i in range(1, n):
            q = self.pos + d * (i / n)
            x, y = self.projeta(q)
            xi = np.clip(x.astype(np.int32), 0, self.W - 1)
            yi = np.clip(y.astype(np.int32), 0, self.H - 1)
            frente = q[..., 2] - self.z[yi, xi]
            vis *= 1.0 - 0.55 * ((frente > 0.25) & (frente < 1.8))
        return ndi.gaussian_filter(vis, 2.5)

    def luz(self, p, cor, forca, raio, sombrear=False, nevoa=1.0):
        """luz linear na forca: calcula uma vez por posicao (a cena nao se mexe) e depois so escala."""
        k = (tuple(np.round(p, 3)), raio, sombrear, nevoa)
        if k not in self.memo:
            self.memo[k] = self._luz_unit(p, raio, sombrear, nevoa)
        dif, esp = self.memo[k]
        cor = np.asarray(cor, np.float32) * forca
        return dif[..., None] * cor, esp[..., None] * cor

    def _luz_unit(self, p, raio, sombrear, nevoa):
        """-> (luz difusa na superficie, espalhamento na nevoa até a superficie)."""
        L = p - self.pos
        dist = np.linalg.norm(L, axis=-1)
        ndl = np.clip((self.n * L).sum(-1) / (dist + 1e-6) * 0.8 + 0.2, 0, 1)
        dif = ndl / (1.0 + (dist / raio) ** 2)
        if sombrear:
            dif = dif * self.sombra(p)
        # integral analitica de 1/r^2 ao longo do raio da camera (nevoa iluminada, cortada pela superficie)
        comp = np.linalg.norm(self.ray, axis=-1)
        dr = self.ray / comp[..., None]
        t0 = dr @ p
        h = np.sqrt(np.maximum(p @ p - t0 * t0, 0.04))
        ts = np.minimum(self.z, P["nevoa_alcance"]) * comp
        esp = (np.arctan((ts - t0) / h) + np.arctan(t0 / h)) / h * nevoa
        return dif.astype(np.float32), esp.astype(np.float32)

    def barra(self, a, b, largura_m):
        """segmento luminoso 3D com oclusao pela cena."""
        k = ('barra', tuple(np.round(a, 3)), tuple(np.round(b, 3)), largura_m)
        if k in self.memo:
            return self.memo[k]
        out = np.zeros(self.z.shape, np.float32)
        t = np.linspace(0, 1, 500)[:, None]
        pts = a + (b - a) * t
        x, y = self.projeta(pts)
        ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H) & (pts[:, 2] > 0.3)
        for xi, yi, z in zip(x[ok].astype(int), y[ok].astype(int), pts[ok, 2]):
            r = max(1, int(round(largura_m * self.f / z / 2)))
            y0, y1, x0, x1 = max(0, yi - r), min(self.H, yi + r), max(0, xi - r), min(self.W, xi + r)
            out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], (self.z[y0:y1, x0:x1] > z - 0.25).astype(np.float32))
        self.memo[k] = ndi.gaussian_filter(out, 0.6)
        return self.memo[k]


def vivida(pix):
    """cor dominante saturada da capa (media ponderada pela saturacao)."""
    peso = (pix.max(1) - pix.min(1)) ** 2 + 1e-4
    c = (pix * peso[:, None]).sum(0) / peso.sum()
    c = np.clip(c - 0.6 * c.min(), 1e-3, None)
    return (c / c.max()).astype(np.float32)


def fuga_auto(cena):
    """ponto de fuga estimado: onde o PISO termina (o ceu engana quem procura so o mais distante)."""
    H, W = cena.z.shape
    x0, x1 = int(W * 0.20), int(W * 0.80)
    yy, xx = np.nonzero(cena.piso[int(H * 0.30):, x0:x1] > 0.6)
    if len(yy) > 0.03 * H * W:
        yy, xx = yy + int(H * 0.30), xx + x0
        topo = np.percentile(yy, 3)
        faixa = yy < topo + 0.05 * H
        return float(xx[faixa].mean() / W), float(np.clip(topo / H, 0.38, 0.72))
    y0, y1 = int(H * 0.42), int(H * 0.70)
    rec = ndi.gaussian_filter(cena.z, 4)[y0:y1, x0:x1]
    peso = np.clip(rec - np.percentile(rec, 92), 0, None) + 1e-9
    gy, gx = np.mgrid[y0:y1, x0:x1]
    return float((gx * peso).sum() / peso.sum() / W), float((gy * peso).sum() / peso.sum() / H)


def simbolo(cena):
    """Placa hexagonal (nossa, provisoria) com janela para a capa/logo/foto. -> (cor emissiva, alfa, posicao 3D)."""
    s = P['simbolo']
    H, W = cena.H, cena.W
    cx, cy = s['centro'][0] * W, s['centro'][1] * H
    R = s['meia_largura'] * W
    u, v = np.meshgrid(np.arange(W) + 0.5 - cx, np.arange(H) + 0.5 - cy)

    def hexa(r):
        d = np.maximum(np.abs(u) * 0.866 + np.abs(v) * 0.5, np.abs(v)) - r * 0.866
        return np.clip(0.5 - d, 0, 1)

    corpo = hexa(R)
    aro = np.clip(hexa(R * 0.93) - hexa(R * 0.86), 0, 1)
    filete = np.clip(hexa(R * 0.70) - hexa(R * 0.675), 0, 1)
    metal = corpo[..., None] * np.array([0.015, 0.016, 0.019], np.float32)
    janela = hexa(R * 0.64)
    if P['capa']:
        capa = recorta(carrega(P['capa']), int(R * 1.5), int(R * 1.5)) ** 2.2
        face = np.zeros((H, W, 3), np.float32)
        y0, x0 = int(cy - capa.shape[0] / 2), int(cx - capa.shape[1] / 2)
        face[y0:y0 + capa.shape[0], x0:x0 + capa.shape[1]] = capa
    else:
        # marca provisoria: tres laminas anguladas
        face = np.zeros((H, W, 3), np.float32)
        for k, dy in enumerate((-0.24, 0.0, 0.24)):
            d = np.maximum(np.abs(v - dy * R + 0.32 * np.abs(u)) - R * 0.055, np.abs(u) - R * (0.40 - 0.07 * abs(k - 1)))
            face += np.clip(0.5 - d, 0, 1)[..., None] * np.array([0.9, 0.9, 0.9], np.float32)
    cor = metal * (1 - janela[..., None]) + face * janela[..., None]
    zc = float(np.median(cena.z[int(cy - R):int(cy + R), int(cx - R):int(cx + R)])) * s['z_rel']
    pos = cena.ponto(s['centro'][0], s['centro'][1], zc)
    vis = np.clip((cena.z - zc) / 0.4 + 1.0, 0, 1)          # o que esta mais perto que a placa passa na frente
    return dict(cor=cor, alfa=corpo * vis, aro=aro * vis, filete=filete * vis, face=janela * vis, pos=pos, z=zc,
                tinta=vivida(face[janela > 0.5]) if P['capa'] else np.array([1.0, 0.55, 0.25], np.float32))


def reflexo(cena, emissivo, passos=36):
    """reflexo em espaco de tela do piso molhado (normal para cima). O mapa de onde cada ponto busca e fixo."""
    if "reflexo" not in cena.memo:
        oy = np.zeros(cena.z.shape, np.int32)
        ox = np.zeros(cena.z.shape, np.int32)
        valido = np.zeros(cena.z.shape, bool)
        achou = cena.piso < 0.05
        d = cena.ray.copy()
        d[..., 1] *= -1
        t = np.zeros(cena.z.shape, np.float32) + 0.15
        for i in range(passos):
            t = t * 1.12 + 0.05
            q = cena.pos + d * t[..., None]
            x, y = cena.projeta(q)
            dentro = (x >= 0) & (x < cena.W) & (y >= 0) & (y < cena.H)
            xi = np.clip(x.astype(np.int32), 0, cena.W - 1)
            yi = np.clip(y.astype(np.int32), 0, cena.H - 1)
            dz = q[..., 2] - cena.z[yi, xi]
            bate = ~achou & dentro & (dz > 0) & (dz < 0.6 + 0.12 * t)
            oy[bate], ox[bate] = yi[bate], xi[bate]
            valido |= bate
            achou |= bate
        cena.memo["reflexo"] = (oy, ox, valido)
    oy, ox, valido = cena.memo["reflexo"]
    out = emissivo[oy, ox] * valido[..., None]
    out = ndi.gaussian_filter(out, (3.5, 0.7, 0))
    return out * (cena.piso * cena.poca)[..., None]


def neutro(c):
    """Khronos PBR Neutral (cores saturadas sem lavar)."""
    inicio, des = 0.8 - 0.04, 0.15
    x = c.min(-1, keepdims=True)
    off = np.where(x < 0.08, x - 6.25 * x * x, 0.04)
    c = c - off
    pico = c.max(-1, keepdims=True)
    dd = 1.0 - inicio
    novo = 1.0 - dd * dd / (np.maximum(pico, inicio) + dd - inicio)
    cc = c * (novo / np.maximum(pico, 1e-6))
    g = 1.0 - 1.0 / (des * (pico - novo) + 1.0)
    return np.where(pico < inicio, c, cc * (1 - g) + novo * g)


class Ico:
    """passes do c4_ico.py (EXR linear, alfa pre-multiplicado), recortados na regiao do simbolo."""

    def __init__(self, pasta, cena, sim):
        self.pasta, self.cache, self.corte = pasta, {}, None
        self.poses = len([f for f in os.listdir(pasta) if f.endswith("_fios.exr")])
        vis = np.clip((cena.z - sim["z"]) / 0.4 + 1.0, 0, 1)
        self.vis = np.clip(ajusta(vis, P["altura"], P["largura"]), 0, 1)[..., None]

    def pose(self, i):
        i %= self.poses
        if i not in self.cache:
            d = {}
            for nome in ("esq", "dir", "fios", "nucleo", "capa"):
                arq = os.path.join(self.pasta, "pose%03d_%s.exr" % (i, nome))
                if os.path.exists(arq):
                    im = bpy.data.images.load(arq)
                    w, h = im.size
                    a = np.empty(w * h * 4, np.float32)
                    im.pixels.foreach_get(a)
                    bpy.data.images.remove(im)
                    a = a.reshape(h, w, 4)[::-1]
                    if self.corte is None:
                        m = int(P['simbolo']['meia_largura'] * w * 1.45)
                        cx, cy = int(P['simbolo']['centro'][0] * w), int(P['simbolo']['centro'][1] * h)
                        self.corte = (slice(max(0, cy - m), min(h, cy + m)), slice(max(0, cx - m), min(w, cx + m)))
                    d[nome] = a[self.corte].astype(np.float16)
            self.cache[i] = d
        return self.cache[i]

    def compoe(self, i, cor_esq, cor_dir, cor_fios, cor_nucleo, f_capa):
        d = {k: v.astype(np.float32) for k, v in self.pose(i).items()}
        emis = d["fios"][..., :3] * cor_fios + d["nucleo"][..., :3] * cor_nucleo
        rgb = d["esq"][..., :3] * cor_esq + d["dir"][..., :3] * cor_dir + emis
        if "capa" in d:
            rgb = rgb + d["capa"][..., :3] * f_capa
        vis = self.vis[self.corte]
        saida = []
        for parte in (rgb * vis, d["fios"][..., 3:] * vis, emis * vis):
            cheio = np.zeros((P["altura"], P["largura"], parte.shape[-1]), np.float32)
            cheio[self.corte] = parte
            saida.append(cheio)
        return tuple(saida)


def prepara(cena, plano=None):
    """aplica o plano de luz (do arquivo P['plano'] ou calculado na hora) a cena: mascaras, piso e cores."""
    import c4_analise as A
    if plano is None and P['plano']:
        plano, masc = A.le(P['plano'])
        if plano['foto'] != os.path.basename(P['foto']) or plano['tamanho'] != [cena.W, cena.H]:
            raise SystemExit('C4: o plano e de outra foto ou tamanho: %s' % plano['foto'])
    else:
        fuga = P['fuga'].split(',') if isinstance(P['fuga'], str) else P['fuga']     # fuga=0.5,0.6 = manual
        plano, masc = A.analisa(cena, cena.rgb, fuga)
    mapa, ids = masc['superficies'], masc['fontes']
    suave = lambda m: ndi.gaussian_filter(m.astype(np.float32), 1.5)
    cena.ceu = suave(mapa == plano['legenda_mascara']['ceu'])
    cena.piso = cena.piso * suave(ndi.binary_dilation(mapa == plano['legenda_mascara']['piso'], iterations=3))
    cena.fontes = {f['id']: suave(ids == f['id'] + 1) for f in plano['fontes'] if f['usar']}
    yy, xx = np.mgrid[0:cena.H, 0:cena.W]
    for f in plano['fontes']:
        if f['usar'] and f['tipo'] == 'sol':             # sol = halo redondo e macio (o recorte da nuvem fica duro)
            r = max(14.0, float(np.sqrt(f['area'] * cena.W * cena.H / np.pi)))
            d2 = (xx - f['fx'] * cena.W) ** 2 + (yy - f['fy'] * cena.H) ** 2
            cena.fontes[f['id']] = (0.75 * np.exp(-d2 / (r * 0.6) ** 2) + 0.25 * np.exp(-d2 / (r * 2.2) ** 2)).astype(np.float32)
    cena.memo.pop('reflexo', None)
    cena.plano = plano
    return plano


def renderiza(cena, sim, foto_lin, e, ico=None, pose=0):
    H, W = cena.H, cena.W
    if cena.plano is None:
        prepara(cena)
    pl = cena.plano
    cn = pl['canais']
    br, dz, fr = (np.array(pl['paleta'][k], np.float32) for k in ('branco', 'destaque', 'frio'))
    luz = np.zeros((H, W, 3), np.float32)
    nev = np.zeros((H, W, 3), np.float32)
    emi = np.zeros((H, W, 3), np.float32)

    def soma(res):
        nonlocal luz, nev
        luz += res[0]
        nev += res[1]

    def acende(itens, cor_canal, v, forca_total, raio, mistura, brilho_fonte, nevoa):
        """cada item e uma fonte real (a propria mancha da foto brilha) ou um ponto numa superficie detectada."""
        nonlocal emi
        if v <= 0.01 or not itens:
            return
        forca = min(6.5, forca_total / len(itens))
        for i, it in enumerate(itens):
            cor = cor_canal
            if it['origem'] == 'fonte':
                propria = np.array(it['cor'], np.float32)
                cor = propria * (1 - mistura) + cor_canal * mistura
                m = cena.fontes[it['id']]
                grande = 1.0 / (1.0 + 12.0 * float(m.mean()) / 0.1)      # janela grande nao pode estourar a tela
                emi += (m * (0.35 + cena.cinza) * v * brilho_fonte * grande)[..., None] * cor
            soma(cena.luz(cena.ponto(it['fx'], it['fy'], it['z']), cor, forca * v, raio, sombrear=i < 3, nevoa=nevoa))

    zc = float(np.percentile(cena.z, 50))
    # as fontes reais ficam acesas de leve fora dos golpes (a foto continua reconhecivel)
    for f in pl['fontes']:
        if f['usar']:
            emi += (cena.fontes[f['id']] * cena.cinza * 0.22 * e['base'])[..., None] * np.array(f['cor'], np.float32)
    # KICK: fontes principais (ou paredes/piso detectados)
    acende(cn['kick'], br, e['kick'], 19.0, 1.7, 0.35, 2.2, 0.10)
    # CAIXA: cor de destaque nas outras fontes
    acende(cn['caixa'], dz, e['caixa'], 18.0, 2.2, 0.75, 1.8, 0.8)
    # HAT: fontes pequenas piscam; sem elas, filetes nas paredes detectadas
    acende(cn['hat']['fontes'], br, e['hat'], 3.0, 0.7, 0.25, 3.0, 0.2)
    if e['hat'] > 0.01:
        for i, it in enumerate(cn['hat']['filetes']):
            a = cena.ponto(it['fx'], it['fy'], it['z'])
            meia = np.array([0, 0.04 * it['z'], 0], np.float32)
            emi += (cena.barra(a + meia, a - meia, 0.040) * e['hat'] * 2.6)[..., None] * br
            if i % 4 < 2:
                soma(cena.luz(a, br, 0.4 * e['hat'], 0.6, nevoa=0.25))
    # BAIXO: nevoa respirando no ponto mais distante que nao e ceu
    nb = cn['baixo']
    longe = np.clip((cena.z - zc) / (zc * 1.5), 0, 1) * (1 - cena.ceu)
    nev_fundo = ndi.gaussian_filter(longe, 14)[..., None] * fr * (0.55 * e['baixo'] * nb['forca'])
    soma(cena.luz(cena.ponto(nb['fx'], nb['fy'], nb['z']), fr, 8.0 * e['baixo'] * nb['forca'], 3.5, nevoa=2.0 * nb['forca']))
    # DROP: linhas so onde o plano achou paredes
    if e['drop'] > 0.01:
        z0 = P['perto'] * 1.7
        for sg in cn['drop']['segmentos']:
            a, b = cena.ponto(*sg['a'], z0), cena.ponto(*sg['b'], zc)
            emi += (cena.barra(a, b, 0.012) * e['drop'] * 2.2)[..., None] * dz
    # SIMBOLO: pulsa com o kick e ilumina o cenario
    forca = e['base'] * (0.35 + 0.65 * max(e['kick'], 0.8 * e['drop']))
    tinta = np.clip(sim['tinta'] * (1 - e['caixa']) + dz * e['caixa'], 0, 1)
    luz_simbolo = tinta if not ico else np.array(TEMA['ico'], np.float32) * (1 - e['caixa']) + dz * e['caixa']
    mostra = bool(int(P['mostra_simbolo']))
    if mostra:
        soma(cena.luz(sim['pos'] + np.array([0, 0, -0.35], np.float32), luz_simbolo, 3.2 * forca, 1.3, sombrear=True, nevoa=0.9))
    aberto = (1 - cena.ceu)[..., None]                    # nao se inventa luz no ceu
    luz, nev = luz * aberto, nev * (0.1 + 0.9 * aberto)

    base = cena.cinza[..., None] * np.array([0.92, 0.95, 1.0], np.float32) * P['base'] * e['base']
    cor = base + cena.albedo * luz + nev * P['nevoa'] + nev_fundo * P['nevoa'] * 6 + emi
    a = sim['alfa'][..., None] * (0.0 if (ico or not mostra) else 1.0)
    camada = None
    if not mostra:
        ico = None
    if ico:
        base_ico = np.array(TEMA['ico'], np.float32) * (1 - e['caixa']) + dz * e['caixa']
        fios = base_ico * (0.5 + ICO['fios'] * max(e['kick'], 0.7 * e['drop'])) * e['base']
        nuc = base_ico * (0.35 + ICO['nucleo'] * max(e['baixo'], 0.8 * e['drop'])) * e['base']
        amb = 0.10 + 0.9 * e['kick']
        c_esq = br * amb + dz * 1.4 * e['caixa']
        c_dir = br * amb * 0.7 + fr * 1.2 * e['baixo'] + dz * 0.8 * e['caixa']
        camada = ico.compoe(pose, c_esq, c_dir, fios, nuc, 0.45 + 0.75 * forca)
        meia = lambda x: np.clip(ajusta(x, H, W), 0, None)
    placa = sim['cor'] * forca * 1.1 + cena.albedo.mean() * 0.04 * luz
    placa = placa + sim['aro'][..., None] * tinta * 2.4 * forca + sim['filete'][..., None] * br * 1.2 * forca
    cor = cor * (1 - a) + placa * a
    if ico:
        brilho = emi + meia(camada[2]) * 0.8
    else:
        brilho = emi + (sim['aro'][..., None] * tinta * 1.3 * forca * mostra)
    molhado = P['molhado'] * cn['molhado']['forca'] / 0.85
    if molhado > 0.01:
        ref = reflexo(cena, np.clip(brilho + cor * a * 0.25 + cena.albedo * luz * 0.7, 0, 6))
        cor = cor * (1 - 0.35 * molhado * (cena.piso * cena.poca)[..., None]) + ref * molhado
    halo = ndi.gaussian_filter(np.maximum(cor - 0.7, 0), (6, 6, 0)) * 0.7 + ndi.gaussian_filter(brilho, (10, 10, 0)) * 0.22
    cor = cor + halo

    # sobe para a resolucao final e devolve o detalhe da foto
    alta = np.clip(ajusta(cor, P['altura'], P['largura']), 0, None)
    if 'det' not in cena.memo:
        cin = foto_lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        cena.memo['det'] = np.clip((cin + 0.06) / (ndi.gaussian_filter(cin, 2.0) + 0.06), 0.8, 1.25).astype(np.float32)
    det = cena.memo['det']
    if ico:
        alta = alta * det[..., None]
        rgb_i, a_i, _ = camada
        alta = alta * (1 - a_i) + rgb_i
    else:
        am = np.clip(1.0 - ajusta(sim['alfa'], P['altura'], P['largura']) * mostra, 0, 1)
        alta = alta * (1 + (det - 1) * am)[..., None]
    return np.clip(neutro(alta * P['exposicao']), 0, 1) ** (1 / 2.2)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = args[0]
    for kv in args[1:]:
        k, v = kv.split('=', 1)
        P[k] = type(P[k])(v) if P.get(k) is not None else v
    os.makedirs(saida, exist_ok=True)
    rgb = recorta(carrega(P['foto']), P['largura'], P['altura'])
    cena = Cena(rgb)
    pl = prepara(cena)
    print('C4 plano: %s %.2f | fontes %d | linhas %s | molhado %.2f' % (pl['tipo_cena']['tipo'], pl['tipo_cena']['confianca'],
          len(cena.fontes), pl['canais']['drop']['linhas'], pl['canais']['molhado']['forca']))
    sim = simbolo(cena)
    foto_lin = rgb ** 2.2
    ico = None
    if P['ico']:
        ico = Ico(P['ico'], cena, sim)
    minis = []
    for nome, e in ESTADOS:
        im = renderiza(cena, sim, foto_lin, e, ico)
        salva(os.path.join(saida, nome + '.png'), im)
        minis.append(ajusta(im, 640, 360))
        print('C4', nome, 'media %.3f' % im.mean(), flush=True)
    sep = 8
    folha = np.zeros((2 * 640 + sep, 3 * 360 + 2 * sep, 3), np.float32) + 0.25
    for i, m in enumerate(minis):
        y, x = (i // 3) * (640 + sep), (i % 3) * (360 + sep)
        folha[y:y + 640, x:x + 360] = np.clip(m, 0, 1)
    salva(os.path.join(saida, 'folha.png'), folha)
    print('C4 pronto', saida)


if __name__ == '__main__':
    main()
