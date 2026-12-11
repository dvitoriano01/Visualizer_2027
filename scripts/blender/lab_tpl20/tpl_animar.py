# TPL20 - anima um template com a ANALISE de um audio: canais do AUDIO_BANDS por quadro + camera cinema; salva o .blend.
# REUSO: t1_signals.Signals (grade, kick/caixa/hat/baixo, drop) como no C5/T3. Trocar o audio NAO muda cena nem material.
# blender -b --factory-startup --python tpl_animar.py -- id=<template> slug=<export em lab/export> t0=<s> seg=<s> salvar=<ABS.blend>
#        [formato=16x9] [fps=30] [mapa=<nome em tpl_params.MAPAS>] [avanco=metros] [png=<ABS.png> quadros=12,70,..]
# Depois o video com som: blender -b <ABS.blend> --python scripts/blender/e6_sphere_ring/render_video_audio.py -- <mp4> <pct> <wav> <t0>
import bpy, sys, os, math, importlib, importlib.util, time
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import tpl_params as C
import tpl_core as K

a = sys.argv[sys.argv.index('--') + 1:]
kv = dict(x.split('=', 1) for x in a if '=' in x)
spec = next(t for t in C.TEMPLATES if t['id'] == kv['id'])
formato, fps = kv.get('formato', C.P['formato']), int(kv.get('fps', C.P['fps']))
seg, t0 = float(kv.get('seg', 10)), float(kv.get('t0', 0))
nf = int(round(seg * fps))

T1 = C.ROOT + '/scripts/blender/lab_t1_tunel'


def _mod(path, nome):
    sp = importlib.util.spec_from_file_location(nome, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def canais(slug):
    """Canais 0..1 por quadro a partir da analise v0.2 + 'onda' = fase dentro do compasso (LED sequencial)."""
    S_, TP = _mod(T1 + '/t1_signals.py', 'tpl_t1_signals'), _mod(T1 + '/t1_params.py', 'tpl_t1_params')
    S = S_.Signals(TP.EXPORT_DIR, slug, TP.PARAMS, fps=fps, t0=t0, nf=nf, preroll=3.0)
    c = {k: S.clip(getattr(S, k)).astype(np.float32) for k in ('kick', 'snare', 'hat', 'bass', 'in_drop')}
    T = S.clip(S.times)
    imp = np.zeros_like(T)
    for t in list(S.drop_starts) or [t for t, l in S.sec_changes if l == 'drop' and T[0] <= t <= T[-1]]:
        m = T >= t; imp[m] = np.maximum(imp[m], np.exp(-(T[m] - t) / 0.7))
    dbs = np.array(S.downbeats or [T[0]])                         # fase 0..1 entre tempos 1 consecutivos
    onda = np.zeros_like(T)
    for i, t in enumerate(T):
        k = np.searchsorted(dbs, t, 'right') - 1
        if k < 0 or k + 1 >= len(dbs):
            onda[i] = ((t - T[0]) / 2.0) % 1.0                   # sem compasso: ciclo de 2 s
        else:
            onda[i] = (t - dbs[k]) / max(dbs[k + 1] - dbs[k], 1e-3)
    return dict(kick=c['kick'], caixa=c['snare'], hat=c['hat'], baixo=c['bass'], drop=imp.astype(np.float32),
                base=0.55 + 0.45 * c['in_drop'], onda=np.clip(onda, 0, 0.999).astype(np.float32)), S


bpy.ops.wm.read_factory_settings(use_empty=True)
K.render_setup(formato, kv.get('motor', C.P['motor']))
cam = importlib.import_module('fam_' + spec['familia']).build(spec, formato)
try:
    import core_realismo
    core_realismo.aplicar(spec, cam)
except ImportError:
    pass
if kv.get('cinema', '1') != '0' and C.P.get('cinema', True):
    K.cinema(cam, spec=spec)
ch, S = canais(kv['slug'])
sc = bpy.context.scene
sc.frame_start, sc.frame_end, sc.render.fps = 1, nf, fps

e = K.bands(); e.animation_data_clear()
for i in range(nf):
    for c in C.CANAIS:
        e[c] = float(ch[c][i]); e.keyframe_insert('["%s"]' % c, frame=i + 1)

# camera: avanca devagar (cinema), tremor de mao que cresce com o kick, empurrao no impacto do drop
x0, y0, z0 = cam.location
av, emp = float(kv.get('avanco', 4.0)), 0.0
bpy.context.view_layer.update()
_f = cam.matrix_world.to_quaternion() @ __import__('mathutils').Vector((0, 0, -1))   # avanco ao longo do eixo de VISAO (horizontal)
_f.z = 0.0
_f = _f.normalized() if _f.length > 1e-4 else __import__('mathutils').Vector((0, 1, 0))
fx, fy = _f.x, _f.y
rng = np.random.default_rng(spec['semente'])
ruido = [np.convolve(rng.normal(0, 1, nf + 40), np.ones(20) / 20, 'same')[20:20 + nf] for _ in range(3)]
for i in range(nf):
    u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u)
    emp += (float(ch['drop'][i] > 0.05) - emp) * 0.05
    k = float(ch['kick'][i])
    d = av * u + 1.2 * emp
    cam.location = (x0 + fx * d + 0.05 * ruido[0][i], y0 + fy * d, z0 + 0.03 * ruido[1][i] + 0.010 * k)
    cam.keyframe_insert('location', frame=i + 1)


# ---- CINEMA: soco de zoom no kick + 3 cameras (principal, baixa de chao, macro) com cortes nos tempos 1 e no drop (tecnica do Artifact_Ico) ----
import mathutils as _mu
fe = bpy.data.objects.get('foco_heroi')
foco = fe.location.copy() if fe else (_mu.Vector((x0, y0, z0)) + _mu.Vector((fx, fy, 0)) * 9.0)
lente0 = cam.data.lens
for i in range(nf):                                                  # kick empurra a lente 1.5 mm (sutil), volta sozinha
    cam.data.lens = lente0 * (1.0 - 0.068 * float(ch['kick'][i]) ** 2 - 0.045 * float(ch['drop'][i]))
    cam.data.keyframe_insert('lens', frame=i + 1)
if kv.get('cortes', '1') != '0':
    cams = [cam]
    def _nova(nome, lente, fstop):
        d = bpy.data.cameras.new(nome); d.sensor_width = cam.data.sensor_width; d.lens = lente
        o = bpy.data.objects.new(nome, d); K.colecao('camera').objects.link(o)
        K.configura_lente(d, fe, fstop)
        if fe:
            t = o.constraints.new('TRACK_TO'); t.target = fe; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
        return o
    def _copia_rot(o):
        t = o.constraints.new('COPY_ROTATION'); t.target = cam
    c_low = _nova('cam_baixa', lente0 * 0.8, 2.2)        # rente ao chao, olhando o heroi de baixo
    c_mac = _nova('cam_macro', lente0 * 2.0, 4.0)        # teleobjetiva fechando no heroi, bokeh forte
    for _t in [c for c in c_mac.constraints]:
        c_mac.constraints.remove(_t)
    _copia_rot(c_mac)                                      # macro = teleobjetiva com a mesma direcao da principal
    ref = [c_low, c_mac]
    for i in range(nf):
        sc.frame_set(i + 1)
        p = cam.location.copy()
        v = foco - p
        c_low.location = p + _mu.Vector((0.9 * (1 if spec['semente'] % 2 else -1), 0, 0)) + v.normalized() * min(v.length * 0.35, 3.0)
        c_low.location.z = max(0.18, z0 * 0.18) + 0.02 * float(ch['baixo'][i])
        c_mac.location = p.lerp(foco, 0.5) + _mu.Vector((-0.5 * math.sin(i / 70.0), 0, 0.2 * math.cos(i / 90.0)))
        c_mac.location.z = z0 + 0.25 * math.cos(i / 90.0)          # altura de olho: macro nunca olha o chao
        c_low.keyframe_insert('location', frame=i + 1); c_mac.keyframe_insert('location', frame=i + 1)
    cams += ref
    dbs = np.array(S.downbeats or [0.0]); t0_ = float(kv.get('t0', 0)); fps_ = fps
    fr_db = [int(round((t - t0_) * fps_)) + 1 for t in dbs if 0 <= (t - t0_) * fps_ < nf]
    drop_f = next((i + 1 for i in range(nf) if ch['drop'][i] > 0.5), None)
    ordem = [0, 1, 0, 2, 0, 1, 0, 2]
    cortes, k, ult = [], 0, 1
    for f in fr_db:
        if f - ult >= int(fps_ * 3.5):                      # no minimo 3,5 s entre cortes
            cortes.append((f, ordem[k % len(ordem)])); k += 1; ult = f
    if drop_f:                                               # o drop sempre corta para a macro
        cortes = [c for c in cortes if abs(c[0] - drop_f) > fps_ * 2] + [(drop_f, 2)]
    for f, idx in [(1, 0)] + sorted(cortes):
        m = sc.timeline_markers.new('corte_%04d' % f, frame=f); m.camera = cams[idx]
    sc.camera = cam
    print('TPL cortes:', [(f, ['principal', 'baixa', 'macro'][i]) for f, i in sorted(cortes)], flush=True)

if kv.get('salvar'):
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True); print('TPL anim salvo', kv['salvar'], flush=True)
if kv.get('png'):
    sc.render.resolution_percentage = int(kv.get('pct', 50))
    for q in (int(x) for x in kv.get('quadros', '10,%d,%d' % (nf // 2, nf - 5)).split(',')):
        sc.frame_set(q); sc.render.filepath = kv['png'].replace('.png', '_%03d.png' % q)
        t = time.time(); bpy.ops.render.render(write_still=True); print('TPL render q%d %.1fs' % (q, time.time() - t), flush=True)
