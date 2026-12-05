# SNARE2 fit (2026-12-05): treina SO no treino do GT1, escolhe SO na validacao, reporta o TESTE uma vez (--teste). EXPERIMENT. numpy puro.
# blender -b --factory-startup --python scripts/audio/snare2_fit.py -- fit | teste
# Camada 1 = backbeat/clap (freq + logica de barra); camada 2 = fills/rolls/clap_offbeat/ghost + build-ups. Kicks: tuned4 (ctx) ou EXATOS do GT1 (teto).
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import snare2
import gt1_baseline as GB
from eval_onsets import match
ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; C0 = ROOT + 'lab/snare2/'; OUTJ = ROOT + 'assets/audio/bench/snare2.json'
FAM = {'snare_backbeat': 'bb', 'clap': 'bb', 'snare_fill': 'fill', 'snare_roll': 'fill', 'clap_offbeat': 'cof', 'ghost': 'ghost',
       'tom': 'ign', 'rim': 'ign', 'ride': 'ign', 'crash': 'ign', 'hat_pedal': 'ign'}
LIMG = ('bb', 'fill', 'cof', 'ghost', 'ign', 'neg'); TOL = .035


def load(split):
    out = []
    for f in sorted(glob.glob(GT + 'gt1_%s_*_[0-9][0-9].json' % split)):
        J = json.load(open(f)); fid = J['arquivo'][:-4]; d = np.load(C0 + 'feat/%s.npz' % fid); cx = json.load(open(C0 + 'ctx/%s.json' % fid))
        out.append(dict(J=J, fid=fid, t=d['t'], FA=d['F'], names=list(d['names']), beats=np.array(cx['beats']), kicks=np.array(cx['kicks'])))
    return out


def gt_kicks(J):
    return np.sort(np.array([t for l in ('kick', 'kick_soft', 'kick_808') for t in J['rotulos'].get(l, [])]))


def label(t, J, off):
    G = sorted((tt, FAM[l]) for l in FAM for tt in J['rotulos'].get(l, [])); lab = np.array(['neg'] * len(t), object); best = np.full(len(t), TOL + 1.0)
    if not G: return lab, np.full(len(t), np.nan)
    gt = np.array([g for g, _ in G]); tc = t - off; err = np.full(len(t), np.nan)
    for i, x in enumerate(tc):
        j = np.searchsorted(gt, x); c = [k for k in (j - 1, j) if 0 <= k < len(gt)]; k = min(c, key=lambda k: abs(gt[k] - x))
        if abs(gt[k] - x) <= TOL: lab[i] = G[k][1]; err[i] = (tc[i] - gt[k]) * 1000
    return lab, err


def fit_gbdt(X, y, w, ntree=200, depth=3, lr=.1, lam=1.0, minh=5.0, nb=32, seed=0):
    edges = [np.unique(np.quantile(X[:, j], np.linspace(0, 1, nb + 1)[1:-1])) for j in range(X.shape[1])]
    Bn = np.stack([np.searchsorted(e, X[:, j], side='left') for j, e in enumerate(edges)], 1).astype(np.int16); nbins = [len(e) + 1 for e in edges]
    p0 = np.clip(np.average(y, weights=w), 1e-3, 1 - 1e-3); base = float(np.log(p0 / (1 - p0))); z = np.full(len(y), base); trees = []
    for it in range(ntree):
        p = 1 / (1 + np.exp(-z)); g = (p - y) * w; h = p * (1 - p) * w; nodes = []
        def build(idx, d):
            G, H = g[idx].sum(), h[idx].sum(); me = len(nodes); nodes.append(None); best = (0.0, None)
            if d < depth and len(idx) > 20:
                for j in range(X.shape[1]):
                    b = Bn[idx, j]; gs = np.bincount(b, g[idx], nbins[j]); hs = np.bincount(b, h[idx], nbins[j]); GL = np.cumsum(gs)[:-1]; HL = np.cumsum(hs)[:-1]
                    GR = G - GL; HR = H - HL; ok = (HL >= minh) & (HR >= minh)
                    if not ok.any(): continue
                    gain = np.where(ok, GL ** 2 / (HL + lam) + GR ** 2 / (HR + lam) - G ** 2 / (H + lam), -1); k = int(np.argmax(gain))
                    if gain[k] > best[0]: best = (gain[k], (j, k))
            if best[1] is None: nodes[me] = ['leaf', float(-G / (H + lam))]; return me
            j, k = best[1]; m = Bn[idx, j] <= k; Lc = build(idx[m], d + 1); Rc = build(idx[~m], d + 1); nodes[me] = [int(j), float(edges[j][k]), Lc, Rc]; return me
        build(np.arange(len(y)), 0); z += snare2.gbdt_predict(X, dict(base=0.0, lr=lr, trees=[nodes])); trees.append(nodes)
    return dict(tipo='gbdt', base=base, lr=lr, trees=trees)


def stack(Ds, key):
    return np.concatenate([d[key] for d in Ds]) if Ds else np.zeros(0)


def target(lab, kind):
    y = np.zeros(len(lab)); w = np.ones(len(lab))
    if kind == 'A': y[np.isin(lab, ('bb', 'fill', 'cof'))] = 1; w[np.isin(lab, ('ign', 'ghost'))] = 0
    else:
        y[lab == kind] = 1; w[lab == 'ign'] = 0
        if kind != 'ghost': w[lab == 'ghost'] = 0
    return y, w


def prep_labels(Ds, off):
    for d in Ds: d['lab'], d['err'] = label(d['t'], d['J'], off)


def folds(Ds, k=4):
    return [[d for i, d in enumerate(Ds) if i % k == f] for f in range(k)]


def stageB(Ds, MA, kick_src, oof=None):
    for i, d in enumerate(Ds):
        pA = oof[d['fid']] if oof is not None else snare2.score(d['FA'], MA)
        kk = gt_kicks(d['J']) if kick_src == 'gt' else d['kicks']; d['pA'] = pA
        d['FB'], _ = snare2.features_b(d['t'], pA, d['FA'], d['names'], d['beats'], kk)


def make_pred(d, P, th, off, layer2=True):
    """Eventos de um arquivo a partir de FB com os modelos P e limiares th. Retorna lista de eventos."""
    FB = d['FB']; t = d['t'] - off
    if len(t) == 0: return []
    pb = d.get('_pb');
    ev = []
    pbb, pfi, pco, pgh = d['_p']['bb'], d['_p']['fill'], d['_p']['cof'], d['_p']['ghost']
    for i in range(len(t)):
        if pbb[i] >= th['bb']: ev.append(dict(t=float(t[i]), rotulo='snare_backbeat', p=float(pbb[i]), camada=1))
        elif layer2:
            r, lab = max((pfi[i] / th['fill'], 'snare_fill'), (pco[i] / th['cof'], 'clap_offbeat'), (pgh[i] / th['ghost'], 'ghost'))
            if r >= 1.0 and d['pA'][i] >= th['pA2']: ev.append(dict(t=float(t[i]), rotulo=lab, p=float(max(pfi[i], pco[i], pgh[i])), camada=2))
    ev.sort(key=lambda e: e['t']); out = []
    for e in ev:
        if out and e['t'] - out[-1]['t'] < th['gap_s']:
            if e['p'] > out[-1]['p']: out[-1] = e
        else: out.append(e)
    return out


def to_pred(ev, rolls_in=None):
    return {'snare': sorted(e['t'] for e in ev if e['rotulo'] != 'ghost' or True), 'kick': [], 'hat': []}


def score_models(Ds, M):
    for d in Ds:
        d['_p'] = {k: snare2.score(d['FB'], M[k]) if len(d['FB']) else np.zeros(0) for k in ('bb', 'fill', 'cof', 'ghost')}


def evaluate(Ds, th, off, layer2=True, only=None, tol=.05, bu=None):
    acc = {}
    for d in Ds:
        ev = make_pred(d, None, th, off, layer2)
        if only: ev = [e for e in ev if e['rotulo'] in only]
        e = GB.eval_file(d['J'], to_pred(ev), tol)
        for key in ('todos', 'genero:' + d['J']['genero'], 'nivel:%+d' % d['J']['bateria_rel_db'], 'acc:' + d['J']['acompanhamento']):
            GB.add(acc.setdefault(key, dict(lab={}, fp={})), e)
    return {k: GB.summarize(v) for k, v in acc.items()}


def buildup_eval(Ds, th, off, Q, P):
    """Build-up: inicio a +-1 compasso do GT (buildup ou virada). P/R/F1 sobre todos os arquivos."""
    tp = fn = fp = 0; terr = []
    for d in Ds:
        ev = make_pred(d, None, th, off, True); J = d['J']; bars = np.median(np.diff(J['downbeats_s'])) if len(J['downbeats_s']) > 1 else 2.0
        P2 = dict(buildup=Q); det = snare2.find_buildups(ev, d['beats'], P2); gt = [s for s in J['secoes'] if s['tipo'] == 'buildup']
        used = set()
        for g in gt:
            hit = [i for i, b in enumerate(det) if abs(b['ini'] - g['ini']) <= bars and i not in used]
            if hit: i = min(hit, key=lambda i: abs(det[i]['ini'] - g['ini'])); used.add(i); tp += 1; terr.append(det[i]['ini'] - g['ini'])
            else: fn += 1
        fp += len(det) - len(used)
    p = tp / max(1, tp + fp); r = tp / max(1, tp + fn); return dict(prec=round(p, 3), rec=round(r, 3), f1=round(2 * p * r / max(1e-9, p + r), 3), tp=tp, fp=fp, fn=fn, err_med_s=round(float(np.median(terr)), 2) if terr else None)


def pool_recall(Ds, off):
    n = tp = 0
    for d in Ds:
        for l in ('snare_backbeat', 'clap', 'snare_fill', 'snare_roll', 'clap_offbeat'):
            for g in d['J']['rotulos'].get(l, []): n += 1; tp += int(np.any(np.abs(d['t'] - off - g) <= TOL))
    return tp / max(1, n)


def main():
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'fit'; t0 = time.time()
    tr, va, te = load('treino'), load('validacao'), (load('teste') if mode == 'teste' else [])
    off = 0.0
    prep_labels(tr, 0.0); e = stack(tr, 'err'); off = float(np.nanmedian(e)) / 1000; print('offset de tempo (mediana) %.1f ms' % (off * 1000), flush=True)
    for D in (tr, va, te): prep_labels(D, off)
    print('recall do pool (+-35 ms): treino %.3f val %.3f' % (pool_recall(tr, off), pool_recall(va, off)), '| cands/s %.1f' % (sum(len(d['t']) for d in tr) / sum(d['J']['dur_s'] for d in tr)), flush=True)
    if mode == 'fit':
        Xa = stack(tr, 'FA'); lab = stack(tr, 'lab'); ya, wa = target(lab, 'A'); res = {}
        best = None
        for cfgA in (dict(ntree=150, depth=3, lr=.1), dict(ntree=300, depth=4, lr=.08)):
            MA = fit_gbdt(Xa, ya, wa, **cfgA)
            # out-of-fold pA no treino (estagio B nao pode ver pA superajustado)
            oof = {}
            for f, grp in enumerate(folds(tr)):
                rest = [d for d in tr if d not in grp]; Mf = fit_gbdt(stack(rest, 'FA'), *target(stack(rest, 'lab'), 'A'), **cfgA)
                for d in grp: oof[d['fid']] = snare2.score(d['FA'], Mf)
            stageB(tr, MA, 'tuned4', oof); stageB(va, MA, 'tuned4')
            Xb = stack(tr, 'FB'); lb = stack(tr, 'lab')
            for cfgB in (dict(ntree=150, depth=3, lr=.08), dict(ntree=250, depth=4, lr=.06)):
                M = {'A': MA}
                for k in ('bb', 'fill', 'cof', 'ghost'): M[k] = fit_gbdt(Xb, *target(lb, k), **cfgB)
                score_models(va, M); sc = {}
                for tb in (.3, .4, .5, .6):
                    th = dict(bb=tb, fill=.5, cof=.5, ghost=.5, pA2=.0, gap_s=.04); R = evaluate(va, th, off, layer2=False)['todos']['caixa_backbeat']; sc[tb] = R['f1']
                tbb = max(sc, key=sc.get); print('cfgA', cfgA['depth'], 'cfgB', cfgB['depth'], 'val bb F1 por limiar', sc, '| t %.0fs' % (time.time() - t0), flush=True)
                if best is None or sc[tbb] > best[0]: best = (sc[tbb], cfgA, cfgB, M, tbb)
        f1v, cfgA, cfgB, M, tbb = best; print('ESCOLHA (val):', f1v, cfgA, cfgB, 'th_bb', tbb, flush=True)
        # recalcula FB/pA da validacao com o MA escolhido ja esta feito para o ultimo; refaz para o melhor
        MA = M['A']; stageB(va, MA, 'tuned4'); score_models(va, M)
        # camada 2: limiares na validacao (F1 fills_rolls com camada 1 fixa; clap_offbeat/ghost pelo recall/precisao no total)
        bestL2 = None
        for tf in (.2, .3, .4, .5, .6):
            for pa2 in (0.0, .3, .5):
                th = dict(bb=tbb, fill=tf, cof=tf, ghost=.7, pA2=pa2, gap_s=.04); S = evaluate(va, th, off)['todos']; v = S['fills_rolls']['f1'] + .5 * S['caixa_backbeat']['f1']
                if bestL2 is None or v > bestL2[0]: bestL2 = (v, th, S['fills_rolls']['f1'], S['caixa_backbeat']['f1'])
        th = bestL2[1]; print('camada 2 (val): fills F1 %.3f | backbeat F1 (com camada 2) %.3f' % (bestL2[2], bestL2[3]), th, flush=True)
        # build-up (val): d_min, len_min
        bq = None
        for dm in (1.5, 2.0, 2.5, 3.0, 4.0):
            for lm in (3, 4, 6, 8):
                Q = dict(d_min=dm, len_min=lm); R = buildup_eval(va, th, off, Q, None)
                if bq is None or R['f1'] > bq[0]: bq = (R['f1'], Q, R)
        print('build-up (val)', bq, flush=True)
        P = dict(versao='snare2-v1', t_offset_s=off, thr=th, buildup=bq[1], A=M['A'], bb=M['bb'], fill=M['fill'], cof=M['cof'], ghost=M['ghost'], cfgA=cfgA, cfgB=cfgB,
                 nomes_A=snare2.NAMES_A, nomes_B=snare2.NAMES_B, escolha_val=dict(bb_f1=f1v, th_bb=tbb, fills=bestL2[2], buildup=bq[2]))
        json.dump(P, open(OUTJ, 'w')); print('salvo', OUTJ, '| %.0fs' % (time.time() - t0)); return
    # ---- TESTE (uma vez) ----
    P = json.load(open(OUTJ)); th = P['thr']; off = P['t_offset_s']; M = {k: P[k] for k in ('A', 'bb', 'fill', 'cof', 'ghost')}; rep = {}
    for ks in ('tuned4', 'gt'):
        stageB(te, M['A'], ks); score_models(te, M)
        L1 = evaluate(te, th, off, layer2=False); L12 = evaluate(te, th, off, layer2=True)
        rep[ks] = dict(camada1=L1, camadas12=L12, buildup=buildup_eval(te, th, off, P['buildup'], None))
        print('KICKS', ks, '| camada1 backbeat F1', L1['todos']['caixa_backbeat'], '| +camada2 backbeat', L12['todos']['caixa_backbeat'], 'fills', L12['todos']['fills_rolls'], '| buildup', rep[ks]['buildup'], flush=True)
        L12_33 = evaluate(te, th, off, layer2=True, tol=.033); rep[ks]['tol33'] = {k: L12_33['todos'][k] for k in ('caixa_backbeat', 'fills_rolls')}
        print('   por rotulo (camadas 1+2):', {l: (d['rec'], d['n']) for l, d in L12['todos']['recall_por_rotulo'].items()})
        for k in sorted(L12):
            print('   %-14s backbeat %.3f fills %.3f (n %d / %d)' % (k, L12[k]['caixa_backbeat']['f1'], L12[k]['fills_rolls']['f1'], L12[k]['caixa_backbeat']['n'], L12[k]['fills_rolls']['n']))
    json.dump(rep, open(GT + 'snare2_teste.json', 'w'), indent=1); print('salvo', GT + 'snare2_teste.json')


if __name__ == '__main__':
    main()
