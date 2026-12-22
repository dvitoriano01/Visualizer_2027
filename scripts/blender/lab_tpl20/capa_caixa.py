# Snare e clap das familias capa_* pela REGRA DO DONO (05/12, repetida em 22/12). EXPERIMENT, 2026-12-22 (Zentraw E119). Sem bpy.
# Camada 1 = metrica basica: PRIMEIRO a frequencia, TAMBEM a posicao. O snare/clap e o contratempo do bumbo: metade do tempo entre os bumbos principais
#   (ou em cima do bumbo 2). Frequencia: quanto a batida tem A MAIS que as duas vizinhas em tres faixas agudas, medido DEPOIS do ataque: o estalo do
#   bumbo ja passou, o corpo do clap nao (montagens com gabarito: 0,88 de separacao, contra 0,51 da curva snare_env).
#   O que decide e a CONSTANCIA da diferenca, nao o tamanho: ha clap com menos de 1 dB a mais, mas em todo compasso.
# Posicao: o lado (batida sim, batida nao) e escolhido pelo trecho todo e nao depende do tempo 1; a batida cai SEMPRE na grade (arrastar) e o trecho
#   firme completa as que faltaram. Sem bumbo por perto nao ha contratempo do bumbo: na calmaria fica em silencio.
# Viradas, rufos e contratempos (camada 2) NAO estao aqui.
import numpy as np
MEDIDAS = (((3000, 6000), (.030, .110)), ((6000, 12000), (.030, .110)), ((1500, 3000), (.020, .060)))   # faixa (Hz) e janela depois da batida (s)
TROCA = 24.0          # dB somados para aceitar que o lado mudou no meio da musica (corte de edicao)
TRECHO = 12           # batidas de cada lado para dizer se ha snare no trecho
ENTRA, SAI = (0.4, 2.5), (0.24, 1.25)   # (dB a mais, quantas vezes o ruido da medida); de 0,81 a 0,86 de F1 em 18 combinacoes: nao e ponto afiado
COM_BUMBO = 0.25      # parte minima das batidas da vizinhanca com bumbo


def niveis(x, sr, batidas):
    """Nivel (dB) depois de cada batida, uma linha por item de MEDIDAS."""
    n, hop = 512, 128; w = np.hanning(n).astype(np.float32); x = np.asarray(x, np.float32); nf = max(1, (len(x) - n) // hop)
    f = np.fft.rfftfreq(n, 1 / sr); e = np.empty((len(MEDIDAS), nf)); q = lambda t: np.clip(((np.asarray(t) * sr - n / 2) / hop).astype(int), 0, nf - 1)
    for a in range(0, nf, 4000):
        i = np.arange(a, min(nf, a + 4000)); P = np.abs(np.fft.rfft(x[i[:, None] * hop + np.arange(n)] * w, axis=1)) ** 2
        for k, ((lo, hi), _) in enumerate(MEDIDAS): e[k, i] = P[:, (f >= lo) & (f < hi)].sum(1)
    sai = []
    for k, (_, (d0, d1)) in enumerate(MEDIDAS):
        c = np.r_[0, np.cumsum(e[k])]; i0 = q(np.asarray(batidas) + d0); i1 = np.maximum(q(np.asarray(batidas) + d1), i0 + 1)
        sai.append(10 * np.log10((c[i1] - c[i0]) / (i1 - i0) + 1e-7))
    return np.array(sai)


def caixa(x, sr, batidas, bumbos):
    """Devolve dict(t, forca, lado, trecho): instantes na grade, forca 0..1, lado de cada batida (0/1) e onde ha snare."""
    b = np.asarray(batidas, float); N = len(b)
    if N < 16: return dict(t=[], forca=[], lado=np.zeros(N, int), trecho=np.zeros(N, bool))
    v = niveis(x, sr, b).mean(0); d = np.zeros(N)                                            # a mais que as vizinhas
    d[1:-1] = v[1:-1] - 0.5 * (v[:-2] + v[2:]); d = np.clip(d, -10, 10)
    s = d * np.where(np.arange(N) % 2 == 1, 1, -1)                                   # > 0: o snare esta nas batidas impares da lista
    # lado do contratempo: dois estados, com custo para trocar
    A = np.zeros((N, 2)); volta = np.zeros((N, 2), int); A[0] = [-s[0], s[0]]
    for i in range(1, N):
        for q in (0, 1):
            fica, troca = A[i - 1, q], A[i - 1, 1 - q] - TROCA
            volta[i, q] = q if fica >= troca else 1 - q; A[i, q] = max(fica, troca) + (s[i] if q else -s[i])
    lado = np.zeros(N, int); lado[-1] = int(np.argmax(A[-1]))
    for i in range(N - 1, 0, -1): lado[i - 1] = volta[i, lado[i]]
    nele = np.arange(N) % 2 == lado
    # ha snare no trecho? o lado certo contra o outro, na vizinhanca, com histerese; e tem de haver bumbo por perto
    perto = np.array([np.abs(np.asarray(bumbos) - t).min() < 0.08 if len(bumbos) else False for t in b]); usa = perto.mean() >= COM_BUMBO
    trecho = np.zeros(N, bool); dentro = False
    for i in range(N):
        a, z = max(0, i - TRECHO), min(N, i + TRECHO + 1); on = d[a:z][nele[a:z]]
        dif = float(np.median(on)) if len(on) > 3 else 0.0
        ruido = 1.4826 * np.median(np.abs(on - dif)) * 1.25 / np.sqrt(max(len(on), 1)) + 0.1      # erro da mediana, resistente a uma ou outra batida fora
        lim = SAI if dentro else ENTRA; dentro = dif >= lim[0] and dif / ruido >= lim[1] and (not usa or perto[a:z].mean() >= COM_BUMBO); trecho[i] = dentro
    bate = nele & trecho
    # meio-tempo (trap, hip-hop em grade dobrada): se so uma de cada duas do lado tem snare, fica so ela
    for par in _pares(np.where(nele)[0], d, trecho): bate[par] = False
    forca = np.clip(0.55 + 0.45 * d / 6.0, 0.55, 1.0)
    # as pontas do trecho nao se inventam: precisam de contraste proprio
    for i in np.where(bate)[0]:
        antes, depois = bate[max(0, i - 4):i].any(), bate[i + 1:i + 5].any()
        if not (antes and depois) and d[i] < SAI[0]: bate[i] = False
    j = np.where(bate)[0]
    return dict(t=b[j].tolist(), forca=forca[j].tolist(), lado=lado, trecho=trecho, dB=d)


def _pares(idx, d, trecho, W=8):
    """Batidas do lado certo que, na vizinhanca, quase nunca tem snare enquanto a alternada tem (snare so no tempo 3)."""
    fora = []
    for k, i in enumerate(idx):
        if not trecho[i]: continue
        mesmas = [d[idx[q]] for q in range(k - W, k + W + 1, 2) if 0 <= q < len(idx)]; outras = [d[idx[q]] for q in range(k - W + 1, k + W, 2) if 0 <= q < len(idx)]
        if len(mesmas) >= 4 and len(outras) >= 4 and np.median(mesmas) < 0.5 and np.median(outras) > 2.0: fora.append(i)
    return fora
