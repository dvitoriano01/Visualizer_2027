# KICK4: extrai o pool frouxo + atributos (mesmo extrator do KICK3) nos 12 casos sinteticos do bench BAIXO2 (lab/baixo2, verdade exata kicks_true).
# Grupos: k808_tr (808_longo_0, 808_sint_0, sem_baixo_0 = treino), k808_va (os _1 = validacao), kout_va (kick_cauda, sidechain, staccato: so regressao).
# Cache lab/kick4/pool808.json (fora do Git). Uso: blender -b --factory-startup --python test_drums_kick4_feat.py
import sys, os, json, re
import numpy as np
src = open('F:/Projetos_2/Visualizer_2027/scripts/audio/test_drums_kick3_feat.py', encoding='utf-8').read().split('def rnd(F)')[0]
exec(compile(src, 'kick3_feat', 'exec'))
from scipy.io import wavfile
B2 = ROOT + '/lab/baixo2/'; OUT4 = ROOT + '/lab/kick4'; os.makedirs(OUT4, exist_ok=True); R4 = {}
def rnd(F): return {k: [round(float(v), 4) for v in vv] for k, vv in F.items()}
for cid in sorted(re.sub(r'^mix_|\.wav$', '', f) for f in os.listdir(B2) if f.startswith('mix_')):
    sr, m = wavfile.read(B2 + 'mix_%s.wav' % cid)
    x = (m.astype(np.float32) / 32768); x = x.mean(1) if x.ndim == 2 else x
    if sr != SR: import librosa; x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    T = np.load(B2 + 'truth_%s.npz' % cid)['kicks_true']; tipo = cid.rsplit('_', 1)[0]; v = cid.rsplit('_', 1)[1]
    g = ('k808_tr' if v == '0' else 'k808_va') if tipo in ('808_longo', '808_sint', 'sem_baixo') else 'kout_va'
    f, bts, cen, en = one(x); R4[cid] = dict(grupo=g, dur=len(x) / SR, gt=[round(float(t), 4) for t in T], beats=[round(float(b), 4) for b in bts], f=rnd(f), cen=cen, en=en)
    print('K4', cid, g, len(f['t']), 'pool;', int(sum(f['t7'])), 't7; gt', len(T), flush=True)
json.dump(R4, open(OUT4 + '/pool808.json', 'w')); print('K4 FIM', flush=True)
