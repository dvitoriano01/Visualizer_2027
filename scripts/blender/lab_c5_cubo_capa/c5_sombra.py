# LUZ E SOMBRA EXPLICITAS: um refletor acompanha o cubo e joga uma poca de luz com a SOMBRA dele no chao (ou no que
# estiver logo abaixo dele na tela). O ponto e achado por raio da camera na foto 3D, entao vale para qualquer foto.
# So o refletor enxerga o "molde" que faz a sombra; as outras luzes passam por ele.
import numpy as np
import bpy, math
from mathutils import Vector


def _raio_tela(sc, cam, sx, sy):
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    p = tl + (tr - tl) * sx + (bl - tl) * sy
    o = cam.matrix_world.translation.copy()
    return o, (p - o).normalized()


def _bate(fotos, o, d):
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in fotos:
        ev = ob.evaluated_get(dg); inv = ev.matrix_world.inverted()
        ok, p, _, _ = ev.ray_cast(inv @ o, (inv.to_3x3() @ d).normalized())
        if ok:
            return ev.matrix_world @ p
    return None


def _piso(sc, cam, fotos, sx, sy):
    """Quanto a superficie em volta do ponto da tela e CHAO (normal para cima): 0 = de frente/parede, 1 = chao."""
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for dx in (-0.08, -0.04, 0.0, 0.04, 0.08):
        for dy in (-0.03, 0.0, 0.03):
            o, d = _raio_tela(sc, cam, sx + dx, sy + dy)
            for ob in fotos:
                ev = ob.evaluated_get(dg); inv = ev.matrix_world.inverted()
                ok, _, n, _ = ev.ray_cast(inv @ o, (inv.to_3x3() @ d).normalized())
                if ok:
                    zs.append(abs((inv.to_3x3().transposed() @ n).normalized().z)); break
    return sorted(zs)[len(zs) // 2] if zs else 0.0


def constroi(sc, P, cam, raiz, fotos, luz_cubo, ch, nf, quadro, ativo):
    """quadro = quadro em que o cubo esta no ponto principal; ativo(f) -> o cubo aparece neste quadro."""
    from bpy_extras.object_utils import world_to_camera_view
    S, h = P.SOMBRA, P.CUBO['aresta'] / 2
    sc.frame_set(quadro)
    M = raiz.matrix_world.copy(); C = M.translation.copy()
    baixo = max(1 - world_to_camera_view(sc, cam, M @ Vector((x, y, z))).y for x in (-h, h) for y in (-h, h) for z in (-h, h))
    sy = min(baixo + S['abaixo'], S['y_max'])
    y_max = S['y_max']
    if P.CENA.get('multiplano'):   # chao em perspectiva de verdade: desce na tela ate o chao ficar a uma distancia parecida com a do cubo
        y_max = S['y_max_multi'] if sc.render.resolution_y >= sc.render.resolution_x else 0.96; olho = cam.matrix_world.translation
        for sy in np.linspace(min(sy, y_max), y_max, 10):
            o, d = _raio_tela(sc, cam, S['x'], float(sy)); p = _bate(fotos[::-1], o, d)
            if p is not None and (p - olho).length <= S['chao_rel'] * (C - olho).length:
                break
        sy = float(sy)
    o, d = _raio_tela(sc, cam, S['x'], sy)
    chao = _bate(fotos[::-1], o, d)
    if chao is None:
        chao = C + Vector((0, 0.5, -3.0))
    # luz o mais de cima e de lado possivel, desde que a sombra continue visivel (de frente ela parece um 2o cubo)
    reto = (C - chao).normalized()
    for k in (1.0, 0.7, 0.45, 0.2, 0.0):
        sobe = (reto + Vector((0.0, 0.0, S['de_cima'])) * k).normalized()
        p = _bate(fotos[::-1], C, -sobe)
        if p is None:
            continue
        v = world_to_camera_view(sc, cam, p)
        if k == 0.0 or (0.12 < v.x < 0.88 and baixo + 0.03 < 1 - v.y < y_max):
            chao = p
            break
    else:
        sobe = reto
    dist = (C - chao).length
    peso = k
    v = world_to_camera_view(sc, cam, chao)
    nz = _piso(sc, cam, fotos[::-1], v.x, 1 - v.y)
    piso = min(max((nz - S['piso'][0]) / (S['piso'][1] - S['piso'][0]), 0.0), 1.0)
    mistura = lambda par, ch_: par + (ch_ - par) * piso
    alto = dist * S['altura']
    D = dist + alto

    # tamanho em PROPORCAO ao cubo na tela: o chao fica mais longe que o cubo, entao o molde cresce na mesma razao
    olho = cam.matrix_world.translation; eixo = -cam.matrix_world.col[2].xyz.normalized()
    longe_rel = (chao - olho).dot(eixo) / max((C - olho).dot(eixo), 0.1)
    razao = min(max(S['tamanho'] * longe_rel / (1 + 1 / S['altura']), 0.4), S['molde_max'])
    me = bpy.data.meshes.new('C5_Sombra_Molde')                # um molde por formato
    k = h * razao
    v_ = [(x, y, z) for x in (-k, k) for y in (-k, k) for z in (-k, k)]
    me.from_pydata(v_, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    molde = bpy.data.objects.new('C5_Sombra_Molde', me); molde.parent = raiz; sc.collection.objects.link(molde)
    for a in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        setattr(molde, a, False)
    molde.display_type = 'BOUNDS'

    ld = bpy.data.lights.new('C5_Luz_Sombra', 'SPOT')
    ld.spot_size = min(2 * math.atan(S['poca'] * 2 * h * longe_rel / D), math.radians(120)); ld.spot_blend = mistura(1.0, S['borda'])
    ld.shadow_soft_size = mistura(S['raio_parede'], S['raio']) * 2 * h
    lo = bpy.data.objects.new('C5_Luz_Sombra', ld); sc.collection.objects.link(lo)

    def colecao(nome, objs):
        c = bpy.data.collections.new(nome)
        for x in objs:
            c.objects.link(x)
        return c

    lo.light_linking.receiver_collection = colecao('C5_recebe_sombra', fotos)
    lo.light_linking.blocker_collection = colecao('C5_faz_sombra', [molde])
    sem = bpy.data.collections.get('C5_ignora_molde') or bpy.data.collections.new('C5_ignora_molde')
    sem.objects.link(molde); sem.collection_objects[len(sem.objects) - 1].light_linking.link_state = 'EXCLUDE'
    for x in sc.objects:                                   # as outras luzes atravessam o molde
        if x.type == 'LIGHT' and not x.name.startswith('C5_Luz_Sombra'):
            x.light_linking.blocker_collection = sem

    sc.frame_set(quadro); na_camera = cam.matrix_world.to_quaternion().inverted() @ sobe
    base = S['forca'] * mistura(S['forca_parede'], 1.0) * 4 * math.pi * D * D
    for i in range(nf):
        f = i + 1
        sc.frame_set(f)
        d_ = cam.matrix_world.to_quaternion() @ na_camera      # a luz gira com a camera: a sombra fica centrada sob o cubo
        lo.location = raiz.matrix_world.translation + d_ * alto; lo.keyframe_insert('location', frame=f)
        lo.rotation_euler = (-d_).to_track_quat('-Z', 'Y').to_euler(); lo.keyframe_insert('rotation_euler', frame=f)
        mult = S['base'] + S['kick'] * float(ch['kick'][i]) + S['baixo'] * float(ch['bass'][i]) + S['drop'] * float(ch['drop'][i])
        ld.energy = base * mult if ativo(f) else 0.0; ld.keyframe_insert('energy', frame=f)
        ld.color = luz_cubo.color; ld.keyframe_insert('color', frame=f)
    print('C5 sombra: molde x%.2f (chao %.2f x a distancia do cubo)' % (razao, longe_rel), flush=True)
    print('C5 sombra: piso %.2f (normal %.2f); luz de cima/lado %.2f; chao na tela y=%.2f, a %.1f m do cubo; refletor %.0f W' % (piso, nz, peso, sy, dist, base), flush=True)
    return lo
