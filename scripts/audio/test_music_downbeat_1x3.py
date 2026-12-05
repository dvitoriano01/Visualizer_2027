# Pistas candidatas para separar TEMPO 1 x TEMPO 3 (erro de meio compasso: Shoop pela escuta). EXPERIMENT 2026-12-05. So mede, nao muda o detector.
# Por faixa e por posicao do GABARITO (0 = tempo 1 verdadeiro): media z de (a) fluxo de agudos na batida (prato/crash, 6-11 kHz), (b) energia de agudos,
# (c) ataque de VOZ/melodia = fluxo positivo da parte HARMONICA (HPSS) em 300-3000 Hz, (d) kick (fluxo 30-150 Hz). Interessa: pos 0 > pos 2 em TODAS as faixas.
# Uso: blender -b --factory-startup --python test_music_downbeat_1x3.py   -> assets/audio/analysis/music_downbeat_1x3_eval.json
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'
SW = json.load(open(A + 'sweet_music_gt.json')); BM = json.load(open(A + 'music_New_Order___Blue_Monday.json'))
SETS = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', downbeats_s=SW['downbeats_s'])]
SETS += [json.load(open(A + 'gt_%s.json' % n)) for n in ('Candy_Shop', 'Mambo', 'Private_Idaho')]
SETS += [dict(name='Blue Monday', mix=ROOT + 'reference/Audio Reference/Musicas/New Order - Blue Monday.mp3', downbeats_s=[d['t'] for d in BM['events']['downbeat']], trecho_s=[0, 120])]
for k, g in json.load(open(A + 'gt_escuta_hiphop.json')).items(): g['name'] = k[:14]; SETS.append(g)
SR, HOP = 22050, 512
out = {}
for g in SETS:
    t0, t1 = g.get('trecho_s', [0, None]); x, sr = librosa.load(g['mix'], sr=44100, mono=True, offset=t0, duration=None if t1 is None else t1 - t0); dur = len(x) / sr
    b = grid.extend_beats(tempo.track(x, sr)['beats'], dur); F = S.beat_features(x, sr, b)
    y = librosa.resample(x, orig_sr=sr, target_sr=SR); H = np.abs(librosa.stft(librosa.effects.harmonic(y, margin=2.0), n_fft=2048, hop_length=HOP)); f = librosa.fft_frequencies(sr=SR, n_fft=2048)
    L = np.log1p(20 * H[(f >= 300) & (f < 3000)]); vfl = np.maximum(np.diff(L, axis=1, prepend=L[:, :1]), 0).sum(0)
    fr = np.clip(librosa.time_to_frames(b, sr=SR, hop_length=HOP), 0, len(vfl) - 1); voc = np.array([vfl[max(0, k - 2):k + 3].max() for k in fr[:-1]])
    ref = np.array(g['downbeats_s']); ref = ref[(ref > 0) & (ref < dur - 0.5)]; i_ref = [int(np.argmin(np.abs(b - t))) for t in ref]; off = int(np.bincount(np.array(i_ref) % 4, minlength=4).argmax())
    n = len(F['rms']); pos = (np.arange(n) - off) % 4; r = {}
    for nm, v in (('crash_fluxo', F['high']), ('agudos_energia', F['hi_e']), ('voz_ataque', voc[:n]), ('kick', F['low'])):
        z = (v - v.mean()) / (v.std() + 1e-9); r[nm] = [round(float(z[pos == p].mean()), 3) for p in range(4)]
    r['ok_1x3'] = {nm: bool(r[nm][0] > r[nm][2]) for nm in ('crash_fluxo', 'agudos_energia', 'voz_ataque', 'kick')}
    out[g['name']] = r; print('X13 %-14s' % g['name'], json.dumps(r))
tot = {nm: '%d/%d' % (sum(out[k]['ok_1x3'][nm] for k in out), len(out)) for nm in ('crash_fluxo', 'agudos_energia', 'voz_ataque', 'kick')}
out['RESUMO_pos0_maior_que_pos2'] = tot; print('RESUMO', tot); json.dump(out, open(A + 'music_downbeat_1x3_eval.json', 'w'), indent=1)
