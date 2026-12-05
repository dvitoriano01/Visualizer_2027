# Teste do exportador completo (frente B). Roda run_export.run e checa contrato. EXPERIMENT 2026-12-05.
# blender -b --factory-startup --python scripts/audio/test_export.py -- <faixa> [...]  -> lab/export/<slug>.full.v02.json + assets/audio/analysis/export_full_eval.json
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import run_export as R
ROOT = R.ROOT; ev_path = ROOT + 'assets/audio/analysis/export_full_eval.json'
out = json.load(open(ev_path)) if os.path.exists(ev_path) else {}
size = lambda o: round(len(json.dumps(o, separators=(',', ':'))) / 1024, 1)
P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
for f in sys.argv[sys.argv.index('--') + 1:]:
    J, el, dur, path, nb = R.run(f, None, P); cv = J['curves']; fps = cv['fps']; n = round(dur * fps)
    new = [k for k in ('energy', 'sub', 'bass', 'low_mid', 'mid', 'high_mid', 'high', 'kick_env', 'snare_env', 'hat_env', 'bass_env', 'lead_env')]
    chk = dict(events_sorted=all(all(a['t'] <= b['t'] for a, b in zip(v, v[1:])) for v in J['events'].values()),
               new_len_ok={k: abs(len(cv[k]) - n) <= 2 for k in new}, new_range_ok={k: bool(min(cv[k]) >= 0 and max(cv[k]) <= 1) for k in new},
               new_nonflat={k: bool(max(cv[k]) > 0.5) for k in new},
               bass_midi_len_ok=abs(len(cv['bass_midi']) - n) <= 2, status_ok=all(J['meta']['status'].get(k) == 'experimental' for k in new), has_curves_norm='curves_norm' in J['meta'])
    chk['all_ok'] = bool(chk['events_sorted'] and all(chk['new_len_ok'].values()) and all(chk['new_range_ok'].values()) and chk['bass_midi_len_ok'] and chk['status_ok'])
    r = dict(duration_s=round(dur, 1), elapsed_s=round(el, 1), x_realtime=round(el / dur, 3), json_kb=round(nb / 1024, 1), path=path, bpm=J['tempo']['bpm'],
             kb_por_bloco={k: size(v) for k, v in J.items()}, kb_curvas={k: size(v) for k, v in cv.items() if isinstance(v, list)},
             kb_curvas_novas=round(sum(size(cv[k]) for k in new), 1), n_events={k: len(v) for k, v in J['events'].items()}, checks=chk)
    out[R.slug_of(f)] = r; print('TEST', R.slug_of(f), json.dumps(r), flush=True)
    json.dump(out, open(ev_path, 'w'), indent=1)
