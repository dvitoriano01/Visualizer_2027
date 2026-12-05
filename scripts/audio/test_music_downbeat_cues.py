# Diagnostico: pistas do tempo 1 (structure.downbeat_phase) na MIX, reindexadas pela posicao do GABARITO (0 = tempo 1 do gabarito). EXPERIMENT 2026-12-05.
# Mostra, por faixa, o vetor de cada pista e o total nas posicoes 0..3 do gabarito, e a posicao escolhida (0 = acerto).
# Uso: blender -b --factory-startup --python test_music_downbeat_cues.py
import sys, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure
ROOT = r'F:/Projetos_2/Visualizer_2027/'
SW = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json'))
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', beats_s=SW['beats_s'], downbeats_s=SW['downbeats_s'])]
SETS += [json.load(open(f)) for f in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json'))]
for g in SETS:
    x, sr = librosa.load(g['mix'], sr=44100, mono=True); dur = len(x) / sr; tr = tempo.track(x, sr); b = grid.extend_beats(tr['beats'], dur)
    gb = np.asarray(g['beats_s']); i0 = int(np.argmin(np.abs(gb - g['downbeats_s'][0]))); gpos = (np.arange(len(gb)) - i0) % 4
    near = np.argmin(np.abs(gb[None, :] - b[:-1, None]), axis=1); ok = np.abs(gb[near] - b[:-1]) < 0.07
    pos = gpos[near]; vals, cnt = np.unique((np.arange(len(pos)) - pos)[ok] % 4, return_counts=True); off = int(vals[np.argmax(cnt)])   # fase p do estimador <-> posicao (p - off) % 4 do gabarito
    F = structure.beat_features(x, sr, b); ph, conf, det = structure.downbeat_phase(F)
    re_ = {c: [v[(p + off) % 4] for p in range(4)] for c, v in det.items()}   # indice = posicao do gabarito
    print('CUES %-13s escolhida=pos %d conf %.2f alinhamento %.2f | %s' % (g['name'], (ph - off) % 4, conf, ok.mean(), json.dumps(re_)))
