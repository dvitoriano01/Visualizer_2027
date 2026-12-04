# Renderiza o E6 em MP4 COM audio (trecho do WAV alinhado ao quadro 1). Uso:
# blender -b <E6.blend> --python render_video_audio.py -- <saida.mp4 ABSOLUTO> <percentual> <wav> <inicio_s> [frame_ini frame_fim]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
OUT, PCT, WAV, T0 = a[0], int(a[1]), a[2], float(a[3])
sc = bpy.context.scene; sc.render.resolution_percentage = PCT
if len(a) >= 6: sc.frame_start, sc.frame_end = int(a[4]), int(a[5])
fps = sc.render.fps; off = int(round(T0 * fps))
se = sc.sequence_editor or sc.sequence_editor_create()
coll = se.strips if hasattr(se, 'strips') else se.sequences
exists = [s for s in coll if s.type == 'SOUND']
if exists: st = exists[0]                         # blend ja traz a tira (fonte sweet)
else:
    st = coll.new_sound('Musica', WAV, 1, 1 - off); st.frame_offset_start = off
st.frame_final_end = sc.frame_end + 1
try: sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'
r = sc.render.ffmpeg; r.format = 'MPEG4'; r.codec = 'H264'; r.constant_rate_factor = 'MEDIUM'; r.audio_codec = 'AAC'; r.audio_bitrate = 192; r.audio_channels = 'STEREO'
sc.render.filepath = OUT
bpy.ops.render.render(animation=True)
print('VIDEO', OUT, sc.frame_start, sc.frame_end, 'audio de', T0, 's')
