# C5 / 3 cameras intercaladas (usuario, 2026-12-08): a principal, uma ALTA (olha para baixo) e uma BAIXA (olha para cima),
# as duas girando em volta do cubo (uma da esquerda para a direita, a outra ao contrario), com o fundo levemente desfocado.
# Truque: foto, sombra e legendas acompanham a camera nova; so o cubo e as particulas sao vistos de outro angulo (3D de
# verdade). O fundo muda pouco (horizonte sobe/desce e desliza), entao a foto nunca e vista de lado nem entorta.
# As legendas ficam num suporte que segue a camera ativa: paradas na tela e sempre no plano de foco (nunca borram).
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
    A, E, centro, L = [], [], [], {o.name: [] for o in luzes}
    for f in range(1, nf + 1):                       # o que ja esta animado para a camera principal
        sc.frame_set(f); bpy.context.view_layer.update()
        A.append(cam.matrix_world.copy()); E.append(emp.matrix_world.copy()); centro.append(raiz.matrix_world.translation.copy())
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
    for a, b, qual in planos:
        if qual == 'principal':
            continue
        K, c = C[qual], novas[qual]
        sentido = 1 if K['az'][1] > K['az'][0] else -1
        anterior = None
        for f in range(max(a - 1, 1), min(b + 1, nf) + 1):        # um quadro de folga de cada lado
            i = f - 1
            u = float(np.clip((min(max(f, a), b) - a) / max(b - a, 1), 0, 1))
            u = 0.35 * u + 0.65 * u * u * (3 - 2 * u)
            az = math.radians(K['az'][0] + (K['az'][1] - K['az'][0]) * u)
            Rz = Matrix.Rotation(az, 4, 'Z')
            direita = (Rz @ A[i]).col[0].xyz.normalized()
            R = Matrix.Rotation(-math.radians(K['el']), 4, direita) @ Rz
            T = Matrix.Translation(centro[i])
            M = T @ R @ T.inverted() @ A[i]
            loc, q, _ = M.decompose()
            if anterior:
                q.make_compatible(anterior)
            anterior = q
            c.location, c.rotation_quaternion = loc, q
            c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f)
            # foco no cubo; mesma distancia da principal, entao as legendas continuam no plano de foco
            d = (centro[i] - loc).length - h
            disco = C['borrao'] * c.data.sensor_width / c.data.lens
            c.data.dof.use_dof = True
            c.data.dof.focus_distance = d; c.data.dof.keyframe_insert('focus_distance', frame=f)
            c.data.dof.aperture_fstop = (c.data.lens / 1000.0) / max(disco * d, 1e-4)
            c.data.dof.keyframe_insert('aperture_fstop', frame=f)
            if a <= f <= b:
                fundo = (Matrix.Translation((-sentido * C['desliza_m'] * (u - 0.5), 0, 0))
                         @ Matrix.Rotation(-sentido * math.radians(C['giro_fundo']) * (u - 0.5), 4, 'Y')
                         @ Matrix.Rotation(math.radians(K['horizonte']), 4, 'X'))
                gira = M @ A[i].inverted()
                ativa[i] = M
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
    print('C5 cameras %s: %s' % (x['nome'], [(a, b, q) for a, b, q in planos]), flush=True)
