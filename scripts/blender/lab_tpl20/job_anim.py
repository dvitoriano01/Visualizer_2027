# Animacao de um template TPL20 a partir da ANALISE de um audio, como FUNCAO (para rodar_job.py).
# ORIGEM: copia parametrizada do bloco de animacao de tpl_animar.py (nao altera o original, que segue CANON/EXPERIMENT do lote).
# Trocar o audio nao muda cena nem material: so canais do AUDIO_BANDS por quadro + camera cinema (dolly, tremor, soco de lente, cortes).
import bpy, sys, os, math, importlib.util
import numpy as np
import mathutils as _mu
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import tpl_params as C
import tpl_core as K
import job_params as J

T1 = C.ROOT + '/scripts/blender/lab_t1_tunel'


def _mod(path, nome):
    sp = importlib.util.spec_from_file_location(nome, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def sinais(export_dir, slug, fps, t0, nf):
    """Canais 0..1 por quadro (indice 0 = quadro 1) + 'onda' = fase dentro do compasso. Retorna (canais, Signals)."""
    S_, TP = _mod(T1 + '/t1_signals.py', 'job_t1_signals'), _mod(T1 + '/t1_params.py', 'job_t1_params')
    S = S_.Signals(export_dir, slug, TP.PARAMS, fps=fps, t0=t0, nf=nf, preroll=J.CAM['preroll_s'])
    c = {k: S.clip(getattr(S, k)).astype(np.float32) for k in ('kick', 'snare', 'hat', 'bass', 'in_drop')}
    T = S.clip(S.times)
    imp = np.zeros_like(T)
    for t in list(S.drop_starts) or [t for t, l in S.sec_changes if l == 'drop' and T[0] <= t <= T[-1]]:
        m = T >= t; imp[m] = np.maximum(imp[m], np.exp(-(T[m] - t) / 0.7))
    dbs = np.array(S.downbeats or [T[0]])
    onda = np.zeros_like(T)
    for i, t in enumerate(T):
        k = np.searchsorted(dbs, t, 'right') - 1
        if k < 0 or k + 1 >= len(dbs):
            onda[i] = ((t - T[0]) / 2.0) % 1.0
        else:
            onda[i] = (t - dbs[k]) / max(dbs[k + 1] - dbs[k], 1e-3)
    return dict(kick=c['kick'], caixa=c['snare'], hat=c['hat'], baixo=c['bass'], drop=imp.astype(np.float32),
                base=0.55 + 0.45 * c['in_drop'], onda=np.clip(onda, 0, 0.999).astype(np.float32)), S


def animar(spec, cam, ch, S, fps, t0, nf, cortes=True):
    """Grava canais e camera (keyframes) para nf quadros. `ch`/`S` vem de sinais(). Retorna lista de cortes [(quadro, nome_camera)]."""
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, nf, fps
    CM = J.CAM
    e = K.bands(); e.animation_data_clear()
    for i in range(nf):
        for c in C.CANAIS:
            e[c] = float(ch[c][i]); e.keyframe_insert('["%s"]' % c, frame=i + 1)

    x0, y0, z0 = cam.location
    av, emp = CM['avanco'], 0.0
    bpy.context.view_layer.update()
    _f = cam.matrix_world.to_quaternion() @ _mu.Vector((0, 0, -1))
    _f.z = 0.0
    _f = _f.normalized() if _f.length > 1e-4 else _mu.Vector((0, 1, 0))
    fx, fy = _f.x, _f.y
    rng = np.random.default_rng(spec['semente'])
    ruido = [np.convolve(rng.normal(0, 1, nf + 40), np.ones(20) / 20, 'same')[20:20 + nf] for _ in range(3)]
    for i in range(nf):
        u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
        emp += (float(ch['drop'][i] > 0.05) - emp) * CM['emp_suav']
        k = float(ch['kick'][i])
        d = av * u + CM['emp_drop'] * emp
        cam.location = (x0 + fx * d + CM['tremor_x'] * ruido[0][i], y0 + fy * d, z0 + CM['tremor_z'] * ruido[1][i] + CM['kick_z'] * k)
        cam.keyframe_insert('location', frame=i + 1)

    fe = bpy.data.objects.get('foco_heroi')
    foco = fe.location.copy() if fe else (_mu.Vector((x0, y0, z0)) + _mu.Vector((fx, fy, 0)) * 9.0)
    lente0 = cam.data.lens
    for i in range(nf):
        cam.data.lens = lente0 * (1.0 - CM['soco_kick'] * float(ch['kick'][i]) ** 2 - CM['soco_drop'] * float(ch['drop'][i]))
        cam.data.keyframe_insert('lens', frame=i + 1)
    resultado = []
    if cortes:
        cams = [cam]

        def _nova(nome, lente, fstop):
            d = bpy.data.cameras.new(nome); d.sensor_width = cam.data.sensor_width; d.lens = lente
            o = bpy.data.objects.new(nome, d); K.colecao('camera').objects.link(o)
            K.configura_lente(d, fe, fstop)
            if fe:
                t = o.constraints.new('TRACK_TO'); t.target = fe; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
            return o
        c_low = _nova('cam_baixa', lente0 * 0.8, 2.2)
        c_mac = _nova('cam_macro', lente0 * 2.0, 4.0)
        for _t in list(c_mac.constraints):
            c_mac.constraints.remove(_t)
        t = c_mac.constraints.new('COPY_ROTATION'); t.target = cam
        for i in range(nf):
            sc.frame_set(i + 1)
            p = cam.location.copy()
            v = foco - p
            c_low.location = p + _mu.Vector((0.9 * (1 if spec['semente'] % 2 else -1), 0, 0)) + v.normalized() * min(v.length * 0.35, 3.0)
            c_low.location.z = max(0.18, z0 * 0.18) + 0.02 * float(ch['baixo'][i])
            c_mac.location = p.lerp(foco, 0.5) + _mu.Vector((-0.5 * math.sin(i / 70.0), 0, 0.2 * math.cos(i / 90.0)))
            c_mac.location.z = z0 + 0.25 * math.cos(i / 90.0)
            c_low.keyframe_insert('location', frame=i + 1); c_mac.keyframe_insert('location', frame=i + 1)
        cams += [c_low, c_mac]
        dbs = np.array(S.downbeats or [0.0])
        fr_db = [int(round((t_ - t0) * fps)) + 1 for t_ in dbs if 0 <= (t_ - t0) * fps < nf]
        drop_f = next((i + 1 for i in range(nf) if ch['drop'][i] > 0.5), None)
        PF = CM.get('por_familia', {}).get(spec.get('familia'), {})
        ordem = PF.get('ordem_cortes', CM['ordem_cortes'])
        cam_drop = PF.get('drop_cam', CM['drop_cam'])
        cs, k, ult = [], 0, 1
        for f in fr_db:
            if f - ult >= int(fps * CM['corte_min_s']):
                cs.append((f, ordem[k % len(ordem)])); k += 1; ult = f
        if drop_f:
            cs = [c for c in cs if abs(c[0] - drop_f) > fps * 2] + [(drop_f, cam_drop)]
        for f, idx in [(1, 0)] + sorted(cs):
            m = sc.timeline_markers.new('corte_%04d' % f, frame=f); m.camera = cams[idx]
            resultado.append((f, cams[idx].name))
        sc.camera = cam
    return resultado
