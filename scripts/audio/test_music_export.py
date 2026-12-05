# Exportacao ponta a ponta no contrato v0.2 (music.analyse_v02 = pipeline.analyse + analyse_music, sem mudar pipeline.py). EXPERIMENT 2026-12-05.
# Mede por faixa: tempo de analise (x duracao), tamanho do JSON compacto (total e por bloco; leads_chroma a 100 e a 25 qps), checagens do contrato
# (eventos ordenados, valores de curva 0..1, comprimentos das curvas = duracao x fps) e o histograma de bar_pos16 de kick/snare (pelo tempo 1 novo).
# Uso: blender -b --factory-startup --python test_music_export.py -- <faixa> [...]   -> lab/export/<slug>.v02.json (LOCAL) + assets/audio/analysis/music_export_eval.json
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import music
ROOT = r'F:/Projetos_2/Visualizer_2027/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json')); os.makedirs(ROOT + 'lab/export', exist_ok=True)
files = sys.argv[sys.argv.index('--') + 1:]; ev_path = ROOT + 'assets/audio/analysis/music_export_eval.json'
out = json.load(open(ev_path)) if os.path.exists(ev_path) else {}
size = lambda o: len(json.dumps(o, separators=(',', ':')))
for f in files:
    nm = os.path.splitext(os.path.basename(f))[0]; slug = ''.join(c if c.isalnum() else '_' for c in nm)[:40].strip('_')
    x, sr = librosa.load(f, sr=44100, mono=True); dur = len(x) / sr; t0 = time.time()
    J = music.analyse_v02(x, sr, P, source=dict(filename=os.path.basename(f))); el = time.time() - t0
    s = json.dumps(J, separators=(',', ':')); open(ROOT + 'lab/export/%s.v02.json' % slug, 'w').write(s)
    cv = J['curves']; n100 = len(cv['bass_midi']); n25 = len(cv['leads_chroma'])
    chk = dict(events_sorted=all(all(a['t'] <= b['t'] for a, b in zip(v, v[1:])) for v in J['events'].values()),
               bass_len_ok=abs(n100 - dur * cv['fps']) <= 2, leads_len_ok=abs(n25 - dur * cv['leads_chroma_fps']) <= 2,
               leads_range_ok=bool(np.all((np.asarray(cv['leads_chroma']) >= 0) & (np.asarray(cv['leads_chroma']) <= 1))),
               pos16_none=sum(e['bar_pos16'] is None for c in ('kick', 'snare', 'hat') for e in J['events'][c]))
    hist = {c: np.bincount([e['bar_pos16'] for e in J['events'][c] if e['bar_pos16'] is not None], minlength=16).tolist() for c in ('kick', 'snare')}
    r = dict(duration_s=round(dur, 1), elapsed_s=round(el, 1), x_realtime=round(el / dur, 3), json_kb=round(len(s) / 1024, 1),
             kb_por_bloco={k: round(size(v) / 1024, 1) for k, v in J.items()}, kb_curvas={k: round(size(v) / 1024, 1) for k, v in cv.items() if isinstance(v, list)},
             leads_chroma_kb_se_100qps=round(size(cv['leads_chroma']) / 1024 * cv['fps'] / cv['leads_chroma_fps'], 1),
             n_events={k: len(v) for k, v in J['events'].items()}, bpm=J['tempo']['bpm'], key=J['music']['key']['key'], phase_jumps=J['tempo']['phase_jumps'], checks=chk, pos16_hist=hist)
    out[slug] = r; print('EXPORT %-40s' % slug, json.dumps(r))
json.dump(out, open(ev_path, 'w'), indent=1)
