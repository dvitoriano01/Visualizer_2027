# SNARE1a: audita o gabarito de caixa v1 (NMF do stem) nas 6 faixas: densidade, intervalo mediano, fracao em tempos 2/4 (grade da mix; tempo 1 = fase de batida com mais kicks v2).
# Uso: blender -b --factory-startup --python test_drums_snare1_audit.py
import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from analyser import tempo
from test_drums_common import ORDER, track_paths, load, ANA, SR
OUT = 'F:/Projetos_2/Visualizer_2027/lab/snare1'; res = {}
def beat_phase(ts, beats, tol=.06):
    """indice de batida mais proxima (se a <= tol), senao -1; e fase 0..3 relativa ao 'tempo 1' dado"""
    b = np.asarray(beats); i = np.clip(np.searchsorted(b, ts), 1, len(b) - 1); i = np.where(np.abs(b[i - 1] - ts) < np.abs(b[i] - ts), i - 1, i); d = np.abs(b[i] - ts); return np.where(d <= tol, i, -1)
for nm in ORDER:
    mp, sp = track_paths(nm); mix = load(mp); tr = tempo.track(mix, SR); beats = tr['beats']; bpm = float(tr['bpm']); T = 60 / bpm; dur = len(mix) / SR
    g = lambda s: np.array([e['t'] for e in json.load(open(s))['eventos'].get(s and 'x', [])]) if False else None
    v1 = json.load(open(f'{ANA}/gt_drums_{nm}.json'))['eventos']; sn = np.array([e['t'] for e in v1['snare']]); kk = np.array([e['t'] for e in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']])
    bk = beat_phase(kk, beats); kh = np.bincount(bk[bk >= 0] % 4, minlength=4); b1 = int(np.argmax(kh))
    bs = beat_phase(sn, beats); sh = np.bincount(bs[bs >= 0] % 4, minlength=4); on = int((bs >= 0).sum())
    ph = (np.where(bs >= 0, bs % 4 - b1, 0) % 4); back = float(np.mean(np.isin(ph[bs >= 0], [1, 3]))) if on else None
    d = np.diff(sn); res[nm] = dict(bpm=round(bpm, 1), batida_s=round(T, 3), n=len(sn), por_s=round(len(sn) / dur, 2), int_med_s=round(float(np.median(d)), 3), int_med_em_batidas=round(float(np.median(d)) / T, 2),
        abaixo_90ms=int((d < .09).sum()), na_batida=round(on / len(sn), 2), hist_snare_por_tempo_rel_kick=[int(((ph == k) & (bs >= 0)).sum()) for k in range(4)], hist_kick=[int(v) for v in np.roll(kh, -b1)], frac_tempos_2_4=None if back is None else round(back, 2))
    print('AUD', nm, res[nm], flush=True)
json.dump(res, open(OUT + '/audit_v1.json', 'w'), indent=1)
