# C5 / camera — dolly RETO entrando no cenario (referencia de qualidade: T1 na caverna/Mambo, 12-06) + orbita curta em volta
# do cubo + pedestal; no drop, empurrao para dentro (mola). Limites herdados do C1/C3: orbita pequena, lente ~32 mm.
import bpy, math, numpy as np
from mathutils import Vector


def _ease(x): return x * x * (3 - 2 * x)


def _curva(nos, t):
    """Catmull-Rom nos nos (um por perna): velocidade continua, sem parar a cada trecho."""
    i = int(min(t, len(nos) - 1.0001)); u = t - i
    p0, p1, p2, p3 = (np.array(nos[min(max(k, 0), len(nos) - 1)], float) for k in (i - 1, i, i + 1, i + 2))
    return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)


def constroi(sc, P, centro, ch):
    C, nf = P.CAM, ch['nf']; d0 = P.CENA['dist_cubo']
    cd = bpy.data.cameras.new('C5_Camera'); cd.lens = C['lens']; cd.sensor_width = C['sensor']; cd.sensor_fit = 'AUTO'; cd.clip_start = 0.1; cd.clip_end = 400
    cam = bpy.data.objects.new('C5_Camera', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    apos = np.maximum.accumulate((ch['drop'] > 0.01).astype(np.float32))                 # 1 depois do impacto do drop
    push = C['drop_push'] * apos * (1 - ch['drop'])                                      # sobe com a mesma constante do clarao
    rng = np.random.default_rng(3); tremor = rng.normal(0, 1, (nf, 3)) * C['kick_shake'] * ch['kick'][:, None]
    passo = C['perna_s'] * P.AUDIO['fps']
    pernas = max(1, int(round(nf / passo)))
    nos = [C['poses'][k % len(C['poses'])] for k in range(pernas + 1)]       # (graus em volta, recuo 0..1, altura)
    P.CENA['_nos'] = [int(round(k * (nf - 1) / pernas)) + 1 for k in range(pernas + 1)]
    P.CENA['_nos_lado'] = [n[0] for n in nos]
    for i in range(nf):
        orb, recuo, z = _curva(nos, i * pernas / max(nf - 1, 1))
        r = d0 + C['dolly'] * recuo - push[i]
        a = math.radians(orb); z = float(z)
        p = centro + Vector((math.sin(a) * r, -math.cos(a) * r, z)) + Vector(tremor[i])
        alvo = centro + Vector((0, 0, C['mira_z']))                                       # mira abaixo: cubo acima do meio
        cam.location = p; cam.rotation_quaternion = (alvo - p).to_track_quat('-Z', 'Y')
        cam.keyframe_insert('location', frame=i + 1); cam.keyframe_insert('rotation_quaternion', frame=i + 1)
    return cam
