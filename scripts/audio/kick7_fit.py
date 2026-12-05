# KICK7 (2026-12-05): treina o classificador de candidatos do kick2 SO no TREINO do GT1, escolhe modelo/limiar/gap SO na VALIDACAO,
# e (com --teste) reporta o TESTE uma vez. Negativos explicitos: acompanhamento sozinho (acc_*). EXPERIMENT. numpy puro.
# blender -b --factory-startup --python scripts/audio/kick7_fit.py -- [pool|fit|teste]
import sys, os, json, glob, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import kick2
import gt1_baseline as GB

ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; FE = ROOT + 'lab/kick7/feat/'; OUTJ = ROOT + 'assets/audio/bench/kick2.json'
KL = ('kick', 'kick_soft', 'kick_808'); TOL = .05


def load(split):
    out = []
    for f in sorted(glob.glob(GT + 'gt1_%s_*_[0-9][0-9].json' % split)):
        J = json.load(open(f)); fid = J['arquivo'][:-4]; d = np.load(FE + fid + '.npz'); a = np.load(FE + 'acc_' + fid + '.npz')
        out.append(dict(J=J, t=d['t'], F=d['F'], names=list(d['names']), ta=a['t'], Fa=a['F']))
    return out


def label(t, J, off=0.0, tol=TOL):
    """Positivo = candidato mais proximo de cada kick do gabarito (1-1, +-tol). y: 0/1; lab: rotulo; err: t-gt."""
    G = sorted((tt, l) for l in KL for tt in J['rotulos'].get(l, [])); y = np.zeros(len(t)); lab = np.array([''] * len(t), object); err = np.full(len(t), np.nan)
    tc = t - off; hit = 0
    for g, l in G:
        j = np.searchsorted(tc, g); best = None
        for k in (j - 1, j, j + 1):
            if 0 <= k < len(tc) and y[k] == 0 and abs(tc[k] - g) <= tol and (best is None or abs(tc[k] - g) < abs(tc[best] - g)): best = k
        if best is not None: y[best] = 1; lab[best] = l; err[best] = (tc[best] - g) * 1000; hit += 1
    return y, lab, err, hit, len(G)


# ---------------- GBDT (histograma, numpy) ----------------
def make_bins(X, nb=32):
    return [np.unique(np.quantile(X[:, j], np.linspace(0, 1, nb + 1)[1:-1])) for j in range(X.shape[1])]

def binize(X, edges):
    return np.stack([np.searchsorted(e, X[:, j], side='left') for j, e in enumerate(edges)], 1).astype(np.int16)

def fit_gbdt(X, y, w, ntree=200, depth=3, lr=.1, lam=1.0, minh=5.0, nb=32, colsample=1.0, seed=0):
    rng = np.random.default_rng(seed); edges = make_bins(X, nb); Bn = binize(X, edges); nbins = [len(e) + 1 for e in edges]
    p0 = np.clip(np.average(y, weights=w), 1e-3, 1 - 1e-3); base = float(np.log(p0 / (1 - p0))); z = np.full(len(y), base); trees = []
    for it in range(ntree):
        p = 1 / (1 + np.exp(-z)); g = (p - y) * w; h = p * (1 - p) * w; nodes = []; feats = np.arange(X.shape[1])
        if colsample < 1: feats = rng.choice(feats, max(1, int(colsample * len(feats))), replace=False)
        def build(idx, d):
            G, H = g[idx].sum(), h[idx].sum(); me = len(nodes); nodes.append(None)
            best = (0.0, None)
            if d < depth and len(idx) > 20:
                for j in feats:
                    b = Bn[idx, j]; gs = np.bincount(b, g[idx], nbins[j]); hs = np.bincount(b, h[idx], nbins[j]); GL = np.cumsum(gs)[:-1]; HL = np.cumsum(hs)[:-1]
                    GR = G - GL; HR = H - HL; ok = (HL >= minh) & (HR >= minh)
                    if not ok.any(): continue
                    gain = np.where(ok, GL ** 2 / (HL + lam) + GR ** 2 / (HR + lam) - G ** 2 / (H + lam), -1)
                    k = int(np.argmax(gain))
                    if gain[k] > best[0]: best = (gain[k], (j, k))
            if best[1] is None: nodes[me] = ['leaf', float(-G / (H + lam))]; return me
            j, k = best[1]; m = Bn[idx, j] <= k; L = build(idx[m], d + 1); R = build(idx[~m], d + 1)
            nodes[me] = [int(j), float(edges[j][k]), L, R]; return me
        build(np.arange(len(y)), 0); M = dict(base=0.0, lr=lr, trees=[nodes]); z += kick2.gbdt_predict(X, M); trees.append(nodes)
    return dict(tipo='gbdt', base=base, lr=lr, trees=trees)


def fit_logit(X, y, w, l2=1.0, it=30):
    mu = X.mean(0); sd = X.std(0) + 1e-6; Z = (X - mu) / sd; Z1 = np.hstack([Z, np.ones((len(Z), 1))]); b = np.zeros(Z1.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(Z1 @ b, -30, 30))); W = w * p * (1 - p); Hm = Z1.T @ (Z1 * W[:, None]) + l2 * np.eye(len(b)); gr = Z1.T @ ((p - y) * w) + l2 * b
        b -= np.linalg.solve(Hm, gr)
    return dict(tipo='logit', mu=mu.tolist(), sd=sd.tolist(), w=b[:-1].tolist(), b=float(b[-1]))


def detect_from_cache(D, nm, thr, gap, off, acc=False):
    t = D['ta'] if acc else D['t']
    if len(t) == 0: return np.zeros(0)
    p = D['PA' if acc else 'P'][nm]; k = kick2.nms(t, p, thr, gap); return t[k] - off


def evaluate(Ds, nm, thr, gap, off, keys=True):
    tot = {}; accr = []
    for D in Ds:
        J = D['J']; pred = {'kick': sorted(detect_from_cache(D, nm, thr, gap, off).tolist()), 'snare': [], 'hat': []}
        for tol in (.05, .033):
            e = GB.eval_file(J, pred, tol); e['lab'] = {l: v for l, v in e['lab'].items() if l in KL}; e['fp'] = {'kick': e['fp']['kick']}
            ks = ('todos',) + (('genero:' + J['genero'], 'nivel:%+d' % J['bateria_rel_db'], 'acc:' + J['acompanhamento']) if keys else ())
            for key in ks: GB.add(tot.setdefault((tol, key), dict(lab={}, fp={})), e)
        accr.append(len(detect_from_cache(D, nm, thr, gap, off, acc=True)) / (J['dur_s'] / 60))
    S = {'%s|tol%d' % (key, round(tol * 1000)): GB.summarize(acc) for (tol, key), acc in tot.items()}
    for k in S: S[k] = {kk: v for kk, v in S[k].items() if kk in ('grupo_kick', 'recall_por_rotulo')}
    S['acc_kicks_por_min'] = round(float(np.mean(accr)), 1); return S


def stack(Ds, off, use_acc=True, key=None):
    """key=None -> atributos F; key='C' -> [F, contexto C] (estagio 2)."""
    X, Y, L = [], [], []
    for D in Ds:
        y, lab, _, _, _ = label(D['t'], D['J'], off); X.append(D['F'] if key is None else np.hstack([D['F'], D['C']])); Y.append(y); L.append(lab)
        if use_acc and len(D['ta']):
            X.append(D['Fa'] if key is None else np.hstack([D['Fa'], D['Ca']])); Y.append(np.zeros(len(D['ta']))); L.append(np.array([''] * len(D['ta']), object))
    X = np.vstack(X); return X, np.concatenate(Y), np.ones(len(X)), np.concatenate(L)


def apply_models(Ds, P):
    """p1 (estagio 1), contexto e p2 (estagio 2) com os modelos finais, em mix e acompanhamento."""
    for D in Ds:
        D.setdefault('P', {}); D.setdefault('PA', {})
        for acc in (False, True):
            t, F = (D['ta'], D['Fa']) if acc else (D['t'], D['F']); p1 = kick2.score(F, P['modelo']); C = kick2.context(t, p1)
            D['PA' if acc else 'P']['s1'] = p1
            if P.get('modelo2'): D['PA' if acc else 'P']['s2'] = kick2.score(np.hstack([F, C]), P['modelo2'])


def pool_report(tr):
    errs = []; hit = n = 0; per = {}
    for D in tr:
        y, lab, err, h, g = label(D['t'], D['J']); errs += list(err[y == 1]); hit += h; n += g
        for l in KL:
            gl = D['J']['rotulos'].get(l, []); ok = sum(1 for q in lab if q == l); per.setdefault(l, [0, 0]); per[l][0] += ok; per[l][1] += len(gl)
    off = float(np.median(errs)) / 1000; ncand = sum(len(D['t']) for D in tr) / sum(D['J']['dur_s'] for D in tr)
    print('POOL treino: recall +-50ms %.3f (%d/%d) | por rotulo %s | candidatos/s %.1f | offset mediano %.1f ms' % (hit / n, hit, n, {l: round(v[0] / max(1, v[1]), 3) for l, v in per.items()}, ncand, off * 1000), flush=True)
    return off


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; mode = a[0] if a else 'fit'
    tr = load('treino'); names = tr[0]['names']; print('treino', len(tr), 'atributos', len(names), flush=True)
    off = pool_report(tr)
    if mode == 'pool': return
    va = load('validacao'); S1 = dict(ntree=300, depth=4, lr=.1); S2 = dict(ntree=200, depth=3, lr=.1)
    X, Y, W, _ = stack(tr, off); print('amostras treino', len(Y), 'positivos', int(Y.sum()), flush=True)
    t0 = time.time(); M1 = fit_gbdt(X, Y, W, **S1); print('estagio 1 (todo o treino) %.0fs' % (time.time() - t0), flush=True)
    # p1 FORA DA DOBRA no treino (dobra = faixa de acompanhamento), para o estagio 2 nao aprender com p1 otimista
    for fold in sorted({D['J']['acompanhamento'] for D in tr}):
        inn = [D for D in tr if D['J']['acompanhamento'] != fold]; out = [D for D in tr if D['J']['acompanhamento'] == fold]
        Xf, Yf, Wf, _ = stack(inn, off); Mf = fit_gbdt(Xf, Yf, Wf, **S1)
        for D in out:
            for acc in (False, True):
                t, F = (D['ta'], D['Fa']) if acc else (D['t'], D['F']); D['Ca' if acc else 'C'] = kick2.context(t, kick2.score(F, Mf))
        print('dobra', fold, 'ok', flush=True)
    X2, Y2, W2, _ = stack(tr, off, key='C'); t0 = time.time(); M2 = fit_gbdt(X2, Y2, W2, **S2); print('estagio 2 %.0fs' % (time.time() - t0), flush=True)
    P = dict(modelo=M1, modelo2=M2); apply_models(va, P)
    best = None; table = []
    for nm in ('s1', 's2'):
        for gap in (.06, .09):
            for thr in (.5, .6, .7, .8, .85, .9, .93, .95, .97):
                S = evaluate(va, nm, thr, gap, off, keys=False); k = S['todos|tol50']['grupo_kick']; ar = S['acc_kicks_por_min']
                table.append((nm, gap, thr, k['f1'], k['prec'], k['rec'], ar)); key = (ar <= 5.0, k['f1'])
                if best is None or key > best[0]: best = (key, nm, gap, thr)
                print('VAL %-3s gap %.2f thr %.2f  F1 %.3f (P %.3f R %.3f)  acc %.1f/min' % (nm, gap, thr, k['f1'], k['prec'], k['rec'], ar), flush=True)
    _, nm, gap, thr = best; print('ESCOLHIDO (validacao):', nm, gap, thr, flush=True)
    Xp, Yp, Wp, Lp = stack(tr, off, use_acc=False); m = Yp == 1; m8 = fit_logit(Xp[m], (Lp[m] == 'kick_808').astype(float), np.ones(m.sum()))
    p8 = kick2.score(Xp[m], m8); print('808: acerto do rotulo no treino %.3f (n808 %d de %d)' % (float(np.mean((p8 >= .5) == (Lp[m] == 'kick_808'))), int((Lp[m] == 'kick_808').sum()), int(m.sum())), flush=True)
    Sva = evaluate(va, nm, thr, gap, off)
    P = dict(versao='kick2-v2', status='EXPERIMENT', data='2026-12-05', origem='KICK7: treino GT1 (96 + acompanhamento sozinho), escolha na validacao GT1 (24)',
             pool=kick2.POOL, feat_names=names, ctx_names=kick2.CTX_NAMES, offset_s=off, limiar=thr, gap_s=gap, modelo=M1, modelo2=M2 if nm == 's2' else None,
             modelo_808=m8, limiar_808=.5, escolha=dict(estagio=nm, val=Sva['todos|tol50'], val_acc_min=Sva['acc_kicks_por_min']))
    json.dump(P, open(OUTJ, 'w')); json.dump(dict(tabela_validacao=table, validacao=Sva), open(ROOT + 'lab/kick7/val_report.json', 'w'), indent=1)
    print('salvo', OUTJ, flush=True)


def teste():
    P = json.load(open(OUTJ)); te = load('teste'); apply_models(te, P); nm = 's2' if P.get('modelo2') else 's1'
    S = evaluate(te, nm, P['limiar'], P['gap_s'], P['offset_s'])
    for tn in sorted({D['J']['acompanhamento'] for D in te}):
        r = [len(detect_from_cache(D, nm, P['limiar'], P['gap_s'], P['offset_s'], acc=True)) / (D['J']['dur_s'] / 60) for D in te if D['J']['acompanhamento'] == tn]
        S['acc_kicks_por_min:' + tn] = round(float(np.mean(r)), 1)
    # rotulo 808 nos acertos
    json.dump(S, open(GT + 'kick7_teste.json', 'w'), indent=1)
    for k in sorted(S):
        if isinstance(S[k], dict) and k.endswith('tol50'): print('TESTE %-18s F1 %.3f (P %.3f R %.3f) n %d fp %d err %s' % (k, S[k]['grupo_kick']['f1'], S[k]['grupo_kick']['prec'], S[k]['grupo_kick']['rec'], S[k]['grupo_kick']['n'], S[k]['grupo_kick']['fp'], S[k]['grupo_kick']['err_med_ms']))
    print('TESTE F1 +-33:', S['todos|tol33']['grupo_kick']); print('TESTE recall por rotulo:', S['todos|tol50']['recall_por_rotulo'])
    print('TESTE acc:', {k: v for k, v in S.items() if k.startswith('acc')})


if __name__ == '__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--') + 1:2 + sys.argv.index('--')] == ['teste']: teste()
    else: main()
