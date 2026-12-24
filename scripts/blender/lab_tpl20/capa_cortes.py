# Politica UNICA de cortes do motor: templates de capa (capa_*) e, desde 23/12, os TPL20 (job_anim.animar). EXPERIMENT, 2026-12-23 (Zentraw E114/E118/E122).
# So decide QUANDO e QUAL das 3 cameras do motor (0 principal, 1 baixa, 2 macro; as de job_anim.animar) aparece. Nao cria camera, nao importa bpy.
# Regras do dono (CANON da Zentraw, 0c-2 e 7):
#   24/12  a PRIMEIRA troca nunca antes de 16 tempos ("Depois pode trocar. A primeira nao!")
#   24/12  SEM corte rapido perto do drop ("Esta fora do padrao"; supera os 2 ou 3 cortes rapidos de 19/12). Nenhum plano com menos de 8 tempos.
#          O ultimo plano antes do 1o drop e da principal e atravessa o drop sem corte; trecho que comeca perto do drop e um plano so ate ele.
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
ALTERNA = (BAIXA, MACRO)
LENTA = 80.0                        # abaixo deste BPM conta em dobro: 16 tempos a 70 BPM dariam 13,7 s, a demora que o dono reprovou (escolha da sessao)
                                    # musica rapida NAO conta pela metade (dono, 23/12, sobre 167 BPM: "trocas a 11s vao deixar a musica sem dinamica")


def _mediana(v):
    v = sorted(v)
    return v[len(v) // 2] if v else 0.5


def revelacoes(m):
    """Tempos (s do clipe) em que a cena se revela: os drops com subida suficiente; sem drop, a 1a secao cheia, a 1a frase ou o 1o tempo 1."""
    minimo = 3.5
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
    """m = musica(...). Devolve [(tempo_s, camera, motivo)] em ordem, a partir de 0. Motivos: abertura, momento, troca, drop.
    abre = (camera, instante): o filme abre com essa camera num momento do template (o titulo, a agulha que pousa). Se nao cabe troca antes do drop, abre na principal.
    macro = False: familia em que a macro nao serve (lua: enche o quadro de textura); a baixa faz o papel dela."""
    td, u = revelacoes(m), tempo(m); k = 0; outras = ALTERNA if macro else (BAIXA,)
    cabe = lambda x, de, ate: x - de >= SOBRA * u - 1e-3 and ate - x >= SOBRA * u - 1e-3

    # antes do 1o drop: contado do drop para tras. O ultimo plano e da principal; para tras, principal e outra se revezam
    em = contagem(m, td[0]); t = td[0]
    antes = [x for x in (em(-TROCA * i) for i in range(int(t / u / TROCA) + 2, 0, -1)) if cabe(x, 0.0, t)]
    # a PRIMEIRA troca nunca vem antes de 16 tempos de filme (dono, 24/12): se a sobra do comeco for menor, ela anda para o compasso seguinte que cumpre
    if antes and antes[0] < (TROCA - 0.1) * u:
        ate = antes[1] if len(antes) > 1 else t
        antes[:1] = [x for x in (em(-4 * i) for i in range(int(t / u / 4) + 2, 0, -1)) if x >= (TROCA - 0.1) * u and ate - x >= SOBRA * u - 1e-3][:1]
    cams = [PRINCIPAL if (len(antes) - i) % 2 else outras[i // 2 % len(outras)] for i in range(len(antes))]      # a ultima e a principal
    inicio = (abre[0] if macro or abre[0] != MACRO else BAIXA) if abre else outras[-1]
    if not antes: inicio = PRINCIPAL
    elif cams[0] == inicio: inicio, cams[0] = (inicio, next(c for c in (BAIXA, MACRO) if c != inicio)) if inicio != PRINCIPAL else (outras[0], cams[0])
    cs = [(0.0, inicio, 'momento' if abre else 'abertura')] + [(x, c, 'troca') for x, c in zip(antes, cams)]

    def trocas(pontos, fim):
        """Principal <-> outra nos pontos dados, sem deixar pedaco com menos de SOBRA tempos."""
        nonlocal k
        for x in pontos:
            if not cabe(x, cs[-1][0] if cs[-1][0] > de else de, fim): continue
            if cs[-1][1] == PRINCIPAL: cs.append((x, outras[k % len(outras)], 'troca')); k += 1
            else: cs.append((x, PRINCIPAL, 'troca'))

    for n, de in enumerate(td):
        if n and cs[-1][1] == PRINCIPAL and cs[-1][2] == 'troca' and cs[-1][0] > td[n - 1] and len(outras) > 1:      # antes de outro drop vem a outra camera, e a principal volta nele
            cs[-1] = (cs[-1][0], next(c for c in outras if c != cs[-2][1]), 'troca')
        if cs[-1][1] != PRINCIPAL: cs.append((de, PRINCIPAL, 'drop'))        # so de um drop para outro: ja ha 8 tempos ou mais no plano
        fim = td[n + 1] if n + 1 < len(td) else m['dur']
        trocas(_adiante(m, de, fim), fim)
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
