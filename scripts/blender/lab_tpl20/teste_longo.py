# Testes do video LONGO (> 60 s: segmentos, retomada, disco, juncao sem reencodar, validacao v0.4) SEM abrir o Blender nem usar GPU.
# O codigo exercitado e o real (rodar_job.main, longo_lib, mp4_concat, mp4_util); so montagem da cena, render e encode sao simulados:
# o "encode" falso grava MP4 de verdade (caixas validas) com uma amostra por quadro, marcada com o numero do quadro.
#   "<blender>/5.2/python/bin/python.exe" teste_longo.py
import contextlib, io, json, os, shutil, struct, sys, tempfile, types, zlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.dont_write_bytecode = True


# ---------------------------------------------------------------- PNG e MP4 falsos (estrutura valida)
def grava_png(caminho, w, h, q):
    def bloco(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    linhas = (b'\x00' + bytes([q % 256, q // 256, 120]) * w) * h
    open(caminho, 'wb').write(b'\x89PNG\r\n\x1a\n' + bloco(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + bloco(b'IDAT', zlib.compress(linhas, 1)) + bloco(b'IEND', b''))


AVCC = bytes.fromhex('0164001fffe1001e6764001facb201103cf7e02d40404050000003001000000303c0f183248001000668ebc3cb22c0fdf8f800')


def cx(t, d):
    return struct.pack('>I4s', len(d) + 8, t.encode()) + d


def grava_mp4(caminho, video=None, audio=None, fps=30, taxa_extra=1000):
    """video/audio = listas de bytes (amostras). Como o Blender: ftyp, mdat e o moov no FIM; video com btrt (taxa varia por arquivo)."""
    ftyp = cx('ftyp', b'isom\x00\x00\x02\x00isomiso2avc1mp41')
    faixas = [(t, a) for t, a in (('vide', video), ('soun', audio)) if a is not None]
    dados, offs, pos = b'', [], len(ftyp) + 8
    for _t, a in faixas:
        offs.append([])
        for s in a:
            offs[-1].append(pos); pos += len(s); dados += s
    traks, dur_filme = b'', 0
    for k, (tipo, a) in enumerate(faixas):
        escala, delta, media_t = (15360, 15360 // fps, 0) if tipo == 'vide' else (48000, 1024, 1024)
        if tipo == 'vide':
            corpo = b'\x00' * 6 + struct.pack('>H', 1) + b'\x00' * 16 + struct.pack('>HH', 108, 192) + b'\x00' * 50
            entrada = cx('avc1', corpo + cx('avcC', AVCC) + cx('btrt', struct.pack('>III', 0, taxa_extra + len(a), 0)))
        else:
            entrada = cx('mp4a', b'\x00' * 6 + struct.pack('>H', 1) + b'\x00' * 8 + struct.pack('>HHHHI', 2, 16, 0, 0, 48000 << 16))
        n = len(a)
        stbl = cx('stsd', struct.pack('>II', 0, 1) + entrada) + cx('stts', struct.pack('>IIII', 0, 1, n, delta))
        if tipo == 'vide':
            chaves = list(range(1, n + 1, 48))
            stbl += cx('stss', struct.pack('>II', 0, len(chaves)) + struct.pack('>%dI' % len(chaves), *chaves))
        stbl += cx('stsc', struct.pack('>IIIII', 0, 1, 1, 1, 1)) + cx('stsz', struct.pack('>III', 0, 0, n) + struct.pack('>%dI' % n, *map(len, a)))
        stbl += cx('stco', struct.pack('>II', 0, n) + struct.pack('>%dI' % n, *offs[k]))
        dur = n * delta; df = int(round((dur - media_t) * 1000 / escala)); dur_filme = max(dur_filme, df)
        mdia = cx('mdhd', struct.pack('>IIIII', 0, 0, 0, escala, dur) + b'\x55\xc4\x00\x00') + cx('hdlr', b'\x00' * 8 + tipo.encode() + b'\x00' * 13)
        mdia += cx('minf', cx('vmhd' if tipo == 'vide' else 'smhd', b'\x00' * 8) + cx('stbl', stbl))
        tkhd = cx('tkhd', struct.pack('>IIIIII', 3, 0, 0, k + 1, 0, df) + b'\x00' * 60)
        traks += cx('trak', tkhd + cx('edts', cx('elst', struct.pack('>IIIiI', 0, 1, df, media_t, 0x10000))) + cx('mdia', mdia))
    mvhd = cx('mvhd', struct.pack('>IIIII', 0, 0, 0, 1000, dur_filme) + b'\x00' * 76 + struct.pack('>I', len(faixas) + 1))
    open(caminho, 'wb').write(ftyp + cx('mdat', dados) + cx('moov', mvhd + traks))


def amostra_video(q):
    return b'V' + struct.pack('>I', q) + bytes([q % 251]) * (7 + q % 5)


def amostra_audio(i):
    return b'A' + struct.pack('>I', i) + b'\x33' * 20


# ---------------------------------------------------------------- bpy falso
RENDERIZADOS, ENCODES, PICO_PNG = [], [], [0]
NS = types.SimpleNamespace
CENA = NS(render=NS(resolution_x=1080, resolution_y=1920, resolution_percentage=10, filepath='', image_settings=NS()), quadro=1)
CENA.frame_set = lambda q: setattr(CENA, 'quadro', q)


def _render(write_still=False, **kw):
    pct = CENA.render.resolution_percentage
    grava_png(CENA.render.filepath, 1080 * pct // 100, 1920 * pct // 100, CENA.quadro)
    RENDERIZADOS.append(CENA.quadro)


sys.modules['bpy'] = NS(app=NS(version_string='teste', binary_path='blender'), context=NS(scene=CENA), ops=NS(render=NS(render=_render)),
                        data=NS(scenes=NS(remove=lambda s: None)), utils=NS())
sys.modules['job_anim'] = NS(sinais=lambda *a: ({}, {}), animar=lambda *a: [])

import faixas_lib as FX
import longo_lib as LG
import mp4_concat as MC
import mp4_util
import rodar_job as RJ
J = RJ.J


class Saiu(BaseException):
    def __init__(self, codigo):
        self.codigo = codigo


def _sai(codigo):
    raise Saiu(codigo)


def _montar(sp):
    CENA.render.resolution_percentage = sp['resolucao_pct']
    return dict(id=sp['template']['id'], familia='teste'), None, None, None


def _encode(pasta_frames, nf, fps, w, h, audio, t0, saida_mp4, com_audio, marca, primeiro_q=1):
    if pasta_frames is None:                                  # so o audio do clipe inteiro (video preto minusculo)
        ENCODES.append(('audio', nf, w, h))
        grava_mp4(saida_mp4, video=[b'p'] * nf, audio=[amostra_audio(i) for i in range(int(nf / fps * 48000 / 1024) + 2)], fps=fps)
        return 'mux'
    qs = range(primeiro_q, primeiro_q + nf)
    faltam = [q for q in qs if not FX.png_valido(os.path.join(pasta_frames, FX.nome_quadro(q)), w, h)]
    assert not faltam, 'encode sem os quadros %s' % faltam[:5]
    PICO_PNG[0] = max(PICO_PNG[0], len([f for f in os.listdir(pasta_frames) if f.endswith('.png')]))
    ENCODES.append(('video', primeiro_q, nf, com_audio))
    grava_mp4(saida_mp4, video=[amostra_video(q) for q in qs], fps=fps, audio=[amostra_audio(0)] if com_audio else None)
    return 'mux'


os._exit, SAIR_DE_VERDADE = _sai, os._exit
RJ.montar = _montar; RJ.encode = _encode
RJ.folha = lambda pngs, saida, colunas=None: (FALTAM_FOLHA.extend(p for p in pngs if not os.path.isfile(p)), open(saida, 'wb').write(b'f'))
RJ.miniaturas = lambda pngs, pasta, prefixo: []
FALTAM_FOLHA = []

OK, FALHAS = [], []


def regista(nome, cond, extra=''):
    (OK if cond else FALHAS).append(nome)
    print('%s %s %s' % ('PASS' if cond else 'FAIL', nome, '' if cond else extra), flush=True)


TMP = tempfile.mkdtemp(prefix='teste_longo_').replace('\\', '/')


def le(p):
    return json.load(open(p, encoding='utf-8'))


AUDIO = TMP + '/a.wav'; open(AUDIO, 'wb').write(b'RIFF-falso' * 50)
ANALISE = TMP + '/a' + J.ANALISE_SUFIXO
json.dump(dict(schema=J.SCHEMA_ANALISE, source=dict(filename='a.wav', duration_s=400.0), music=dict(sections=[])), open(ANALISE, 'w'))


def spec_d(nome, dur=61.0, schema=J.SCHEMA_SPEC_V04, **kw):
    s = dict(schema=schema, job_id='longo', kind='preview_clip', template=dict(id='lua_agua'), formato='9x16', fps=30, resolucao_pct=10, amostras=4, motor='EEVEE',
             janela=dict(t0_s=1.0, dur_s=dur), midia=dict(audio=AUDIO), analise=dict(path=ANALISE), saida=dict(pasta=TMP + '/' + nome))
    s.update(kw)
    return s


def roda(nome, env=None, **kw):
    for k in ('ZENTRAW_FAIXA', 'ZENTRAW_FALHA_SIMULADA', 'ZENTRAW_KEEP_FRAMES', 'ZENTRAW_TIMEOUT_S', 'ZENTRAW_CACHE_ANALISE', 'ZENTRAW_SEGMENTO_S'):
        os.environ.pop(k, None)
    os.environ.update(env or {})
    RJ.PARCIAL.clear(); RJ.PARTE.clear()
    del RENDERIZADOS[:]; del ENCODES[:]; del FALTAM_FOLHA[:]; PICO_PNG[0] = 0
    f = TMP + '/spec_%s.json' % nome
    json.dump(spec_d(nome, **kw), open(f, 'w'))
    sys.argv = ['blender', '--', 'spec=' + f]
    saida, codigo = io.StringIO(), None
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
        try:
            RJ.main()
        except Saiu as e:
            codigo = e.codigo
    return codigo, saida.getvalue().splitlines()


def amostras(mp4, tipo):
    f = MC.le_faixa(mp4, tipo)
    b = open(mp4, 'rb').read()
    return [b[o:o + t] for o, t in zip(f['offs'], f['tams'])], f


# ---------------------------------------------------------------- unidades
regista('segmentos: cobrem 1..nf sem buraco', LG.segmentos(1000, 450) == [(1, 450), (451, 900), (901, 1000)])
regista('eh_longo: 60 s nao, 60 s + 1 quadro sim, forcado sim', not LG.eh_longo(1800, 30) and LG.eh_longo(1801, 30) and LG.eh_longo(90, 30, '2'))
r = LG.preencher_cortes([10.0], [float(x) for x in range(0, 300, 2)], [], 0.0, 100.0, 20.0)
m = [0.0] + r + [100.0]
regista('preencher_cortes: nenhum plano acima de 20 s, cortes originais mantidos', max(b - a for a, b in zip(m, m[1:])) <= 20.0 and 10.0 in r, str(r))
regista('preencher_cortes: sem tempo 1 corta a cada 20 s', LG.preencher_cortes([], [], [], 0.0, 70.0, 20.0) == [20.0, 40.0, 60.0])
regista('preencher_cortes: cortes proximos ficam iguais', LG.preencher_cortes([8.0, 16.0], [], [24.0], 0.0, 30.0) == [8.0, 16.0])
regista('limite de tempo cresce com os quadros', LG.limite_tempo(14400, 9000) == 9000 * LG.TIMEOUT_POR_QUADRO_S and LG.limite_tempo(14400, 100) == 14400)


def valida(**kw):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            RJ.validar(spec_d('v', **kw))
        return None
    except RJ.JobErro as e:
        return str(e)


regista('v0.4 aceita 300 s', valida(dur=300) is None, valida(dur=300))
regista('v0.4 aceita 360 s', valida(dur=360) is None)
regista('v0.4 recusa 361 s', valida(dur=361) is not None)
for sc_ in (J.SCHEMA_SPEC, J.SCHEMA_SPEC_V02, J.SCHEMA_SPEC_V03):
    regista('%s continua limitado a 60 s' % sc_.split('.')[-1], valida(dur=61, schema=sc_) is not None and valida(dur=60, schema=sc_) is None)
regista('v0.4 auto_drop 200 s', valida(janela=dict(auto_drop=True, dur_s=200)) is None)
e_ = valida(texto={}, textos=[dict(valor='A', de_s=1, ate_s=2)])
regista('v0.4 reconhece texto e textos[] (so o conteudo do estilo e conferido depois)', e_ is None or 'desconhecido' not in e_, str(e_))

with contextlib.redirect_stdout(io.StringIO()):
    ex_ = RJ.validar(le(AQUI + '/exemplos_spec/longo_teste.json'))
regista('exemplo longo_teste.json valida (trecho depois do segundo 60)', ex_['janela']['t0_s'] > 60)

# ---------------------------------------------------------------- 61 s de ponta a ponta (1830 quadros, 5 segmentos)
NF = 61 * 30
cod, linhas = roda('a')
mp4 = TMP + '/a/longo.mp4'
regista('61 s: saida 0 e video gerado', cod == 0 and os.path.isfile(mp4), '%s %s' % (cod, linhas[-4:]))
res = le(TMP + '/a/result.json')
regista('61 s: result ok com %d quadros' % NF, res['status'] == 'ok' and res['frames']['count'] == NF, str(res.get('error')))
regista('61 s: cada quadro renderizado uma vez, em ordem', RENDERIZADOS == list(range(1, NF + 1)))
regista('61 s: 5 segmentos de video sem audio + 1 encode do audio 64x64', [e[:3] for e in ENCODES if e[0] == 'video'] == [('video', 1 + 450 * k, min(450, NF - 450 * k)) for k in range(5)]
        and not any(e[3] for e in ENCODES if e[0] == 'video') and [e for e in ENCODES if e[0] == 'audio'] == [('audio', NF, 64, 64)], str(ENCODES))
regista('61 s: nunca mais de 450 PNGs em disco', PICO_PNG[0] == 450, str(PICO_PNG[0]))
v, fv = amostras(mp4, 'vide')
regista('juncao: video com todas as amostras na ordem, bytes identicos', v == [amostra_video(q) for q in range(1, NF + 1)], '%d' % len(v))
a, fa = amostras(mp4, 'soun')
regista('juncao: audio unico, completo, com o atraso inicial do AAC mantido', a == [amostra_audio(i) for i in range(len(a))] and len(a) > 2800 and fa['media_t'] == 1024, '%d' % len(a))
regista('juncao: quadros-chave deslocados por segmento', fv['chaves'][:3] == [0, 48, 96] and 450 in fv['chaves'] and 1800 in fv['chaves'])
info = mp4_util.inspeciona(mp4)
regista('juncao: faststart, avc1/yuv420p + mp4a, 61 s', info['faststart'] and info['faixas'][0]['codec'] == 'avc1' and info['faixas'][0]['pix_fmt'] == 'yuv420p'
        and info['faixas'][1]['codec'] == 'mp4a' and abs(info['faixas'][0]['duracao_s'] - 61.0) < 0.01, str(info))
regista('61 s: folha com quadros que existiam', not FALTAM_FOLHA and res['outputs']['sheet'].endswith('folha_quadros.png'), str(FALTAM_FOLHA))
regista('61 s: intermediarios apagados', not os.path.isdir(TMP + '/a/segmentos') and not os.path.isdir(TMP + '/a/frames') and res['outputs']['frames_dir'] is None)
prog = [l for l in linhas if l.startswith('ZPROGRESS') and '"rendering"' in l]
regista('61 s: progresso ate o total', len(prog) >= NF and ('%d' % NF) in prog[-1], prog[-1:])
tm = le(TMP + '/a/timings.json')
regista('61 s: timings.json lista os segmentos', tm['detalhe']['segmentos']['n'] == 5)

# ---------------------------------------------------------------- falha no quadro 1000 e retomada
cod, linhas = roda('b', env=dict(ZENTRAW_FALHA_SIMULADA='quadro:1000'))
seg = TMP + '/b/segmentos'
res = le(TMP + '/b/result.json')
regista('falha no quadro 1000: saida 4 / E_RENDER', cod == 4 and res['error']['code'] == 'E_RENDER', '%s %s' % (cod, res.get('error')))
regista('falha: 2 segmentos prontos e 99 quadros guardados', os.path.isfile(seg + '/seg_001.mp4') and not os.path.isfile(seg + '/seg_002.mp4')
        and len([f for f in os.listdir(seg + '/quadros') if f.endswith('.png')]) == 99)
cod, linhas = roda('b')
res = le(TMP + '/b/result.json')
regista('retomada: termina ok', cod == 0 and res['status'] == 'ok', '%s %s' % (cod, linhas[-4:]))
regista('retomada: so renderiza o que faltava (1000..%d)' % NF, RENDERIZADOS == list(range(1000, NF + 1)), '%s..%s (%d)' % (RENDERIZADOS[:1], RENDERIZADOS[-1:], len(RENDERIZADOS)))
v, _ = amostras(TMP + '/b/longo.mp4', 'vide')
regista('retomada: video completo e em ordem', v == [amostra_video(q) for q in range(1, NF + 1)])

# ---------------------------------------------------------------- pedido mudou: descarta
roda('c', env=dict(ZENTRAW_FALHA_SIMULADA='quadro:500'))
cod, linhas = roda('c', amostras=8)
regista('pedido mudou: segmentos antigos descartados, renderiza tudo', cod == 0 and len(RENDERIZADOS) == NF and any('descartados' in l for l in linhas))

# ---------------------------------------------------------------- disco
real = shutil.disk_usage
shutil.disk_usage = lambda p: NS(free=100 * 2 ** 20)
cod, linhas = roda('d')
shutil.disk_usage = real
res = le(TMP + '/d/result.json')
regista('disco insuficiente: falha antes de renderizar, com a conta', cod == 4 and not RENDERIZADOS and 'disco insuficiente' in res['error']['message'], '%s %s' % (cod, res.get('error')))
regista('estimativa de disco 1080p 5 min cabe em 4,7 GB', LG.disco_necessario(450, 9000, 9000, 30, 1920, 1080) < 4.7e9, str(LG.disco_necessario(450, 9000, 9000, 30, 1920, 1080)))

# ---------------------------------------------------------------- forcado (teste curto depois do segundo 60) e caminho antigo
cod, linhas = roda('e', env=dict(ZENTRAW_SEGMENTO_S='2'), dur=4.0, janela=dict(t0_s=65.0, dur_s=4.0))
regista('forcado: trecho de 4 s apos o segundo 60 em 2 segmentos', cod == 0 and [e[:3] for e in ENCODES if e[0] == 'video'] == [('video', 1, 60), ('video', 61, 60)], '%s %s' % (cod, ENCODES))
cod, linhas = roda('f', env=dict(ZENTRAW_KEEP_FRAMES='1'), janela=dict(t0_s=65.0, dur_s=1.0))
regista('ate 60 s: caminho antigo (um encode com audio, sem segmentos)', cod == 0 and len(ENCODES) == 1 and ENCODES[0] == ('video', 1, 30, True) and not os.path.isdir(TMP + '/f/segmentos'), '%s %s' % (cod, ENCODES))
cod, linhas = roda('g', env=dict(ZENTRAW_SEGMENTO_S='1', ZENTRAW_KEEP_FRAMES='1'), janela=dict(t0_s=65.0, dur_s=2.0), saida=dict(pasta=TMP + '/g', mux_audio=False))
res = le(TMP + '/g/result.json')
regista('sem audio + manter quadros', cod == 0 and MC.le_faixa(TMP + '/g/longo.mp4', 'soun') is None and not [e for e in ENCODES if e[0] == 'audio']
        and res['outputs']['frames_dir'] and len(os.listdir(res['outputs']['frames_dir'])) == 60, '%s %s' % (cod, res.get('outputs')))

# ---------------------------------------------------------------- juncao recusa segmentos de encoder diferente / com video real do motor
grava_mp4(TMP + '/s1.mp4', video=[amostra_video(1)])
b = open(TMP + '/s1.mp4', 'rb').read().replace(AVCC, AVCC[:-1] + b'\x01')
open(TMP + '/s2.mp4', 'wb').write(b)
try:
    MC.junta([TMP + '/s1.mp4', TMP + '/s2.mp4'], None, TMP + '/x.mp4'); recusou = False
except MC.ErroConcat:
    recusou = True
regista('juncao recusa parametros de video diferentes', recusou and not os.path.exists(TMP + '/x.mp4'))
REAL = J.ROOT + '/lab/jobs_teste/lyric/out/lyric_teste.mp4'
if os.path.isfile(REAL):
    info = MC.junta([REAL, REAL, REAL], REAL, TMP + '/real.mp4')
    r1, _ = amostras(REAL, 'vide'); r3, _ = amostras(TMP + '/real.mp4', 'vide'); s1, _ = amostras(REAL, 'soun'); s3, _ = amostras(TMP + '/real.mp4', 'soun')
    i = mp4_util.inspeciona(TMP + '/real.mp4')
    regista('video real do motor x3: amostras identicas, 27,9 s', r3 == r1 * 3 and s3 == s1 and i['faststart'] and abs(i['faixas'][0]['duracao_s'] - 27.9) < 0.01, str(i))
else:
    print('(sem video real em lab/: caso pulado)')

shutil.rmtree(TMP, ignore_errors=True)
print('RESUMO: %d ok, %d falhas %s' % (len(OK), len(FALHAS), FALHAS), flush=True)
SAIR_DE_VERDADE(0 if not FALHAS else 1)
