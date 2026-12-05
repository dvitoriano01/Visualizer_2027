# Tempo 1: variantes do rastreamento (pesos das pistas, eps do salto, trava) contra TODOS os gabaritos disponiveis. EXPERIMENT 2026-12-05.
# Gabaritos: stems (Sweet, Candy corrigida pela escuta, Mambo, Private Idaho), escuta do usuario (Blue Monday inteira = saida validada;
# 3 trechos de hip-hop 0:30-1:30 em gt_escuta_hiphop.json). Metrica: F (mir_eval, +-70 ms) dos tempos 1 + numero de saltos; pistas por posicao do gabarito.
# Uso: blender -b --factory-startup --python test_music_downbeat_variants.py   -> assets/audio/analysis/music_downbeat_variants_eval.json
import sys, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'
SW = json.load(open(A + 'sweet_music_gt.json')); BM = json.load(open(A + 'music_New_Order___Blue_Monday.json'))
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', downbeats_s=SW['downbeats_s'])]
SETS += [json.load(open(A + 'gt_%s.json' % n)) for n in ('Candy_Shop', 'Mambo', 'Private_Idaho')]
SETS += [dict(name='Blue Monday', mix=ROOT + 'reference/Audio Reference/Musicas/New Order - Blue Monday.mp3', downbeats_s=[d['t'] for d in BM['events']['downbeat']])]
for k, g in json.load(open(A + 'gt_escuta_hiphop.json')).items(): g['name'] = k[:14]; SETS.append(g)
W0 = dict(S.CUE_W)
VARS = {'atual': dict(weights=W0, eps=0.03),
        'paridade0.5': dict(weights=W0, eps=0.03, parity_sep=0.5), 'paridade0.8': dict(weights=W0, eps=0.03, parity_sep=0.8), 'paridade1.0': dict(weights=W0, eps=0.03, parity_sep=1.0),
        'sem_nov': dict(weights=dict(W0, nov=0.0), eps=0.03)}
out = {}
for g in SETS:
    t0, t1 = g.get('trecho_s', [0, None]); x, sr = librosa.load(g['mix'], sr=44100, mono=True, offset=t0, duration=None if t1 is None else t1 - t0)
    dur = len(x) / sr; b = grid.extend_beats(tempo.track(x, sr)['beats'], dur); F = S.beat_features(x, sr, b)
    ref = np.array(g['downbeats_s']); ref = ref[(ref > 0) & (ref < dur - 0.5)]; r = {}
    for vn, v in VARS.items():
        dbi, _, j = S.downbeat_track(F, weights=v['weights'], eps=v['eps'], parity_sep=v.get('parity_sep')); ph, conf, _ = S.downbeat_phase(F, weights=v['weights'])
        r[vn] = dict(F=round(mir_eval.beat.f_measure(ref, b[dbi], 0.07), 3), F_global=round(mir_eval.beat.f_measure(ref, b[ph::4], 0.07), 3), jumps=j, conf=round(conf, 3))
    # pistas reindexadas pela posicao do gabarito (0 = tempo 1 verdadeiro)
    _, _, det = S.downbeat_phase(F); near = np.argmin(np.abs(ref[None, :] - b[:, None]), axis=1); i_ref = [int(np.argmin(np.abs(b - t))) for t in ref]
    off = int(np.bincount(np.array(i_ref) % 4, minlength=4).argmax()); r['cues_pos_gt'] = {c: [v[(p + off) % 4] for p in range(4)] + ([v[4]] if len(v) > 4 else []) for c, v in det.items()}
    out[g['name']] = r; print('VAR %-14s' % g['name'], ' | '.join('%s F%.2f/g%.2f j%d' % (vn, r[vn]['F'], r[vn]['F_global'], r[vn]['jumps']) for vn in VARS), '| cues', json.dumps(r['cues_pos_gt']))
summ = {vn: dict(F_medio=round(float(np.mean([out[n][vn]['F'] for n in out])), 3), F_stems4=round(float(np.mean([out[n][vn]['F'] for n in ('Sweet', 'Candy Shop', 'Mambo', 'Private Idaho')])), 3),
               F_hiphop3=round(float(np.mean([out[n][vn]['F'] for n in list(out)[-3:]])), 3), saltos=int(sum(out[n][vn]['jumps'] for n in out))) for vn in VARS}
out['RESUMO'] = summ; print('RESUMO', json.dumps(summ)); json.dump(out, open(A + 'music_downbeat_variants_eval.json', 'w'), indent=1)
