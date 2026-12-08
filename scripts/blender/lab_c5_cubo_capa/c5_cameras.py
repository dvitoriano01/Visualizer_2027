# C5 / 3 cameras intercaladas (usuario, 2026-12-08): a principal, uma ALTA (olha para baixo) e uma BAIXA (olha para cima),
# as duas em CLOSE no cubo e girando em volta dele (uma da esquerda para a direita, a outra ao contrario), fundo levemente
# desfocado.
# Truque: foto, sombra e legendas acompanham a camera nova; so o cubo e as particulas sao vistos de outro angulo (3D de
# verdade). O fundo muda pouco (horizonte sobe/desce e desliza), entao a foto nunca e vista de lado nem entorta.
# As legendas ficam num suporte que segue a camera ativa: paradas na tela e do mesmo tamanho (o zoom das novas e
# compensado e elas ficam logo a frente do cubo). Nas novas o desfoque e so o do fundo, leve e constante; o ciclo do kick 1 vale na camera principal.
import bpy, math, numpy as np
from mathutils import Matrix, Vector


def plano_de_cortes(P, ch, nf, ini, fim):
    """-> lista (quadro_ini, quadro_fim, 'principal'|'alta'|'baixa'); cortes no tempo 1."""
    import c5_lente
    C, fps = P.PLANOS, P.AUDIO['fps']
    tempos = [m for m in c5_lente.momentos(P, ch, nf) if ini + C['minimo_s'] <= m < fim - C['minimo_s']][::C['compassos']]
    cortes = [1] + [int(round(t * fps)) + 1 for t in tempos] + [min(int(round(fim * fps)) + 1, nf + 1), nf + 1]
    ordem = ('principal', 'alta', 'baixa')
    planos = []
    for n, (a, b) in enumerate(zip(cortes[:-1], cortes[1:])):
        if b > a:
            planos.append((a, b - 1, 'principal' if a >= int(round(fim * fps)) + 1 else ordem[n % 3]))
    return planos


def _constante(obj, quadros):
    """Sem mistura entre o ultimo quadro de um plano e o primeiro do seguinte (o desfoque de movimento borraria o corte)."""
    from bpy_extras import anim_utils
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) in quadros:
                k.interpolation = 'CONSTANT'


def segura_cubo(sc, P, raiz, planos, nf):
    """Nos planos alto e baixo o cubo gira menos, para o giro da CAMERA aparecer (uma vez: o cubo e dos dois formatos)."""
    giro = []
    for f in range(1, nf + 1):
        sc.frame_set(f); giro.append(Vector(raiz.rotation_euler))
    lento = {f for a, b, q in planos if q != 'principal' for f in range(a, b + 1)}
    atual = giro[0].copy()
    for f in range(2, nf + 1):
        atual += (giro[f - 1] - giro[f - 2]) * (P.PLANOS['giro_cubo'] if f in lento else 1.0)
        raiz.rotation_euler = atual; raiz.keyframe_insert('rotation_euler', frame=f)


def constroi(sc, P, x, raiz, planos, nf):
    """Chamar por ultimo (depois de lente e sombra)."""
    C, cam, h = P.PLANOS, x['cam'], P.CUBO['aresta'] / 2
    emp = x['emp']
    luzes = [o for o in sc.objects if o.name.startswith(('C5_Luz_Sombra', 'C5_Luz_Respingo'))]
    A, E, W, centro, Lm, L = [], [], [], [], [], {o.name: [] for o in luzes}
    for f in range(1, nf + 1):                       # o que ja esta animado para a camera principal
        sc.frame_set(f); bpy.context.view_layer.update()
        A.append(cam.matrix_world.copy()); E.append(emp.matrix_world.copy()); centro.append(raiz.matrix_world.translation.copy())
        W.append(raiz.matrix_world.copy())
        Lm.append(cam.data.lens)                     # a lente principal e animada
        for o in luzes:
            L[o.name].append(o.matrix_world.copy())

    novas = {}
    for nome in ('alta', 'baixa'):
        c = cam.copy(); c.data = cam.data.copy(); c.name = c.data.name = 'C5_Camera_' + nome
        c.animation_data_clear(); c.data.animation_data_clear(); sc.collection.objects.link(c); c.rotation_mode = 'QUATERNION'
        novas[nome] = c

    # suporte das legendas: segue a camera ativa
    suporte = bpy.data.objects.new('C5_HUD_suporte', None); sc.collection.objects.link(suporte); suporte.rotation_mode = 'QUATERNION'
    presos = [o for o in cam.children]
    for o in presos:
        o.parent = suporte

    ativa = list(A)                                  # matriz da camera ativa, quadro a quadro
    foto = list(E)
    luz = {n: list(v) for n, v in L.items()}
    escala = [(1.0, 1.0)] * nf                       # das legendas: (lado a lado, profundidade)
    N = C['niveis'][C['nivel']]
    def pose(i, qual, a, b):                         # -> (avanco do plano 0..1, orbita em volta do cubo, camera apontada)
        K = C[qual]
        u = float(np.clip((min(max(i + 1, a), b) - a) / max(b - a, 1), 0, 1))
        u = 0.35 * u + 0.65 * u * u * (3 - 2 * u)
        Rz = Matrix.Rotation(math.radians(K['centro'] + K['sentido'] * N['varre'] * (u - 0.5)), 4, 'Z')
        direita = (Rz @ A[i]).col[0].xyz.normalized()
        R = Matrix.Rotation(-math.radians(K['el']), 4, direita) @ Rz
        T = Matrix.Translation(centro[i])
        orbita = T @ R @ T.inverted() @ A[i]
        ao_cubo = (orbita.inverted() @ centro[i]).normalized()      # close: o objeto no meio da tela
        return u, orbita, orbita @ Vector((0, 0, -1)).rotation_difference(ao_cubo).to_matrix().to_4x4()

    # close: mede a silhueta do cubo nas novas e fecha a lente ate ele ocupar `close` da tela (9 de cada 10 quadros cabem)
    novos = [(f - 1, q, a, b) for a, b, q in planos if q != 'principal' for f in range(a, b + 1, 3)]
    i0 = novos[0][0] if novos else 0
    sc.frame_set(i0 + 1); bpy.context.view_layer.update()
    pecas = [o for o in raiz.children_recursive if o.type == 'MESH' and o.visible_camera and not o.hide_render]   # sem os moldes de sombra
    pts = [raiz.matrix_world.inverted() @ o.matrix_world @ Vector(v) for o in pecas for v in o.bound_box]
    tr, _, bl, tl = cam.data.view_frame(scene=sc)
    tela = (abs(tr.x - tl.x) / abs(tr.z), abs(tl.y - bl.y) / abs(tr.z))
    lado = 0 if tela[1] >= tela[0] else 1            # em pe manda a largura; deitado, a altura
    tam = []
    for i, q, a, b in novos:
        inv = pose(i, q, a, b)[2].inverted()
        v = [inv @ (W[i] @ p) for p in pts]
        tam.append(2 * max(abs(p[lado] / p.z) for p in v) * Lm[i] / Lm[i0])
    alvo = C['close'][lado]
    zoom = max(1.0, alvo * tela[lado] / float(np.percentile(tam, 90))) if tam else 1.0

    for a, b, qual in planos:
        if qual == 'principal':
            continue
        K, c = C[qual], novas[qual]
        sentido = K['sentido']
        anterior = None
        for f in range(max(a - 1, 1), min(b + 1, nf) + 1):        # um quadro de folga de cada lado
            i = f - 1
            u, orbita, M = pose(i, qual, a, b)
            loc, q, _ = M.decompose()
            if anterior:
                q.make_compatible(anterior)
            anterior = q
            c.location, c.rotation_quaternion = loc, q
            c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f)
            # foco no cubo; mesma distancia da principal, entao as legendas continuam no plano de foco
            d = (centro[i] - loc).length - h
            c.data.lens = Lm[i] * zoom; c.data.keyframe_insert('lens', frame=f)
            disco = C['borrao'] * c.data.sensor_width / c.data.lens
            c.data.dof.use_dof = True
            c.data.dof.focus_distance = d; c.data.dof.keyframe_insert('focus_distance', frame=f)
            c.data.dof.aperture_fstop = (c.data.lens / 1000.0) / max(disco * d, 1e-4)
            c.data.dof.keyframe_insert('aperture_fstop', frame=f)
            if a <= f <= b:
                fundo = (Matrix.Translation((-sentido * N['desliza_m'] * (u - 0.5), 0, 0))
                         @ Matrix.Rotation(-sentido * math.radians(N['giro_fundo']) * (u - 0.5), 4, 'Y')
                         @ Matrix.Rotation(math.radians(K['horizonte']), 4, 'X'))
                gira = orbita @ A[i].inverted()
                ativa[i] = M
                dc = (centro[i] - loc).length
                fr = min(1.0, (dc - 1.73 * h) / max(dc - h, 0.1))   # legendas na frente da quina mais proxima
                escala[i] = (fr / zoom, fr)
                foto[i] = M @ fundo @ A[i].inverted() @ E[i]
                for n in luz:
                    luz[n][i] = gira @ L[n][i]

    ant_s = ant_e = None
    ant_l = {}
    for f in range(1, nf + 1):
        i = f - 1
        loc, q, _ = ativa[i].decompose()
        if ant_s: q.make_compatible(ant_s)
        ant_s = q
        suporte.location, suporte.rotation_quaternion = loc, q
        suporte.keyframe_insert('location', frame=f); suporte.keyframe_insert('rotation_quaternion', frame=f)
        suporte.scale = (escala[i][0], escala[i][0], escala[i][1]); suporte.keyframe_insert('scale', frame=f)
        loc, q, _ = foto[i].decompose()
        if ant_e: q.make_compatible(ant_e)
        ant_e = q
        emp.location, emp.rotation_quaternion = loc, q
        emp.keyframe_insert('location', frame=f); emp.keyframe_insert('rotation_quaternion', frame=f)
        for o in luzes:
            loc, q, _ = luz[o.name][i].decompose()
            o.location = loc; o.keyframe_insert('location', frame=f)
            if o.data.type == 'SPOT':
                e = q.to_euler('XYZ', ant_l[o.name]) if o.name in ant_l else q.to_euler('XYZ')
                ant_l[o.name] = e
                o.rotation_euler = e; o.keyframe_insert('rotation_euler', frame=f)

    cortes = {a - 1 for a, _, _ in planos if a > 1}
    for o in [suporte, emp] + luzes:
        _constante(o, cortes)
    sc.timeline_markers.clear()
    for n, (a, b, qual) in enumerate(planos):
        m = sc.timeline_markers.new('%02d_%s' % (n + 1, qual), frame=a)
        m.camera = cam if qual == 'principal' else novas[qual]
    print('C5 cameras %s: giro nivel %d, close %.2f (lente x%.2f, %d pecas do cubo): %s' % (x['nome'], C['nivel'], alvo, zoom, len(pecas), [(a, b, q) for a, b, q in planos]), flush=True)
