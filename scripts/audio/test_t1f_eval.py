# T1F: avalia a fase do compasso (tempo 1) nas faixas em cache (test_t1f_cache.py). Metricas: F contra gabarito (stems/escuta validada) quando existe;
# saltos de fase; fracao dos tempos 1 com snare / kick do detector tuned4 (so como DIAGNOSTICO, nao como verdade: ISSUE-2026-12-05-02); posicoes de salto.
# Uso: blender -b --factory-startup --python test_t1f_eval.py -- [--tag=x]   -> assets/audio/analysis/t1f_eval_<tag>.json
import sys, os, json, pickle, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, mir_eval
from analyser import structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; tag = ([a[6:] for a in sys.argv if a.startswith('--tag=')] or ['x'])[0]
def near(ts, t, tol=0.07): return len(ts) > 0 and np.min(np.abs(ts - t)) < tol
def run(d):
    F = d['F']; b = d['beats']; meter, _ = S.meter_estimate(F); ph, conf, cues = S.downbeat_phase(F, meter)
    dbi, pos, jumps = S.downbeat_track(F, meter, drums=dict(kick=d['kick'], snare=d['snare'], ks=d['ks'], ss=d['ss'], beats=b)) if 'drums' in S.downbeat_track.__code__.co_varnames else S.downbeat_track(F, meter)
    fb = False
    if jumps > S.JUMP_MAX_PER_BAR * len(pos) / meter: pos = (np.arange(len(pos)) - ph) % meter; dbi = np.where(pos == 0)[0]; jumps = 0; fb = True
    return meter, dbi, pos, jumps, fb, conf
res = {}
for f in sorted(glob.glob(ROOT + 'lab/t1f/*.pkl')):
    d = pickle.load(open(f, 'rb')); meter, dbi, pos, jumps, fb, conf = run(d); b = d['beats']; t1 = b[dbi]; r = dict(meter=meter, jumps=int(jumps), fb=fb, conf=round(conf, 2), n=len(t1))
    r['snare_on1'] = round(float(np.mean([near(d['snare'], t) for t in t1])), 2); r['kick_on1'] = round(float(np.mean([near(d['kick'], t) for t in t1])), 2)
    r['snare_all'] = round(float(np.mean([near(d['snare'], t) for t in b[:-1]])), 2)
    jp = [round(float(b[i]), 1) for i in range(1, len(pos)) if pos[i] != (pos[i - 1] + 1) % meter]; r['jump_t'] = jp[:8]
    if d['gt']: g = np.array(d['gt']); r['F'] = round(mir_eval.beat.f_measure(g, t1, 0.07), 3)
    res[d['name']] = r; print('T1F %-11s' % d['name'], json.dumps(r), flush=True)
json.dump(res, open(ROOT + 'assets/audio/analysis/t1f_eval_%s.json' % tag, 'w'), indent=1)
