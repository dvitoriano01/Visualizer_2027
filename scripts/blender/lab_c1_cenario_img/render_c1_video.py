# C1 — video de prova: abre lab_c1_imagem.blend (gerado por build_c1.py imagem ...) e anima a camera: aproximacao (dolly)
# com balanco lateral leve, dentro dos limites medidos. Sem audio ainda (proximo passo: kick/tempo 1 dirigem a camera).
# blender -b --python render_c1_video.py -- <saida.mp4> [segundos]
import bpy, sys, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c1_params as P

V = dict(fps=30, dolly_m=2.5, sway_m=0.25, sway_hz=0.25, bob_m=0.08)   # parametros do movimento de prova
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; secs = float(a[1]) if len(a) > 1 else 6.0
sc = bpy.context.scene; src = bpy.data.objects['C1_cam_fonte']; M0 = src.matrix_world.copy()
cd = src.data.copy(); cd.lens = src.data.lens * P.CROP; cam = bpy.data.objects.new('C1_cam_video', cd); sc.collection.objects.link(cam)
n = int(secs * V['fps']); sc.frame_start, sc.frame_end = 1, n; sc.render.fps = V['fps']
for f in range(1, n + 1):
    t = (f - 1) / V['fps']; u = (f - 1) / max(1, n - 1); e = u * u * (3 - 2 * u)   # suavizado
    off = (V['sway_m'] * math.sin(2 * math.pi * V['sway_hz'] * t), V['bob_m'] * math.sin(2 * math.pi * 2 * V['sway_hz'] * t), -V['dolly_m'] * e)
    cam.matrix_world = M0 @ Matrix.Translation(Vector(off)); cam.keyframe_insert('location', frame=f)
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(d, 'use', d.type == tp) for d in pr.devices]
        if any(d.type == tp for d in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.camera = cam; sc.view_settings.view_transform = P.VT_REC; sc.cycles.samples = P.SPP_REC; sc.cycles.use_denoising = False
sc.render.resolution_percentage = 100
try: sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'; r = sc.render.ffmpeg; r.format = 'MPEG4'; r.codec = 'H264'; r.constant_rate_factor = 'HIGH'
sc.render.filepath = out; bpy.ops.render.render(animation=True); print('C1 VIDEO', out, n, 'quadros')
