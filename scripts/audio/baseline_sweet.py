# Baseline do detector atual (mix) contra o gabarito provisorio dos stems, no formato do avaliador. EXPERIMENT.
# Uso: blender -b --factory-startup --python baseline_sweet.py -- <mix_ks.json> <stems_analysis.json> <saida.json> [tol=0.05]
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from eval_onsets import evaluate, confusion, format_report
a = sys.argv[sys.argv.index('--') + 1:]; tol = float(a[3]) if len(a) > 3 else 0.05
m = json.load(open(a[0])); g = json.load(open(a[1]))
T = {c: [e['t'] for e in g['onsets'][c]] for c in ('kick', 'snare', 'hat')}
P = {'kick': [e['t'] for e in m['kicks']], 'snare': [e['t'] for e in m['snares']], 'hat': []}
r = evaluate(T, P, m['dur_s'], tol); print(format_report(r)); C = confusion(T, P, tol); print('confusao', C)
json.dump({'tol_s': tol, 'dur_s': m['dur_s'], 'gabarito': 'stems (circular, ~20 ms)', 'metricas': r, 'confusao': C}, open(a[2], 'w'), indent=1)
