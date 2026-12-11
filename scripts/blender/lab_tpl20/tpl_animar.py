# TPL20 - anima um template com a ANALISE de um audio: canais do AUDIO_BANDS por quadro + camera cinema; salva o .blend.
# REUSO: t1_signals.Signals (grade, kick/caixa/hat/baixo, drop) como no C5/T3. Trocar o audio NAO muda cena nem material.
# blender -b --factory-startup --python tpl_animar.py -- id=<template> slug=<export em lab/export> t0=<s> seg=<s> salvar=<ABS.blend>
#        [formato=16x9] [fps=30] [mapa=<nome em tpl_params.MAPAS>] [avanco=metros] [png=<ABS.png> quadros=12,70,..]
# Depois o video com som: blender -b <ABS.blend> --python scripts/blender/e6_sphere_ring/render_video_audio.py -- <mp4> <pct> <wav> <t0>
import bpy, sys, os, importlib, importlib.util, time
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
K.render_setup(formato, kv.get('motor', 'EEVEE'))
cam = importlib.import_module('fam_' + spec['familia']).build(spec, formato)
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

if kv.get('salvar'):
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=kv['salvar'], copy=True); print('TPL anim salvo', kv['salvar'], flush=True)
if kv.get('png'):
    sc.render.resolution_percentage = int(kv.get('pct', 50))
    for q in (int(x) for x in kv.get('quadros', '10,%d,%d' % (nf // 2, nf - 5)).split(',')):
        sc.frame_set(q); sc.render.filepath = kv['png'].replace('.png', '_%03d.png' % q)
        t = time.time(); bpy.ops.render.render(write_still=True); print('TPL render q%d %.1fs' % (q, time.time() - t), flush=True)
