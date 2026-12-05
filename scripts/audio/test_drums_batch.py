# D1: lote de variantes do caminho nmf_flux na MIX (em segundo plano). Grava assets/audio/analysis/drums_batch_<rotulo>_eval.json e
# imprime UMA linha por variante (F1 agregado). Uso: blender ... --python test_drums_batch.py -- <rotulo> <ajuste|teste|todas> '<json lista de variantes>'
import sys, json, copy
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from analyser.onsets import detect_drums
from test_drums_common import ORDER, SPLIT, SR, ANA
import test_drums_eval as E
a = sys.argv[sys.argv.index('--') + 1:]; label, which, VARS = a[0], a[1], json.loads(a[2])
if len(a) > 3 and a[3] == 'sep': E.SRC = lambda nm: f'F:/Projetos_2/Visualizer_2027/lab/sep/{nm}/drums.wav'   # teto: drums separado (Demucs, so lab)
if len(a) > 4: BASEF = a[4]
BASE = json.load(open(BASEF if 'BASEF' in dir() else 'F:/Projetos_2/Visualizer_2027/assets/audio/bench/tuned5.json')); names = [n for n in ORDER if which == 'todas' or SPLIT[n] == which]
out = {}
for vn, ch in VARS.items():
    P = copy.deepcopy(BASE)
    for k, v in ch.items():
        if '.' in k: c, f = k.split('.'); P[c][f] = v
        else: P[k] = v
    res, summ = E.run(lambda x, xlr: detect_drums(x, SR, P, x_lr=xlr), vn, names, save=False, quiet=True)
    out[vn] = {'mudancas': ch, 'agregado': summ, 'por_faixa_f1': {nm: {c: res[nm][c]['f1'] for c in res[nm]} for nm in res},
               'por_faixa_pr': {nm: {c: [res[nm][c]['precision'], res[nm][c]['recall'], (res[nm][c]['err_ms'] or {}).get('median')] for c in res[nm]} for nm in res}}
    print('BATCH', vn, ' '.join(f"{k} {v[2]:.3f}" for k, v in sorted(summ.items())), flush=True)
    json.dump(out, open(f'{ANA}/drums_batch_{label}_eval.json', 'w'), indent=1)
