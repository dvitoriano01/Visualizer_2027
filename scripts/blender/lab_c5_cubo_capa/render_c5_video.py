# C5 — VIDEO com audio a partir do .blend salvo pelo build (lab/c5/c5_<tag>.blend). Liga a GPU (preferencia nao vai no .blend)
# e REUSA scripts/blender/e6_sphere_ring/render_video_audio.py (tira de som alinhada ao quadro 1, H.264 + AAC).
# blender -b F:/Projetos_2/Visualizer_2027/lab/c5/c5_beco.blend --python render_c5_video.py -- <saida.mp4> [pct=50] [spp=24]
import bpy, sys, os, runpy, time
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import c5_params as P
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; kv = dict(x.split('=', 1) for x in a[1:] if '=' in x)
sc = bpy.context.scene; sc.cycles.samples = int(kv.get('spp', P.RENDER['spp']))
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
t = time.time()
sys.argv = [sys.argv[0], '--', out, kv.get('pct', str(P.RENDER['pct'])), P.AUDIO['wav'], str(P.AUDIO['t0'])]
runpy.run_path(P.ROOT + '/scripts/blender/e6_sphere_ring/render_video_audio.py', run_name='__main__')
n = sc.frame_end - sc.frame_start + 1; dt = time.time() - t
print('C5 VIDEO %s: %d quadros em %.0f s (%.2f s/quadro)' % (out, n, dt, dt / n), flush=True)
try:
    import aud; s = aud.Sound(out); print('C5 AUDIO no mp4: %.2f s, %d Hz' % (s.length, s.specs[0]), flush=True)   # ISSUE-2026-12-03-05
except Exception as ex: print('C5 AUDIO verificacao falhou: %r' % ex, flush=True)
