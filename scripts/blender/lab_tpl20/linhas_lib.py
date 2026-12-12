# Lyric video: linhas de letra com janela de tempo (render_spec v0.3, campo `textos`). So biblioteca padrao (sem bpy): testavel fora do Blender.
# Tempos em SEGUNDOS DO AUDIO (o artista marca tocando a musica); o motor converte para quadros do clipe com o t0 da janela.
import math

MAX_LINHAS = 200
ENTRADA_PADRAO = SAIDA_PADRAO = 0.1      # fade curto: o texto ja aparece no quadro da batida
CHAVES = ('valor', 'de_s', 'ate_s', 'entrada_s', 'saida_s')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def normaliza_linhas(textos, falha):
    """-> lista ordenada por de_s, com os padroes. falha(msg) levanta o erro 2 do contrato."""
    if not (isinstance(textos, list) and 1 <= len(textos) <= MAX_LINHAS):
        falha('textos deve ser lista de 1 a %d linhas' % MAX_LINHAS)
    saida = []
    for n, ln in enumerate(textos):
        onde = 'textos[%d]' % n
        if not isinstance(ln, dict):
            falha(onde + ' deve ser objeto')
        for k in ln:
            if k not in CHAVES:
                falha('%s: campo desconhecido "%s"' % (onde, k))
        v = ln.get('valor')
        if not (isinstance(v, str) and 1 <= len(v) <= 200 and v.strip()):
            falha(onde + '.valor deve ser texto de 1 a 200 caracteres')
        de, ate = ln.get('de_s'), ln.get('ate_s')
        if not (_num(de) and de >= 0 and _num(ate) and ate > de):
            falha(onde + ': de_s >= 0 e ate_s > de_s (segundos do audio)')
        for k in ('entrada_s', 'saida_s'):
            if k in ln and not (_num(ln[k]) and 0 <= ln[k] <= 2):
                falha('%s.%s fora de 0..2' % (onde, k))
        saida.append(dict(valor=v, de_s=float(de), ate_s=float(ate), entrada_s=float(ln.get('entrada_s', ENTRADA_PADRAO)),
                          saida_s=float(ln.get('saida_s', SAIDA_PADRAO)), indice=n))
    saida.sort(key=lambda x: x['de_s'])
    for a, b in zip(saida, saida[1:]):
        if b['de_s'] < a['ate_s'] - 1e-6:
            falha('textos[%d] e textos[%d] se sobrepoem (uma linha por vez; duas fileiras = "\\n" no valor)' % (a['indice'], b['indice']))
    return saida


def agenda(linhas, t0, fps, nf):
    """Janela de cada linha em quadros do clipe: q_ini <= i < q_fim (i 0-based, pode passar das bordas: o fade nao recomeca no corte).
    So as que aparecem em 0..nf-1."""
    out = []
    for k, ln in enumerate(linhas):
        qi = int(math.floor((ln['de_s'] - t0) * fps + 0.5)); qf = int(math.floor((ln['ate_s'] - t0) * fps + 0.5))
        if qf > qi and qf > 0 and qi < nf:
            out.append(dict(linha=k, q_ini=qi, q_fim=qf, n_in=int(round(ln['entrada_s'] * fps)), n_out=int(round(ln['saida_s'] * fps))))
    return out


def no_quadro(ag, i):
    """-> (indice da linha, opacidade 0..1) no quadro i, ou (None, 0.0) entre linhas."""
    for a in ag:
        if a['q_ini'] <= i < a['q_fim']:
            entra = min(1.0, (i - a['q_ini'] + 1) / (a['n_in'] + 1.0))
            sai = min(1.0, (a['q_fim'] - i) / (a['n_out'] + 1.0))
            return a['linha'], min(entra, sai)
    return None, 0.0
