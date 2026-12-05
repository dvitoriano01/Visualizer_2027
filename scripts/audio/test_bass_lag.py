# B3: lag por faixa com janela larga (+-20 quadros) para explicar a variacao. blender -b --factory-startup --python scripts/audio/test_bass_lag.py
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, test_bass_eval as E
DS = E.load(); out = {}
for k in ('base', 'm_raw_30_250', 'c4_h61_all', 'm_raw_40_200'):
    out[k] = {}
    for nm, D in DS.items():
        r = E.comp_z(E.zlin(D[k]), D['gt'], maxlag=20); out[k][nm] = dict(lag=r['lag'], corr0=r['corr'], corr_lag=r['corr_lag'])
        print(k, nm, r, flush=True)
# onset do gabarito vs onset da mix: lag do FLUXO positivo (taxa de subida) tambem
for nm, D in DS.items():
    g = np.log(E.smooth(D['gt']) + 1e-6); b = np.log(E.smooth(D['m_raw_30_250']) + 1e-6); dg = np.maximum(np.diff(g), 0); db = np.maximum(np.diff(b), 0); n = min(len(dg), len(db)); res = {}
    for k in range(-20, 21):
        a = db[max(0, k):n + min(0, k)]; c = dg[max(0, -k):n - max(0, k)]; res[k] = float(np.corrcoef(a, c)[0, 1])
    print('fluxo', nm, max(res, key=res.get), round(max(res.values()), 3), 'gt_dur', len(D['gt']), flush=True)
json.dump(out, open(E.ROOT + 'assets/audio/analysis/bass_lag_eval.json', 'w'), indent=1)
