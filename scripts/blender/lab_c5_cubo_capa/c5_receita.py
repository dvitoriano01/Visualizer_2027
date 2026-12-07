# RECEITA AUTOMATICA: o reconhecimento da foto (c4_analise) escolhe a geometria e quanto a camera pode andar.
# Regra geral, sem nada por foto. Quanto menos a caixa explica a foto, menos a camera entra nela.
import numpy as np

MOVIMENTO = dict(   # fol = quanto a foto acompanha a camera (1 = nao ha paralaxe); drop = empurrao no drop (m)
    pleno=dict(fol=0.90, fol_frente=0.30, drop_push=0.55),
    medio=dict(fol=0.94, fol_frente=0.55, drop_push=0.40),
    contido=dict(fol=0.98, fol_frente=0.82, drop_push=0.22),
)
SUPERFICIE = dict(chao='piso', esq='parede_esq', dir='parede_dir', teto='teto')


def escolhe(plano, area_min=0.08):
    """-> (planos permitidos, nivel de movimento, motivo)."""
    sup = plano['superficies']
    tipo = plano['tipo_cena']['tipo']
    planos = [n for n, s in SUPERFICIE.items() if sup.get(s, {}).get('presente') and sup[s].get('area', 0) >= area_min]
    if tipo == 'corredor_beco' and {'esq', 'dir'} <= set(planos) and plano['ponto_de_fuga']['confianca'] >= 0.4:
        nivel = 'pleno'
    elif tipo in ('corredor_beco', 'ambiente_interno'):
        nivel = 'medio'
    else:                                      # paisagem aberta ou desconhecido: so chao e fundo
        planos = [n for n in planos if n == 'chao']
        nivel = 'contido'
    return planos, nivel, '%s (%.2f)' % (tipo, plano['tipo_cena']['confianca'])


def aplica(P, plano):
    planos, nivel, motivo = escolhe(plano)
    m = MOVIMENTO[nivel]
    P.CENA['planos_caixa'], P.CENA['nivel'] = planos, nivel
    P.CENA['fol'], P.CENA['fol_frente'] = m['fol'], m['fol_frente']
    P.CAM['drop_push'] = m['drop_push']
    print('C5 receita: %s -> planos %s, movimento %s' % (motivo, planos, nivel), flush=True)
    return nivel


def freia(P, ia, caixa, limite=0.12, folga=0.14):
    """Objeto grande a frente da caixa (carro, pessoa, escultura): a caixa nao o representa -> movimento contido."""
    h, w = ia.shape
    meio = (slice(int(h * 0.15), int(h * 0.75)), slice(int(w * 0.2), int(w * 0.8)))
    fora = float(((ia[meio] - caixa[meio]) > folga).mean())
    if fora > limite and P.CENA.get('nivel') != 'contido':
        P.CENA['nivel'] = 'contido'
        P.CENA['fol'], P.CENA['fol_frente'] = MOVIMENTO['contido']['fol'], MOVIMENTO['contido']['fol_frente']
    print('C5 receita: %.0f%% do centro e objeto a frente da caixa -> movimento %s' % (100 * fora, P.CENA.get('nivel')), flush=True)
    return fora


def ondula(sc, ob, quadro, n=80):
    """-> (p90 em px, % de janelas > 3 px) do quanto a foto foge de uma deformacao de plano, numa tela 1080x1920."""
    from mathutils import Vector
    md = [m for m in ob.modifiers if m.type == 'NODES'][0]
    e = {i.name: i.default_value for i in md.node_group.interface.items_tree
         if getattr(i, 'in_out', '') == 'INPUT' and hasattr(i, 'default_value')}
    import bpy
    sc.frame_set(quadro)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    M = np.array(sc.camera.matrix_world.inverted() @ ob.matrix_world)
    s = sc.camera.data.lens / sc.camera.data.sensor_width * 1920
    pts = np.full((n, n, 2), np.nan)
    for j, v in enumerate(np.linspace(0.15, 0.95, n)):
        for i, u in enumerate(np.linspace(0.05, 0.95, n)):
            d = Vector(((u - 0.5) * e['Sensor'] / e['Lente'], (0.5 - v) * e['Sensor'] * e['Aspecto'] / e['Lente'], -1.0)).normalized()
            ok, p, _, _ = ev.ray_cast(Vector((0, 0, 0)), d)
            if ok:
                c = M[:3, :3] @ np.array(p) + M[:3, 3]
                pts[j, i] = (c[0] / -c[2] * s + 540, 960 - c[1] / -c[2] * s)
    res = []
    y, x = np.mgrid[0:8, 0:8].reshape(2, -1) / 7.0
    for j in range(0, n - 8, 4):
        for i in range(0, n - 8, 4):
            P = pts[j:j + 8, i:i + 8].reshape(-1, 2)
            if np.isnan(P).any():
                continue
            A = np.zeros((128, 8))
            A[0::2, 0], A[0::2, 1], A[0::2, 2] = x, y, 1; A[1::2, 3], A[1::2, 4], A[1::2, 5] = x, y, 1
            A[0::2, 6], A[0::2, 7] = -x * P[:, 0], -y * P[:, 0]; A[1::2, 6], A[1::2, 7] = -x * P[:, 1], -y * P[:, 1]
            h = np.linalg.lstsq(A, P.ravel(), rcond=None)[0]
            den = h[6] * x + h[7] * y + 1
            Q = np.stack([(h[0] * x + h[1] * y + h[2]) / den, (h[3] * x + h[4] * y + h[5]) / den], 1)
            res.append(np.sqrt(((P - Q) ** 2).sum(1)).max())
    res = np.array(res) if res else np.array([99.0])
    return float(np.percentile(res, 90)), float((res > 3).mean() * 100)


def porta(P, sc, ob, quadros, p90_max=1.0, acima_max=1.0):
    """PORTA: a paralaxe so fica se a medida disser que a foto nao deforma; senao cai para o modo FIEL (zoom + panoramica)."""
    med = [ondula(sc, ob, q) for q in quadros]
    p90, acima = max(m[0] for m in med), max(m[1] for m in med)
    ok = p90 <= p90_max and acima <= acima_max and P.CENA.get('permite_paralaxe', 1)
    P.CENA['modo'] = 'paralaxe' if ok else 'fiel'
    print('C5 porta: ondulacao p90 %.2f px, %.0f%% > 3 px -> modo %s' % (p90, acima, P.CENA['modo']), flush=True)
    return ok
