# Testes do render por faixa (estado por parte, progresso, retomada, juncao, result.json) SEM abrir o Blender: um bpy falso grava PNGs pequenos.
# O codigo exercitado e o real (rodar_job.main e junta_faixas.main); so montagem da cena, render e encode sao simulados.
#   "<blender>/5.2/python/bin/python.exe" teste_faixas.py
import contextlib, io, json, os, shutil, struct, sys, tempfile, types, zlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True


# ---------------------------------------------------------------- bpy falso
def grava_png(caminho, w, h, cor):
    def bloco(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    linhas = (b'\x00' + bytes([cor % 256, 80, 120]) * w) * h
    open(caminho, 'wb').write(b'\x89PNG\r\n\x1a\n' + bloco(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + bloco(b'IDAT', zlib.compress(linhas)) + bloco(b'IEND', b''))


RENDERIZADOS = []
NS = types.SimpleNamespace
CENA = NS(render=NS(resolution_x=1080, resolution_y=1920, resolution_percentage=10, filepath='', image_settings=NS()), quadro=1)
CENA.frame_set = lambda q: setattr(CENA, 'quadro', q)


def _render(write_still=False, **kw):
    pct = CENA.render.resolution_percentage
    grava_png(CENA.render.filepath, 1080 * pct // 100, 1920 * pct // 100, CENA.quadro)
    RENDERIZADOS.append(CENA.quadro)


sys.modules['bpy'] = NS(app=NS(version_string='teste', binary_path='blender'), context=NS(scene=CENA), ops=NS(render=NS(render=_render)), data=NS(), utils=NS())
sys.modules['job_anim'] = NS(sinais=lambda *a: ({}, {}), animar=lambda *a: [])

import faixas_lib as FX
import mp4_util
import rodar_job as RJ
import junta_faixas as JF
J = RJ.J


class Saiu(BaseException):
    def __init__(self, codigo):
        self.codigo = codigo


def _sai(codigo):
    raise Saiu(codigo)


def _montar(sp):
    CENA.render.resolution_percentage = sp['resolucao_pct']
    return dict(id=sp['template']['id'], familia='teste'), None, None, None


def _encode(pasta_frames, nf, fps, w, h, audio, t0, saida_mp4, com_audio, marca):
    faltam = [i for i in range(1, nf + 1) if not FX.png_valido(os.path.join(pasta_frames, FX.nome_quadro(i)), w, h)]
    assert not faltam, 'encode sem os quadros %s' % faltam
    open(saida_mp4, 'wb').write(b'v' * 5000)


INSPECAO = dict(faixas=[dict(tipo='vide', codec='avc1', pix_fmt='yuv420p', largura=108, altura=192), dict(tipo='soun', codec='mp4a')], faststart=True, bytes=5000)
os._exit, SAIR_DE_VERDADE = _sai, os._exit
mp4_util.faststart = lambda p: None
mp4_util.inspeciona = lambda p: INSPECAO
for m in (RJ, JF.RJ):
    m.montar = _montar; m.encode = _encode; m.folha = lambda pngs, saida, colunas=None: open(saida, 'wb').write(b'f')
    m.miniaturas = lambda pngs, pasta, prefixo: []

OK, FALHAS = [], []


def regista(nome, cond, extra=''):
    (OK if cond else FALHAS).append(nome)
    print('%s %s %s' % ('PASS' if cond else 'FAIL', nome, '' if cond else extra), flush=True)


TMP = tempfile.mkdtemp(prefix='teste_faixas_').replace('\\', '/')


def le(p):
    return json.load(open(p, encoding='utf-8'))


def roda(modulo, argv, env=None):
    """Um "processo": limpa o estado global, roda main() e devolve (codigo de saida, linhas do stdout, quadros renderizados)."""
    for k in ('ZENTRAW_FAIXA', 'ZENTRAW_FALHA_SIMULADA', 'ZENTRAW_KEEP_FRAMES', 'ZENTRAW_TIMEOUT_S', 'ZENTRAW_CACHE_ANALISE'):
        os.environ.pop(k, None)
    os.environ.update(env or {})
    for m in (RJ, JF.RJ):
        m.PARCIAL.clear(); m.PARTE.clear()
    del RENDERIZADOS[:]
    sys.argv = ['blender', '--'] + argv
    saida, codigo = io.StringIO(), None
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
        try:
            modulo.main()
        except Saiu as e:
            codigo = e.codigo
    return codigo, saida.getvalue().splitlines(), list(RENDERIZADOS)


# ---------------------------------------------------------------- cenario: 10 quadros em 108x192
AUDIO = TMP + '/a.wav'; open(AUDIO, 'wb').write(b'RIFF-falso' * 50)
ANALISE = TMP + '/a' + J.ANALISE_SUFIXO
json.dump(dict(schema=J.SCHEMA_ANALISE, source=dict(filename='a.wav', duration_s=20.0), music=dict(sections=[])), open(ANALISE, 'w'))


def spec(nome, **kw):
    s = dict(schema=J.SCHEMA_SPEC, job_id='faixas', kind='preview_clip', template=dict(id='lua_agua'), formato='9x16', fps=30, resolucao_pct=10, amostras=4, motor='EEVEE',
             janela=dict(t0_s=1.0, dur_s=round(10 / 30.0, 4)), midia=dict(audio=AUDIO), analise=dict(path=ANALISE), saida=dict(pasta=TMP + '/' + nome))
    s.update(kw)
    f = TMP + '/spec_%s.json' % nome
    json.dump(s, open(f, 'w'))
    return 'spec=' + f


def parte(nome, faixa, falha=None, **kw):
    env = dict(ZENTRAW_FAIXA=faixa)
    if falha:
        env['ZENTRAW_FALHA_SIMULADA'] = falha
    return roda(RJ, [spec(nome, **kw)], env)


def junta(nome, keep=False, extra=()):
    return roda(JF, ['pasta=' + TMP + '/' + nome] + list(extra), dict(ZENTRAW_KEEP_FRAMES='1') if keep else None)


def quadros(pdir):
    return sorted(int(f[2:7]) for f in os.listdir(pdir) if f.startswith('f_') and f.endswith('.png'))


# assinatura do motor: pelo conteudo, nao pelo commit
mraiz = TMP + '/motor'; os.makedirs(mraiz + '/m/__pycache__')
def _grava_m(nome, dado):
    open(mraiz + '/m/' + nome, 'wb').write(dado)
_grava_m('a.py', b'x = 1\ny = 2\n'); _grava_m('teste_a.py', b'1'); _grava_m('__pycache__/a.pyc', b'z')
sm = lambda: FX.sha_motor(mraiz, ('m', 'nao_existe'), J.MOTOR_IGNORA)
s0 = sm()
_grava_m('a.py', b'x = 1\r\ny = 2\r\n'); _grava_m('teste_a.py', b'2'); _grava_m('LEIA.md', b'doc')
regista('sha_motor: fim de linha, testes e documentacao nao mudam a assinatura', sm() == s0)
_grava_m('a.py', b'x = 2\n')
regista('sha_motor: mudar um arquivo do motor muda a assinatura', sm() != s0)
regista('sha_motor: o motor real inclui o template do tunel', FX.sha_motor(J.ROOT, J.MOTOR_PASTAS, J.MOTOR_IGNORA) == RJ.SHA_MOTOR != FX.sha_motor(J.ROOT, ('scripts/blender/lab_tpl20',), J.MOTOR_IGNORA))

job = TMP + '/j'
p1, p2 = FX.pasta_parte(job, 1, 6), FX.pasta_parte(job, 7, 10)

# 1) parte que falha no quadro 4
c, out, r = parte('j', '1:6', falha='quadro:4')
e = FX.le_estado(p1)
regista('falha no quadro 4: saida 4, quadros 1..3 guardados', c == 4 and r == [1, 2, 3] and quadros(p1) == [1, 2, 3], 'c=%s r=%s %s' % (c, r, out[-3:]))
regista('falha: faixa.json com status erro, 3/6 e o codigo', e['status'] == FX.ERRO and e['feitos'] == 3 and e['total'] == 6 and e['erro']['code'] == 'E_RENDER', str(e))
regista('falha: result.json de erro na pasta da PARTE, nao na do job', le(p1 + '/result.json')['status'] == 'error' and not os.path.exists(job + '/result.json'))
prog = [json.loads(l.split(' ', 1)[1]) for l in out if l.startswith('ZPROGRESS') and '"rendering"' in l]
regista('progresso por parte no stdout (faixa, done 0..3 de 6)', [x['done'] for x in prog] == [0, 1, 2, 3] and all(x['total'] == 6 and x['faixa'] == '1:6' for x in prog), str(prog))
s = FX.situacao(job)
regista('situacao do job: 3 quadros feitos, 0 prontos, falta 1:10', s['feitos'] == 3 and s['prontos'] == 0 and s['falta'] == ['1:10'] and s['partes'][0]['status'] == 'erro', str(s))

# 2) juntar antes da hora
c, out, _ = junta('j')
r = le(job + '/result.json')
regista('junta com parte falha: saida 4, ZERROR por ultimo e result.json dizendo o que rodar', c == 4 and out[-1].startswith('ZERROR') and r['status'] == 'error' and r['error']['code'] == 'E_RENDER' and 'ZENTRAW_FAIXA=1:6' in r['error']['message'], str(r['error']))

# 3) retomada: so o que falta
c, out, r = parte('j', '1:6')
e = FX.le_estado(p1)
regista('retomada renderiza so 4..6', c == 0 and r == [4, 5, 6], 'c=%s r=%s %s' % (c, r, out[-3:]))
regista('retomada: status ok, 6/6, 2a tentativa, 3 reaproveitados, erro antigo removido', e['status'] == FX.OK and e['feitos'] == 6 and e['tentativas'] == 2 and e['reaproveitados'] == 3 and e['erro'] is None and not os.path.exists(p1 + '/result.json'), str(e))
regista('sem restos .parcial.png', not [f for f in os.listdir(p1) if 'parcial' in f])
c, out, r = parte('j', '1:6')
regista('repetir parte pronta nao renderiza nada', c == 0 and r == [] and FX.le_estado(p1)['status'] == FX.OK, str(r))

c, out, _ = junta('j')
regista('junta sem a segunda parte: aponta os quadros que faltam', c == 4 and 'faltam os quadros 7:10' in le(job + '/result.json')['error']['message'], out[-1])

# 4) quadro cortado e quadro apagado sao refeitos
c, _, r = parte('j', '7:10')
assert c == 0 and r == [7, 8, 9, 10]
q8 = p2 + '/' + FX.nome_quadro(8); dados = open(q8, 'rb').read(); open(q8, 'wb').write(dados[:len(dados) // 2])
os.remove(p2 + '/' + FX.nome_quadro(9))
c, out, _ = junta('j')
regista('junta recusa quadro cortado ou ausente e diz a faixa', c == 4 and '8:9' in le(job + '/result.json')['error']['message'], out[-1])
c, _, r = parte('j', '7:10')
regista('retomada refaz so o quadro cortado e o apagado', c == 0 and r == [8, 9], str(r))

# 5) pedido mudou: nao mistura quadros antigos
c, out, r = parte('j', '7:10', amostras=8)
regista('spec mudou: descarta os quadros da parte e renderiza todos', c == 0 and r == [7, 8, 9, 10] and any('descartados' in l for l in out), str(r))
c, out, _ = junta('j')
regista('junta recusa partes de pedidos diferentes', c == 4 and 'outro pedido' in le(job + '/result.json')['error']['message'], out[-1])
c, _, r = parte('j', '7:10')
regista('voltando ao spec original a parte e refeita', c == 0 and r == [7, 8, 9, 10], str(r))

# 6) juncao e result.json do job
c, out, _ = junta('j')
r = le(job + '/result.json')
regista('junta ok: saida 0, ZRESULT por ultimo', c == 0 and out[-1].startswith('ZRESULT') and json.loads(out[-1].split(' ', 1)[1])['result'].endswith('/j/result.json'), str(out[-3:]))
chaves = {'schema', 'job_id', 'status', 'error', 'outputs', 'timings_s', 'frames', 'engine'}
regista('result.json do video juntado segue o contrato', set(r) == chaves and r['schema'] == J.SCHEMA_RESULT and r['status'] == 'ok' and r['error'] is None
        and set(r['outputs']) == {'video', 'frames_dir', 'sheet', 'thumbs', 'analysis'} and set(r['timings_s']) == {'analysis', 'build', 'render', 'encode', 'per_frame_avg'}
        and r['frames'] == dict(count=10, width=108, height=192, fps=30) and set(r['engine']) == {'blender', 'template', 'motor', 'git'}
        and r['engine']['template'] == 'lua_agua' and os.path.isfile(r['outputs']['video']) and os.path.isfile(r['outputs']['sheet']) and r['outputs']['frames_dir'] is None, json.dumps(r))
regista('tempos sao a soma das partes', r['timings_s']['render'] > 0 and abs(r['timings_s']['per_frame_avg'] - r['timings_s']['render'] / 10) < 0.002, str(r['timings_s']))
regista('depois do video os quadros das partes saem do disco e o faixa.json fica', quadros(p1) == [] and quadros(p2) == [] and FX.le_estado(p1)['status'] == FX.OK
        and not [d for d in os.listdir(job) if d.startswith('junta_')])

# 7) divisao diferente na retomada, KEEP_FRAMES e partes em pastas separadas
parte('k', '1:6', falha='quadro:3')
parte('k', '1:4'); parte('k', '5:10')
c, out, _ = junta('k', keep=True)
r = le(TMP + '/k/result.json')
regista('parte falha coberta por outra divisao e ignorada; KEEP_FRAMES devolve frames_dir', c == 0 and r['outputs']['frames_dir'].endswith('/k/frames') and quadros(TMP + '/k/frames') == list(range(1, 11)), str(out[-2:]))
parte('m1', '1:5'); parte('m2', '6:10')
pp = ','.join([FX.pasta_parte(TMP + '/m1', 1, 5), FX.pasta_parte(TMP + '/m2', 6, 10)])
c, out, _ = junta('m_fim', extra=['partes=' + pp])
regista('partes de pastas diferentes (maquinas diferentes) juntam: assinatura igual', c == 0 and le(TMP + '/m_fim/result.json')['status'] == 'ok', str(out[-2:]))
parte('n', '1:6'); parte('n', '5:10')
c, out, _ = junta('n')
regista('faixas sobrepostas sao recusadas', c == 4 and 'sobrepostas' in le(TMP + '/n/result.json')['error']['message'], out[-1])

# 8) faixa fora do total: erro do pedido, sem parte falsa
c, out, r = parte('o', '1:99')
regista('faixa alem do total: saida 2, result no job, nenhuma parte', c == 2 and le(TMP + '/o/result.json')['error']['code'] == 'E_SPEC' and FX.achar_partes(TMP + '/o') == [] and r == [], str(out[-1:]))

# 9) render inteiro continua igual
c, out, r = roda(RJ, [spec('i')])
res = le(TMP + '/i/result.json')
regista('sem ZENTRAW_FAIXA: render inteiro, sem pasta partes, ZPROGRESS sem "faixa"', c == 0 and r == list(range(1, 11)) and res['status'] == 'ok' and not os.path.exists(TMP + '/i/partes')
        and not any('faixa' in l for l in out if l.startswith('ZPROGRESS')), str(out[-3:]))

# 10) partes da biblioteca
w = TMP + '/png'; os.makedirs(w)
grava_png(w + '/a.png', 4, 6, 1); b = open(w + '/a.png', 'rb').read()
open(w + '/flip.png', 'wb').write(b[:45] + bytes([b[45] ^ 1]) + b[46:]); open(w + '/lixo.png', 'wb').write(b + b'x'); open(w + '/jpg.png', 'wb').write(b'\xff\xd8' * 40)
regista('png_valido: aceita o inteiro; recusa tamanho errado, byte trocado, sobra, outro formato e ausente', FX.png_valido(w + '/a.png', 4, 6) and not any(
    (FX.png_valido(w + '/a.png', 6, 4), FX.png_valido(w + '/flip.png'), FX.png_valido(w + '/lixo.png'), FX.png_valido(w + '/jpg.png'), FX.png_valido(w + '/nada.png'))))
sa = dict(job_id='x', saida=dict(pasta='C:/um', mux_audio=True), midia=dict(audio=AUDIO), analise=dict(path='C:/a.json'))
outro = TMP + '/copia.wav'; shutil.copyfile(AUDIO, outro)
sb = dict(job_id='x', saida=dict(pasta='D:/dois', mux_audio=True), midia=dict(audio=outro))
a0 = FX.assinatura(sa, dict(nf=10))
regista('assinatura ignora pastas e caminhos e muda com o conteudo do audio ou o extra', a0 == FX.assinatura(sb, dict(nf=10)) and a0 != FX.assinatura(sb, dict(nf=11)) and (open(outro, 'ab').write(b'1') and a0 != FX.assinatura(sb, dict(nf=10))))
outra_an = TMP + '/b' + J.ANALISE_SUFIXO; j_ = le(ANALISE); j_['source']['filename'] = 'outro nome.wav'; json.dump(j_, open(outra_an, 'w'))
regista('sha_analise ignora o nome do arquivo de origem', FX.sha_analise(ANALISE) == FX.sha_analise(outra_an))
meta = lambda r: dict(schema=J.SCHEMA_RESULT_V02, v02=True, template='ico_tunel', motor='EEVEE', blender='x', git='y', texto=dict(glitch_quadros_ativos=1), grade=None, analise='a', timings=dict(analysis=1, build=2, render=r))
est = lambda i, f, g, r: (dict(ini=i, fim=f, nf=10, fps=30, w=4, h=6, job_id='z', glitch_quadros=g, meta=meta(r)), '')
res = FX.resultado_junto([est(1, 5, [2, 3], 4.0), est(6, 10, [7], 6.0)], {}, 1.0, 'y')
regista('result v0.2 junto: texto com glitch somado, grade null, render = soma', res['schema'] == J.SCHEMA_RESULT_V02 and res['texto']['glitch_quadros_ativos'] == 3 and res['grade'] is None
        and res['timings_s'] == dict(analysis=2, build=4, render=10.0, encode=1.0, per_frame_avg=1.0), json.dumps(res))

shutil.rmtree(TMP, ignore_errors=True)
print('RESUMO: %d ok, %d falhas %s' % (len(OK), len(FALHAS), FALHAS), flush=True)
sys.stdout.flush(); SAIR_DE_VERDADE(0 if not FALHAS else 1)
