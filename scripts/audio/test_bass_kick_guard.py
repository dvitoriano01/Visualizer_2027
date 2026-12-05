# BAIXO3 (EXPERIMENT 2026-12-05): diagnostico da queda de Mambo com kick_sub (eventos tuned9) e varredura de salvaguardas.
# Uso: blender -b --factory-startup --python scripts/audio/test_bass_kick_guard.py -- reais|todos [tag]   (reusa helpers/caches de test_synth_bass_kick)
import sys, os, json
os.environ['B2_EVS'] = 't9'
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
import test_synth_bass_kick as S
from analyser import bass as B
import test_bass_eval as E, test_bass_feats as T
ROOT = S.ROOT
G = json.load(open(ROOT + 'scripts/audio/bass_guard_variants.json')) if os.path.exists(ROOT + 'scripts/audio/bass_guard_variants.json') else {}
BASE = dict(q=0.25, L_s=0.8, mode='abs')
VAR = {'atual': None, 'q25': dict(BASE), 'q25_a15': dict(BASE, alpha=1.5)}
VAR.update(G)
if os.environ.get('B3_VARS'): VAR = {k: v for k, v in VAR.items() if k in os.environ['B3_VARS'].split(',') or k == 'atual'}
def reais(R):
    for nm in E.NAMES:
        mix, d = T.TR[nm]
        if nm != 'Sweet': mix = json.load(open(ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']
        xs, sr = librosa.load(mix, sr=44100, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs]); kt = S.kicks_for('real_' + nm, xs, sr, 't9')
        gt = np.load(ROOT + 'lab/b3/%s.npz' % nm)['gt']; R['reais'][nm] = {'nk': len(kt), 'dur': round(xs.shape[1] / sr, 1)}
        for vn, ks in VAR.items():
            o = B.bass_activity(xs, sr, kick_times=kt if ks is not None else None, kick_sub=ks); r = E.comp_z(E.zlin(o['env']), gt); R['reais'][nm][vn] = dict(corr=r['corr'], auc=r['auc'])
        print('real', nm, R['reais'][nm]['nk'], R['reais'][nm]['dur'], {vn: R['reais'][nm][vn]['corr'] for vn in VAR}, flush=True)
def sint(R):
    sets = [('novo', os.path.basename(p)[4:-4], p, S.OUT + 'truth_%s.npz' % os.path.basename(p)[4:-4]) for p in sorted(__import__('glob').glob(S.OUT + 'mix_*.wav'))]
    sets += [('voz2', os.path.basename(p)[4:-4], p, ROOT + 'lab/voz2/truth_%s.npz' % os.path.basename(p)[4:-4]) for p in sorted(__import__('glob').glob(ROOT + 'lab/voz2/mix_*.wav'))]
    for st, cid, p, tp in sets:
        xs, sr = librosa.load(p, sr=None, mono=False); kt = S.kicks_for(st + '_' + cid, xs, sr, 't9'); tr = np.load(tp); R[st][cid] = {}
        for vn, ks in VAR.items():
            o = B.bass_activity(xs, sr, 100, kick_times=kt if ks is not None else None, kick_sub=ks); R[st][cid][vn] = S.score_synth(o['env'], o['conf'], tr['gt_bass'], tr['pres_bass'])
def resumo(R):
    out = {}
    for vn in VAR:
        m = {}
        for st in ('novo', 'voz2'):
            v = [c[vn].get('corr') for c in R[st].values() if c[vn].get('corr') is not None]; m[st] = round(float(np.mean(v)), 3) if v else None
        m['voz2_04'] = R['voz2'].get('04', {}).get(vn, {}).get('corr'); rc = [R['reais'][n][vn]['corr'] for n in R['reais']]; m['reais'] = round(float(np.mean(rc)), 3)
        m['dmin'] = round(min(R['reais'][n][vn]['corr'] - R['reais'][n]['atual']['corr'] for n in R['reais']), 3); m['por_faixa'] = {n[:6]: R['reais'][n][vn]['corr'] for n in R['reais']}
        out[vn] = m
    return out
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; R = dict(novo={}, voz2={}, reais={}); reais(R)
    if a[0] == 'todos': sint(R)
    else: R['novo'] = R['voz2'] = {}
    tag = a[1] if len(a) > 1 else 'x'
    if a[0] == 'todos': R['_resumo'] = resumo(R); print(json.dumps(R['_resumo'], indent=1))
    json.dump(R, open(ROOT + 'lab/baixo3/guard_%s.json' % tag, 'w'), indent=1)
