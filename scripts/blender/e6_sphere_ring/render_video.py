# Renderiza a sequencia do E6 em MP4 (sem audio). Uso: blender -b <E6.blend> --python render_video.py -- <saida.mp4 ABSOLUTO> <percentual> [frame_ini frame_fim]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
OUT, PCT = a[0], int(a[1])
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
if len(a) >= 4: sc.frame_start, sc.frame_end = int(a[2]), int(a[3])
ok = False
try:
    try: sc.render.image_settings.media_type = 'VIDEO'          # Blender 5.x
    except Exception: pass
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    ok = True
except Exception as e:
    print('FFMPEG indisponivel:', repr(e))
sc.render.filepath = OUT if ok else OUT.rsplit('.', 1)[0] + '_'
bpy.ops.render.render(animation=True)
print('VIDEO', sc.render.filepath, 'frames', sc.frame_start, sc.frame_end, 'ffmpeg' if ok else 'png')
