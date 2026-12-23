# Animacao de um template TPL20 a partir da ANALISE de um audio, como FUNCAO (para rodar_job.py).
# ORIGEM: copia parametrizada do bloco de animacao de tpl_animar.py (nao altera o original, que segue CANON/EXPERIMENT do lote).
# Trocar o audio nao muda cena nem material: so canais do AUDIO_BANDS por quadro + camera cinema (dolly, tremor, soco de lente, cortes).
import bpy, sys, os, math, tempfile
import numpy as np
import mathutils as _mu
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import tpl_params as C
import tpl_core as K
import job_params as J
import capa_cortes as CC
import capa_lib as CL



def sinais(export_dir, slug, fps, t0, nf, audio=None, pasta=None):
    """Canais 0..1 por quadro (indice 0 = quadro 1) e o Signals. Desde 23/12 a mesma leitura dos templates de capa (capa_lib): batida pela grade
    presa ao bumbo e snare/clap por frequencia e posicao, aprovados na escuta pelo dono (22/12). Antes: detectores individuais, fora da batida em 27 de 50 bumbos."""
    ch, S, _ = CL.sinais(os.path.join(export_dir, slug + CL.SUFIXO), pasta or tempfile.mkdtemp(prefix='sinais_'), fps, t0, nf, J.CAM['preroll_s'], audio)
    return {c: ch[c] for c in C.CANAIS}, S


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
    onde = []                                   # posicao da principal por quadro: as outras cameras leem daqui, sem recalcular a cena a cada quadro
    for i in range(nf):
        u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
        emp += (float(ch['drop'][i] > 0.05) - emp) * CM['emp_suav']
        k = float(ch['kick'][i])
        d = av * u + CM['emp_drop'] * emp
        cam.location = (x0 + fx * d + CM['tremor_x'] * ruido[0][i], y0 + fy * d, z0 + CM['tremor_z'] * ruido[1][i] + CM['kick_z'] * k)
        cam.keyframe_insert('location', frame=i + 1); onde.append(cam.location.copy())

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
            p = onde[i].copy()
            v = foco - p
            c_low.location = p + _mu.Vector((0.9 * (1 if spec['semente'] % 2 else -1), 0, 0)) + v.normalized() * min(v.length * 0.35, 3.0)
            c_low.location.z = max(0.18, z0 * 0.18) + 0.02 * float(ch['baixo'][i])
            c_mac.location = p.lerp(foco, 0.5) + _mu.Vector((-0.5 * math.sin(i / 70.0), 0, 0.2 * math.cos(i / 90.0)))
            c_mac.location.z = z0 + 0.25 * math.cos(i / 90.0)
            c_low.keyframe_insert('location', frame=i + 1); c_mac.keyframe_insert('location', frame=i + 1)
        cams += [c_low, c_mac]
        cs = CC.plano(CC.musica(S, t0, fps, nf), macro=spec.get('familia') not in CM['sem_macro'])
        for f, idx in CC.quadros(cs, fps):
            m = sc.timeline_markers.new('corte_%04d' % f, frame=f); m.camera = cams[idx]
            resultado.append((f, cams[idx].name))
        sc.camera = cam
    return resultado
