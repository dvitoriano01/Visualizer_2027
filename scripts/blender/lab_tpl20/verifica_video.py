# Verifica um MP4 gerado pelo motor: fluxo de video (quadros, fps, tamanho) e fluxo de audio (duracao, canais) + SINCRONIA.
# blender -b --factory-startup --python verifica_video.py -- <mp4> [<json_saida>] [<analise.full.v02.json> <t0_s>]
# Sincronia (independente da analise): decodifica o audio DO MP4, mede o envelope de baixa frequencia (onsets de grave) e
# correlaciona com a variacao de luminancia do VIDEO decodificado; o atraso do pico de correlacao e o erro A/V em ms.
import bpy, sys, os, json
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
mp4 = a[0]
saida = a[1] if len(a) > 1 else None
out = dict(arquivo=mp4, bytes=os.path.getsize(mp4))

mc = bpy.data.movieclips.load(mp4)
out['video'] = dict(quadros=mc.frame_duration, fps=round(mc.fps, 3), largura=mc.size[0], altura=mc.size[1])

import aud
snd = aud.Sound(mp4)
sp = snd.specs
out['audio'] = dict(taxa=sp[0], canais=sp[1], duracao_s=round(snd.length / sp[0], 3) if snd.length > 100 else None)
dados = snd.data()                                    # (n, canais) float32
mono = dados.mean(axis=1) if dados.ndim == 2 else dados
sr = sp[0]
out['audio']['duracao_s'] = round(len(mono) / sr, 3)
out['audio']['rms'] = float(np.sqrt((mono ** 2).mean()))

# envelope de energia de graves (<150 Hz) por quadro de video, e luminancia media por quadro decodificada do MP4
fps = mc.fps; nfr = mc.frame_duration
n = int(len(mono))
from numpy.fft import rfft, irfft
X = rfft(mono); f = np.fft.rfftfreq(n, 1 / sr); X[f > 150] = 0
grave = irfft(X, n)
spq = int(sr / fps)
env = np.array([np.sqrt((grave[i * spq:(i + 1) * spq] ** 2).mean()) if (i + 1) * spq <= n else 0 for i in range(nfr)])
env_d = np.maximum(np.diff(env, prepend=env[0]), 0)

# luminancia: renderiza cada quadro do clipe pelo sequenciador numa cena temporaria 64 px
sc = bpy.data.scenes.new('vv')
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 64, 64, 100
sc.frame_start, sc.frame_end = 1, nfr
sc.view_settings.view_transform = 'Standard'
se = sc.sequence_editor_create()
coll = se.strips if hasattr(se, 'strips') else se.sequences
st = coll.new_movie('m', mp4, 1, 1)
st.transform.scale_x = 64 / mc.size[0]; st.transform.scale_y = 64 / mc.size[1]
sc.render.image_settings.file_format = 'PNG'
tmpd = os.path.join(os.path.dirname(os.path.abspath(mp4)), "_vv"); os.makedirs(tmpd, exist_ok=True)
sc.render.filepath = tmpd.replace(chr(92), "/") + "/q_"
bpy.ops.render.render(animation=True, scene="vv")      # (frame_set + render still NAO troca o quadro em cena nao ativa; animation=True troca)
lum = []
for q in range(1, nfr + 1):
    p = os.path.join(tmpd, "q_%04d.png" % q)
    im = bpy.data.images.load(p, check_existing=False); im.colorspace_settings.name = "Non-Color"
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    lum.append(float(px.reshape(-1, 4)[:, :3].mean()))
import shutil; shutil.rmtree(tmpd, ignore_errors=True)
lum = np.array(lum); lum_d = np.maximum(np.diff(lum, prepend=lum[0]), 0)


def z(v):
    v = v - v.mean(); s = v.std(); return v / s if s > 0 else v


c = {}
for lag in range(-12, 13):
    A, B = z(env_d), z(lum_d)
    c[lag] = float(np.mean(A[max(0, lag):len(A) + min(0, lag)] * B[max(0, -lag):len(B) + min(0, -lag)])) if len(A) > 20 else 0.0
melhor = max(c, key=c.get)
# interpolacao parabolica do pico (precisao sub-quadro); c[lag] correlaciona audio[i+lag] com video[i]  =>  atraso do video = -lag
frac = 0.0
if -12 < melhor < 12:
    y0, y1, y2 = c[melhor - 1], c[melhor], c[melhor + 1]
    den = (y0 - 2 * y1 + y2)
    frac = 0.5 * (y0 - y2) / den if den != 0 else 0.0
atraso_q = -(melhor + frac)
out['sincronia'] = dict(atraso_video_quadros=round(atraso_q, 2), atraso_video_ms=round(1000 * atraso_q / fps, 1), corr_pico=round(c[melhor], 3),
                        corr_lag0=round(c[0], 3), convencao='positivo = o video reage DEPOIS do grave do audio do MP4; meta do projeto: |erro| <= 33 ms')
out['luminancia'] = dict(min=float(lum.min()), max=float(lum.max()))
txt = json.dumps(out, indent=1)
print('VERIFICA', txt)
if saida:
    open(saida, 'w').write(txt)
