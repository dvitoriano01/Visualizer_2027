# COMPASSO 3/4 x 4/4 a partir da MIX (frente A, EXPERIMENT 2026-12-05). Gabarito CONTROLADO: faixas 4/4 com tempo 1 validado (stems/escuta)
# editadas para 3/4 cortando a 4a batida de cada compasso (crossfade 10 ms) -> tempos 1 exatos conhecidos. Mede: pontuacao de compasso por pista
# (autocorrelacao das pistas por batida nos atrasos m, 2m, 4m e separabilidade de fase) em 4/4 originais (alarme falso) e 3/4 editadas (acerto),
# e o tempo 1 com meter=3 nas editadas.
# Uso: blender -b --factory-startup --python test_music_meter.py   -> assets/audio/analysis/music_meter_eval.json
import sys, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, mir_eval
from analyser import tempo, grid, structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; M = ROOT + 'reference/Audio Reference/Musicas/'
SW = json.load(open(A + 'sweet_music_gt.json')); BM = json.load(open(A + 'music_New_Order___Blue_Monday.json'))
G = {n: json.load(open(A + 'gt_%s.json' % n)) for n in ('Mambo', 'Private_Idaho', 'Candy_Shop')}
BASE = [dict(name='Sweet', mix=r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav', beats=SW['beats_s'], db=SW['downbeats_s'], dur=None),
        dict(name='Blue Monday', mix=M + 'New Order - Blue Monday.mp3', beats=BM['tempo']['beats_s'], db=[d['t'] for d in BM['events']['downbeat']], dur=120),
        dict(name='Mambo', mix=G['Mambo']['mix'], beats=G['Mambo']['beats_s'], db=G['Mambo']['downbeats_s'], dur=None),
        dict(name='Private Idaho', mix=G['Private_Idaho']['mix'], beats=G['Private_Idaho']['beats_s'], db=G['Private_Idaho']['downbeats_s'], dur=120),
        dict(name='Candy Shop', mix=G['Candy_Shop']['mix'], beats=G['Candy_Shop']['beats_s'], db=G['Candy_Shop']['downbeats_s'], dur=None)]

def to_34(x, sr, beats, db):
    """Corta a 4a batida de cada compasso 4/4 completo. Retorna (audio, tempos 1 novos)."""
    beats = np.asarray(beats); out = []; newdb = []; t = 0.0; xf = int(0.01 * sr)
    for k in range(len(db) - 1):
        bb = beats[(beats >= db[k] - 1e-3) & (beats < db[k + 1] - 1e-3)]
        if len(bb) != 4: continue
        seg = x[int(bb[0] * sr):int(bb[3] * sr)].copy()
        if out and xf < len(seg): seg[:xf] *= np.linspace(0, 1, xf); out[-1][-xf:] *= np.linspace(1, 0, xf)
        newdb.append(t); out.append(seg); t += len(seg) / sr
    return np.concatenate(out), np.array(newdb)

def cue_seq(F):
    harm = S._change(F['chroma']); bass = S._change(F['bchroma']) * (F['bass_e'] / (np.percentile(F['bass_e'], 95) + 1e-9)).clip(0, 1)
    e = np.log1p(F['rms'] / (np.median(F['rms']) + 1e-9)); k = F['low'] / (F['low'].std() + 1e-9)
    return dict(harm=harm, bass=bass, energy=e, kick=k, chroma=F['chroma'])

def meter_scores(F):
    c = cue_seq(F); r = {}
    for m in (3, 4):
        ac = {}
        for nm in ('harm', 'bass', 'energy', 'kick'):
            v = c[nm] - c[nm].mean(); den = (v * v).sum() + 1e-9
            ac[nm] = float(np.mean([(v[L:] * v[:-L]).sum() / den for L in (m, 2 * m, 4 * m) if L < len(v)]))
        C = c['chroma'] / (np.linalg.norm(c['chroma'], axis=0, keepdims=True) + 1e-9)   # auto-similaridade da harmonia por batida
        ac['chroma_sim'] = float(np.mean([np.mean((C[:, L:] * C[:, :-L]).sum(0)) for L in (m, 2 * m, 4 * m)]))
        sep = {nm: S._phase_vec(c[nm], m)[1] for nm in ('harm', 'bass', 'energy', 'kick')}
        r[m] = dict(ac={k: round(v, 3) for k, v in ac.items()}, sep={k: round(v, 3) for k, v in sep.items()})
    return r

out = {}
for g in BASE:
    x, sr = librosa.load(g['mix'], sr=44100, mono=True, duration=g['dur'])
    for kind in ('4/4', '3/4'):
        if kind == '3/4': y, ref = to_34(x, sr, g['beats'], [t for t in g['db'] if t < len(x) / sr])
        else: y, ref = x, np.array([t for t in g['db'] if t < len(x) / sr])
        dur = len(y) / sr; b = grid.extend_beats(tempo.track(y, sr)['beats'], dur); F = S.beat_features(y, sr, b); sc = meter_scores(F)
        r = dict(scores=sc)
        for m in (3, 4):
            dbi, _, j = S.downbeat_track(F, meter=m, parity_sep=None if m == 3 else S.PARITY_SEP); r['db_F_meter%d' % m] = round(mir_eval.beat.f_measure(ref[ref < dur - 0.5], b[dbi], 0.07), 3)
        out['%s %s' % (g['name'], kind)] = r; print('METER %-22s' % ('%s %s' % (g['name'], kind)), json.dumps(r))
json.dump(out, open(A + 'music_meter_eval.json', 'w'), indent=1)
