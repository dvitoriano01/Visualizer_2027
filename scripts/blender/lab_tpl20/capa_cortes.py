# Politica UNICA de cortes do motor: templates de capa (capa_*) e, desde 23/12, os TPL20 (job_anim.animar). EXPERIMENT, 2026-12-23 (Zentraw E114/E118/E122).
# So decide QUANDO e QUAL das 3 cameras do motor (0 principal, 1 baixa, 2 macro; as de job_anim.animar) aparece. Nao cria camera, nao importa bpy.
# Regras do dono (CANON da Zentraw, 0c-2 e 7):
#   19/12  2 ou 3 cortes rapidos na subida; depois a principal fica mais tempo
#   20/12  depois do drop, principal por uns 8 s
#   23/12  a camera troca a cada 16 TEMPOS (7,7 s a 124 BPM), contados do drop para tras e para a frente
#   23/12  Reels e YouTube sao UM filme so: aqui nada sabe o formato do video. Conferido por teste_um_filme.py
# Tudo em tempos da musica, nunca em segundos fixos.
# ORIGEM: portado de Zentraw_2027/labs/artstudio-spike/scripts/ponte/procedural/roteiro.py (Espiral procedural, 21/12).
# Ate 23/12 os TPL20 tinham cortes proprios em job_anim (troca a partir de 3,5 s, drop na macro); agora usam estes.
import math
PRINCIPAL, BAIXA, MACRO = 0, 1, 2
TROCA = 16                          # tempos por plano (dono, 23/12)
SOBRA = 8                           # um pedaco com menos tempos que isto se junta ao plano vizinho (escolha da sessao)
RAPIDOS = ((7, BAIXA), (5, MACRO), (3, BAIXA))      # tempos antes do drop
ANTES_RAPIDO = 4                    # tempos do pouso (ou momento de abertura) ate o 1o corte rapido, no minimo; sem momento, metade
ENTRE_DROPS = 11                    # com outro drop logo adiante, a principal fica ao menos isto antes da nova subida (uns 8 s: drops ficam a 12 s ou mais)
ALTERNA = (BAIXA, MACRO)
LENTA = 80.0                        # abaixo deste BPM conta em dobro: 16 tempos a 70 BPM dariam 13,7 s, a demora que o dono reprovou (escolha da sessao)
                                    # musica rapida NAO conta pela metade (dono, 23/12, sobre 167 BPM: "trocas a 11s vao deixar a musica sem dinamica")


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


def _oitava(m):
    """Quantas batidas da analise valem 1 tempo da contagem: 1 no normal, 0.5 em musica lenta (ou lida pela metade)."""
    bpm, k = 60.0 / m['passo'], 1.0
    while bpm < LENTA: bpm *= 2; k /= 2
    return k


def tempo(m):
    """Duracao (s) de 1 tempo da contagem."""
    return m['passo'] * _oitava(m)


def contagem(m, ancora):
    """Funcao n -> instante (s do clipe) do tempo n contado a partir da ancora (o drop). Segue as batidas da musica; onde nao ha batida, segue o passo."""
    p, k = m['passo'], _oitava(m)
    b = sorted(m['batidas']) or [ancora]; g = [b[0]]
    for x in b[1:]:                                              # buraco na lista (trecho sem bumbo): completa por igual
        v = max(1, int(round((x - g[-1]) / p))); a = g[-1]
        g += [a + (x - a) * i / v for i in range(1, v + 1)]
    i0 = min(range(len(g)), key=lambda i: abs(g[i] - ancora))
    if abs(g[i0] - ancora) > p: g, i0 = [ancora], 0               # drop fora da parte com batida

    def em(n):
        i = i0 + n * k
        if i <= 0: return g[0] + i * p
        if i >= len(g) - 1: return g[-1] + (i - len(g) + 1) * p
        j = int(math.floor(i)); return g[j] + (g[j + 1] - g[j]) * (i - j)
    return em


def plano(m, abre=None, macro=True):
    """m = musica(...). Devolve [(tempo_s, camera, motivo)] em ordem, a partir de 0. Motivos: abertura, momento, troca, subida, drop.
    abre = (camera, instante): o filme abre com essa camera num momento do template (a agulha que pousa) e fica nela ate 4 tempos depois dele, no compasso.
    macro = False: familia em que a macro nao serve (lua: enche o quadro de textura); a baixa faz o papel dela."""
    td, u = revelacoes(m), tempo(m); k = 0
    cs = [(0.0, abre[0], 'momento') if abre else (0.0, PRINCIPAL, 'abertura')]

    def trocas(pontos, fim):
        """Principal <-> outra nos pontos dados, sem deixar pedaco com menos de SOBRA tempos."""
        nonlocal k
        for x in pontos:
            if x - cs[-1][0] < SOBRA * u - 1e-3 or fim - x < SOBRA * u - 1e-3: continue
            if cs[-1][1] == PRINCIPAL: cs.append((x, ALTERNA[k % 2] if macro else BAIXA, 'troca')); k += 1
            else: cs.append((x, PRINCIPAL, 'troca'))

    def subida(em, livre):
        r = [(em(-n), c) for n, c in RAPIDOS if em(-n) >= livre - 1e-3]
        return r if len(r) >= 2 else []

    for n, t in enumerate(td):
        em = contagem(m, t)
        if n == 0:
            rap = subida(em, abre[1] + ANTES_RAPIDO * u if abre else ANTES_RAPIDO * u / 2); fim = rap[0][0] if rap else t
            if abre:
                x = next(em(-4 * i) for i in range(int(t / u / 4) + 2, -200, -1) if em(-4 * i) >= abre[1] + 4 * u - 1e-3)
                if fim - x >= SOBRA * u - 1e-3: cs.append((x, PRINCIPAL, 'abertura'))
            trocas([em(-TROCA * i) for i in range(int(t / u / TROCA) + 2, 0, -1) if em(-TROCA * i) > 0], fim)
        else:
            rap = subida(em, td[n - 1] + ENTRE_DROPS * u); fim = rap[0][0] if rap else t
            trocas(_adiante(m, td[n - 1], fim), fim)
        if rap and not macro:                                     # so duas cameras: alterna, e a ultima antes do drop e a baixa sempre que ha 3 cortes
            if cs[-1][1] == BAIXA and len(rap) == 3: rap = rap[1:]
            i0 = 0 if cs[-1][1] == PRINCIPAL else 1
            rap = [(x, PRINCIPAL if (i + i0) % 2 else BAIXA) for i, (x, _) in enumerate(rap)]
        elif rap and rap[0][1] == cs[-1][1]:                      # nunca a mesma camera dos dois lados de um corte
            rap = [(x, MACRO if c == BAIXA else BAIXA) for x, c in rap]
        cs += [(x, c, 'subida') for x, c in rap]
        if cs[-1][1] != PRINCIPAL: cs.append((t, PRINCIPAL, 'drop'))
    trocas(_adiante(m, td[-1], m['dur']), m['dur'])
    return cs


def _adiante(m, de, fim):
    em, r = contagem(m, de), []
    while em(TROCA * (len(r) + 1)) < fim: r.append(em(TROCA * (len(r) + 1)))
    return r


def musica(S, t0, fps, nf):
    """Le o que a politica precisa de um t1_signals.Signals (tempos em s do audio) e passa para s do clipe."""
    r = lambda ts: [float(x) - t0 for x in ts]
    b = r(S.beats)
    return dict(dur=nf / fps, batidas=b, tempos1=r(S.downbeats), frases=r(S.phr4), passo=_mediana([y - x for x, y in zip(b, b[1:])]),
                secoes=[(float(s['t0']) - t0, float(s['t1']) - t0, s.get('label', 'main')) for s in S.sections])


def quadros(cs, fps):
    """[(quadro 1-based, camera)] pronto para virar marcador de corte."""
    return [(int(round(t * fps)) + 1, c) for t, c, _ in cs]
