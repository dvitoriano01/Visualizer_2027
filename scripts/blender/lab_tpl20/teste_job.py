# Testes do motor (rodar_job.py) SEM GPU: validacao do spec (unitario) + codigos de saida 1/2/3/4/5 (subprocessos Blender) + result.json (contrato 3.).
#   blender -b --factory-startup --python scripts/blender/lab_tpl20/teste_job.py
# Os casos 4 e 1 usam injecao de falha (ZENTRAW_FALHA_SIMULADA) que dispara ANTES de qualquer render; nenhum render e feito.
import bpy, sys, os, json, copy, subprocess, importlib.util, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
sp_ = importlib.util.spec_from_file_location('rodar_job', os.path.join(AQUI, 'rodar_job.py'))
RJ = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(RJ)       # __name__ != '__main__': nao executa main()

TMP = J.ROOT + '/lab/jobs_teste/unit'
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP, exist_ok=True)
AUDIO = J.ROOT + '/lab/jobs_teste/audio/too_sweet.mp3'
ANALISE = J.ROOT + '/lab/export/TOO_SWEET__SAMPLE.full.v02.json'
OK, FALHAS = [], []


def base(**kw):
    s = dict(schema=J.SCHEMA_SPEC, job_id='t1', kind='preview_clip', template=dict(id='lua_agua'), formato='9x16', fps=24, motor='EEVEE',
             midia=dict(audio=AUDIO), saida=dict(pasta=TMP + '/out'))
    s.update(kw)
    return s


def regista(nome, cond, extra=''):
    (OK if cond else FALHAS).append(nome)
    print(('PASS ' if cond else 'FAIL ') + nome + (' | ' + extra if extra and not cond else ''), flush=True)


def invalido(nome, sp, trecho=None):
    try:
        RJ.validar(sp)
        regista(nome, False, 'aceitou spec invalido')
    except RJ.JobErro as e:
        regista(nome, e.codigo == 'E_SPEC' and e.saida == 2 and (trecho is None or trecho in e.msg), '%s %s %s' % (e.codigo, e.saida, e.msg))


def valido(nome, sp):
    try:
        out = RJ.validar(sp)
        regista(nome, True)
        return out
    except RJ.JobErro as e:
        regista(nome, False, e.msg)


# ------------------------------------------------------------ unitarios do validar()
v = valido('minimo valido', base())
regista('defaults aplicados', v and v['resolucao_pct'] == 50 and v['amostras'] == 24 and v['saida']['mux_audio'] is True and v['saida']['marca_dagua'] is False)
valido('completo valido', base(resolucao_pct=100, amostras=256, estados=['1_calma', '6_drop'], janela=dict(t0_s=0, dur_s=60),
                               template=dict(id='ico_tunel', paleta=None, semente=999999, flags=dict(a=True, b=1.5, c='x')),
                               midia=dict(audio=AUDIO, capa=None, foto=None), analise=dict(schema=J.SCHEMA_ANALISE, path=None)))
valido('janela auto_drop', base(janela='auto_drop'))
valido('fps 30 CYCLES final', base(fps=30, motor='CYCLES', kind='final'))
for k in ('schema', 'job_id', 'kind', 'template', 'formato', 'fps', 'motor', 'midia', 'saida'):
    s = base(); del s[k]; invalido('falta %s' % k, s, 'obrigatorio')
s = base(); s['extra'] = 1; invalido('campo extra no topo', s, 'desconhecido')
invalido('schema errado', base(schema='3dv.render_spec.v0.2'))
invalido('job_id com espaco', base(job_id='a b'))
invalido('job_id vazio', base(job_id=''))
invalido('job_id 65 chars', base(job_id='a' * 65))
invalido('kind invalido', base(kind='render'))
invalido('formato 4x3', base(formato='4x3'))
invalido('fps 60', base(fps=60))
invalido('fps bool', base(fps=True))
invalido('motor invalido', base(motor='OCTANE'))
invalido('resolucao_pct 5', base(resolucao_pct=5))
invalido('resolucao_pct 101', base(resolucao_pct=101))
invalido('resolucao_pct float', base(resolucao_pct=50.5))
invalido('amostras 3', base(amostras=3))
invalido('amostras 257', base(amostras=257))
invalido('template sem id', base(template={}))
invalido('template id maiusculo', base(template=dict(id='Lua_Agua')))
invalido('template campo extra', base(template=dict(id='lua_agua', x=1)))
invalido('semente negativa', base(template=dict(id='lua_agua', semente=-1)))
invalido('semente 1000000', base(template=dict(id='lua_agua', semente=1000000)))
invalido('flags com lista', base(template=dict(id='lua_agua', flags=dict(a=[1]))))
invalido('estados duplicados', base(estados=['1_calma', '1_calma']))
invalido('estado inexistente', base(estados=['7_x']))
invalido('janela string errada', base(janela='drop'))
invalido('janela sem dur', base(janela=dict(t0_s=1)))
invalido('janela dur 61', base(janela=dict(t0_s=0, dur_s=61)))
invalido('janela dur 0', base(janela=dict(t0_s=0, dur_s=0)))
invalido('janela t0 negativo', base(janela=dict(t0_s=-1, dur_s=5)))
invalido('janela NaN', base(janela=dict(t0_s=float('nan'), dur_s=5)))
invalido('janela campo extra', base(janela=dict(t0_s=0, dur_s=5, x=1)))
invalido('audio relativo', base(midia=dict(audio='musica.mp3')), 'ABSOLUTO')
invalido('midia sem audio', base(midia=dict(capa=None)))
invalido('midia extra', base(midia=dict(audio=AUDIO, x=1)))
invalido('analise schema errado', base(analise=dict(schema='3dv.audio_analysis.v0.1')))
invalido('analise path numero', base(analise=dict(path=3)))
invalido('saida pasta relativa', base(saida=dict(pasta='out')), 'ABSOLUTO')
invalido('saida mux_audio texto', base(saida=dict(pasta=TMP + '/o', mux_audio='sim')))
invalido('spec nao e objeto', [1, 2])

# ------------------------------------------------------------ result.json conforme contrato 3
def checa_result(caminho):
    erros = []
    try:
        r = json.load(open(caminho, encoding='utf-8'))
    except Exception as e:
        return ['ilegivel: %s' % e]
    def tem(d, ks, onde):
        for k in ks:
            if k not in d:
                erros.append('falta %s.%s' % (onde, k))
    tem(r, ('schema', 'job_id', 'status', 'error', 'outputs', 'timings_s', 'frames', 'engine'), 'result')
    if r.get('schema') != J.SCHEMA_RESULT: erros.append('schema')
    if r.get('status') not in ('ok', 'error'): erros.append('status')
    if (r.get('status') == 'ok') != (r.get('error') is None): erros.append('status x error incoerente')
    if r.get('error') is not None: tem(r['error'], ('code', 'message'), 'error')
    tem(r.get('outputs', {}), ('video', 'frames_dir', 'sheet', 'thumbs', 'analysis'), 'outputs')
    if not isinstance(r.get('outputs', {}).get('thumbs'), list): erros.append('thumbs nao e lista')
    tem(r.get('timings_s', {}), ('analysis', 'build', 'render', 'encode', 'per_frame_avg'), 'timings_s')
    tem(r.get('frames', {}), ('count', 'width', 'height', 'fps'), 'frames')
    tem(r.get('engine', {}), ('blender', 'template', 'motor', 'git'), 'engine')
    return erros


# ------------------------------------------------------------ subprocessos (codigos de saida)
BIN = bpy.app.binary_path


def roda(nome, spec_obj, esperado_exit, esperado_cod, env=None, bruto=None):
    d = '%s/%s' % (TMP, nome); os.makedirs(d, exist_ok=True)
    sp = d + '/spec.json'
    open(sp, 'w', encoding='utf-8').write(bruto if bruto is not None else json.dumps(spec_obj))
    e = dict(os.environ); e.update(env or {})
    p = subprocess.run([BIN, '-b', '--factory-startup', '--python', AQUI + '/rodar_job.py', '--', 'spec=' + sp], capture_output=True, text=True, env=e, timeout=300)
    linhas = [l for l in p.stdout.splitlines() if l.startswith(('ZPROGRESS', 'ZLOG', 'ZRESULT', 'ZERROR'))]
    ult = linhas[-1] if linhas else ''
    cod = json.loads(ult.split(' ', 1)[1]).get('code') if ult.startswith('ZERROR') else None
    ok_exit = p.returncode == esperado_exit
    ok_cod = (cod == esperado_cod) if esperado_cod else ult.startswith('ZRESULT')
    pasta = (spec_obj or {}).get('saida', {}).get('pasta') if isinstance(spec_obj, dict) else None
    er = checa_result(pasta + '/result.json') if (pasta and esperado_cod) else []
    regista('saida %s (%s) exit=%d ultima=%s' % (nome, esperado_cod, p.returncode, ult[:60]), ok_exit and ok_cod and not er, 'exit=%s cod=%s erros_result=%s' % (p.returncode, cod, er))


def pasta(n):
    return TMP + '/out_' + n

b = base(saida=dict(pasta=pasta('a')), formato='4x3'); roda('e2_formato', b, 2, 'E_SPEC')
roda('e2_json_quebrado', None, 2, 'E_SPEC', bruto='{nao e json')
roda('e2_spec_nao_objeto', None, 2, 'E_SPEC', bruto='[]')
roda('e2_template_inexistente', base(template=dict(id='nao_existe'), saida=dict(pasta=pasta('b')), kind='preview_stills'), 2, 'E_TEMPLATE')
roda('e2_paleta_inexistente', base(template=dict(id='lua_agua', paleta='roxo'), saida=dict(pasta=pasta('c')), kind='preview_stills', resolucao_pct=10, amostras=4), 2, 'E_TEMPLATE')
roda('e3_audio_inexistente', base(midia=dict(audio=TMP + '/nao_existe.mp3'), saida=dict(pasta=pasta('d'))), 3, 'E_AUDIO')
open(TMP + '/lixo.mp3', 'wb').write(b'isto nao e audio' * 100)
roda('e3_audio_corrompido', base(midia=dict(audio=TMP + '/lixo.mp3'), saida=dict(pasta=pasta('e'))), 3, 'E_AUDIO')
open(TMP + '/analise_ruim.full.v02.json', 'w').write('{"schema": "outro"}')
roda('e3_analise_schema_errado', base(analise=dict(path=TMP + '/analise_ruim.full.v02.json'), saida=dict(pasta=pasta('f'))), 3, 'E_ANALISE')
roda('e2_janela_alem_do_audio', base(janela=dict(t0_s=500, dur_s=5), analise=dict(path=ANALISE), saida=dict(pasta=pasta('g'))), 2, 'E_JANELA')
roda('e4_render_simulado', base(kind='preview_stills', resolucao_pct=10, amostras=4, estados=['1_calma'], saida=dict(pasta=pasta('h'))), 4, 'E_RENDER', env=dict(ZENTRAW_FALHA_SIMULADA='render'))
roda('e5_timeout', base(kind='preview_stills', saida=dict(pasta=pasta('i'))), 5, 'E_TIMEOUT', env=dict(ZENTRAW_TIMEOUT_S='0.0001'))
roda('e1_inesperado', base(saida=dict(pasta=pasta('j'))), 1, 'E_UNEXPECTED', env=dict(ZENTRAW_FALHA_SIMULADA='inesperado'))
# result.json dos jobs reais ja gerados (sucesso) tambem seguem o contrato
for n in ('vitrine_ico_9x16', 'vitrine_ico_16x9', 'vitrine_16x9', 'ico_stills916'):
    p = J.ROOT + '/lab/jobs_teste/%s/out/result.json' % n
    if os.path.isfile(p):
        er = checa_result(p); regista('result.json de sucesso conforme contrato: %s' % n, not er, str(er))

# ------------------------------------------------------------ encode CPU: quadros PNG + audio -> MP4 web (H.264 yuv420p + AAC, faststart)
import mp4_util
fr = J.ROOT + '/lab/jobs_teste/j_clip/out/frames'
if os.path.isfile(fr + '/f_00001.png'):
    n = len([f for f in os.listdir(fr) if f.startswith('f_')])
    saida = TMP + '/enc_teste.mp4'
    RJ.encode(fr, n, 24, 270, 480, AUDIO, 11.0, saida, True, False)
    mp4_util.faststart(saida)
    info = mp4_util.inspeciona(saida)
    vf = next(f for f in info['faixas'] if f['tipo'] == 'vide'); af = next(f for f in info['faixas'] if f['tipo'] == 'soun')
    regista('mp4 web: avc1/yuv420p, aac estereo 48k, faststart', vf['codec'] == 'avc1' and vf['pix_fmt'] == 'yuv420p' and af['codec'] == 'mp4a' and af['canais'] == 2 and af['taxa'] == 48000 and info['faststart'], json.dumps(info))
    regista('mp4 duracoes: video=%.2fs audio=%.2fs (%d quadros a 24 fps)' % (vf['duracao_s'], af['duracao_s'], n), abs(vf['duracao_s'] - n / 24.0) < 0.05 and abs(af['duracao_s'] - n / 24.0) < 0.1)
else:
    print('SKIP encode CPU: quadros de teste ausentes')

print('RESUMO: %d ok, %d falhas %s' % (len(OK), len(FALHAS), FALHAS), flush=True)
os._exit(0 if not FALHAS else 1)
