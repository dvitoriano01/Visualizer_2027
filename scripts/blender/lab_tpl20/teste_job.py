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
valido('janela auto_drop com dur_s', base(janela=dict(auto_drop=True, dur_s=8)))
valido('janela auto_drop dur_s 60', base(janela=dict(auto_drop=True, dur_s=60)))
invalido('janela auto_drop false', base(janela=dict(auto_drop=False, dur_s=8)), 'auto_drop')
invalido('janela auto_drop sem dur_s', base(janela=dict(auto_drop=True)), 'dur_s')
invalido('janela auto_drop dur_s 0', base(janela=dict(auto_drop=True, dur_s=0)))
invalido('janela auto_drop dur_s 61', base(janela=dict(auto_drop=True, dur_s=61)))
invalido('janela auto_drop dur_s texto', base(janela=dict(auto_drop=True, dur_s='8')))
invalido('janela auto_drop com t0_s', base(janela=dict(auto_drop=True, t0_s=1, dur_s=5)))
valido('analise null (= analisar)', base(analise=None))
valido('analise path null', base(analise=dict(path=None)))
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
    return p.stdout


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
# ------------------------------------------------------------ escolha do drop (maior salto de energia) e duracao da janela auto_drop
def analise_sint(drops, energia_fn, total=100.0, nome='sint'):
    n = int(total * 100)
    j = dict(schema=J.SCHEMA_ANALISE, source=dict(duration_s=total), curves=dict(fps=100, energy=[energia_fn(i / 100.0) for i in range(n)]),
             music=dict(sections=[dict(t0=t, t1=t + 5, label='drop') for t in drops] + [dict(t0=0, t1=1, label='main')]))
    p = TMP + '/%s.full.v02.json' % nome
    json.dump(j, open(p, 'w')); return j, p


# energia 0,2 ate 20 s; 0,4 de 20 a 50; 0,9 a partir de 50  -> salto em 20 s = x2, em 50 s = x2,25, em 80 s = x1
f3 = lambda t: 0.2 if t < 20 else (0.4 if t < 50 else 0.9)
j3, p3 = analise_sint([20.0, 50.0, 80.0], f3, nome='tres')
d, info = RJ.escolher_drop(j3)
regista('escolher_drop: 3 candidatos -> maior salto (50 s)', d == 50.0 and '3 drops' in info, info)
j3b, _ = analise_sint([50.0, 20.0], f3, nome='dois_ordem')                     # ordem das secoes nao importa
regista('escolher_drop: ordem invertida -> 50 s', RJ.escolher_drop(j3b)[0] == 50.0)
j1, p1 = analise_sint([20.0], f3, nome='um')
d, info = RJ.escolher_drop(j1)
regista('escolher_drop: um so -> o proprio (comportamento anterior)', d == 20.0, info)
j0, p0 = analise_sint([], f3, nome='zero')
regista('escolher_drop: nenhum -> None', RJ.escolher_drop(j0)[0] is None)
jplano, _ = analise_sint([10.0, 60.0], lambda t: 0.5, nome='plano')
regista('escolher_drop: empate -> o primeiro', RJ.escolher_drop(jplano)[0] == 10.0)
jsc = copy.deepcopy(j3); del jsc['curves']['energy']
regista('escolher_drop: sem curva de energia -> o primeiro', RJ.escolher_drop(jsc)[0] == 20.0)
regista('salto_energia: drop em 0 s usa o piso (sem divisao por zero)', (RJ.salto_energia(j3, 0.0) or 0) > 0)
regista('salto_energia: valor x2,25 em 50 s', abs(RJ.salto_energia(j3, 50.0) - 2.25) < 0.01, str(RJ.salto_energia(j3, 50.0)))
# janela: dur_s do contrato > env > padrao
def jan(janela, env=None):
    sp = base(janela=janela); old = os.environ.get('ZENTRAW_AUTO_DROP_DUR_S')
    if env: os.environ['ZENTRAW_AUTO_DROP_DUR_S'] = env
    else: os.environ.pop('ZENTRAW_AUTO_DROP_DUR_S', None)
    try: return RJ.escolher_janela(sp, p3, 30)
    finally:
        if old is None: os.environ.pop('ZENTRAW_AUTO_DROP_DUR_S', None)
        else: os.environ['ZENTRAW_AUTO_DROP_DUR_S'] = old
t0, dur, tot = jan(dict(auto_drop=True, dur_s=8))
regista('janela {auto_drop,dur_s=8}: 8 s centrados no drop de 50 s (46-54)', abs(dur - 8) < 1e-6 and abs(t0 - 46.0) < 0.04, '%s %s' % (t0, dur))
t0, dur, tot = jan(dict(auto_drop=True, dur_s=8), env='4')
regista('janela {auto_drop,dur_s}: dur_s ganha da env', abs(dur - 8) < 1e-6)
t0, dur, tot = jan('auto_drop', env='4')
regista('janela "auto_drop": env vira o padrao (4 s)', abs(dur - 4) < 1e-6 and abs(t0 - 48.0) < 0.04, '%s %s' % (t0, dur))
t0, dur, tot = jan('auto_drop')
regista('janela "auto_drop": padrao do motor (%.0f s)' % J.AUTO_DROP_DUR_S, abs(dur - J.AUTO_DROP_DUR_S) < 1e-6)
t0, dur, tot = jan(dict(auto_drop=True, dur_s=60))
regista('janela {auto_drop,dur_s=60} em audio de 100 s cabe (t0 ajustado)', abs(dur - 60) < 1e-6 and 0 <= t0 <= 40.0 + 0.04, '%s %s' % (t0, dur))
t0, dur, tot = jan(dict(t0_s=3, dur_s=5))
regista('janela fixa {t0_s,dur_s} inalterada', abs(t0 - 3) < 0.04 and abs(dur - 5) < 1e-6)

# ------------------------------------------------------------ analise null + cache + modo rapido (subprocessos; stills do ico_tunel a 10%, audio curto)
CACHE = TMP + '/cache_analise'
envc = dict(ZENTRAW_ANALISE_RAPIDA='1', ZENTRAW_CACHE_ANALISE=CACHE)
sp_ico = lambda n, **kw: base(kind='preview_stills', template=dict(id='ico_tunel'), resolucao_pct=10, amostras=4, estados=['1_calma', '6_drop'],
                              analise=None, saida=dict(pasta=pasta(n)), **kw)
o1 = roda('analise_null_rapida_cache_miss', sp_ico('k1', janela=dict(auto_drop=True, dur_s=2)), 0, None, env=envc)
regista('analise null: motor analisou em modo rapido e gravou no cache', 'modo rapido' in o1 and 'analise gerada' in o1 and len(os.listdir(CACHE)) == 1 and os.listdir(CACHE)[0].endswith('_rapida.full.v02.json'), o1[-300:])
regista('janela {auto_drop,dur_s=2} no job real: 2 s (48 quadros a 24 fps)', 'dur=2.00s (48 quadros' in o1, o1[-400:])
o2 = roda('analise_null_cache_hit', sp_ico('k2', janela=dict(auto_drop=True, dur_s=2)), 0, None, env=envc)
regista('cache de analise: 2o job reaproveita (sem reanalisar)', 'reaproveitada do cache' in o2 and 'analisando o audio' not in o2, o2[-300:])
envf = dict(ZENTRAW_ANALISE_RAPIDA='0', ZENTRAW_CACHE_ANALISE=CACHE)
o3 = roda('analise_completa_cache_separado', sp_ico('k3', janela=dict(auto_drop=True, dur_s=2)), 0, None, env=envf)
regista('cache separa modo rapido e completo (completa nao reaproveita a rapida)', 'reaproveitada do cache' not in o3 and len(os.listdir(CACHE)) == 2, o3[-300:])
a1 = json.load(open(pasta('k1') + '/analise.full.v02.json')); a3 = json.load(open(pasta('k3') + '/analise.full.v02.json'))
regista('rapida e completa: mesmos kicks e secoes na faixa de teste', len(a1['events']['kick']) == len(a3['events']['kick']) and [s['label'] for s in a1['music']['sections']] == [s['label'] for s in a3['music']['sections']])
o4 = roda('analise_null_sem_cache', sp_ico('k4'), 0, None, env=dict(ZENTRAW_ANALISE_RAPIDA='1', ZENTRAW_CACHE_ANALISE=''))
regista('sem cache e janela omitida (stills): analisa e usa auto_drop', 'analise gerada' in o4 and 'auto_drop' in o4, o4[-300:])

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
