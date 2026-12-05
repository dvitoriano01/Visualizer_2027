# Canal de TROCA DE ACORDE por batida (structure.analyse_structure -> harm_change) contra o gabarito dos stems (troca de chroma de Bass+Other/Leads
# nas batidas do gabarito, igual a test_music_gt_multi.py). Metricas: Pearson por batida e AUC para as batidas com troca forte (top 25% do gabarito).
# Uso: blender -b --factory-startup --python test_music_chords.py   -> assets/audio/analysis/music_chords_eval.json
import sys, json, glob, os
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import structure as S
ROOT = r'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SD = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
SW = json.load(open(A + 'sweet_music_gt.json'))
SETS = [dict(name='Sweet', mix=SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', beats=SW['beats_s'], st=[glob.glob(SD + 'Bass-*')[0], glob.glob(SD + 'Leads-*')[0]])]
for f in sorted(glob.glob(A + 'gt_*.json')):
    if 'escuta' in f: continue
    g = json.load(open(f)); d = [p for p in glob.glob(ROOT + 'reference/Audio Reference/Stems/*') if os.path.basename(p).startswith(g['name'])][0]
    SETS.append(dict(name=g['name'], mix=g['mix'], beats=g['beats_s'], st=[glob.glob(os.path.join(d, '*-%s-*' % n))[0] for n in ('Bass', 'Other')]))
SR, HOP = 22050, 256
def chg(y, beats):
    fr = librosa.time_to_frames(beats, sr=SR, hop_length=HOP); C = librosa.util.sync(librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP), fr, aggregate=np.median)[:, 1:]
    C = C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9); return np.r_[0, 1 - (C[:, 1:] * C[:, :-1]).sum(0)][:len(beats)]
def auc(s, lab):
    p, q = s[lab], s[~lab]; r = np.argsort(np.argsort(np.r_[p, q])); return float((r[:len(p)].sum() - len(p) * (len(p) - 1) / 2) / (len(p) * len(q)))
out = {}
for g in SETS:
    b = np.asarray(g['beats']); x, sr = librosa.load(g['mix'], sr=44100, mono=True); F = S.beat_features(x, sr, b); est = S._change(F['chroma'])
    gt = sum(chg(librosa.load(p, sr=SR, mono=True)[0], b) for p in g['st']); n = min(len(est), len(gt)); est, gt = est[:n], gt[:n]; lab = gt >= np.percentile(gt, 75)
    out[g['name']] = dict(corr=round(float(np.corrcoef(est, gt)[0, 1]), 3), auc=round(auc(est, lab), 3)); print('CHORD', g['name'], out[g['name']])
out['RESUMO'] = dict(corr=round(float(np.mean([v['corr'] for v in out.values()])), 3), auc=round(float(np.mean([v['auc'] for v in out.values()])), 3)); print('RESUMO', out['RESUMO'])
json.dump(out, open(A + 'music_chords_eval.json', 'w'), indent=1)
