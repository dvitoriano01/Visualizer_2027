# D1: sanidade do gabarito real sem escuta: % de eventos por posicao de 16 avos no compasso (batidas/downbeats dos gt_*.json),
# fracao na grade de 16 avos (+-30 ms) e eventos/min. Uma linha por faixa e classe.
import sys, json
import numpy as np
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio')
from test_drums_common import ORDER, ANA
for nm in ORDER:
    g = json.load(open(f'{ANA}/gt_drums_{nm}.json')); ref = json.load(open(f'{ANA}/' + ('sweet_music_gt.json' if nm == 'Sweet' else f'gt_{nm}.json'), encoding='utf-8'))
    b = np.array(ref['beats_s']); db = np.array(ref['downbeats_s']); bi = np.arange(len(b)); d0 = np.searchsorted(b, db[0] - .05)
    for c in ('kick', 'snare', 'hat'):
        t = np.array([e['t'] for e in g['eventos'][c]]); t = t[(t >= b[0]) & (t < b[-1])]; f = np.interp(t, b, bi)
        pos = np.round(((f - d0) % 4) * 4).astype(int) % 16; ongrid = np.mean(abs((f * 4) - np.round(f * 4)) * np.interp(t, b[1:], np.diff(b)) / 4 < .03)
        h = np.bincount(pos, minlength=16) / max(1, len(pos)); top = np.argsort(-h)[:4]
        print(f'{nm:13s} {c:5s} n={len(t):4d} /min={len(t)/(b[-1]-b[0])*60:5.0f} grade16={ongrid:.2f} top pos16: ' + ' '.join(f'{p}:{h[p]:.2f}' for p in top))
print('coincidencia (fracao de A com B a <=20 ms): k->s k->h s->k s->h h->k h->s')
for nm in ORDER:
    g = json.load(open(f'{ANA}/gt_drums_{nm}.json')); T = {c: np.array([e['t'] for e in g['eventos'][c]]) for c in ('kick', 'snare', 'hat')}
    co = lambda a, b: np.mean([np.min(abs(T[b] - t)) <= .02 for t in T[a]]) if len(T[a]) and len(T[b]) else 0
    S = {c: np.array([e['s'] for e in g['eventos'][c]]) for c in T}
    print(f'{nm:13s}', ' '.join(f'{co(a, b):.2f}' for a, b in (('kick', 'snare'), ('kick', 'hat'), ('snare', 'kick'), ('snare', 'hat'), ('hat', 'kick'), ('hat', 'snare'))),
          '| forca mediana', {c: round(float(np.median(S[c])), 2) for c in S})
