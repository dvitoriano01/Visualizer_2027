# T1 — renderiza o clipe direto em MP4 (H.264 + AAC) com o audio do trecho (tira 'Musica' gravada pelo build).
# Uso: blender -b <T1.blend> --python render_t1_video.py -- <saida.mp4 ABSOLUTO> <percentual> [amostras] [f_ini f_fim]
import bpy, sys, time
a = sys.argv[sys.argv.index('--') + 1:]
OUT, PCT = a[0], int(a[1])
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
if len(a) > 2 and a[2] != '-': sc.cycles.samples = int(a[2])
if len(a) >= 5: sc.frame_start, sc.frame_end = int(a[3]), int(a[4])
try: sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'
r = sc.render.ffmpeg; r.format = 'MPEG4'; r.codec = 'H264'; r.constant_rate_factor = 'HIGH'
r.audio_codec = 'AAC'; r.audio_bitrate = 192; r.audio_channels = 'STEREO'
sc.render.filepath = OUT
t0 = time.time()
bpy.ops.render.render(animation=True)
print('[T1] VIDEO', OUT, sc.frame_start, sc.frame_end, 'tempo %.1fs' % (time.time() - t0))
try:
    import aud
    d = aud.Sound(OUT).data(); import numpy as np
    print('[T1] audio no mp4: %.2f s, rms %.3f' % (d.shape[0] / 48000.0, float(np.sqrt((d ** 2).mean()))))
except Exception as e:
    print('[T1] verificacao de audio falhou', e)
