# QUAL1b: testa, SEM audio, regras de precisao do kick sobre o cache de test_drums_kickfeat_q1b.py (kicks aceitos pelo tuned6).
# Ideias: (a) supressao por vizinho mais forte [W s, R x]; (b) limiar adaptativo por percentil local [L s, p, f];
# (c) intervalo minimo guloso por forca [g s]; (d) clique 2-5 kHz como BONUS de escore: s = act * (1 + cb * min(clk, cz) / cz).
# Gabarito: v2 (reais), verdade exata (bench). Tolerancia 50 ms. Grava lab/q1b/rules_<rotulo>.json e imprime o top por F1 do AJUSTE
# (restricao: bench treino >= 0,93 e bench teste >= tuned6 - 0,01). Uso: blender ... --python test_drums_kickrule_q1b.py -- <rotulo> '<json variantes>'
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import match
ROOT = 'F:/Projetos_2/Visualizer_2027'; R = json.load(open(ROOT + '/lab/q1b/kickfeat_q1b.json'))
a = sys.argv[sys.argv.index('--') + 1:]; label = a[0]; VARS = json.load(open(a[1][1:])) if a[1].startswith('@') else json.loads(a[1])
DET = '--det' in sys.argv
GROUPS = ('ajuste', 'teste', 'bench_treino', 'bench_teste')

def select(F, v):
    t = np.asarray(F['t']); act = np.asarray(F['act']); clk = np.asarray(F['clk']); n = len(t)
    st = v.get('strength', 'act'); gv = np.asarray(F['gv']); rise = np.asarray(F['rise'])
    s = {'act': act, 'gv': gv, 'actgv': np.sqrt(act * gv)}[st].copy()
    if v.get('click'):                      # (d) bonus [cb, cz]
        cb, cz = v['click']; s = s * (1 + cb * np.clip(clk, 0, cz) / cz)
    keep = np.ones(n, bool)
    if v.get('floor'): keep &= s >= v['floor']
    if v.get('rise'): keep &= rise >= v['rise']
    if v.get('gvfloor'): keep &= gv >= v['gvfloor']
    if v.get('dec'): keep &= ~((np.asarray(F['dec']) >= v['dec'][0]) & (s < v['dec'][1]))
    if v.get('gap'):                        # (c) guloso por forca
        g = v['gap']; order = np.argsort(-s); kept = []
        for i in order:
            if not keep[i]: continue
            if any(abs(t[i] - t[j]) < g for j in kept): keep[i] = False
            else: kept.append(i)
    if v.get('ns'):                         # (a) vizinho mais forte (simultaneo, sobre o conjunto atual)
        W, Rr = v['ns']; idx = np.where(keep)[0]; tt, ss = t[idx], s[idx]; drop = np.zeros(len(idx), bool)
        for k in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[k] - W), np.searchsorted(tt, tt[k] + W)
            nb = np.r_[lo:k, k + 1:hi]
            if len(nb) and (ss[nb] >= Rr * ss[k]).any(): drop[k] = True
        keep[idx[drop]] = False
    if v.get('adapt'):                      # (b) s >= f * percentil p do escore dos candidatos em +-L s
        L, p, f = v['adapt']; idx = np.where(keep)[0]; tt, ss = t[idx], s[idx]; drop = np.zeros(len(idx), bool)
        for k in range(len(idx)):
            lo, hi = np.searchsorted(tt, tt[k] - L), np.searchsorted(tt, tt[k] + L)
            if ss[k] < f * np.percentile(ss[lo:hi], p): drop[k] = True
        keep[idx[drop]] = False
    return keep

def run(v):
    agg = {g: [0, 0, 0] for g in GROUPS}; per = {}
    for nm, e in R.items():
        keep = select(e['f'], v); t = list(np.asarray(e['f']['t'])[keep]); tp = len(match(sorted(e['gt']), t, .05)); fp = len(t) - tp; fn = len(e['gt']) - tp
        g = agg[e['grupo']]; g[0] += tp; g[1] += fp; g[2] += fn
        if not e['grupo'].startswith('bench'): per[nm] = round(2 * tp / max(1, 2 * tp + fp + fn), 3) if not DET else [round(2 * tp / max(1, 2 * tp + fp + fn), 3), tp + fp, len(e['gt']), tp]
    f1 = {g: round(2 * tp / max(1, 2 * tp + fp + fn), 4) for g, (tp, fp, fn) in agg.items()}
    pr = {g: [round(tp / max(1, tp + fp), 3), round(tp / max(1, tp + fn), 3)] for g, (tp, fp, fn) in agg.items()}
    return f1, pr, per

out = {}; base = run({})[0]
for vn, v in VARS.items():
    f1, pr, per = run(v); ok = f1['bench_treino'] >= 0.93 and f1['bench_teste'] >= base['bench_teste'] - 0.01
    out[vn] = dict(v=v, f1=f1, pr=pr, faixa=per, ok_bench=ok)
json.dump(out, open(f'{ROOT}/lab/q1b/rules_{label}.json', 'w'), indent=1)
print('RULE BASE tuned6', base)
for vn, o in sorted(out.items(), key=lambda kv: -kv[1]['f1']['ajuste'] if kv[1]['ok_bench'] else 9)[:int(a[2]) if len(a) > 2 else 12]:
    print('RULE', vn, 'OK' if o['ok_bench'] else 'XX', ' '.join(f"{g} {o['f1'][g]:.3f}" for g in GROUPS), o['faixa'], flush=True)
