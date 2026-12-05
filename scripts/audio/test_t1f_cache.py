# T1F: cache por faixa (batidas pos-oitava, features por batida F, kick/snare do detector tuned4) para iterar a fase do compasso sem recomputar. EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_t1f_cache.py -- [nome ...]   -> lab/t1f/<nome>.pkl (local, fora do Git)
import sys, os, json, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, music, structure as S
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; M = ROOT + 'reference/Audio Reference/Musicas/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
SW = json.load(open(A + 'sweet_music_gt.json')); BM = json.load(open(A + 'music_New_Order___Blue_Monday.json'))
SETS = {  # nome: (mix, trecho, gabarito de tempo 1 ou None)
 'HeyYa': (M + 'Outkast - Hey Ya (Remix).mp3', (30, 90), None), 'Falco': (M + 'Falco - Rock Me Amadeus (12 inch remix).mp3', (30, 90), None),
 'Turn': (ROOT + 'reference/Audio Reference/Turn The Lights Off [Sample].mp3', (0, 60), None), 'Psycho': (M + 'Psycho Killer - Talking Heads.mp3', (30, 90), None),
 'Sweet': (r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', (0, None), SW['downbeats_s']),
 'BlueMonday': (M + 'New Order - Blue Monday.mp3', (0, None), [d['t'] for d in BM['events']['downbeat']])}
for n in ('Candy_Shop', 'Mambo', 'Private_Idaho'):
    g = json.load(open(A + 'gt_%s.json' % n)); SETS[n] = (g['mix'], (0, 120) if n == 'Private_Idaho' else (0, None), g['downbeats_s'])
for k, g in json.load(open(A + 'gt_escuta_hiphop.json')).items(): SETS['hh_' + k[:8]] = (g['mix'], tuple(g['trecho_s']), g['downbeats_s'])
want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(SETS)
os.makedirs(ROOT + 'lab/t1f', exist_ok=True)
for n in want:
    mix, (t0, t1), gt = SETS[n]; x, sr = librosa.load(mix, sr=44100, mono=True, offset=t0, duration=None if t1 is None else t1 - t0); dur = len(x) / sr
    tr = tempo.track(x, sr); beats = grid.extend_beats(tr['beats'], dur); ev = detect_drums(x, sr, P); dr = {c: [dict(t=t, strength=s) for t, s in ev[c]] for c in ev}
    oc = music.tempo_octave(tr['bpm'], beats, dr)
    if oc['rule'].startswith('dobro'): beats = music.double_beats(beats)
    F = S.beat_features(x, sr, beats); gt = None if gt is None else [g for g in gt if 0 < g < dur - 0.5]
    pickle.dump(dict(name=n, beats=beats, F=F, kick=np.array([e['t'] for e in dr['kick']]), snare=np.array([e['t'] for e in dr['snare']]), ks=np.array([e['strength'] for e in dr['kick']]), ss=np.array([e['strength'] for e in dr['snare']]),
                     gt=gt, dur=dur, oct=oc, mix=mix, trecho=(t0, t1)), open(ROOT + 'lab/t1f/%s.pkl' % n, 'wb'))
    print('CACHE', n, 'bpm', oc['bpm'], oc['rule'][:12], 'nbeats', len(beats), 'kick', len(dr['kick']), 'snare', len(dr['snare']), flush=True)
