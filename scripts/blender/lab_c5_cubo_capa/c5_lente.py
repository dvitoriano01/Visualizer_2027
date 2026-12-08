# PROFUNDIDADE DE CAMPO da propria camera. Cubo e legendas no mesmo plano. A cada KICK 1 segue o ciclo: desfoca o fundo,
# nitido, desfoca cubo e legendas (foco vai para o fundo), nitido.
# Para as legendas ficarem no plano de foco sem a foto passar na frente delas, a foto 3D inteira e afastada em torno da
# camera (a imagem na tela nao muda) e as luzes dela acompanham, com a potencia corrigida.
import bpy, math, json, numpy as np
from mathutils import Matrix
import c5_fontes


def momentos(P, ch, nf):
    """Tempos (s do clipe) de cada KICK UM (tempo 1 de cada compasso), grudados no kick detectado."""
    J = json.load(open(P.ROOT + '/lab/export/%s.full.v02.json' % P.AUDIO['slug'], encoding='utf-8'))
    fps, t0 = P.AUDIO['fps'], P.AUDIO['t0']
    saida = []
    for t in (t - t0 for t in J['tempo']['downbeats_s'] if -0.05 <= t - t0 < nf / fps):
        i = int(round(t * fps))
        perto = [j for j in range(max(i - 3, 1), min(i + 4, nf)) if ch['kick'][j] - ch['kick'][j - 1] > 0.15]
        saida.append(min(perto, key=lambda j: abs(j - i)) / fps if perto else t)
    return saida


def _mais_perto(sc, cam, foto, pct=1):
    """Distancia (no eixo da camera) do ponto mais proximo da foto dentro do quadro."""
    ev = foto.evaluated_get(bpy.context.evaluated_depsgraph_get()); inv = ev.matrix_world.inverted()
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    o = cam.matrix_world.translation; eixo = -cam.matrix_world.col[2].xyz.normalized(); zs = []
    for sx in np.linspace(0.04, 0.96, 11):
        for sy in np.linspace(0.04, 0.96, 19):
            d = (tl + (tr - tl) * float(sx) + (bl - tl) * float(sy) - o).normalized()
            ok, p, _, _ = ev.ray_cast(inv @ o, (inv.to_3x3() @ d).normalized())
            if ok:
                zs.append((ev.matrix_world @ p - o).dot(eixo))
    return float(np.percentile(zs, pct)) if zs else 100.0


def aplica(sc, P, x, raiz, luz_cubo, ch, nf, em_foco, quadro_principal):
    L, fps = P.LENTE, P.AUDIO['fps']
    cam, h = x['cam'], P.CUBO['aresta'] / 2
    dist_cubo = lambda: (raiz.matrix_world.translation - cam.matrix_world.translation).length - h

    # plano de foco quadro a quadro: a face da frente do cubo (depois que ele chega); antes, o ponto principal
    sc.frame_set(quadro_principal); principal = dist_cubo()
    D = np.full(nf, principal)
    for i in range(nf):
        if em_foco(i + 1):
            sc.frame_set(i + 1); D[i] = dist_cubo()

    # afasta a foto para tras do plano das legendas
    sc.frame_set(quadro_principal)
    perto = min(_mais_perto(sc, cam, f) for f in x['fotos'])
    esc = max(1.0, L['folga'] * float(D.max()) / max(perto, 0.1))
    x['foto_esc'] = esc
    meio = bpy.data.objects.new('C5_Foto_escala', None); sc.collection.objects.link(meio); meio.parent = x['emp']
    meio.matrix_basis = x['C0'] @ Matrix.Scale(esc, 4) @ x['C0'].inverted()
    for o in x['alvos']:
        o.parent = meio
    c5_fontes.anima(P, x['fontes'], ch, nf, esc * esc)

    # a luz do cubo continua iluminando a foto afastada como antes: copia dela "afastada" junto, so para a foto
    sem = bpy.data.collections.get('C5_cubo_sem_foto') or bpy.data.collections.new('C5_cubo_sem_foto')
    for o in x['fotos']:
        sem.objects.link(o); sem.collection_objects[len(sem.objects) - 1].light_linking.link_state = 'EXCLUDE'
    luz_cubo.light_linking.receiver_collection = sem
    ld = bpy.data.lights.new('C5_Luz_Respingo', 'POINT'); ld.shadow_soft_size = luz_cubo.data.shadow_soft_size * esc
    resp = bpy.data.objects.new('C5_Luz_Respingo', ld); sc.collection.objects.link(resp)
    so = bpy.data.collections.new('C5_recebe_respingo')
    for o in x['fotos']:
        so.objects.link(o)
    resp.light_linking.receiver_collection = so

    # diafragma fechado por padrao; a cada kick 1 o ciclo diz o que desfocar
    sc.frame_set(quadro_principal)
    longe = max(_mais_perto(sc, cam, x['fotos'][1], 70), principal * 2.0)   # plano do fundo (para focar la)
    t = np.arange(nf) / fps
    liga = np.zeros(nf); frente = np.zeros(nf, bool); eventos = []
    # o ciclo anda so nos compassos da camera principal (nas novas o fundo ja esta sempre desfocado)
    cortes = x.get('planos')
    na_principal = lambda f: not cortes or any(a <= f <= b and tipo == 'principal' for a, b, tipo in cortes)
    for n, q in enumerate([m for m in momentos(P, ch, nf) if na_principal(int(round(m * fps)) + 1)]):
        modo = L['ciclo'][n % len(L['ciclo'])]
        eventos.append((round(q, 2), modo or 'nitido'))
        if not modo:
            continue
        u = t - q
        env = np.clip(np.minimum((u + 0.5 / fps) / L['entra_s'], (L['dura_s'] - u) / L['sai_s']), 0, 1)
        env[u < -0.5 / fps] = 0
        liga = np.maximum(liga, env * env * (3 - 2 * env))
        frente[(u >= -0.5 / fps) & (u < L['dura_s'])] = modo == 'frente'
    dof = cam.data.dof; dof.use_dof = L['forca'] > 0; dof.aperture_blades = L['laminas']
    for i in range(nf):
        f = i + 1
        sc.frame_set(f)
        olho = cam.matrix_world.translation
        resp.location = olho + (raiz.matrix_world.translation - olho) * esc; resp.keyframe_insert('location', frame=f)
        ld.energy = luz_cubo.data.energy * esc * esc; ld.keyframe_insert('energy', frame=f)
        ld.color = luz_cubo.data.color; ld.keyframe_insert('color', frame=f)
        lente = cam.data.lens
        d = float(D[i])
        foco = longe if frente[i] else d
        # o mesmo tamanho de desfoque nos dois sentidos: no fundo distante, ou no cubo quando o foco vai para o fundo
        disco = L['borrao'] * L['forca'] * (L['base'] + (1 - L['base']) * liga[i]) * cam.data.sensor_width / lente
        abertura = disco / max(1.0 / d - 1.0 / foco, 1e-6) if frente[i] else disco * d
        dof.focus_distance = foco; dof.keyframe_insert('focus_distance', frame=f)
        dof.aperture_fstop = (lente / 1000.0) / max(float(abertura), 1e-4); dof.keyframe_insert('aperture_fstop', frame=f)
        k = x['L_hud'] / lente                           # legendas no plano do cubo, paradas na tela
        for o, p0, s0 in x['presos']:
            o.location = (p0.x * k * d, p0.y * k * d, p0.z * d); o.scale = (s0.x * k * d, s0.y * k * d, s0.z * d)
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    for o, _, _ in x['presos']:
        for y in [o] + list(o.children_recursive):
            y.visible_diffuse = y.visible_glossy = False
    print('C5 lente %s: cubo e legendas a %.1f m, fundo a %.1f m; foto x%.2f; kick 1: %s' % (x['nome'], principal, longe, esc, eventos), flush=True)
