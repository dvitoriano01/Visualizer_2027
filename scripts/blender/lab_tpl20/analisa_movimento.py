# Avalia o que ANIMA num clipe do motor: movimento por quadro, reatividade a cada papel (kick/snare/hat/baixo/downbeat) e tira de quadros.
# blender -b --factory-startup --python analisa_movimento.py -- <mp4> <analise.full.v02.json> <t0_s> <saida_prefixo> [larg=135]
# reatividade(papel) = movimento medio nos 100 ms APOS cada evento / movimento medio geral (>1.3 = reage; ~1 = indiferente).
import bpy, sys, os, json, shutil
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
mp4, aj, t0, pref = a[0], a[1], float(a[2]), a[3]
W = int(a[4]) if len(a) > 4 else 135
mc = bpy.data.movieclips.load(mp4); nfr = mc.frame_duration; fps = mc.fps
H = int(round(W * mc.size[1] / mc.size[0]))
sc = bpy.data.scenes.new('mv'); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.frame_start, sc.frame_end = 1, nfr; sc.view_settings.view_transform = 'Standard'
se = sc.sequence_editor_create(); coll = se.strips if hasattr(se, 'strips') else se.sequences
st = coll.new_movie('m', mp4, 1, 1); st.transform.scale_x = W / mc.size[0]; st.transform.scale_y = H / mc.size[1]
sc.render.image_settings.file_format = 'PNG'
tmp = pref + '_tmp'; os.makedirs(tmp, exist_ok=True); sc.render.filepath = tmp.replace(chr(92), '/') + '/q_'
bpy.ops.render.render(animation=True, scene='mv')
fr = []
for q in range(1, nfr + 1):
    im = bpy.data.images.load(os.path.join(tmp, 'q_%04d.png' % q), check_existing=False); im.colorspace_settings.name = 'Non-Color'
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    fr.append(px.reshape(H, W, 4)[:, :, :3])
shutil.rmtree(tmp, ignore_errors=True)
F = np.array(fr)                                       # (n,H,W,3), origem inferior
d = np.abs(np.diff(F, axis=0)).mean(axis=3)            # (n-1,H,W)
mov = np.concatenate([[0], d.mean(axis=(1, 2))])
lum = F.mean(axis=(1, 2, 3))
J = json.load(open(aj)); ev = J['events']
out = dict(arquivo=mp4, quadros=nfr, mov_medio=round(float(mov.mean()), 4), mov_cv=round(float(mov.std() / (mov.mean() + 1e-9)), 2),
           lum_min=round(float(lum.min()), 3), lum_max=round(float(lum.max()), 3),
           quadros_estaticos_pct=round(100 * float((mov < 0.15 * mov.mean()).mean()), 1))
# regiao: onde ha movimento (grade 3x3, fracao do total; linha 0 = base da imagem)
g = d.mean(axis=0); out['mapa_3x3_pct'] = [[round(100 * float(g[r * H // 3:(r + 1) * H // 3, c * W // 3:(c + 1) * W // 3].sum() / g.sum()), 1) for c in range(3)] for r in (2, 1, 0)]
rea = {}
for papel in ('kick', 'snare', 'hat', 'downbeat', 'bass_note'):
    ts = [e['t'] for e in ev.get(papel, []) if e.get('strength', 1.0) >= (0.7 if papel in ('kick', 'snare', 'hat') else 0.0)]
    qs = [int(round((t - t0) * fps)) for t in ts if 0 <= t - t0 < nfr / fps - 0.15]
    if len(qs) < 3: rea[papel] = dict(n=len(qs), reatividade=None); continue
    post = np.mean([mov[q + 1:q + 4].mean() for q in qs]); rea[papel] = dict(n=len(qs), reatividade=round(float(post / (mov.mean() + 1e-9)), 2))
out['reatividade'] = rea
json.dump(out, open(pref + '_mov.json', 'w'), indent=1)
# tira de 8 quadros (1 por segundo)
idx = [min(nfr - 1, int(i * fps)) for i in range(8)]
tira = np.concatenate([F[i] for i in idx], axis=1)
tira = np.concatenate([tira, np.ones((tira.shape[0], tira.shape[1], 1), np.float32)], axis=2)
img = bpy.data.images.new('t', tira.shape[1], tira.shape[0], alpha=False); img.pixels = tira.ravel().tolist()
img.filepath_raw = pref + '_tira.png'; img.file_format = 'PNG'; img.save()
print('MOV', json.dumps(out))
