# C3 — video com AUDIO de um .blend do c3_dentro (T1 dentro da Foto3D com IA). So renderiza; nao salva o .blend.
# blender -b <lab_c3_dentro_*.blend> --python render_c3_video.py -- <saida.mp4> [segundos] [pct] [spp]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; secs = float(a[1]) if len(a) > 1 else 10.0
pct = int(a[2]) if len(a) > 2 else 50; spp = int(a[3]) if len(a) > 3 else 16
sc = bpy.context.scene; fps = sc.render.fps / sc.render.fps_base
sc.frame_end = min(sc.frame_end, sc.frame_start + int(round(secs * fps)) - 1)
seq = sc.sequence_editor; nsom = len([s for s in (seq.strips_all if seq and hasattr(seq, 'strips_all') else (seq.sequences_all if seq else [])) if s.type == 'SOUND'])
sc.render.resolution_percentage = pct; sc.cycles.samples = spp; sc.cycles.use_denoising = True
pr = bpy.context.preferences.addons['cycles'].preferences
for tp in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tp; pr.get_devices(); [setattr(x, 'use', x.type == tp) for x in pr.devices]
        if any(x.type == tp for x in pr.devices): sc.cycles.device = 'GPU'; break
    except Exception: pass
try: sc.render.image_settings.media_type = 'VIDEO'   # Blender 5.x: video e um tipo de midia proprio
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'; r = sc.render.ffmpeg; r.format = 'MPEG4'; r.codec = 'H264'; r.constant_rate_factor = 'HIGH'
r.audio_codec = 'AAC'; r.audio_bitrate = 192; sc.render.filepath = out
print('C3V quadros %d-%d a %.0f fps, %d%%, %d amostras, faixas de som: %d' % (sc.frame_start, sc.frame_end, fps, pct, spp, nsom), flush=True)
bpy.ops.render.render(animation=True); print('C3V FIM', out, flush=True)
