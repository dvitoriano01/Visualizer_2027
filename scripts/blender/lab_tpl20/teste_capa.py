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
        for f in ('9x16', '16x9'):
            cs, P, onde = CC.plano(m, f), CC.POLITICA[f], '%s %s t0=%.1f dur=%.1f' % (nome, f, t0, dur)
            ts = [c[0] for c in cs]
            confere(cs[0][:2] == (0.0, 0), onde + ': comeca na principal')
            confere(all(b > a for a, b in zip(ts, ts[1:])) and ts[-1] < dur, onde + ': ordem %s' % ts)
            confere(all(a[1] != b[1] for a, b in zip(cs, cs[1:])), onde + ': corte para a mesma camera')
            for x in td:
                viva = [c for c in cs if c[0] <= x + 1e-6][-1]
                prox = next((c[0] for c in cs if c[0] > x + 1e-6), dur)
                confere(viva[1] == 0 and (prox - x >= P['principal_s'] - 1e-6 or prox == dur), onde + ': principal depois do drop %.2f, proximo %.2f' % (x, prox))
                rap = [c for c in cs if c[2] == 'subida' and x - 8 * m['passo'] - 0.1 <= c[0] < x]
                confere(len(rap) <= len(P['rapidos']), onde + ': cortes rapidos demais')
            grade = m['frases'] + m['tempos1']
            confere(all(min(abs(c[0] - g) for g in grade) < 1e-6 for c in cs if c[2] == 'frase'), onde + ': troca fora da frase')
            if t0 == 0.0 and dur == total:
                print('%-44s %s  %5.1f s  %2d planos  drops %s' % (nome[:44], f, dur, len(cs), [round(x, 1) for x in td]))
confere(set(corrigidas) <= {'Freaky_1__Sample'} and (DE > 1 or corrigidas), 'so a Freaky 1 deveria ter a grade corrigida: %s' % corrigidas)
for n, k in mortos.items():
    if k: print('sem variacao na faixa inteira: %-44s %s' % (n[:44], ' '.join(k)))
print('teste_capa: %d ok, %d falhas' % (ok, falhas)); sys.exit(1 if falhas else 0)
