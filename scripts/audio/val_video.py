# VAL (EXPERIMENT 2026-12-05): VIDEO-ESCUTA de 20 s por faixa: audio da mix a -6 dB + grafico das 3 curvas da exportacao (padrao atual: tuned4) com cursor.
# Faixas (de cima p/ baixo): VOZ (laranja, vocal_env), LEADS (verde, lead_env2), BAIXO (azul, bass_env). Curvas normalizadas 0..1 pela propria exportacao.
# Uso: blender -b --factory-startup --python scripts/audio/val_video.py -- <Sweet|Love_Missile> [inicio_s|auto]   -> renders/iterations/val_<faixa>.mp4
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, bpy
from analyser import export
ROOT = 'F:/Projetos_2/Visualizer_2027/'; SR = 44100; FPSV = 24; DUR = 20; W, H = 1280, 360
SW = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/SWEET DISPOSITION [AUDIO TEST] EDIT.wav'
a = sys.argv[sys.argv.index('--') + 1:]; nm = a[0]; t0a = a[1] if len(a) > 1 else 'auto'
mix = SW if nm == 'Sweet' else json.load(open(ROOT + 'assets/audio/analysis/gt_%s.json' % nm))['mix']
P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
CF = ROOT + 'lab/val/curves_%s.npz' % nm
if os.path.exists(CF): z = np.load(CF); cv = {k: z[k] for k in z.files}
else:
    xs, sr = librosa.load(mix, sr=SR, mono=False); xs = xs if xs.ndim == 2 else np.vstack([xs, xs])
    J = export.export_full(xs.mean(0), sr, P, source=dict(filename=os.path.basename(mix), channels=2, decoder='x'), x_lr=xs)
    cv = {k: np.asarray(J['curves'][k], float) for k in ('vocal_env', 'lead_env2', 'bass_env')}; np.savez(CF, **cv)
n = min(len(v) for v in cv.values()); tot = n / 100.0
if t0a == 'auto':   # janela de 20 s com as tres curvas ativas e variando (mais "evento": soma do desvio padrao local, penaliza curva morta)
    best, bt = -1, 10
    for t in range(5, int(tot - DUR - 5), 1):
        s = [cv[k][t * 100:(t + DUR) * 100] for k in cv]; sc = sum(min(x.std(), 0.3) * min(x.mean() * 3, 1) for x in s)
        if sc > best: best, bt = sc, t
    T0 = bt
else: T0 = int(t0a)
print('JANELA', nm, T0, '-', T0 + DUR, flush=True)
# ---- quadros (PNG) com numpy: fundo escuro, 3 faixas em area, cursor
PW = W - 40; lanes = [('vocal_env', (1.0, 0.55, 0.1)), ('lead_env2', (0.2, 0.85, 0.35)), ('bass_env', (0.25, 0.55, 1.0))]; LH = (H - 30) // 3
def lane_img(col):
    br = np.zeros((H, W, 3), np.float32); dm = np.zeros((H, W, 3), np.float32); br[:] = 0.04; dm[:] = 0.04
    for li, (k, c) in enumerate(lanes):
        y0 = 10 + li * (LH + 5); v = cv[k][T0 * 100:(T0 + DUR) * 100]
        br[y0 + LH, 20:W - 20] = 0.25; dm[y0 + LH, 20:W - 20] = 0.25
        br[y0:y0 + LH, 4:14] = c; dm[y0:y0 + LH, 4:14] = c   # marca de cor da faixa
        for x in range(PW):
            seg = v[int(x * len(v) / PW): max(int((x + 1) * len(v) / PW), int(x * len(v) / PW) + 1)]; h = int(round(float(seg.max()) * (LH - 2))) if len(seg) else 0
            if h > 0: br[y0 + LH - h:y0 + LH, 20 + x] = c; dm[y0 + LH - h:y0 + LH, 20 + x] = [q * 0.32 for q in c]
    return br, dm
br, dm = lane_img(None); fdir = ROOT + 'lab/val/frames_%s/' % nm; os.makedirs(fdir, exist_ok=True)
img = bpy.data.images.new('f', W, H, alpha=False); img.colorspace_settings.name = 'sRGB'
NF = FPSV * DUR; t0 = time.time()
for f in range(NF):
    cx = 20 + int(PW * f / NF); fr = np.concatenate([br[:, :cx], dm[:, cx:]], 1).copy(); fr[:, cx:cx + 2] = 1.0
    out = np.ones((H, W, 4), np.float32); out[..., :3] = fr[::-1]   # PNG: origem embaixo
    img.pixels.foreach_set(out.ravel()); img.filepath_raw = fdir + 'f_%04d.png' % (f + 1); img.file_format = 'PNG'; img.save()
print('QUADROS', NF, round(time.time() - t0), 's', flush=True)
# ---- VSE: sequencia de imagens + tira de som (mix a -6 dB) -> MP4
sc = bpy.context.scene; sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100; sc.render.fps = FPSV
sc.frame_start = 1; sc.frame_end = NF; se = sc.sequence_editor_create(); coll = se.strips if hasattr(se, 'strips') else se.sequences
st = coll.new_image('curvas', fdir + 'f_0001.png', 1, 1)
for f in range(2, NF + 1): st.elements.append('f_%04d.png' % f)
off = int(round(T0 * FPSV)); so = coll.new_sound('mix', mix, 2, 1 - off); so.frame_offset_start = off; so.frame_final_end = NF + 1; so.volume = 10 ** (-6 / 20)
try: sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'; sc.view_settings.view_transform = 'Standard'
r = sc.render.ffmpeg; r.format = 'MPEG4'; r.codec = 'H264'; r.constant_rate_factor = 'MEDIUM'; r.audio_codec = 'AAC'; r.audio_bitrate = 192; r.audio_channels = 'STEREO'
outp = ROOT + 'renders/iterations/val_%s.mp4' % nm; sc.render.filepath = outp; bpy.ops.render.render(animation=True)
try:
    import aud; d = aud.Sound(outp).data(); print('AUDIO_MP4', d.shape, 'dur', round(d.shape[0] / 44100, 2), 'RMS', round(float(np.sqrt((d.astype(float) ** 2).mean())), 4))
except Exception as e: print('AUD_FAIL', e)
print('VIDEO', outp, 'janela', T0, T0 + DUR)
