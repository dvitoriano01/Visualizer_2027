# KICK8 (2026-12-05): VALIDACAO CRUZADA por faixa de acompanhamento em treino+validacao do GT1 (Sweet, Candy, Idaho, LoveMissile) +
# ramos por tipo (kick / 808 / soft) com limiar proprio + recuperacao limitada por grade. EXPERIMENT. numpy puro.
# So Sweet gera trap/808 (BPM 129 no intervalo do trap): os arquivos com 808 sao repartidos entre as 4 dobras (fatia 808 de cada dobra);
# nas dobras != Sweet, o baixo da Sweet aparece no treino da dobra (vazamento de ACOMPANHAMENTO so na fatia 808, documentado).
# blender -b --factory-startup --python scripts/audio/kick8_cv.py -- fold <k> | final | select | teste
import sys, os, json, time, itertools
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import kick2
import kick7_fit as K7

ROOT = K7.ROOT; OUT = ROOT + 'lab/kick8/'; os.makedirs(OUT, exist_ok=True); OUTJ = K7.OUTJ
TRACKS = ('Sweet', 'Candy', 'Idaho', 'LoveMissile'); S1 = dict(ntree=300, depth=4, lr=.1)


def all_files():
    Ds = K7.load('treino') + K7.load('validacao')
    f808 = [D for D in Ds if len(D['J']['rotulos'].get('kick_808', []))]
    for i, D in enumerate(sorted(f808, key=lambda D: D['J']['arquivo'])): D['fold808'] = i % 4
    for D in Ds:
        D['fold'] = D['fold808'] if 'fold808' in D else TRACKS.index(D['J']['acompanhamento'])
    return Ds


def fit_tipo(Ds, off):
    X, Y, W, L = K7.stack(Ds, off, use_acc=False); m = Y == 1; X, L = X[m], L[m]
    return {r: K7.fit_logit(X, (L == r).astype(float), np.ones(len(L))) for r in kick2.RAMOS}


def offset(Ds):
    e = []
    for D in Ds: y, _, err, _, _ = K7.label(D['t'], D['J']); e += list(err[y == 1])
    return float(np.median(e)) / 1000


def fold(k):
    Ds = all_files(); off = offset(Ds); tr = [D for D in Ds if D['fold'] != k]; ho = [D for D in Ds if D['fold'] == k]
    X, Y, W, _ = K7.stack(tr, off); t0 = time.time(); M = K7.fit_gbdt(X, Y, W, **S1); MT = fit_tipo(tr, off); out = {}
    for D in ho:
        fid = D['J']['arquivo'][:-4]
        out[fid] = dict(p=kick2.score(D['F'], M).tolist(), q=kick2.tipo_probs(D['F'], MT).tolist(), pa=kick2.score(D['Fa'], M).tolist(), qa=kick2.tipo_probs(D['Fa'], MT).tolist())
    json.dump(dict(fold=k, off=off, arquivos=out), open(OUT + 'oof_%d.json' % k, 'w')); print('dobra', k, 'treino', len(tr), 'fora', len(ho), '%.0fs' % (time.time() - t0), flush=True)


def final():
    Ds = all_files(); off = offset(Ds); X, Y, W, _ = K7.stack(Ds, off); t0 = time.time(); M = K7.fit_gbdt(X, Y, W, **S1); MT = fit_tipo(Ds, off)
    json.dump(dict(modelo=M, modelo_tipo=MT, offset_s=off, feat_names=Ds[0]['names']), open(OUT + 'final_model.json', 'w')); print('final %.0fs' % (time.time() - t0), flush=True)


def quick_eval(Ds, P, keys=False):
    """F1 do grupo kick (mesma metrica do gt1_baseline) + kicks/min no acompanhamento, com p/q fora da dobra ja em D."""
    tot = {}; accr = []
    for D in Ds:
        J = D['J']; k = kick2.decide(D['t'], D['F'], P, D['p'], D['q'], D['C']); pred = {'kick': sorted((D['t'][k] - P['offset_s']).tolist()), 'snare': [], 'hat': []}
        for tol in ((.05, .033) if keys else (.05,)):
            e = K7.GB.eval_file(J, pred, tol); e['lab'] = {l: v for l, v in e['lab'].items() if l in K7.KL}; e['fp'] = {'kick': e['fp']['kick']}
            ks = ('todos',) + (('genero:' + J['genero'], 'nivel:%+d' % J['bateria_rel_db'], 'acc:' + J['acompanhamento']) if keys else ())
            for key in ks: K7.GB.add(tot.setdefault((tol, key), dict(lab={}, fp={})), e)
        ka = kick2.decide(D['ta'], D['Fa'], P, D['pa'], D['qa'], D['Ca']); accr.append(len(ka) / (J['dur_s'] / 60)); D.setdefault('_acc', {})[J['acompanhamento']] = 1
    S = {'%s|tol%d' % (key, round(tol * 1000)): K7.GB.summarize(acc) for (tol, key), acc in tot.items()}
    for kk in S: S[kk] = {a: v for a, v in S[kk].items() if a in ('grupo_kick', 'recall_por_rotulo')}
    S['acc_kicks_por_min'] = round(float(np.mean(accr)), 2); return S


def attach(Ds, src):
    for D in Ds:
        r = src[D['J']['arquivo'][:-4]]; D['p'] = np.array(r['p']); D['q'] = np.array(r['q']); D['pa'] = np.array(r['pa']); D['qa'] = np.array(r['qa'])
        D['C'] = kick2.context(D['t'], D['p']); D['Ca'] = kick2.context(D['ta'], D['pa']) if len(D['ta']) else np.zeros((0, 9))


def select():
    Ds = all_files(); oof = {}
    for k in range(4): oof.update(json.load(open(OUT + 'oof_%d.json' % k))['arquivos'])
    attach(Ds, oof); off = offset(Ds); names = Ds[0]['names']
    base = dict(feat_names=names, offset_s=off, gap_s=.06, modelo=None, modelo_tipo=None)
    def mk(tn, t8, ts, rec=None):
        return dict(base, ramos=dict(limiar={'kick': tn, 'kick_808': t8, 'kick_soft': ts}, recuperacao=rec))
    res = []; G = (.6, .7, .8, .85, .9, .93, .95, .97)
    # 1) limiar unico (referencia KICK7) e 2) busca por coordenadas dos 3 limiares (comeca do unico), criterio: F1 com acc <= 5/min
    best = None
    for th in G:
        S = quick_eval(Ds, mk(th, th, th)); k = S['todos|tol50']['grupo_kick']; key = (S['acc_kicks_por_min'] <= 5, k['f1'])
        print('VC unico %.2f  F1 %.3f (P %.3f R %.3f) acc %.2f' % (th, k['f1'], k['prec'], k['rec'], S['acc_kicks_por_min']), flush=True)
        if best is None or key > best[0]: best = (key, [th, th, th])
    unico = list(best[1]); cur = list(best[1]); bk = best[0]
    for rnd in range(2):
        for j in range(3):
            for th in (.3, .4, .5, .6, .7, .8, .85, .9, .93, .95, .97, .99):
                c = list(cur); c[j] = th; S = quick_eval(Ds, mk(*c)); k = S['todos|tol50']['grupo_kick']; key = (S['acc_kicks_por_min'] <= 5, k['f1'])
                if key > bk: bk, cur = key, c; print('VC ramos %s  F1 %.3f (P %.3f R %.3f) acc %.2f rec %s' % (c, k['f1'], k['prec'], k['rec'], S['acc_kicks_por_min'], {l: v['rec'] for l, v in S['todos|tol50']['recall_por_rotulo'].items()}), flush=True)
    # 3) recuperacao limitada por grade
    rbest = None
    for rp, rs, rj in itertools.product((.2, .35, .5), (.9, .95, .98), (3.0, 6.0)):
        rec = dict(ativo=True, p=rp, sup=rs, jump=rj); S = quick_eval(Ds, mk(*cur, rec)); k = S['todos|tol50']['grupo_kick']; key = (S['acc_kicks_por_min'] <= 5, k['f1'])
        if key > bk and (rbest is None or key > rbest[0]): rbest = (key, rec); print('VC recuperacao %s  F1 %.3f (P %.3f R %.3f) acc %.2f' % (rec, k['f1'], k['prec'], k['rec'], S['acc_kicks_por_min']), flush=True)
    rec = rbest[1] if rbest else dict(ativo=False)
    S = quick_eval(Ds, mk(*cur, rec), keys=True)
    Su = quick_eval(Ds, mk(*unico), keys=False)
    print('VC FINAL ramos', cur, 'recuperacao', rec, '| F1', S['todos|tol50']['grupo_kick'], '| acc/min', S['acc_kicks_por_min'], flush=True)
    print('VC FINAL recall por rotulo', {l: (v['rec'], v['n']) for l, v in S['todos|tol50']['recall_por_rotulo'].items()}, flush=True)
    for kk in sorted(S):
        if kk.endswith('tol50') and kk != 'todos|tol50': print('VC %-18s F1 %.3f (P %.3f R %.3f)' % (kk, S[kk]['grupo_kick']['f1'], S[kk]['grupo_kick']['prec'], S[kk]['grupo_kick']['rec']), flush=True)
    FM = json.load(open(OUT + 'final_model.json'))
    P = dict(versao='kick2-v3 (KICK8)', status='EXPERIMENT', data='2026-12-05',
             origem='KICK8: modelo final em treino+validacao GT1 (120 + acompanhamento sozinho); limiares por ramo e recuperacao escolhidos por VC 4 dobras (faixa de acompanhamento; fatia 808 repartida)',
             pool=kick2.POOL, feat_names=FM['feat_names'], offset_s=FM['offset_s'], gap_s=.06, limiar=cur[0], modelo=FM['modelo'], modelo2=None,
             modelo_tipo=FM['modelo_tipo'], ramos=dict(limiar=dict(zip(kick2.RAMOS, cur)), recuperacao=rec),
             vc=dict(final=S['todos|tol50'], acc_min=S['acc_kicks_por_min'], limiar_unico=unico, f1_limiar_unico=Su['todos|tol50']['grupo_kick'], acc_min_unico=Su['acc_kicks_por_min']))
    json.dump(P, open(OUTJ, 'w')); json.dump(S, open(OUT + 'vc_report.json', 'w'), indent=1); print('salvo', OUTJ, flush=True)


def teste():
    P = json.load(open(OUTJ)); te = K7.load('teste')
    for D in te:
        D['p'] = kick2.score(D['F'], P['modelo']); D['q'] = kick2.tipo_probs(D['F'], P['modelo_tipo']); D['C'] = kick2.context(D['t'], D['p'])
        D['pa'] = kick2.score(D['Fa'], P['modelo']); D['qa'] = kick2.tipo_probs(D['Fa'], P['modelo_tipo']); D['Ca'] = kick2.context(D['ta'], D['pa'])
    S = quick_eval(te, P, keys=True)
    for tn in ('Freaky', 'Mambo'):
        S['acc_kicks_por_min:' + tn] = round(float(np.mean([len(kick2.decide(D['ta'], D['Fa'], P, D['pa'], D['qa'], D['Ca'])) / (D['J']['dur_s'] / 60) for D in te if D['J']['acompanhamento'] == tn])), 1)
    S['_nota'] = '2a leitura do teste do GT1 (a 1a foi o KICK7)'
    json.dump(S, open(K7.GT + 'kick8_teste.json', 'w'), indent=1)
    for k in sorted(S):
        if isinstance(S[k], dict) and k.endswith('tol50'): print('TESTE %-18s F1 %.3f (P %.3f R %.3f) n %d fp %d err %s' % (k, S[k]['grupo_kick']['f1'], S[k]['grupo_kick']['prec'], S[k]['grupo_kick']['rec'], S[k]['grupo_kick']['n'], S[k]['grupo_kick']['fp'], S[k]['grupo_kick']['err_med_ms']))
    print('TESTE F1 +-33:', S['todos|tol33']['grupo_kick']); print('TESTE recall por rotulo:', {l: (v['rec'], v['n']) for l, v in S['todos|tol50']['recall_por_rotulo'].items()})
    print('TESTE acc:', {k: v for k, v in S.items() if k.startswith('acc')})


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    {'fold': lambda: fold(int(a[1])), 'final': final, 'select': select, 'teste': teste}[a[0]]()
