# Testes sem Blender e sem render de capa_lib/capa_cortes nas analises prontas de lab/export.
#   "<Blender>/5.2/python/bin/python.exe" teste_capa.py [parte=1/4]   (as partes podem rodar juntas; sem parte = tudo)
import glob, os, sys, tempfile
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import capa_cortes as CC, capa_lib as CL
ok = falhas = 0
PARTE, DE = (int(x) for x in next((a[6:] for a in sys.argv if a.startswith('parte=')), '1/1').split('/'))


def confere(cond, msg):
    global ok, falhas
    if cond: ok += 1
    else: falhas += 1; print('FALHA', msg)


def politica(m, abre, onde):
    """As regras dos cortes, contadas em tempos da musica (dono, 23/12: 16 tempos)."""
    cs, u, td, dur = CC.plano(m, abre), CC.tempo(m), CC.revelacoes(m), m['dur']
    ts = [c[0] for c in cs]; fim = dict(zip(ts, ts[1:] + [dur])); onde += ' abre=%s' % bool(abre)
    antes = [c for c in cs if c[0] < td[0] - 1e-3]
    confere(cs[0][0] == 0.0 and antes[-1][1] == 0 and not any(abs(c[0] - td[0]) < CC.SOBRA * u * 0.97 for c in cs if c[0] > 0), onde + ': corte perto do 1o drop, ou a principal nao atravessa o drop: %s' % (cs[:5],))
    if len(ts) > 1: confere(ts[1] >= (CC.TROCA - 0.2) * u or (ts[1] in td and len(td) > 1), onde + ': a 1a troca vem com %.1f tempos' % (ts[1] / u))      # dono, 24/12
    confere(all(z - a >= CC.SOBRA * u * 0.97 for a, z in zip(ts, ts[1:])), onde + ': corte rapido %s' % [round(x, 2) for x in ts])
    if abre and len(antes) > 1: confere(cs[0][1] == abre[0], onde + ': abertura %s' % (cs[0],))
    confere(all(b > a for a, b in zip(ts, ts[1:])) and ts[-1] < dur, onde + ': ordem %s' % ts)
    confere(all(a[1] != b[1] for a, b in zip(cs, cs[1:])), onde + ': corte para a mesma camera')
    confere(CC.TROCA * u <= 12.1 and (60 / m['passo'] < CC.LENTA or abs(u - m['passo']) < 1e-9), onde + ': 16 tempos = %.1f s' % (CC.TROCA * u))      # rapida conta 16 de verdade (dono, 23/12)
    for x in td:
        viva = [c for c in cs if c[0] <= x + 1e-6][-1]; prox = next((c[0] for c in cs if c[0] > x + 1e-6), dur)
        em = CC.contagem(m, x)
        confere(viva[1] == 0 and (prox >= em(CC.TROCA) - 0.06 * u or prox == dur or prox in td), onde + ': principal depois do drop %.2f, proximo %.2f' % (x, prox))
    marcas = sorted(set(ts) | set(td)) + [dur]                    # a principal atravessa o 1o drop, e os outros quando ha menos de 24 tempos entre eles
    maior = max(z - a for a, z in zip(marcas, marcas[1:]))
    confere(maior <= (CC.TROCA + CC.SOBRA + 1) * u * 1.05, onde + ': plano de %.1f tempos' % (maior / u))
    n = max(60, int(1.5 * dur / (CC.TROCA * u)) + 2)              # alcanca a musica inteira, tambem a rapida (177 BPM) e a tocada, com batida irregular
    pontos = np.array([em(CC.TROCA * i) for em in [CC.contagem(m, t) for t in td] for i in range(-n, n + 1)]); compassos = np.array([em(-4 * i) for em in [CC.contagem(m, td[0])] for i in range(n * 4)])
    for x, _, mot in cs:                                          # toda troca cai a 16, 32, 48... tempos de um drop
        if mot == 'troca':
            erro = float(np.abs((compassos if x == ts[1] and x < td[0] else pontos) - x).min())
            confere(erro < 0.02, onde + ': troca em %.2f fora dos 16 tempos (%.2f s)' % (x, erro)); confere(fim[x] - x >= CC.SOBRA * u * 0.97, onde + ': plano curto em %.2f' % x)
    return cs


CANAIS = {'kick', 'caixa', 'hat', 'baixo', 'drop', 'base', 'onda'} | set(CL.EXTRAS)
mortos = {}
tmp = tempfile.mkdtemp()
corrigidas = []
for arq in sorted(glob.glob(os.path.join(AQUI, '../../../lab/export/*' + CL.SUFIXO)))[PARTE - 1::DE]:
    nome = os.path.basename(arq)[:-len(CL.SUFIXO)]
    import json
    j = json.load(open(arq, encoding='utf-8'))
    total = float((j['tempo'].get('beats_s') or [30])[-1])
    drop = next((float(s['t0']) for s in (j.get('music') or {}).get('sections') or [] if s.get('label') == 'drop'), total / 2)
    for t0, dur in ((0.0, total), (max(0.0, drop - 5), min(15.0, total)), (max(0.0, drop - 5), min(60.0, total)), (0.0, min(6.0, total))):
        fps = 24; nf = max(1, int(round(dur * fps)))
        ch, S, tr = CL.sinais(arq, tmp, fps, t0, nf)
        if tr and nome not in corrigidas: corrigidas.append(nome)
        confere(set(ch) == CANAIS and all(len(v) == nf and np.isfinite(v).all() and v.min() >= 0 and v.max() <= 1 for v in ch.values()), nome + ': canais')
        if t0 == 0.0 and dur == total: mortos[nome] = [k for k, v in ch.items() if float(v.max() - v.min()) < 0.05]
        m = CC.musica(S, t0, fps, nf); td = CC.revelacoes(m)
        confere(all(ch['drop'][min(nf - 1, int(x * fps) + 1)] > 0.8 for x in td), nome + ': revelacao sem clarao')
        for abre in (None, (CC.MACRO, 0.55)):
            cs = politica(m, abre, '%s t0=%.1f dur=%.1f' % (nome, t0, dur))
        if t0 == 0.0 and dur == total:
            print('%-44s %5.1f s  %2d planos  tempo %.2f s  drops %s' % (nome[:44], dur, len(cs), CC.tempo(m), [round(x, 1) for x in td]))
if PARTE == 1:                                                    # musica inventada: qualquer andamento, sem drop, varios drops, sem batida, buraco na batida, janela no meio
    rnd = np.random.default_rng(23)
    for i in range(400):
        bpm, dur = rnd.uniform(55, 200), rnd.choice([6, 15, 17, 30, 60, 150, 360]); p = 60 / bpm; ini = -rnd.uniform(0, 40)
        b = list(np.arange(ini, dur + rnd.uniform(-3, 20), p)) if i % 10 else []
        if i % 7 == 0 and len(b) > 60: del b[20:45]
        nd = i % 5; dr = sorted(float(b[int(k)]) for k in rnd.integers(0, len(b), nd)) if b else []
        secoes = [(ini, dr[0] if dr else dur, 'build')] + [(a, z, 'drop') for a, z in zip(dr, dr[1:] + [dur])]
        m = dict(dur=float(dur), batidas=[float(x) for x in b], tempos1=[float(x) for x in b[::4]], frases=[float(x) for x in b[::16]], passo=p if b else 0.5, secoes=secoes)
        for abre in (None, (CC.MACRO, 0.6)): politica(m, abre, 'inventada %d bpm=%.0f dur=%d drops=%s' % (i, bpm, dur, [round(x, 1) for x in dr]))
confere(set(corrigidas) <= {'Freaky_1__Sample'} and (DE > 1 or corrigidas), 'so a Freaky 1 deveria ter a grade corrigida: %s' % corrigidas)
for n, k in mortos.items():
    if k: print('sem variacao na faixa inteira: %-44s %s' % (n[:44], ' '.join(k)))
print('teste_capa: %d ok, %d falhas' % (ok, falhas)); sys.exit(1 if falhas else 0)
