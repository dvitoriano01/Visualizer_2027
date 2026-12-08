# Cameras em CLOSE na galeria 3D (usuario, 2026-12-08: levar as 3 cameras do C5 aos modelos 3D reais).
# Aqui o giro e de verdade: o fundo e geometria, entao a perspectiva muda sem truque e sem risco de borda de foto.
import math
import bpy
from mathutils import Vector

# varre = graus do giro; acima de ~44 a coluna do primeiro portico entra na frente da placa
# close = parte do menor lado da tela que a placa ocupa (em pe: largura; deitado: altura)
CAMS = dict(lente=50.0, close=(0.90, 0.68), fstop=1.0, varre=44.0,
            alta=dict(sentido=1, el=(22.0, 14.0)), baixa=dict(sentido=-1, el=(-12.0, -12.0)))   # el = (em pe, deitado)


def constroi(sc, alvo, lado, planos):
    """alvo = centro da peca principal; lado = largura dela (m); planos = [(quadro_ini, quadro_fim, tipo)]."""
    w, h = sc.render.resolution_x, sc.render.resolution_y
    close = CAMS['close'][0 if h >= w else 1]
    dist = lado * CAMS['lente'] / (close * 36.0 * min(w, h) / max(w, h))
    principal = sc.camera
    cams = {'principal': principal}
    for tipo in ('alta', 'baixa'):
        cd = bpy.data.cameras.new('cam_' + tipo)
        cd.lens, cd.sensor_width = CAMS['lente'], 36.0
        cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, dist, CAMS['fstop']
        o = bpy.data.objects.new(cd.name, cd)
        sc.collection.objects.link(o)
        cams[tipo] = o
    for a, b, tipo in planos:
        if tipo == 'principal':
            continue
        K, o = CAMS[tipo], cams[tipo]
        anterior = None
        for f in range(a, b + 1):
            u = (f - a) / max(b - a, 1)
            u = 0.35 * u + 0.65 * u * u * (3 - 2 * u)
            az = math.radians(K['sentido'] * CAMS['varre'] * (u - 0.5))
            el = math.radians(K['el'][0 if h >= w else 1])
            o.location = alvo + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
            e = (alvo - o.location).to_track_quat('-Z', 'Y').to_euler('XYZ', anterior) if anterior else \
                (alvo - o.location).to_track_quat('-Z', 'Y').to_euler('XYZ')
            anterior = e
            o.rotation_euler = e
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)
    sc.timeline_markers.clear()
    for n, (a, b, tipo) in enumerate(planos):
        m = sc.timeline_markers.new('%02d_%s' % (n + 1, tipo), frame=a)
        m.camera = cams[tipo]
    print('T3 cameras: placa a %.1f m; %s' % (dist, planos), flush=True)
