# Testes da porta das familias capa_* (sem render): validacao do pedido, dados do lancamento, letra inteira, acabamento por quadro.
# blender -b --factory-startup --python teste_capa_motor.py
import bpy, sys, os, json, tempfile, copy
AQUI = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/'); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import numpy as np
import capa_motor as CM, capa_pecas as E, tpl_params as C
n = [0, 0]


def ok(nome, v):
    n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + nome, flush=True)


def codigo(f, *a):
    try: f(*a)
    except CM.CapaErro as e: return e.codigo
    return None


T = tempfile.mkdtemp(prefix='capa_'); kit = os.path.join(T, 'kit'); os.makedirs(kit)
px = lambda p, h=8, w=8: CM.grava_png(p, np.full((h, w, 3), 0.5))
foto = os.path.join(T, 'foto.png'); px(foto); px(os.path.join(kit, 'a.png'))
M = dict(largura=1080, altura=1920, luz=dict(acento='#fff', fundo='#fff', contra='#fff'), camadas=[dict(id='grao', arquivo='a.png', papel='overlay', mistura='overlay', opacidade=0.5)])
grava = lambda m: json.dump(m, open(os.path.join(kit, 'manifesto.json'), 'w'))
sp = lambda **k: dict(formato=k.pop('formato', '9x16'), midia={'audio': 'x', 'foto': foto, 'kit': kit, **k})

ids = [t['id'] for t in C.TEMPLATES]
ok('nenhum id repetido com os templates TPL20', not set(ids) & {t['id'] for t in CM.CATALOGO})
ok('templates TPL20 nao entram na porta de capas', not any(CM.eh_capa(t) or CM.acha(t['id']) for t in C.TEMPLATES))
ok('toda familia do catalogo tem arquivo', all(os.path.isfile(AQUI + '/fam_%s.py' % t['familia']) for t in CM.CATALOGO))
# um motor so (dono, 23/12, E125): peca que tpl_core.py ja tem nao se escreve de novo, e familia nao cria camera, luz, corte ou ligacao por conta propria
import ast, re
funcoes = lambda p: {f.name for f in ast.walk(ast.parse(open(AQUI + '/' + p, encoding='utf-8').read())) if isinstance(f, ast.FunctionDef)}
DO_MOTOR = funcoes('tpl_core.py') | funcoes('job_anim.py')
PROIBIDO = re.compile(r'cameras\.new|lights\.new|driver_add|timeline_markers|AUDIO_BANDS|librosa')
for p in ['capa_pecas.py'] + ['fam_%s.py' % t['familia'] for t in CM.CATALOGO]:
    repete = funcoes(p) & DO_MOTOR; ok(p + ' nao repete funcao do motor ' + str(sorted(repete) or ''), not repete)
soltas = {f.name for f in ast.parse(open(AQUI + '/capa_pecas.py', encoding='utf-8').read()).body if isinstance(f, ast.FunctionDef)}
for p in ['fam_%s.py' % t['familia'] for t in CM.CATALOGO]:
    repete = {f.name for f in ast.parse(open(AQUI + '/' + p, encoding='utf-8').read()).body if isinstance(f, ast.FunctionDef)} & soltas
    ok(p + ' nao repete peca comum das capas ' + str(sorted(repete) or ''), not repete)
    s = re.sub(r'#.*', '', open(AQUI + '/' + p, encoding='utf-8').read()); achou = sorted(set(PROIBIDO.findall(s)))
    ok(p + ' usa camera, luz, corte e canais do motor ' + str(achou or ''), not achou)
ok('sem manifesto = E_MIDIA', codigo(CM.dados, sp()) == 'E_MIDIA')
grava(M); ok('kit certo passa', codigo(CM.dados, sp()) is None)
ok('sem kit = E_SPEC', codigo(CM.dados, sp(kit=None)) == 'E_SPEC')
ok('sem foto = E_SPEC', codigo(CM.dados, sp(foto=None)) == 'E_SPEC')
ok('foto que nao existe = E_MIDIA', codigo(CM.dados, sp(foto=T + '/nada.png')) == 'E_MIDIA')
ambar = CM.acha('capa_ambar'); ok('template com forma pede forma.json no kit = E_MIDIA', codigo(CM.dados, sp(foto=None), ambar) == 'E_MIDIA')
open(kit + '/forma.json', 'w').write('{}'); ok('template sem foto passa sem foto, e nao le a foto que vier', CM.dados(sp(foto=None), ambar)['foto'] is None and CM.dados(sp(foto=T + '/nada.png'), ambar)['foto'] is None)
ok('so o Ambar dispensa foto', [t['id'] for t in CM.CATALOGO if t.get('sem_foto')] == ['capa_ambar'])
ok('kit em pe com pedido deitado = E_SPEC', codigo(CM.dados, sp(formato='16x9')) == 'E_SPEC')
m = copy.deepcopy(M); m['camadas'][0]['arquivo'] = '../foto.png'; grava(m); ok('camada fora da pasta do kit = E_SPEC', codigo(CM.dados, sp()) == 'E_SPEC')
m['camadas'][0]['arquivo'] = 'nada.png'; grava(m); ok('camada ausente = E_MIDIA', codigo(CM.dados, sp()) == 'E_MIDIA')
m = copy.deepcopy(M); del m['luz']; grava(m); ok('manifesto sem luz = E_SPEC', codigo(CM.dados, sp()) == 'E_SPEC')

# acabamento: contas e repeticao
a = np.random.default_rng(1).random((40, 30, 3)).astype(np.float32)
for tipo in ('normal', 'multiply', 'screen', 'add', 'overlay', 'soft-light'):
    ok('mistura %s com opacidade 0 nao muda o quadro' % tipo, np.allclose(CM.mistura(a, a[::-1], 0.0, tipo), a))
ok('multiply', np.allclose(CM.mistura(a, a[::-1], 1.0, 'multiply'), a * a[::-1]))
ok('mistura desconhecida = E_SPEC', codigo(CM.mistura, a, a, 1.0, 'xis') == 'E_SPEC')
CM.grava_png(kit + '/a.png', np.random.default_rng(2).random((64, 48, 3))); grava(M)
p = CM.PorCima(CM.dados(sp()), ('grao', 'nao_existe'), 30, 40); q = []
for quadro in (7, 7, 8):
    f = T + '/q.png'; CM.grava_png(f, a); p(f, quadro); q.append(CM._le(f, 30, 40)[..., :3])
ok('mesmo quadro = mesmo grao (partes e retomadas)', np.array_equal(q[0], q[1])); ok('quadro seguinte = grao em outro lugar', not np.array_equal(q[0], q[2]))

# letra gasta: a lasca no contorno nao abre a face
W, H = 400, 200; al = np.zeros((H, W)); y, x = np.mgrid[:H, :W]; r = np.hypot(x - 120, y - 100); al[(r < 70) & (r > 32)] = 1
rng = np.random.default_rng(3)
for _ in range(120):
    cx, cy, k = rng.uniform(50, 190), rng.uniform(30, 170), rng.uniform(0.8, 2.6); al[np.hypot(x - cx, y - cy) < k] = 0
al[95:98, 150:192] = 0                                             # rachadura que atravessa a letra
al[40:160, 250:290] = 1
im = bpy.data.images.new('t', W, H, alpha=True); b = np.ones((H, W, 4), np.float32); b[..., 3] = al; im.pixels.foreach_set(b[::-1].ravel())
im.filepath_raw, im.file_format = T + '/titulo.png', 'PNG'; im.save()
class P:                                                           # palco minimo
    s = 2.0
    def escala(self, prof): return 1.0
    def ponto(self, x, y, prof): return (x, prof, y)
ls = E.solido(P(), T + '/titulo.png', 'X', 0, bpy.data.materials.new('m'), 0.07, 0.008)
ok('duas letras', len(ls) == 2)
area = lambda o: sum(f.area for f in o.data.polygons if abs(f.normal.y) > 0.99) / 2 / (P.s / W) ** 2
certa = np.pi * (70 ** 2 - 32 ** 2); ok('letra gasta sai com a face inteira (%.0f%%)' % (100 * area(ls[0][0]) / certa), 0.8 < area(ls[0][0]) / certa < 1.05)
print('RESUMO: %d ok, %d falhas' % tuple(n), flush=True); sys.stdout.flush(); os._exit(1 if n[1] else 0)
