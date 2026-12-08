# CINEMA: camera de mao (yaw/pitch/roll), tremor nos impactos e no kick, e o objeto chegando do fundo da cena.
# A camera gira DEPOIS do seguidor da foto: a foto fica parada no mundo e o quadro passeia por ela (so rotacao = sem
# deformar). Cabecalho e rodape sao filhos da camera, entao ficam parados na tela.
import bpy, math, numpy as np
from mathutils import Vector, Euler


def _ruido(t, periodo, semente):
    r = np.random.default_rng(semente).uniform(0, 2 * math.pi, 3)
    return (np.sin(2 * math.pi * t / periodo + r[0]) + 0.45 * np.sin(2 * math.pi * t * 2.3 / periodo + r[1])
            + 0.2 * np.sin(2 * math.pi * t * 5.1 / periodo + r[2])) / 1.65


def tremor(sc, P, cam, ch, nf):
    M, fps = P.MAO, P.AUDIO['fps']
    t = np.arange(nf) / fps
    imp = np.zeros(nf)
    for i in range(1, nf):
        imp[i] = max(imp[i - 1] * math.exp(-1.0 / (fps * M['impacto_dura_s'])), float(ch['drop'][i]))
    eixos = []
    for k, (amp, sem) in enumerate(((M['pitch'], 1), (M['yaw'], 2), (M['roll'], 3))):
        e = amp * _ruido(t, M['periodo_s'] * (1 + 0.17 * k), sem)
        e += (M['impacto'] * imp + M['kick'] * ch['kick'][:nf]) * _ruido(t, M['tremor_periodo_s'], sem + 10) * (0.4 if k == 2 else 1.0)
        eixos.append(np.radians(e))
    for i in range(nf):
        sc.frame_set(i + 1)
        cam.rotation_quaternion = cam.rotation_quaternion @ Euler((eixos[0][i], eixos[1][i], eixos[2][i])).to_quaternion()
        cam.keyframe_insert('rotation_quaternion', frame=i + 1)
    print('C5 mao: yaw %.1f, pitch %.1f graus (max)' % (math.degrees(np.abs(eixos[1]).max()), math.degrees(np.abs(eixos[0]).max())), flush=True)


def entrada(sc, P, cam, raiz, foto, centro, nf, t_ini, t_fim):
    """O objeto vem do fundo e chega em t_fim. O quanto 'fundo' e medido na foto, para ele nunca sumir dentro dela."""
    fps = P.AUDIO['fps']
    sc.frame_set(min(int(t_fim * fps) + 1, nf))
    olho = cam.matrix_world.translation.copy()
    dist = (centro - olho).length
    direcao = (centro - olho).normalized()
    ev = foto.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv = ev.matrix_world.inverted()
    livre = []
    for dx, dz in ((0, 0), (-0.8, 0), (0.8, 0), (0, 0.8), (0, -0.8)):
        d = (centro + Vector((dx, 0, dz)) - olho).normalized()
        ok, p, _, _ = ev.ray_cast(inv @ olho, (inv.to_3x3() @ d).normalized())
        if ok:
            livre.append((ev.matrix_world @ p - olho).length)
    fundo = float(np.clip((min(livre) - dist - 1.2) if livre else P.CUBO['entrada_m'], 0.0, P.CUBO['entrada_m']))
    for i in range(nf):
        u = float(np.clip((i / fps - t_ini) / max(t_fim - t_ini, 0.1), 0, 1))
        u = 1 - (1 - u) ** 3
        raiz.delta_location = direcao * fundo * (1 - u)
        raiz.keyframe_insert('delta_location', frame=i + 1)
    print('C5 entrada: cubo vem de %.1f m atras (%.1f s a %.1f s)' % (fundo, t_ini, t_fim), flush=True)
