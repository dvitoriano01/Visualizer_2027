# HAT2 fit (2026-12-05): treina SO no treino do GT1, escolhe SO na validacao, reporta o TESTE uma vez (--teste). EXPERIMENT. numpy puro.
# blender -b --factory-startup --python scripts/audio/hat2_fit.py -- fit | teste
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import hat2, snare2
import gt1_baseline as GB
from snare2_fit import fit_gbdt
ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; C0 = ROOT + 'lab/hat2/'; CB = ROOT + 'lab/snare2/ctx/'; OUTJ = ROOT + 'assets/audio/bench/hat2.json'
FAM = {'hat_closed': 'closed', 'hat_open': 'open', 'hat_roll': 'roll', 'hat_pedal': 'ign', 'ride': 'ign', 'crash': 'ign'}   # neutros (metrica): peso 0; o resto = negativo
TOL = .035


def load(split):
    out = []
    for f in sorted(glob.glob(GT + 'gt1_%s_*_[0-9][0-9].json' % split)):
        J = json.load(open(f)); fid = J['arquivo'][:-4]; d = np.load(C0 + 'feat/%s.npz' % fid); cx = json.load(open(CB + '%s.json' % fid))
        out.append(dict(J=J, fid=fid, t=d['t'], FA=d['F'], beats=np.array(cx['beats'])))
    return out


def label(t, J, off):
    """1 candidato por hat verdadeiro (o mais proximo a +-35 ms) = positivo; os demais candidatos dentro da tolerancia = ign (duplicata, peso 0); resto = neg."""
    G = sorted((tt, FAM[l]) for l in FAM for tt in J['rotulos'].get(l, [])); lab = np.array(['neg'] * len(t), object); err = np.full(len(t), np.nan)
    if not G: return lab, err
    gt = np.array([g for g, _ in G]); tc = t - off
    for i, x in enumerate(tc):   # candidato perto de algum gabarito: ign por padrao
        j = np.searchsorted(gt, x); c = [k for k in (j - 1, j) if 0 <= k < len(gt)]; k = min(c, key=lambda k: abs(gt[k] - x))
        if abs(gt[k] - x) <= TOL: lab[i] = 'ign'
    for k, (g, l) in enumerate(G):   # o candidato mais proximo de cada hat verdadeiro recebe o rotulo
        j = np.searchsorted(tc, g); c = [m for m in (j - 1, j) if 0 <= m < len(tc)]
        if not c: continue
        m = min(c, key=lambda m: abs(tc[m] - g))
        if abs(tc[m] - g) <= TOL and lab[m] == 'ign': lab[m] = l; err[m] = (tc[m] - g) * 1000
    return lab, err


def stack(Ds, key): return np.concatenate([d[key] for d in Ds])


def target(lab, kind):
    y = np.zeros(len(lab)); w = np.ones(len(lab)); hat = np.isin(lab, ('closed', 'open', 'roll'))
    if kind == 'det': y[hat] = 1; w[lab == 'ign'] = 0
    else:
        y[lab == kind] = 1; w[~hat] = 0   # so entre hats verdadeiros
    return y, w


def stageB(Ds, oof=None, MA=None, use_beats=True):
    for d in Ds:
        d['pA'] = oof[d['fid']] if oof is not None else snare2.score(d['FA'], MA)
        d['FB'], _ = hat2.features_b(d['t'], d['pA'], d['beats'] if use_beats else None); d['X'] = np.concatenate([d['FA'], d['FB']], 1)


def score_models(Ds, M):
    for d in Ds: d['_p'] = {k: snare2.score(d['X'], M[k]) for k in ('det', 'open', 'roll')}


def events(d, th, off):
    return hat2.events_from(d['t'], d['_p']['det'], d['_p']['open'], d['_p']['roll'], th, off)


def evaluate(Ds, th, off, tol=.05):
    acc = {}
    for d in Ds:
        ev = events(d, th, off); e = GB.eval_file(d['J'], {'hat': [x['t'] for x in ev], 'kick': [], 'snare': []}, tol)
        for key in ('todos', 'genero:' + d['J']['genero'], 'nivel:%+d' % d['J']['bateria_rel_db'], 'acc:' + d['J']['acompanhamento']):
            GB.add(acc.setdefault(key, dict(lab={}, fp={})), e)
    return {k: GB.summarize(v) for k, v in acc.items()}


def label_acc(Ds, th, off):
    """Dos hats detectados que casam com um hat verdadeiro (+-50 ms): matriz verdade x rotulo previsto."""
    from eval_onsets import match
    cm = {a: {b: 0 for b in ('hat_closed', 'hat_open', 'hat_roll')} for a in ('hat_closed', 'hat_open', 'hat_roll')}
    for d in Ds:
        ev = events(d, th, off); R = d['J']['rotulos']; T = sorted((t, l) for l in cm for t in R.get(l, [])); P = [e['t'] for e in ev]
        for i, j in match([t for t, _ in T], P, .05): cm[T[i][1]][ev[j]['rotulo']] += 1
    rec = {a: cm[a][a] / max(1, sum(cm[a].values())) for a in cm}; return cm, rec


def main():
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'fit'; t0 = time.time()
    tr, va, te = load('treino'), load('validacao'), (load('teste') if mode == 'teste' else [])
    for D in (tr, va, te):
        for d in D: d['lab'], d['err'] = label(d['t'], d['J'], 0.0)
    off = float(np.nanmedian(stack(tr, 'err'))) / 1000; print('offset de tempo (mediana, treino) %.1f ms' % (off * 1000), flush=True)
    for D in (tr, va, te):
        for d in D: d['lab'], d['err'] = label(d['t'], d['J'], off)
    pr = lambda D: sum(int(np.isin(d['lab'], ('closed', 'open', 'roll')).sum()) for d in D) / max(1, sum(sum(len(d['J']['rotulos'].get(l, [])) for l in ('hat_closed', 'hat_open', 'hat_roll')) for d in D))
    print('recall do pool (+-35 ms, 1 cand por hat): treino %.3f val %.3f | cands/s %.1f' % (pr(tr), pr(va), sum(len(d['t']) for d in tr) / sum(d['J']['dur_s'] for d in tr)), flush=True)
    if mode == 'fit':
        Xa = stack(tr, 'FA'); lab = stack(tr, 'lab'); ya, wa = target(lab, 'det'); best = None
        for cfgA in (dict(ntree=100, depth=3, lr=.12),):
            MA = fit_gbdt(Xa, ya, wa, **cfgA); oof = {}
            for f in range(4):
                grp = [d for i, d in enumerate(tr) if i % 4 == f]; rest = [d for i, d in enumerate(tr) if i % 4 != f]
                Mf = fit_gbdt(stack(rest, 'FA'), *target(stack(rest, 'lab'), 'det'), **cfgA)
                for d in grp: oof[d['fid']] = snare2.score(d['FA'], Mf)
            print('A ok %.0fs' % (time.time() - t0), flush=True)
            stageB(tr, oof); stageB(va, None, MA); Xb = stack(tr, 'X'); lb = stack(tr, 'lab')
            for cfgB in (dict(ntree=160, depth=3, lr=.1),):
                M = {'A': MA, 'det': fit_gbdt(Xb, *target(lb, 'det'), **cfgB), 'open': fit_gbdt(Xb, *target(lb, 'open'), **cfgB), 'roll': fit_gbdt(Xb, *target(lb, 'roll'), **cfgB)}
                score_models(va, M); sc = {}
                for tb, gp in [(a, b) for a in (.3, .4, .5, .6, .7, .8) for b in (.02, .03, .04)]:
                    th = dict(det=tb, open=.5, roll=.5, gap_s=gp); sc[(tb, gp)] = evaluate(va, th, off)['todos']['grupo_hat']['f1']
                tbb = max(sc, key=sc.get); print('cfgB depth', cfgB['depth'], 'val hat F1 por limiar', sc, '| t %.0fs' % (time.time() - t0), flush=True)
                if best is None or sc[tbb] > best[0]: best = (sc[tbb], cfgA, cfgB, M, tbb)
        f1v, cfgA, cfgB, M, tbb = best; print('ESCOLHA (val):', f1v, cfgA, cfgB, 'th_det', tbb, flush=True)
        tbb, gpp = tbb
        MA = M['A']; stageB(va, None, MA); score_models(va, M)
        bestL = None
        for to in (.3, .4, .5, .6):
            for trr in (.3, .4, .5, .6, .7):
                th = dict(det=tbb, open=to, roll=trr, gap_s=gpp); cm, rec = label_acc(va, th, off); bal = np.mean(list(rec.values()))
                if bestL is None or bal > bestL[0]: bestL = (bal, th, rec)
        th = bestL[1]; print('rotulos (val): recall balanceado %.3f' % bestL[0], bestL[2], th, flush=True)
        S = evaluate(va, th, off)['todos']; print('VAL hat', S['grupo_hat'], flush=True)
        P = dict(versao='hat2-v1', t_offset_s=off, thr=th, A=M['A'], det=M['det'], open=M['open'], roll=M['roll'], cfgA=cfgA, cfgB=cfgB, nomes_A=hat2.NAMES_A, nomes_B=hat2.NAMES_B,
                 escolha_val=dict(hat_f1=f1v, th_det=tbb, rotulos_recall_bal=bestL[0], rec_rot=bestL[2], hat=S['grupo_hat']))
        json.dump(P, open(OUTJ, 'w')); print('salvo', OUTJ, '| %.0fs' % (time.time() - t0)); return
    # ---- TESTE (uma vez) ----
    P = json.load(open(OUTJ)); th = P['thr']; off = P['t_offset_s']; M = {k: P[k] for k in ('A', 'det', 'open', 'roll')}; rep = {}
    for ub, nm in ((True, 'com_grade'), (False, 'sem_grade')):
        for d in te: d['pA'] = None
        stageB(te, None, M['A'], ub); score_models(te, M); S = evaluate(te, th, off); S33 = evaluate(te, th, off, .033)['todos']['grupo_hat']; cm, rec = label_acc(te, th, off)
        rep[nm] = dict(todos=S['todos'], tol33=S33, matriz_rotulos=cm, recall_rotulo_correto=rec, por_chave={k: dict(f1=v['grupo_hat']['f1'], prec=v['grupo_hat']['prec'], rec=v['grupo_hat']['rec'], n=v['grupo_hat']['n']) for k, v in S.items()})
        print('==', nm, '| hat', S['todos']['grupo_hat'], '| ±33ms', S33['f1'], '| rotulo correto', {k: round(v, 3) for k, v in rec.items()})
        print('   por rotulo:', {l: (d['rec'], d['n']) for l, d in S['todos']['recall_por_rotulo'].items() if l.startswith('hat')})
        for k in sorted(S): print('   %-14s hat F1 %.3f (P %.2f R %.2f, n %d)' % (k, S[k]['grupo_hat']['f1'], S[k]['grupo_hat']['prec'], S[k]['grupo_hat']['rec'], S[k]['grupo_hat']['n']))
    json.dump(rep, open(GT + 'hat2_teste.json', 'w'), indent=1); print('salvo', GT + 'hat2_teste.json')


if __name__ == '__main__':
    main()
