# C4/C5 — RECONHECIMENTO DA FOTO: qualquer imagem -> PLANO DE LUZ (JSON + mascaras) usado pelo c4_luz.py (EXPERIMENT).
# So o que ja temos: profundidade do 09 (Depth Anything V2 Small), normais, cor e brilho (numpy/scipy). Nao sabe o que e
# cada objeto: "cor_acesa" (letreiro ou superficie colorida iluminada), "janela_ou_porta", "lampada" e "sol" sao palpites.
# Uso: blender -b --factory-startup --python c4_analise.py -- <foto> [foto ...] [folha=<png>] [diag=<pasta>]
# Saida por foto: lab/c5/<foto>_plano.json, <foto>_mascaras.npz (superficies + fontes) e <foto>_diag.png.
import os, sys, json, colorsys, importlib.util, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c4_luz as C
from c4_params import P, TEMA, ROOT
from scipy import ndimage as ndi

A = dict(
    saida=ROOT + '/lab/c5',
    ceu_disp=0.008,         # disparidade relativa abaixo disto = "infinito" (ceu ~0,000; teto escuro 0,015-0,1)
    ny_piso=0.55, ny_teto=0.50, nx_parede=0.50,
    min_area=dict(piso=0.05, parede_esq=0.03, parede_dir=0.03, teto=0.03, ceu=0.02, fundo=0.01),
    fonte_min_px=22, fonte_max_area=0.08, fonte_contraste=0.20, fonte_razao=2.0, max_fontes=16,   # razao: emissor x vizinhanca (linear)
)
SUPS = ('outros', 'piso', 'parede_esq', 'parede_dir', 'teto', 'ceu', 'fundo')      # indice = valor na mascara
CORES_SUP = dict(outros=(0.35, 0.35, 0.35), piso=(0.1, 0.8, 0.2), parede_esq=(0.9, 0.15, 0.15), parede_dir=(0.15, 0.35, 1.0),
                 teto=(0.95, 0.85, 0.1), ceu=(0.1, 0.85, 0.9), fundo=(0.85, 0.15, 0.85))


def _mod(nome, arq):
    sp = importlib.util.spec_from_file_location(nome, os.path.join(HERE, '..', 'lab_c1_cenario_img', arq))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _r(v, n=3):
    return [round(float(x), n) for x in v]


def _grandes(mask, minimo):
    """tira pedacos menores que 'minimo' (fracao da imagem)."""
    lab, n = ndi.label(mask)
    if not n:
        return mask
    area = np.bincount(lab.ravel()) / mask.size
    area[0] = 0
    return area[lab] >= minimo


def superficies(cena, d):
    H, W = cena.z.shape
    zs = ndi.gaussian_filter(ndi.median_filter(cena.z, 7), 4.0)
    ps = cena.ray * zs[..., None]
    n = np.cross(np.gradient(ps, axis=1), np.gradient(ps, axis=0))
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    n *= -np.sign((n * cena.ray).sum(-1, keepdims=True) + 1e-9)
    nx, ny = n[..., 0], n[..., 1]
    fx = (np.arange(W)[None, :] + 0.5) / W
    fy = (np.arange(H)[:, None] + 0.5) / H
    # ceu: "infinito" para a rede E ligado a parte de cima da imagem
    lab, k = ndi.label(ndi.binary_opening(d < A['ceu_disp'], iterations=2))
    topo = [t for t in np.unique(lab[:int(H * 0.45)]) if t]
    ceu = np.isin(lab, topo) if topo else np.zeros((H, W), bool)
    ceu = _grandes(ceu, 0.008)
    piso = (ny > A['ny_piso']) & (fy > 0.42) & ~ceu
    piso = _grandes(ndi.binary_opening(piso, iterations=2), 0.015)
    teto = (ny < -A['ny_teto']) & (fy < 0.55) & ~ceu
    teto = _grandes(ndi.binary_opening(teto, iterations=3), 0.015)
    livre = ~(ceu | piso | teto)
    esq = _grandes(ndi.binary_opening((nx > A['nx_parede']) & (fx < 0.55) & livre, iterations=3), 0.012)
    dire = _grandes(ndi.binary_opening((nx < -A['nx_parede']) & (fx > 0.45) & livre, iterations=3), 0.012)
    livre &= ~(esq | dire)
    nao_ceu = cena.z[~ceu] if (~ceu).any() else cena.z.ravel()
    fundo = livre & (cena.z >= np.percentile(nao_ceu, 82)) & (np.abs(fx - 0.5) < 0.38) & (fy > 0.15) & (fy < 0.85)
    fundo = _grandes(ndi.binary_opening(fundo, iterations=2), 0.006)
    mapa = np.zeros((H, W), np.uint8)
    for nome, m in (('fundo', fundo), ('parede_esq', esq), ('parede_dir', dire), ('teto', teto), ('piso', piso), ('ceu', ceu)):
        mapa[m] = SUPS.index(nome)
    info = {}
    for i, nome in enumerate(SUPS[1:], 1):
        m = mapa == i
        area = float(m.mean())
        info[nome] = dict(area=round(area, 4), presente=bool(area >= A['min_area'][nome]))
        if m.any():
            yy, xx = np.nonzero(m)
            info[nome].update(centro=_r((np.median(xx) / W, np.median(yy) / H)), z=round(float(np.median(cena.z[m])), 2))
    return mapa, info


def ponto_de_fuga(cena, rgb, info, manual=None):
    if manual:
        return dict(x=float(manual[0]), y=float(manual[1]), confianca=1.0, metodo='manual')
    H, W = cena.z.shape
    ex = _mod('ex05', '05_extrusor.py')
    lum = C.ajusta(rgb, H // 2, W // 2) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    (lx, ly), nota = ex.vanishing_point(lum)
    linhas = (lx / (W // 2), ly / (H // 2))
    prof = C.fuga_auto(cena)
    dist = float(np.hypot(linhas[0] - prof[0], (linhas[1] - prof[1]) * H / W))
    paredes = info['parede_esq']['presente'] + info['parede_dir']['presente']
    if dist < 0.18:
        x, y, metodo, conf = (linhas[0] + prof[0]) / 2, (linhas[1] + prof[1]) / 2, 'linhas+profundidade', 0.85 - dist
    else:
        x, y, metodo = prof[0], prof[1], 'profundidade (linhas discordam)'
        conf = 0.45 if info['piso']['presente'] else 0.2
    conf *= 0.6 + 0.2 * paredes
    return dict(x=round(float(x), 3), y=round(float(y), 3), confianca=round(float(np.clip(conf, 0, 1)), 2), metodo=metodo,
                linhas=_r(linhas), profundidade=_r(prof), nota_linhas=round(float(nota), 3))


def fontes(cena, rgb, mapa, info):
    """componentes claros e contrastados -> palpite de fonte de luz. -> (lista, mapa de ids, foto diurna?)."""
    H, W = cena.z.shape
    img = np.clip(C.ajusta(rgb, H, W), 0, 1)
    v = img.max(-1)
    sat = (v - img.min(-1)) / (v + 1e-6)
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ceu = mapa == SUPS.index('ceu')
    med = float(np.median(lum))
    lum_ceu = float(np.median(lum[ceu])) if ceu.any() else 0.0
    exterior_dia = lum_ceu > 0.38 and info['ceu']['area'] > 0.05
    exterior_dia = exterior_dia or (med > 0.40 and info['teto']['area'] < 0.08)
    diurna = med > 0.40 or exterior_dia
    ref_ceu = np.median(img[ceu], 0) if (ceu.any() and lum_ceu > 0.38) else None
    achados = []

    def junta(m, so_sol=False, nucleo=False):
        lab, k = ndi.label(m)
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            if sl is None:
                continue
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            r = int(np.clip(0.5 * np.sqrt(h * w), 4, 30))
            y0, x0 = max(0, sl[0].start - r), max(0, sl[1].start - r)
            jan = (slice(y0, min(H, sl[0].stop + r)), slice(x0, min(W, sl[1].stop + r)))
            comp = lab[jan] == i
            px = int(comp.sum())
            if px < A['fonte_min_px'] or px / (H * W) > (0.04 if so_sol else A['fonte_max_area']):
                continue
            anel = ndi.binary_dilation(comp, iterations=r) & ~comp
            if not anel.any():
                continue
            contraste = float(lum[jan][comp].mean() - np.median(lum[jan][anel]))
            cmed = img[jan][comp].mean(0)
            s = float((cmed.max() - cmed.min()) / (cmed.max() + 1e-6))
            if so_sol:
                if float(lum[jan][comp].mean()) - lum_ceu < 0.2:     # muito acima do proprio ceu
                    continue
            else:                                       # fonte = MUITO mais clara que quase toda a vizinhanca (rocha ou parede iluminada nao e)
                razao = float((lum[jan][comp] ** 2.2).mean() / (np.percentile(lum[jan][anel] ** 2.2, 75) + 0.01))
                neon = s > 0.60 and float(v[jan][comp].mean()) > 0.80 and float(v[jan][comp].mean() - np.percentile(v[jan][anel], 75)) > 0.22
                lim = (0.15, 1.2) if nucleo else (A['fonte_contraste'], A['fonte_razao'])   # nucleo: lampada com o proprio halo em volta
                if not ((contraste >= lim[0] and razao >= lim[1]) or neon):
                    continue
                if px / (H * W) > 0.006 and px / float(h * w) < 0.30:   # forma grande e retorcida = borda de rocha/folhagem
                    continue
                if nucleo:                              # lampada e compacta; risco claro ou letra de letreiro nao e
                    letra = np.median(v[jan][anel]) > 0.70 and np.median(sat[jan][anel]) > 0.72
                    if letra or px / float(h * w) < 0.30 or contraste < 0.17:
                        continue
            yy, xx = np.nonzero(comp)
            cheio = px / float(h * w)
            along = max(h, w) / float(max(1, min(h, w)))
            pico = float(np.percentile(lum[jan][comp], 95))
            sups = np.bincount(mapa[jan][anel], minlength=len(SUPS)) / anel.sum()
            sup = SUPS[int(sups.argmax())]
            no_piso = sups[SUPS.index('piso')] > 0.5
            area = px / (H * W)
            conf = float(np.clip(contraste * 1.6 + (pico - 0.6), 0.05, 0.95))
            if so_sol:
                tipo, usar = 'sol', True
            elif nucleo:
                tipo, usar, conf = 'lampada', True, max(conf, 0.7)
            elif no_piso and not (area < 0.003 and pico > 0.85 and contraste > 0.35 and along < 2.2):
                tipo, usar, conf = 'reflexo', False, conf * 0.5
            elif no_piso:
                tipo, usar = 'lampada', True
            elif area < 0.004 and pico > 0.88:
                tipo, usar = 'lampada', True
            elif s > 0.45 and cmed.max() > 0.55:
                tipo, usar = 'cor_acesa', True
            elif cheio > 0.55 and area > 0.0025 and along < 4.5 and pico > 0.6:
                tipo, usar = 'janela_ou_porta', True
            elif area < 0.004 and pico > 0.8:
                tipo, usar = 'lampada', True
            else:
                tipo, usar, conf = 'area_clara', contraste > 0.35 and not diurna, conf * 0.5
            if exterior_dia and tipo != 'sol':          # de dia, ao ar livre, quase nada "esta aceso"
                usar, conf = False, conf * 0.3
            elif tipo != 'sol' and ref_ceu is not None and y0 + yy.mean() < 0.6 * H and np.abs(cmed - ref_ceu).sum() < 0.30:
                tipo, usar, conf = 'ceu_entre_obstaculos', False, conf * 0.3
            cor = cmed / (cmed.max() + 1e-6)
            if s > 0.12:
                peso = (img[jan][comp].max(1) - img[jan][comp].min(1)) ** 2 + 1e-4
                cor = (img[jan][comp] * peso[:, None]).sum(0) / peso.sum()
                cor = cor / (cor.max() + 1e-6)
            cy, cx = y0 + yy.mean(), x0 + xx.mean()
            if nucleo:                                   # a lampada fica no ponto mais brilhante, nao no meio do reflexo
                pk = np.argmax(np.where(comp, ndi.gaussian_filter(lum[jan], 5), 0))
                cy, cx = y0 + pk // comp.shape[1], x0 + pk % comp.shape[1]
            zz = float(np.median(cena.z[jan][comp]))
            full = np.zeros((H, W), bool)
            full[jan] = comp
            achados.append(dict(
                tipo=tipo, usar=bool(usar), confianca=round(conf, 2), fx=round(cx / W, 3), fy=round(cy / H, 3),
                z=round(zz, 2), largura=round(w / W, 3), altura=round(h / H, 3), area=round(area, 5), cor=_r(cor),
                lado='esquerda' if cx < 0.4 * W else ('direita' if cx > 0.6 * W else 'centro'), superficie=sup,
                forca=round(float(max(contraste, 0.05) * (0.4 + pico) * (1 + s) * np.sqrt(area) * 100), 3), _m=full))

    if lum_ceu > 0.30:                                   # sol: ponto muito mais claro que o proprio ceu
        zona = ndi.binary_dilation(ceu, iterations=6)
        sol = zona & (lum > max(0.78, float(np.percentile(lum[ceu], 97)))) & (v > 0.90)
        junta(ndi.binary_closing(sol, iterations=3), so_sol=True)
        achados = sorted(achados, key=lambda f: -f['forca'])[:1]
        fora = ~zona
    else:
        fora = np.ones((H, W), bool)
    acima = lum - ndi.gaussian_filter(lum, 25)
    cand = (((v > 0.80) & (lum > 0.50) & (acima > 0.10)) | ((v > 0.68) & (sat > 0.60) & (v - ndi.gaussian_filter(v, 25) > 0.12))) & fora
    # nucleos: pontos quase brancos e pequenos (lampada acesa), mesmo no chao ou dentro do proprio halo
    nuc = (lum > 0.88) & (v > 0.96) & (lum - ndi.gaussian_filter(lum, 14) > 0.16) & fora
    lab_n, _ = ndi.label(nuc)
    nuc &= (np.bincount(lab_n.ravel()) < 0.003 * H * W)[lab_n]
    junta(ndi.binary_closing(cand, iterations=4) & fora)
    ja = np.zeros((H, W), bool)                          # nucleo dentro de fonte ja aceita (janela, letreiro) nao a fragmenta
    for f in achados:
        if f['usar']:
            ja |= ndi.binary_dilation(f['_m'], iterations=3)
    antes = len(achados)
    junta(ndi.binary_closing(nuc, iterations=3) & ~ja, nucleo=True)
    for f in achados[antes:]:
        f['forca'] = round(f['forca'] * 3.0, 3)          # lampada visivel manda mais que superficie clara
    achados.sort(key=lambda f: (not f['usar'], -f['forca']))
    achados = achados[:A['max_fontes']]
    ids = np.zeros((H, W), np.uint8)
    for i, f in enumerate(achados):
        f['id'] = i
        ids[f.pop('_m')] = i + 1
    return achados, ids, diurna


def paleta(cena, rgb, achados, ids):
    H, W = cena.z.shape
    img = np.clip(C.ajusta(rgb, H, W), 0, 1)[::3, ::3].reshape(-1, 3)
    peso_fonte = 1.0 + 6.0 * (ids[::3, ::3].ravel() > 0)
    mx, mn = img.max(1), img.min(1)
    dlt = mx - mn + 1e-9
    r, g, b = img.T
    h = np.where(mx == r, (g - b) / dlt % 6, np.where(mx == g, (b - r) / dlt + 2, (r - g) / dlt + 4)) * 60.0
    peso = ((mx - mn) / (mx + 1e-6)) * mx ** 2 * peso_fonte
    hist = np.bincount((h / 10).astype(int) % 36, weights=peso, minlength=36)
    hist = ndi.gaussian_filter1d(hist, 1.2, mode='wrap')
    frac = hist / (hist.sum() + 1e-9)
    matiz = np.arange(36) * 10 + 5
    quente = (matiz < 70) | (matiz > 290)
    frio = (matiz > 175) & (matiz < 265)
    colorida = float(peso.sum() / (peso_fonte.sum() + 1e-9))
    dist = lambda a, b: min(abs(a - b), 360 - abs(a - b))
    if colorida < 0.025:
        hd, od = None, 'padrao (foto quase sem cor)'
    else:
        hd, od = float(matiz[int(hist.argmax())]), 'matiz dominante da foto'
    if frio.any() and frac[frio].sum() > 0.08:
        hf, of = float(matiz[frio][int(hist[frio].argmax())]), 'matiz fria da foto'
    else:
        hf, of = 215.0, 'derivada (a foto nao tem frio)'
    if hd is not None and dist(hd, hf) < 55:                     # as duas precisam contrastar
        if frac[quente].sum() > 0.06:
            hd, od = float(matiz[quente][int(hist[quente].argmax())]), 'matiz quente secundaria da foto'
        else:
            hd, od = (hf + 165.0) % 360, 'derivada (complementar da fria)'
    destaque = np.array(TEMA['destaque']) if hd is None else np.array(colorsys.hsv_to_rgb(hd / 360, 0.92, 1.0))
    fria = np.array(colorsys.hsv_to_rgb(hf / 360, 0.68, 1.0))
    usadas = [f for f in achados if f['usar']]
    branco = np.array(TEMA['branco'])
    if usadas:
        m = np.average([f['cor'] for f in usadas], axis=0, weights=[f['forca'] for f in usadas])
        branco = 0.65 * branco + 0.35 * m / (m.max() + 1e-6)
    rng = np.random.default_rng(3)
    amostra = img[rng.choice(len(img), min(3000, len(img)), replace=False)]
    centros = amostra[np.argsort(amostra.sum(1))[np.linspace(50, len(amostra) - 50, 5).astype(int)]].copy()
    for _ in range(10):
        k = ((amostra[:, None] - centros[None]) ** 2).sum(-1).argmin(1)
        for i in range(5):
            if (k == i).any():
                centros[i] = amostra[k == i].mean(0)
    return dict(destaque=_r(destaque), frio=_r(fria), branco=_r(branco), origem_destaque=od, origem_frio=of,
                cores=[_r(c) for c in centros])


def tipo_de_cena(info, fuga, diurna):
    a = {k: v['area'] for k, v in info.items()}
    sat = lambda x, lim: float(np.clip(x / lim, 0, 1))
    pe, pd = sat(a['parede_esq'], 0.07), sat(a['parede_dir'], 0.07)
    aberto_cima = sat(a['ceu'], 0.15)
    s = dict(
        corredor_beco=np.sqrt(pe * pd) * (0.5 + 0.5 * sat(a['piso'], 0.08)) * (0.7 + 0.5 * fuga['confianca']),
        ambiente_interno=(1 - sat(a['ceu'], 0.03)) * (0.8 * sat(a['teto'], 0.06) + 0.25 * max(pe, pd) + 0.1),
        paisagem_aberta=max(aberto_cima, 0.7 if (diurna and a['teto'] < 0.05) else 0.0) * (1.2 - 0.8 * np.sqrt(pe * pd)),
        outro=0.25)
    total = sum(s.values())
    tipo = max(s, key=s.get)
    return dict(tipo=tipo, confianca=round(float(s[tipo] / total), 2), pontos={k: round(float(v), 2) for k, v in s.items()})


def _na_mascara(cena, m, q, recuo):
    """ponto da superficie na faixa de profundidade q (percentil): sempre um pixel QUE PERTENCE a ela."""
    H, W = cena.z.shape
    yy, xx = np.nonzero(m)
    if len(yy) < 60:
        return None
    z = cena.z[yy, xx]
    faixa = (z >= np.percentile(z, max(0, q - 8))) & (z <= np.percentile(z, min(100, q + 8)))
    yy, xx, z = yy[faixa], xx[faixa], z[faixa]
    i = int(np.argmin((yy - np.median(yy)) ** 2 + (xx - np.median(xx)) ** 2))
    return dict(fx=round(float(xx[i] / W), 3), fy=round(float(yy[i] / H), 3),
                z=round(float(max(P['perto'] * 0.9, z[i] - recuo)), 2))


def canais(cena, mapa, info, achados, fuga, tipo, rgb):
    m = lambda nome: mapa == SUPS.index(nome)
    tem = {k: v['presente'] for k, v in info.items()}
    usadas = [f for f in achados if f['usar']]
    justif = []

    def da_fonte(f):
        z = f['z']
        if f['tipo'] == 'sol':                           # sol: a luz entra pela direcao dele, a meia profundidade
            z = float(np.percentile(cena.z[~m('ceu')], 70)) if (~m('ceu')).any() else z
        return dict(origem='fonte', id=f['id'], tipo=f['tipo'], fx=f['fx'], fy=f['fy'], z=round(max(P['perto'] * 0.9, z - 0.35), 2), cor=f['cor'])

    def da_sup(nome, q, recuo, lado=None):
        mm = m(nome).copy()
        if lado == 'esquerda':
            mm[:, mm.shape[1] // 2:] = False
        if lado == 'direita':
            mm[:, :mm.shape[1] // 2] = False
        p = _na_mascara(cena, mm, q, recuo)
        return dict(origem='superficie', sup=nome, **p) if p else None

    # KICK: as fontes reais mais fortes, tentando os dois lados; lado sem fonte usa a parede (ou o piso) DETECTADA
    kick = []
    for lado in ('esquerda', 'direita'):
        do_lado = [f for f in usadas if f['lado'] == lado][:2]
        kick += [da_fonte(f) for f in do_lado]
        if not do_lado:
            par = 'parede_esq' if lado == 'esquerda' else 'parede_dir'
            p = da_sup(par, 30, 0.6) if tem[par] else (da_sup('piso', 25, 0.5, lado) if tem['piso'] else None)
            if p:
                kick.append(p)
            else:
                justif.append('kick: nada para acender no lado %s' % lado)
    sol = [f for f in usadas if f['tipo'] == 'sol']
    if sol and sol[0]['id'] not in [k.get('id') for k in kick]:
        kick.append(da_fonte(sol[0]))
    ja = {k.get('id') for k in kick}
    resto = [f for f in usadas if f['id'] not in ja]
    # CAIXA: as proximas fontes; sem elas, paredes a meia distancia, fundo ou piso
    medias = sorted(resto, key=lambda f: -f['forca'])[:4]
    caixa = [da_fonte(f) for f in medias]
    if len(caixa) < 2:
        for nome, q, rec in (('parede_esq', 65, 1.0), ('parede_dir', 65, 1.0), ('fundo', 40, 1.2), ('piso', 65, 0.8), ('teto', 55, 0.8)):
            if tem[nome] and len(caixa) < 2:
                p = da_sup(nome, q, rec)
                if p:
                    caixa.append(p)
    ja |= {f['id'] for f in medias}
    # HAT: fontes pequenas que sobraram; senao filetes SO nas paredes detectadas
    miudas = [f for f in usadas if f['id'] not in ja and f['area'] < 0.006][:10]
    if len(miudas) < 3:
        miudas += [f for f in usadas if f['area'] < 0.003 and f not in miudas][:3 - len(miudas)]
    filetes = []
    if len(miudas) < 3 and tipo['tipo'] != 'paisagem_aberta':       # ao ar livre, "parede" costuma ser arvore: sem filetes
        for par in ('parede_esq', 'parede_dir'):
            if tem[par]:
                for q in (15, 40, 65, 85):
                    p = da_sup(par, q, 0.12)
                    if p:
                        filetes.append(p)
    hat = dict(fontes=[da_fonte(f) for f in miudas], filetes=filetes)
    if not hat['fontes'] and not filetes:
        justif.append('hat: sem fontes pequenas nem paredes; fica sem luz propria')
    # BAIXO: nevoa no ponto mais distante que NAO e ceu
    nao_ceu = ~m('ceu')
    zn = float(np.percentile(cena.z[nao_ceu], 88))
    alvo = m('fundo') if tem['fundo'] else (nao_ceu & (cena.z >= np.percentile(cena.z[nao_ceu], 85)))
    yy, xx = np.nonzero(alvo)
    nevoa = dict(fx=round(float(np.median(xx) / cena.W), 3), fy=round(float(np.median(yy) / cena.H), 3), z=round(zn, 2),
                 forca=0.4 if tipo['tipo'] == 'paisagem_aberta' else 1.0, excluir_ceu=True)
    # DROP: linhas so onde ha parede para elas correrem ate o ponto de fuga
    segs = []
    if fuga['confianca'] >= 0.3 and tipo['tipo'] != 'paisagem_aberta':
        for par, ax in (('parede_esq', 0.0), ('parede_dir', 1.0)):
            if not tem[par]:
                continue
            col = m(par)[:, :cena.W // 5] if ax == 0.0 else m(par)[:, -cena.W // 5:]
            ys = np.nonzero(col)[0]
            alturas = np.percentile(ys, (20, 80)) / cena.H if len(ys) > 100 else np.array([0.2, 0.7])
            for ay in alturas:
                segs.append(dict(parede=par, a=_r((ax, ay)), b=_r((ax + (fuga['x'] - ax) * 0.82, ay + (fuga['y'] - ay) * 0.82))))
    drop = dict(linhas=bool(segs), segmentos=segs,
                motivo='paredes detectadas convergindo ao ponto de fuga' if segs else 'cena aberta, sem paredes ou fuga incerta')
    # MOLHADO: so com piso; forte apenas se a foto ja mostra brilhos/reflexos nele
    if tem['piso']:
        img = np.clip(C.ajusta(rgb, cena.H, cena.W), 0, 1) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        brilhos = float(((img - ndi.gaussian_filter(img, 9) > 0.10) & m('piso')).sum() / max(1, m('piso').sum()))
        escuro = float(np.median(img[m('piso')])) < 0.35
        forca = 0.85 if (brilhos > 0.02 and escuro) else (0.4 if escuro else 0.15)
        molhado = dict(forca=forca, brilhos=round(brilhos, 3), motivo='piso detectado; brilho existente %.1f%%' % (100 * brilhos))
    else:
        molhado = dict(forca=0.0, motivo='sem piso plausivel')
    return dict(kick=kick, caixa=caixa, hat=hat, baixo=nevoa, drop=drop, molhado=molhado, avisos=justif)


def analisa(cena, rgb, fuga=None):
    """cena (c4_luz.Cena) + foto recortada -> (plano, mascaras). Nao altera a cena."""
    d = C.ajusta(C.profundidade(rgb), cena.H, cena.W)
    mapa, info = superficies(cena, d)
    pf = ponto_de_fuga(cena, rgb, info, fuga)
    achados, ids, diurna = fontes(cena, rgb, mapa, info)
    tipo = tipo_de_cena(info, pf, diurna)
    plano = dict(
        foto=os.path.basename(P['foto']), tamanho=[cena.W, cena.H], diurna=bool(diurna), tipo_cena=tipo, ponto_de_fuga=pf,
        superficies=info, legenda_mascara={n: i for i, n in enumerate(SUPS)}, fontes=achados,
        paleta=paleta(cena, rgb, achados, ids), canais=canais(cena, mapa, info, achados, pf, tipo, rgb))
    return plano, dict(superficies=mapa, fontes=ids)


def nome_base(foto):
    return os.path.splitext(os.path.basename(foto))[0]


def grava(plano, masc, pasta=None):
    pasta = pasta or A['saida']
    os.makedirs(pasta, exist_ok=True)
    base = os.path.join(pasta, nome_base(plano['foto']))
    plano['mascaras'] = os.path.basename(base) + '_mascaras.npz'
    np.savez_compressed(base + '_mascaras.npz', **masc)
    with open(base + '_plano.json', 'w', encoding='utf-8') as fh:
        json.dump(plano, fh, ensure_ascii=False, indent=1)
    return base + '_plano.json'


def le(caminho):
    with open(caminho, encoding='utf-8') as fh:
        plano = json.load(fh)
    z = np.load(os.path.join(os.path.dirname(os.path.abspath(caminho)), plano['mascaras']))
    return plano, {k: z[k] for k in z.files}


# ---------------------------------------------------------------- diagnostico
FONTE = {k: v for k, v in zip(
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._- ?',
    ('010101111101101 110101110101110 011100100100011 110101101101110 111100110100111 111100110100100 011100101101011 '
     '101101111101101 111010010010111 001001001101010 101101110101101 100100100100111 101111111101101 110101101101101 '
     '010101101101010 110101110100100 010101101111011 110101110101101 011100010001110 111010010010010 101101101101111 '
     '101101101101010 101101111111101 101101010101101 101101010010010 111001010100111 '
     '111101101101111 010110010010111 110001010100111 110001010001110 101101111001001 111100110001110 011100110101010 '
     '111001010010010 010101010101010 010101011001110 '
     '000000000000010 000000000000111 000000111000000 000000000000000 110001010000010').split())}
FONTE[' '] = '000000000000000'
FONTE['?'] = '110001010000010'


def escreve(img, texto, x, y, cor=(1, 1, 1), s=3):
    H, W = img.shape[:2]
    larg = len(texto) * 4 * s + s
    img[max(0, y - s):min(H, y + 6 * s), max(0, x - s):min(W, x + larg)] *= 0.25
    for i, ch in enumerate(texto.upper()):
        bits = FONTE.get(ch, FONTE['?'])
        for k, b in enumerate(bits):
            if b == '1':
                px, py = x + (i * 4 + k % 3) * s, y + (k // 3) * s
                if 0 <= px < W - s and 0 <= py < H - s:
                    img[py:py + s, px:px + s] = cor


def diagnostico(cena, rgb, plano, masc):
    H, W = cena.H, cena.W
    img = np.clip(C.ajusta(rgb, H, W), 0, 1)
    cor = np.array([CORES_SUP[n] for n in SUPS], np.float32)[masc['superficies']]
    alfa = np.where(masc['superficies'] > 0, 0.5, 0.0)[..., None]
    out = (0.25 + 0.75 * img) * (1 - alfa) + cor * alfa
    ids = masc['fontes']
    borda = (ids > 0) & (ndi.minimum_filter(ids, 3) == 0)
    out[ndi.binary_dilation(borda)] = (1, 1, 1)
    yy, xx = np.mgrid[0:H, 0:W]

    def anel(fx, fy, r, c, e=2.0):
        d = np.hypot(xx - fx * W, yy - fy * H)
        out[np.abs(d - r) < e] = c

    usos = {}
    cn = plano['canais']
    for letra, lista in (('K', cn['kick']), ('C', cn['caixa']), ('H', cn['hat']['fontes'])):
        for it in lista:
            if it['origem'] == 'fonte':
                usos.setdefault(it['id'], '')
                usos[it['id']] += letra
    cores_c = dict(K=(1, 1, 1), C=(1.0, 0.45, 0.0), H=(1.0, 1.0, 0.1))
    for f in plano['fontes']:
        r = max(9, 0.5 * max(f['largura'] * W, f['altura'] * H) + 4)
        u = usos.get(f['id'], '')
        c = cores_c[u[0]] if u else ((0.7, 0.7, 0.7) if f['usar'] else (0.1, 0.1, 0.1))
        anel(f['fx'], f['fy'], r, c, 2.0 if u else 1.0)
        if f['usar']:
            curto = dict(cor_acesa='COR', janela_ou_porta='JAN', lampada='LAMP', sol='SOL', area_clara='CLARO', reflexo='REF', ceu_entre_obstaculos='CEU')[f['tipo']]
            escreve(out, '%d %s %s' % (f['id'], curto, u), int(f['fx'] * W - 18), int(f['fy'] * H + min(r, 40) + 3), c, 2)
    for letra, lista in (('K', cn['kick']), ('C', cn['caixa'])):          # luz de superficie (sem fonte real): losango
        for it in lista:
            if it['origem'] == 'superficie':
                d = np.abs(xx - it['fx'] * W) + np.abs(yy - it['fy'] * H)
                out[np.abs(d - 14) < 3] = cores_c[letra]
                escreve(out, letra, int(it['fx'] * W - 4), int(it['fy'] * H - 5), cores_c[letra], 2)
    for it in cn['hat']['filetes']:
        x, y = int(it['fx'] * W), int(it['fy'] * H)
        out[max(0, y - 14):y + 14, max(0, x - 2):x + 2] = cores_c['H']
    for sg in cn['drop']['segmentos']:
        t = np.linspace(0, 1, 900)
        x = np.clip(((sg['a'][0] + (sg['b'][0] - sg['a'][0]) * t) * W).astype(int), 0, W - 2)
        y = np.clip(((sg['a'][1] + (sg['b'][1] - sg['a'][1]) * t) * H).astype(int), 0, H - 2)
        liga = (np.arange(900) // 25) % 2 == 0
        out[y[liga], x[liga]] = out[y[liga] + 1, x[liga]] = plano['paleta']['destaque']
    pf = plano['ponto_de_fuga']
    x, y = int(pf['x'] * W), int(pf['y'] * H)
    out[max(0, y - 2):y + 3, max(0, x - 26):x + 27] = (1, 0, 1)
    out[max(0, y - 26):y + 27, max(0, x - 2):x + 3] = (1, 0, 1)
    anel(pf['x'], pf['y'], 14, (1, 1, 1))
    t = plano['tipo_cena']
    escreve(out, '%s %.2f' % (t['tipo'].replace('_', ' '), t['confianca']), 10, 10, (1, 1, 1), 4)
    escreve(out, 'FUGA %.2f  MOLHADO %.2f  LINHAS %s' % (pf['confianca'], cn['molhado']['forca'], 'SIM' if cn['drop']['linhas'] else 'NAO'), 10, 36, (1, 1, 1), 2)
    for i, n in enumerate(SUPS[1:]):
        s = plano['superficies'][n]
        escreve(out, '%s %d' % (n.replace('_', ' '), round(100 * s['area'])), 10, 56 + 14 * i, CORES_SUP[n], 2)
    for i, k in enumerate(('destaque', 'frio', 'branco')):
        out[H - 40:H - 8, 10 + 40 * i:44 + 40 * i] = plano['paleta'][k]
    return np.clip(out, 0, 1)


def resumo(p):
    s = p['superficies']
    c = p['canais']
    tipos = {}
    for f in p['fontes']:
        if f['usar']:
            tipos[f['tipo']] = tipos.get(f['tipo'], 0) + 1
    print('PLANO %-24s %-16s %.2f | areas %s | fuga %.2f,%.2f c%.2f | fontes %s | k%d c%d h%d+%d linhas %d molh %.2f dia %d' % (
        p['foto'][7:31], p['tipo_cena']['tipo'], p['tipo_cena']['confianca'],
        ' '.join('%s%d' % (n.replace('parede_', 'p')[:3], round(100 * s[n]['area'])) for n in SUPS[1:]),
        p['ponto_de_fuga']['x'], p['ponto_de_fuga']['y'], p['ponto_de_fuga']['confianca'], tipos,
        len(c['kick']), len(c['caixa']), len(c['hat']['fontes']), len(c['hat']['filetes']), len(c['drop']['segmentos']),
        c['molhado']['forca'], p['diurna']), flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    fotos = [a for a in args if '=' not in a]
    op = dict(a.split('=', 1) for a in args if '=' in a)
    pares = []
    for foto in fotos:
        P['foto'] = os.path.abspath(foto).replace('\\', '/')
        rgb = C.recorta(C.carrega(P['foto']), P['largura'], P['altura'])
        cena = C.Cena(rgb)
        plano, masc = analisa(cena, rgb)
        grava(plano, masc, op.get('saida'))
        resumo(plano)
        diag = diagnostico(cena, rgb, plano, masc)
        C.salva(os.path.join(op.get('diag') or A['saida'], nome_base(foto) + '_diag.png'), diag)
        if 'folha' in op:
            pares.append((C.ajusta(C.ajusta(rgb, cena.H, cena.W), 640, 360), C.ajusta(diag, 640, 360)))
    if pares:
        sep = 6
        folha = np.zeros((2 * 640 + sep, len(pares) * 360 + (len(pares) - 1) * sep, 3), np.float32) + 0.9
        for i, (a, b) in enumerate(pares):
            x = i * (360 + sep)
            folha[:640, x:x + 360] = np.clip(a, 0, 1)
            folha[640 + sep:, x:x + 360] = np.clip(b, 0, 1)
        C.salva(op['folha'], folha)
        print('PLANO folha', op['folha'])


if __name__ == '__main__':
    main()
