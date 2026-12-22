# Politica UNICA de cortes das familias capa_* (templates de capa da Zentraw no motor). EXPERIMENT, 2026-12-22 (Zentraw E114/E118).
# So decide QUANDO e QUAL das 3 cameras do motor (0 principal, 1 baixa, 2 macro; as de job_anim.animar) aparece. Nao cria camera, nao importa bpy.
# Regras do dono (CANON da Zentraw, secao D):
#   19/12  2 ou 3 cortes rapidos na subida; depois a principal fica mais tempo
#   20/12  depois do drop, principal por uns 8 s ou mais; a troca cai no fim de uma frase de 4 compassos (em teste)
#   21/12  video longo do YouTube (16x9): poucas trocas e mais suaves (direcao, nao regra fechada)
# ORIGEM: portado de Zentraw_2027/labs/artstudio-spike/scripts/ponte/procedural/roteiro.py (Espiral procedural, 21/12).
# Por que nao usar os cortes de job_anim: la o drop abre na macro (CAM['drop_cam']) e a troca seguinte vem 3,5 s depois.
PRINCIPAL, BAIXA, MACRO = 0, 1, 2
POLITICA = {
    # principal_s 7.5: a frase da Too Sweet fecha 7,74 s depois do drop ("uns 8 segundos")
    '9x16': dict(rapidos=(7, 5, 3), cams_rapidas=(BAIXA, MACRO, BAIXA), abertura_s=9.0, principal_s=7.5, outra_s=7.0),
    # 16x9: numeros de PARTIDA da sessao, a ajustar com o dono
    '16x9': dict(rapidos=(), cams_rapidas=(), abertura_s=16.0, principal_s=15.0, outra_s=7.0),
}
ALTERNA = (BAIXA, MACRO)
FIM_S = 1.5             # nenhum plano novo a menos disto do fim


def _mediana(v):
    v = sorted(v)
    return v[len(v) // 2] if v else 0.5


def revelacoes(m):
    """Tempos (s do clipe) em que a cena se revela: os drops com subida suficiente; sem drop, a 1a secao cheia, a 1a frase ou o 1o tempo 1."""
    minimo = max(3.5, 7 * m['passo'] + 0.2)
    cabe = lambda ts: [x for x in sorted(ts) if minimo <= x <= m['dur'] - 2]
    drops = []
    for x in cabe([a for a, _, r in m['secoes'] if r == 'drop']):
        if not drops or x - drops[-1] >= 12.0:           # dois drops colados sao um so
            drops.append(x)
    if drops:
        return drops
    for ts in ([a for a, _, r in m['secoes'] if r == 'main'], m['frases'], m['tempos1']):
        if cabe(ts):
            return cabe(ts)[:1]
    return [min(minimo, m['dur'] * 0.6)]


def _fim_de_frase(m, de, ate):
    """1o fim de frase em [de, ate]; sem frase ate 12 s depois de `de`, o 1o tempo 1. None se nao couber."""
    f = [x for x in m['frases'] if de <= x <= min(ate, de + 12.0)] or [x for x in m['tempos1'] if de <= x <= ate]
    return f[0] if f else None


def plano(m, formato):
    """m = musica(...). Devolve [(tempo_s, camera, motivo)] em ordem; o primeiro e sempre (0, principal)."""
    P, td = POLITICA[formato], revelacoes(m)
    cs, k = [(0.0, PRINCIPAL, 'abertura')], 0

    def alterna(de, ate, primeira):
        """Entre `de` e `ate`: principal <-> outra, sempre em fim de frase."""
        nonlocal k
        ult, espera = de, primeira
        while True:
            x = _fim_de_frase(m, ult + espera, ate)
            if x is None:
                return
            if cs[-1][1] == PRINCIPAL:
                cs.append((x, ALTERNA[k % 2], 'frase')); k += 1; espera = P['outra_s']
            else:
                cs.append((x, PRINCIPAL, 'frase')); espera = P['principal_s']
            ult = x

    de, espera = 0.0, P['abertura_s'] * 0.6
    for n, t in enumerate(td):
        antes = [b for b in m['batidas'] if b < t - 0.08]
        rap = [antes[-i] for i in P['rapidos'] if len(antes) >= i]
        livre = cs[-1][0] + (P['principal_s'] if n else 1.0)      # a principal do drop anterior nao e encurtada pela subida seguinte
        rap = [(x, c) for x, c in zip(rap, P['cams_rapidas'][-len(rap):] if rap else ()) if x >= max(livre, 0.6)]
        alterna(de, (rap[0][0] if rap else t) - 2.5, espera)
        if rap and rap[0][1] == cs[-1][1]:                        # nunca a mesma camera dos dois lados de um corte
            rap = [(x, MACRO if c == BAIXA else BAIXA) for x, c in rap]
        cs += [(x, c, 'subida') for x, c in rap if x > cs[-1][0]]
        if cs[-1][1] != PRINCIPAL:
            cs.append((t, PRINCIPAL, 'drop'))
        de, espera = t, P['principal_s']
    alterna(de, m['dur'] - FIM_S, espera)
    return cs


def musica(S, t0, fps, nf):
    """Le o que a politica precisa de um t1_signals.Signals (tempos em s do audio) e passa para s do clipe."""
    r = lambda ts: [float(x) - t0 for x in ts]
    b = r(S.beats)
    return dict(dur=nf / fps, batidas=b, tempos1=r(S.downbeats), frases=r(S.phr4), passo=_mediana([y - x for x, y in zip(b, b[1:])]),
                secoes=[(float(s['t0']) - t0, float(s['t1']) - t0, s.get('label', 'main')) for s in S.sections])


def quadros(cs, fps):
    """[(quadro 1-based, camera)] pronto para virar marcador de corte."""
    return [(int(round(t * fps)) + 1, c) for t, c, _ in cs]
