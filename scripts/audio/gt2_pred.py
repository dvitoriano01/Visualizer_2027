# GT2 (2026-12-06) - PREDICOES (so mede; nada e ajustado). Exportacao padrao (tuned4, run_export.run) + detectores EXPERIMENT kick2/snare2/hat2
# nas mixagens do GT2, e exportacao nas MIXAGENS DO PRODUTOR (Complete Mix / FULL MIX, lidas do E: sem copiar) para BPM e tonalidade.
# Uso: blender -b --factory-startup --python scripts/audio/gt2_pred.py -- [gt2|produtor|tudo]
# Cache: lab/gt2/pred/export/<id>.json, lab/gt2/pred/det2/<id>.json, lab/gt2/pred/produtor/<slug>.json
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from gt2_common import LAB, ROOT, read_wav, save_json, check_path
import run_export
from analyser import kick2, snare2, hat2, grid

def det2(J, xs, sr, ex):
    xm = xs.mean(1); dur = len(xm) / sr
    beats = grid.extend_beats(np.array(ex['tempo']['beats_s']), dur); kicks = np.array([e['t'] for e in ex['events']['kick']])
    t0 = time.time(); K = kick2.detect_kick(xm, sr, xs)
    S = snare2.detect_snare(xm, sr, beats, kicks, xs); H = hat2.detect_hat(xm, sr, beats, xs)
    return dict(kick=[dict(t=e['t'], rotulo=e.get('rotulo')) for e in K],
                snare=[dict(t=e['t'], rotulo=e.get('rotulo'), camada=e.get('camada')) for e in S['events']],
                buildups=S.get('buildups', []), hat=[dict(t=e['t'], rotulo=e.get('rotulo')) for e in H['events']], proc_s=round(time.time() - t0, 1))

def main():
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else 'tudo'
    if mode in ('gt2', 'tudo'):
        man = json.load(open(ROOT + 'assets/audio/gt2/manifest.json', encoding='utf-8'))
        for m in man:
            f = LAB + 'mix/' + m['id'] + '.wav'; pe = LAB + 'pred/export/' + m['id'] + '.json'; pd = LAB + 'pred/det2/' + m['id'] + '.json'
            if not os.path.exists(pe):
                os.makedirs(os.path.dirname(pe), exist_ok=True); J, el, dur, _, _ = run_export.run(f, pe); print('EXP', m['id'], '%.2fx' % (el / dur), flush=True)
            if not os.path.exists(pd):
                ex = json.load(open(pe)); xs, sr = read_wav(f); save_json(pd, det2(m, xs, sr, ex)); print('DET2', m['id'], flush=True)
    if mode in ('produtor', 'tudo'):
        inv = json.load(open(LAB + 'inventario.json', encoding='utf-8'))
        for K in inv:
            mixes = [w for w in K['wav'] if w.get('cat') == 'mix']
            if not mixes: continue
            mixes.sort(key=lambda w: (0 if ('complete mix.wav' in w['f'].lower() or 'full mix' in w['f'].lower() or w['f'].lower().endswith('/mix.wav')) else 1, w['f']))
            w = mixes[0]; slug = run_export.slug_of(K['kit'] + '_' + os.path.basename(w['f'])); po = LAB + 'pred/produtor/' + slug + '.json'
            if os.path.exists(po): continue
            os.makedirs(os.path.dirname(po), exist_ok=True); J, el, dur, _, _ = run_export.run(check_path(K['dir'] + '/' + w['f']), po)
            print('PROD', K['kit'], w['f'], 'bpm', J['tempo']['bpm'], flush=True)

main()
