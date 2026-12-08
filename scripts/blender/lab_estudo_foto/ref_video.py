# Referencia em video -> quadros pequenos (lab/ref/<nome>/), duracao, fps, tamanho e audio em WAV. So leitura do original.
# blender -b --factory-startup --python ref_video.py -- <video.mp4> <pasta_saida> [largura=270]
import bpy, sys, os

a = sys.argv[sys.argv.index('--') + 1:]
video, saida = a[0], a[1]
larg = int(dict(x.split('=', 1) for x in a[2:] if '=' in x).get('largura', 270))
os.makedirs(saida, exist_ok=True)
sc = bpy.context.scene
ed = sc.sequence_editor_create()
tiras = ed.strips if hasattr(ed, 'strips') else ed.sequences
v = tiras.new_movie('v', video, 1, 1)
e = v.elements[0]
w, h = e.orig_width, e.orig_height
fps = getattr(e, 'orig_fps', 30.0) or 30.0
n = v.frame_duration
sc.render.fps = int(round(fps)); sc.render.fps_base = int(round(fps)) / fps
sc.frame_start, sc.frame_end = 1, n
sc.render.resolution_x, sc.render.resolution_y = larg, int(round(larg * h / w))
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'
v.transform.scale_x = v.transform.scale_y = larg / w
print('REF %dx%d %.2f fps %d quadros %.2f s' % (w, h, fps, n, n / fps), flush=True)
try:
    s = tiras.new_sound('a', video, 2, 1)
    bpy.ops.sound.mixdown(filepath=saida + '/audio.wav', container='WAV', codec='PCM', format='S16')
    print('REF audio ok', flush=True)
except Exception as ex:
    print('REF sem audio: %r' % ex, flush=True)
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 80
sc.render.filepath = saida + '/q'
bpy.ops.render.render(animation=True)
print('REF FIM', flush=True)
