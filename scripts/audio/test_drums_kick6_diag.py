# KICK6: diagnostico dos candidatos ADICIONADOS pelo termo C (nao aceitos pelo tuned9): medianas de atributos em acertos vs falsos positivos, por grupo. Uso: blender ... --python test_drums_kick6_diag.py -- <rotulo> <extras> <l2> <thC>
import sys, json
import numpy as np
exec(open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick6_or.py', encoding='utf-8').read().split("GROUPS = (")[0])
thC = float(a[3]); rows = {'bench': ([], []), 'real': ([], []), 'k808': ([], [])}
for nm, e in R.items():
    add = sel(e, thC) & ~e['k9']; g = 'bench' if e['grupo'].startswith('bench') else ('k808' if e['grupo'].startswith('k808') else 'real')
    for i in np.where(add)[0]: rows[g][0 if e['y'][i] else 1].append([e['d'][k][i] for k in FC] + [e['pC'][i]])
for g, (tp, fp) in rows.items():
    print('K6D', g, 'TP', len(tp), 'FP', len(fp))
    if tp and fp: print('K6D  ', ' '.join(f"{k}:{np.median(np.array(tp)[:, j]):.2f}/{np.median(np.array(fp)[:, j]):.2f}" for j, k in enumerate(FC + ['pC'])), flush=True)
