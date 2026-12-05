# D2: testa regras de selecao de kick SEM audio, sobre o cache lab/d2/kickfeat.json (test_drums_kickfeat.py). F1 por grupo
# (real ajuste/teste, bench treino/teste); FN = gabarito - TP selecionados. Escolha SO por ajuste real + bench treino.
# Uso: blender -b --factory-startup --python test_drums_kickrule.py -- [saida.json]
import sys, json, itertools
import numpy as np
R = json.load(open('F:/Projetos_2/Visualizer_2027/lab/d2/kickfeat.json'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
G = ('ajuste', 'teste', 'bench_treino', 'bench_teste')
A = {nm: {k: np.array(v) for k, v in r['f'].items()} for nm, r in R.items()}
def f1(sel):
    out = {}
    for g in G:
        tp = fp = n = 0
        for nm, r in R.items():
            if r['grupo'] != g: continue
            s = sel(A[nm]); tp += int((s & (A[nm]['tp'] == 1)).sum()); fp += int((s & (A[nm]['tp'] == 0)).sum()); n += r['n_gt']
        out[g] = (round(2 * tp / max(1, 2 * tp + fp + (n - tp)), 3), round(tp / max(1, tp + fp), 3), round(tp / max(1, n), 3))
    return out
def line(name, r): print(f'{name:44s}', '  '.join(f"{g[:8]} {r[g][0]:.3f}({r[g][1]:.2f}/{r[g][2]:.2f})" for g in G), flush=True); return r
base = lambda F: (F['act'] >= .2) & (F['z'] >= 2) & (F['gv'] >= .4)
res = {'base': line('BASE tuned5 (aprox.)', f1(base))}
# AUC (TP vs FP) de cada atributo entre os selecionados pelo tuned5
def auc(pos, neg):
    if not len(pos) or not len(neg): return None
    r = np.argsort(np.argsort(np.concatenate([pos, neg]))) + 1; return round(float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))), 3)
for g in G:
    cat = {k: np.concatenate([A[nm][k][base(A[nm])] for nm in R if R[nm]['grupo'] == g]) for k in ('tp', 'act', 'z', 'gv', 'dec', 'clk', 'bass_dt', 'bass_len', 'grid')}
    tp = cat['tp'] == 1; cat['abs_bdt'] = np.abs(cat['bass_dt']); cat['bnear'] = (cat['abs_bdt'] <= .04).astype(float)
    print('AUC', g, f'nTP {tp.sum()} nFP {(~tp).sum()}', ' '.join(f"{k} {auc(cat[k][tp], cat[k][~tp])}" for k in ('act', 'z', 'gv', 'dec', 'clk', 'abs_bdt', 'bnear', 'bass_len', 'grid')), flush=True)
    near = (cat['abs_bdt'] <= .06)
    print('   ', g, 'mediana bass_dt (|dt|<=60ms) TP', round(float(np.median(cat['bass_dt'][near & tp])) if (near & tp).any() else -1, 3), 'FP', round(float(np.median(cat['bass_dt'][near & ~tp])) if (near & ~tp).any() else -1, 3),
          'frac perto TP', round(float(near[tp].mean()), 2), 'FP', round(float(near[~tp].mean()), 2), '| dec med TP', round(float(np.median(cat['dec'][tp])), 3), 'FP', round(float(np.median(cat['dec'][~tp])), 3), flush=True)
best = {}
def tryv(fam, name, sel):
    r = f1(sel); res[name] = r; key = r['ajuste'][0] + r['bench_treino'][0]
    if fam not in best or key > best[fam][0]: best[fam] = (key, name, r)
# 1) veto pelo baixo: inicio de nota a <= tol, nota >= L s, e sem clique (clk < C)
for tol, L, C in itertools.product((.03, .05), (.1, .2, .35), (1e9, 2, 3, 5)):
    tryv('1_baixo', f'baixo tol{tol} L{L} C{C:g}', lambda F, tol=tol, L=L, C=C: base(F) & ~((np.abs(F['bass_dt']) <= tol) & (F['bass_len'] >= L) & (F['clk'] < C)))
# 2) prior de grade (desempate): fora da meia-batida (grid > gt) exige ativacao maior; na grade pode baixar o piso
for gt_, fon, foff, gon in itertools.product((.06, .1), (.12, .16, .2), (.3, .4, .5, .7), (.3, .4)):
    tryv('2_grade', f'grade g{gt_} on{fon} off{foff} gate{gon}', lambda F, gt_=gt_, fon=fon, foff=foff, gon=gon:
         (F['z'] >= 2) & np.where(F['grid'] <= gt_, (F['act'] >= fon) & (F['gv'] >= gon), (F['act'] >= foff) & (F['gv'] >= .4)))
# 3) decaimento 60-150 ms: veta sustentado (dec >= D), opcionalmente so fora da grade ou com ativacao baixa
for D, cond in itertools.product((.25, .35, .45, .55, .7), ('sempre', 'fora_grade', 'act<.5')):
    tryv('3_decai', f'decai D{D} {cond}', lambda F, D=D, cond=cond: base(F) & ~((F['dec'] >= D) & (np.ones(len(F['t']), bool) if cond == 'sempre' else (F['grid'] > .08) if cond == 'fora_grade' else (F['act'] < .5))))
# 4) escore combinado (desempate suave): log(act) - wg*grade - wd*dec - wb*[baixo perto sem clique] >= limiar
for wg, wd, wb, th in itertools.product((0, 4, 8), (0, 1, 2), (0, .5, 1), (-1.9, -1.6, -1.3, -1.0)):
    tryv('4_comb', f'comb wg{wg} wd{wd} wb{wb} th{th}', lambda F, wg=wg, wd=wd, wb=wb, th=th: (F['z'] >= 2) & (F['gv'] >= .4) &
         (np.log(F['act'] + 1e-6) - wg * F['grid'] - wd * F['dec'] - wb * ((np.abs(F['bass_dt']) <= .04) & (F['bass_len'] >= .2)) >= th))
for fam, (k, name, r) in sorted(best.items()): line('MELHOR ' + fam + ': ' + name, r)
if a: json.dump({'base': res['base'], 'melhores': {f: [n, r] for f, (k, n, r) in best.items()}}, open(a[0], 'w'), indent=1)
# ---- fase 2: AUC por faixa (ajuste real) e combinacoes decaimento x grade ----
for nm in R:
    if not R[nm]['grupo'] in ('ajuste', 'teste'): continue
    F = A[nm]; s = base(F); tp = F['tp'][s] == 1
    print('AUCF', nm, f'nTP {tp.sum()} nFP {(~tp).sum()}', ' '.join(f"{k} {auc(F[k][s][tp], F[k][s][~tp])}" for k in ('act', 'dec', 'clk', 'grid', 'gv')), flush=True)
best2 = {}
for D, Aq, gt_, foff in itertools.product((.2, .3, .35, .45), (.4, .5, .6, .7, 1.01), (.06, .1, 9), (.2, .3, .4)):
    nm_ = f'decai D{D} act<{Aq} + grade g{gt_} off{foff}'
    sel = lambda F, D=D, Aq=Aq, gt_=gt_, foff=foff: base(F) & ~((F['dec'] >= D) & (F['act'] < Aq)) & ((F['grid'] <= gt_) | (F['act'] >= foff))
    r = f1(sel); res[nm_] = r; key = r['ajuste'][0] + r['bench_treino'][0]
    if 'x' not in best2 or key > best2['x'][0]: best2['x'] = (key, nm_, r, sel)
    if 'r' not in best2 or r['ajuste'][0] > best2['r'][0]: best2['r'] = (r['ajuste'][0], nm_, r, sel)
for k in ('x', 'r'):
    line('MELHOR2 ' + k + ': ' + best2[k][1], best2[k][2])
    for nm in R:
        if R[nm]['grupo'] in ('ajuste', 'teste'):
            F = A[nm]; s0, s1 = base(F), best2[k][3](F)
            f = lambda s: round(2 * int((s & (F['tp'] == 1)).sum()) / max(1, int(s.sum()) + R[nm]['n_gt']), 3)
            print('   ', nm, f(s0), '->', f(s1), flush=True)
