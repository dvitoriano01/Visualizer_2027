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
    if P.CENA.get('fiel', 1):    # padrao (12-07, usuario): a foto nunca deforma; movimento = zoom + panoramica
        P.CENA['fol'], P.CENA['fol_frente'], P.CENA['fol_giro'] = 1.0, 1.0, 0.85
        P.CENA['zoom'] = dict(pleno=0.16, medio=0.13, contido=0.10)[nivel]
    print('C5 receita: %s -> planos %s, movimento %s' % (motivo, planos, nivel), flush=True)
    return nivel


def freia(P, ia, caixa, limite=0.12, folga=0.14):
    """Objeto grande a frente da caixa (carro, pessoa, escultura): a caixa nao o representa -> movimento contido."""
    h, w = ia.shape
    meio = (slice(int(h * 0.15), int(h * 0.75)), slice(int(w * 0.2), int(w * 0.8)))
    fora = float(((ia[meio] - caixa[meio]) > folga).mean())
    if fora > limite and P.CENA.get('nivel') != 'contido' and not P.CENA.get('fiel', 1):
        P.CENA['nivel'] = 'contido'
        P.CENA['fol'], P.CENA['fol_frente'] = MOVIMENTO['contido']['fol'], MOVIMENTO['contido']['fol_frente']
    print('C5 receita: %.0f%% do centro e objeto a frente da caixa -> movimento %s' % (100 * fora, P.CENA.get('nivel')), flush=True)
    return fora
