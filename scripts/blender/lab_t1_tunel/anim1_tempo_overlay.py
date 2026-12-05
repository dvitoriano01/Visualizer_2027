# ANIM1 — sobreposicao de TEMPO (batidas, tempo 1, frases, secoes) para faixas cuja exportacao e ANTERIOR a uma correcao
# validada por escuta. Caso atual: Hey Ya (exportacao v12 14:11 em meio-tempo 79,5 bpm; T1F 15:43 corrigiu para 159 bpm,
# escuta7 aprovada). Le o cache do T1F (lab/t1f/<nome>.pkl: batidas pos-oitava) e roda analyser.structure.analyse_structure
# (somente IMPORTA o analisador; nada em analyser/* e alterado). Saida LOCAL: lab/anim1/<slug>.tempo_overlay.json.
# Quando a exportacao for refeita com o T1F, apagar a sobreposicao: o T1 volta a ler so o JSON da exportacao.
# Uso: blender -b --factory-startup --python anim1_tempo_overlay.py -- <nome_cache> <slug_exportacao>
import sys, os, json, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env  # noqa: F401
import numpy as np, librosa
from analyser import structure as S

ROOT = r'F:/Projetos_2/Visualizer_2027/'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['HeyYa', 'Outkast___Hey_Ya__Remix']
name, slug = a[0], a[1]
d = pickle.load(open(ROOT + 'lab/t1f/%s.pkl' % name, 'rb'))
t0, t1 = d['trecho']
x, sr = librosa.load(d['mix'], sr=44100, mono=True, offset=t0, duration=None if t1 is None else t1 - t0)
st = S.analyse_structure(x, sr, d['beats'])
sh = lambda v: round(float(v) + t0, 4)
beats = [sh(b) for b in d['beats'] if 0 <= b <= len(x) / sr]
out = dict(schema='3dv.tempo_overlay.v0', slug=slug, window_s=[float(t0), float(t0 + len(x) / sr)],
           source='lab/t1f/%s.pkl (T1F, batidas pos-oitava) + analyser.structure.analyse_structure' % name,
           tempo=dict(bpm=float(d['oct']['bpm']), octave_rule=d['oct']['rule'], meter=st['meter'], beats_s=beats,
                      downbeats_s=[sh(t) for t in st['downbeats_s']], phase_jumps=st['phase_jumps']),
           events=dict(downbeat=[dict(t=sh(t), strength=1.0) for t in st['downbeats_s']],
                       **{'phrase_%s' % k: [dict(t=sh(t)) for t in v] for k, v in st['phrases'].items()}),
           music=dict(sections=[dict(t0=sh(s['t0']), t1=sh(s['t1']), label=s['label']) for s in st['sections']]))
os.makedirs(ROOT + 'lab/anim1', exist_ok=True)
p = ROOT + 'lab/anim1/%s.tempo_overlay.json' % slug
json.dump(out, open(p, 'w', encoding='utf-8'), indent=0)
db = np.array(out['tempo']['downbeats_s'])
print('[ANIM1] overlay', p, 'bpm', out['tempo']['bpm'], 'batidas', len(beats), 'tempos1', len(db),
      'intervalo UM %.2f s' % float(np.median(np.diff(db))), 'saltos', st['phase_jumps'],
      'secoes', [(s['t0'], s['label']) for s in out['music']['sections']])
