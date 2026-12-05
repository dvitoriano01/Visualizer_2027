# Regressao PONTA A PONTA do tempo 1 (analyse_music: compasso automatico + trava de paridade + salvaguarda de saltos) contra os gabaritos validados.
# Uso: blender -b --factory-startup --python test_music_regress.py   -> assets/audio/analysis/music_regress_eval.json
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import tempo, music
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
SW = json.load(open(A + 'sweet_music_gt.json'))
REF = [('Sweet', r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', SW['downbeats_s'])]
for n in ('Candy_Shop', 'Mambo', 'Private_Idaho'): g = json.load(open(A + 'gt_%s.json' % n)); REF.append((g['name'], g['mix'], g['downbeats_s']))
out = {}
for name, mix, ref in REF:
    x, sr = librosa.load(mix, sr=44100, mono=True); ev = detect_drums(x, sr, P); dr = {c: [dict(t=t, strength=s) for t, s in ev[c]] for c in ev}
    m = music.analyse_music(x, sr, tempo.track(x, sr), None, dr); t = m['tempo']; ref = np.array(ref); ref = ref[ref < len(x) / sr - 0.5]
    out[name] = dict(F=round(mir_eval.beat.f_measure(ref, np.array(t['downbeats_s']), 0.07), 3), meter=t['meter'], jumps=t['phase_jumps'], fallback=t['downbeat_fallback']); print('REG', name, out[name])
out['F_medio'] = round(float(np.mean([v['F'] for v in out.values()])), 3); print('RESUMO', out['F_medio']); json.dump(out, open(A + 'music_regress_eval.json', 'w'), indent=1)
