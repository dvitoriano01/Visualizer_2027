# KICK4: gera assets/audio/bench/tuned9.json = tuned8 + kick.lr.lr2 (modelo B treinado em ajuste + 808 *_0; lab/kick4/or_p1.json). Uso: blender ... --python test_drums_kick4_mk.py -- <rotulo> <thB>
import sys, json
ROOT = 'F:/Projetos_2/Visualizer_2027'; a = sys.argv[sys.argv.index('--') + 1:]; o = json.load(open(f'{ROOT}/lab/kick4/or_{a[0]}.json')); P = json.load(open(ROOT + '/assets/audio/bench/tuned8.json'))
P['nota'] = ('KICK4 2026-12-05: tuned8 + modelo B (lr2) em OU: aceita tambem candidatos com pB >= %s. B = logistico (L2 3) treinado em ajuste + 808 sinteticos *_0 do bench BAIXO2; '
             'atributos extras jump/jump2 (salto de energia do sub). Sem lr2 = tuned8 bit a bit. tuned4..8 intactos. ' % a[1]) + P['nota']
P['kick']['lr']['lr2'] = dict(th=float(a[1]), feats=o['feats'], w=o['w']); json.dump(P, open(ROOT + '/assets/audio/bench/tuned9.json', 'w'), indent=1); print('K4 tuned9 ok')
