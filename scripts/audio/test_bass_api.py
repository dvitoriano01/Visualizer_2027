# B3: valida a API analyser.bass.bass_activity de ponta a ponta nas 6 faixas (corr/AUC/lag vs stem Bass) e mede o tempo. -> assets/audio/analysis/bass_api_eval.json
# blender -b --factory-startup --python scripts/audio/test_bass_api.py
import sys, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, test_bass_eval as E, test_bass_feats as T
from analyser import bass
R = {}
for nm in E.NAMES:
    mix, d = T.TR[nm]
    if nm != 'Sweet': mix = json.load(open(T.ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']
    xs, sr = librosa.load(mix, sr=44100, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); dur = xs.shape[1] / sr
    t0 = time.time(); o = bass.bass_activity(xs, sr); dt = time.time() - t0
    gt = np.load(T.ROOT + 'lab/b3/%s.npz' % nm)['gt']; r = E.comp_z(E.zlin(o['env']), gt); r['lag_20'] = E.comp_z(E.zlin(o['env']), gt, 20)['lag']
    r.update(t_s=round(dt, 1), rt=round(dt / dur, 3), n=len(o['env']), conf_med=round(float(np.median(o['conf'])), 2)); R[nm] = r; print(nm, r, flush=True)
R['_media'] = E.summ({k: v for k, v in R.items()}); R['_rt_medio'] = round(float(np.mean([v['rt'] for k, v in R.items() if k in E.NAMES])), 3)
json.dump(R, open(T.ROOT + 'assets/audio/analysis/bass_api_eval.json', 'w'), indent=1); print('MEDIA', R['_media'], 'rt', R['_rt_medio'])
