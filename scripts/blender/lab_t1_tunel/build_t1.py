# T1 "Tunel runico fraturado" — reconstroi a cena do ZERO (EXPERIMENT, frente S, 2026-12-05)
# Uso (headless; NAO usar o Blender aberto na porta 9876):
#   blender -b --factory-startup --python build_t1.py -- <saida.blend ABSOLUTO> <musica> [t0_s|auto] [n_quadros]
#   <musica> = chave de t1_params.SONGS (sweet, candy, mambo, bluemonday, freaky)
# Ordem: 01 tunel -> 02 terreno -> 03 nucleo -> 04 fraturas -> 05 runas -> 06 luzes/camera -> 07 reacoes -> 08 render/pos.
# Trocar a musica = mesmo script com outra chave: geometria/materiais identicos (sementes fixas), so os keyframes mudam.
import bpy, sys, os, importlib.util, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import t1_params as TP
import t1_signals

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else TP.ROOT + '/blender/lab_t1_tunel.blend'
SONG = ARGS[1] if len(ARGS) > 1 else 'sweet'
T0 = ARGS[2] if len(ARGS) > 2 else 'auto'
NF = int(ARGS[3]) if len(ARGS) > 3 else int(TP.PARAMS['clip_seconds'] * TP.FPS)


def load(name):
    spec = importlib.util.spec_from_file_location('t1_' + name.split('_')[0], os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def main():
    t_start = time.time()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)   # cena de fabrica -> vazia
    song = TP.SONGS[SONG]
    S = t1_signals.Signals(TP.EXPORT_DIR, song['json'], TP.PARAMS, fps=TP.FPS, t0=('auto' if T0 == 'auto' else float(T0)), nf=NF)
    ctx = dict(P=TP.PARAMS, TH=TP.THEME, S=S, audio=song['audio'], song=SONG)
    log = {}
    for name in ('01_tunel', '02_terreno', '03_nucleo', '04_fraturas', '05_runas', '06_luzes_camera', '07_reacoes', '08_render_pos'):
        t = time.time()
        r = load(name).build(ctx)
        log[name] = r; print('[T1]', name, '->', r, '(%.1fs)' % (time.time() - t))
    sc = bpy.context.scene
    ctl = bpy.data.objects.new('T1_Params', None); sc.collection.objects.link(ctl)   # registro legivel no .blend
    ctl['song'] = SONG; ctl['t0'] = S.t0; ctl['analysis'] = os.path.basename(S.j['_path'])
    ctl['signals'] = json.dumps(S.summary(), ensure_ascii=False); ctl['theme'] = TP.THEME['name']
    sc.frame_set(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print('[T1] sinais:', json.dumps(S.summary(), ensure_ascii=False))
    print('[T1] OK', OUT, '%.1fs' % (time.time() - t_start))


main()
