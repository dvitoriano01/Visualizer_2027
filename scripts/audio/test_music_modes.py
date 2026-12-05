# Diagnostico de MODOS (frente A, continuacao, EXPERIMENT 2026-12-05): dado o perfil de classes de altura que music.estimate_key ja calcula
# (leads + baixo, 12 valores), qual dos 7 modos diatonicos sobre a TONICA estimada explica melhor o perfil? So mede; nao muda a tonalidade.
# Gabarito = tonalidades verificadas pelo usuario (escuta_usuario.json) + rotulos confiaveis. Le os JSON v0.2 de lab/export (test_music_export.py).
# Uso: blender -b --factory-startup --python test_music_modes.py
import sys, json, glob, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
ROOT = r'F:/Projetos_2/Visualizer_2027/'; NOTE = 'C C# D D# E F F# G G# A A# B'.split()
MODES = dict(ionian=[0, 2, 4, 5, 7, 9, 11], dorian=[0, 2, 3, 5, 7, 9, 10], phrygian=[0, 1, 3, 5, 7, 8, 10], lydian=[0, 2, 4, 6, 7, 9, 11],
             mixolydian=[0, 2, 4, 5, 7, 9, 10], aeolian=[0, 2, 3, 5, 7, 8, 10])
REF = {'Candy_Shop__Sample': ('F#', 'phrygian'), 'New_Order___Blue_Monday': ('D', 'dorian'), 'SWEET_DISPOSITION__AUDIO_TEST__EDIT': ('B', 'aeolian'),
       'Freaky_1__Sample': ('D', 'ionian'), 'The_B_52S___Private_Idaho__Remix': ('E', 'aeolian'), 'Mambo__Sample': ('B', 'ionian'),
       'Sigue_Sigue_Sputnik___Love_Missile_F111': ('E', 'ionian')}

def tmpl(iv, w_tonic=2.0, w_fifth=1.5, w_third=1.25):
    t = np.zeros(12); t[iv] = 1.0; t[0] = w_tonic; t[7] = max(t[7], w_fifth) if 7 in iv else t[7]; t[iv[2]] = w_third; return t

out = {}
for f in sorted(glob.glob(ROOT + 'lab/export/*.v02.json')):
    slug = os.path.basename(f)[:-9]; J = json.load(open(f)); k = J['music']['key']; prof = np.array(k['profile']); tonic = NOTE.index(k['tonic'])
    rel = np.roll(prof, -tonic); sc = {m: float(np.corrcoef(rel, tmpl(iv))[0, 1]) for m, iv in MODES.items()}; best = max(sc, key=sc.get)
    ref = REF.get(slug); r = dict(key=k['key'], profile_rel_tonic=[round(float(v), 2) for v in rel], mode_scores={m: round(v, 3) for m, v in sc.items()}, mode_best=best,
                                  ref=ref, tonic_ok=(ref[0] == k['tonic']) if ref else None, mode_ok=(ref[1] == best) if ref else None)
    out[slug] = r; print('MODE %-40s' % slug, json.dumps(r))
json.dump(out, open(ROOT + 'assets/audio/analysis/music_modes_eval.json', 'w'), indent=1)
