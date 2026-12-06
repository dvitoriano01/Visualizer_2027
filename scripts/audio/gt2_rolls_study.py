# GT2 (2026-12-06) - ESTUDO: perfil de densidade e velocidade dos rolls de build-up do produtor (VUF1 MIDI Fills, 140 BPM). So leitura do E:.
# Uso: blender -b --factory-startup --python scripts/audio/gt2_rolls_study.py  -> assets/audio/gt2/estudo_rolls.json
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
import numpy as np
from gt2_common import ROOT, midi_notes, save_json
from gt2_build import vuf_pairs
bar = 240 / 140.0; R = []
for p in vuf_pairs():
    try: nt, _, _, _ = midi_notes(p['midi'], 140.0)
    except ValueError: continue
    t = np.array(sorted(set(round(n[0], 3) for n in nt))); v = np.array([n[3] for n in sorted(nt)])
    nb = p['bars']; d = [int(((t >= i * bar) & (t < (i + 1) * bar)).sum()) for i in range(nb)]
    vb = [round(float(np.mean([n[3] for n in nt if i * bar <= n[0] < (i + 1) * bar])), 1) if d[i] else 0 for i in range(nb)]
    R.append(dict(fill=os.path.basename(p['midi']), compassos=nb, notas_por_compasso=d, vel_media=vb))
oito = [r for r in R if r['compassos'] == 8]; D = np.array([r['notas_por_compasso'] for r in oito], float); V = np.array([r['vel_media'] for r in oito], float)
res = dict(n=len(R), n_8compassos=len(oito), densidade_mediana_por_compasso=np.median(D, 0).tolist(), densidade_p25=np.percentile(D, 25, 0).tolist(),
           densidade_p75=np.percentile(D, 75, 0).tolist(), vel_mediana_por_compasso=np.median(V, 0).tolist(),
           razao_ultimo_sobre_primeiro=round(float(np.median((D[:, -1] + 1) / (D[:, 0] + 1))), 2), fills=R)
save_json(ROOT + 'assets/audio/gt2/estudo_rolls.json', res)
print({k: v for k, v in res.items() if k != 'fills'})
