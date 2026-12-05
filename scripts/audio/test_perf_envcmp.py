# FE2 (EXPERIMENT 2026-12-05): trava de qualidade. Compara duas chaves de assets/audio/analysis/export_envelopes_eval.json (base x nova).
# blender -b --factory-startup --python scripts/audio/test_perf_envcmp.py -- fe1_p3 fe2_p1
# Regra FE2: nenhuma metrica (corr/auc/corr_lag, inclusive *_10) cai mais que 0,005 na media nem 0,02 em nenhuma faixa.
import sys, json
import numpy as np
ROOT = 'F:/Projetos_2/Visualizer_2027/'
b, n = sys.argv[sys.argv.index('--') + 1:][:2]
E = json.load(open(ROOT + 'assets/audio/analysis/export_envelopes_eval.json')); B, N = E[b], E[n]
tr = [t for t in B if not t.startswith('_') and t in N]
worst_mean, worst_one, rows = 0.0, 0.0, []
for c in sorted({c for t in tr for c in N[t] if isinstance(N[t][c], dict)}):
    for m in ('corr', 'auc', 'corr_lag'):
        d = [N[t][c][m] - B[t][c][m] for t in tr if c in B[t] and c in N[t] and m in B[t][c] and m in N[t][c]]
        if not d: continue
        rows.append((c, m, np.mean(d), min(d))); worst_mean = min(worst_mean, np.mean(d)); worst_one = min(worst_one, min(d))
print('faixas', len(tr), '| pior queda media %.4f | pior queda numa faixa %.4f | %s' % (worst_mean, worst_one, 'OK' if worst_mean >= -0.005 and worst_one >= -0.02 else 'FALHOU'))
for c, m, a, w in rows:
    if abs(a) > 0 or w < 0: print('  %-14s %-8s media %+.4f  pior %+.4f' % (c, m, a, w))
print('tempo/rtf:', {t: (B[t].get('_rtf'), N[t].get('_rtf')) for t in tr})
