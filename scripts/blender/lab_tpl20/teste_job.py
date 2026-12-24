# Testes do motor (rodar_job.py) SEM GPU: validacao do spec (unitario) + codigos de saida 1/2/3/4/5 (subprocessos Blender) + result.json (contrato 3.).
#   blender -b --factory-startup --python scripts/blender/lab_tpl20/teste_job.py
# Os casos 4 e 1 usam injecao de falha (ZENTRAW_FALHA_SIMULADA) que dispara ANTES de qualquer render; nenhum render e feito.
import bpy, sys, os, json, copy, subprocess, importlib.util, shutil, glob, re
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
invalido('schema errado', base(schema='3dv.render_spec.v0.9'))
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
for k_ in ('preview_clip', 'final'):
    for f_ in ('9x16', '16x9'):
        invalido('resolucao_pct 33 em %s %s (tamanho impar)' % (k_, f_), base(kind=k_, formato=f_, resolucao_pct=33))
valido('resolucao_pct 33 so em quadros', base(kind='preview_stills', resolucao_pct=33))
invalido('amostras 3', base(amostras=3))
invalido('amostras 257', base(amostras=257))
valido('CYCLES com 32 amostras', base(motor='CYCLES', amostras=32))
invalido('CYCLES com 33 amostras', base(motor='CYCLES', amostras=33), 'teto')
regista('nenhuma familia de capa mexe nas amostras', not [p for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fam_capa_*.py')) if re.search(r'\.samples\b', open(p, encoding='utf-8').read())])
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
t0, dur, tot = jan(dict(auto_drop=True, dur_s=30))
regista('auto_drop, 30 s: comeca 5,5 s antes do drop, e nao com ele no meio (dono, 24/12)', abs(t0 - 44.5) < 0.04 and abs(dur - 30) < 1e-6, '%s %s' % (t0, dur))
jc = copy.deepcopy(j3); jc['events'] = dict(downbeat=[dict(t=x / 10) for x in range(0, 1000, 18)])
regista('comeco: sem voz nem frase, no compasso', abs(RJ.comeco_relevante(jc, 50.0)[0] - 45.0) < 1e-6, str(RJ.comeco_relevante(jc, 50.0)))
jc['events']['phrase_4'] = [dict(t=43.0), dict(t=44.0), dict(t=50.0)]
regista('comeco: frase ganha do compasso; fora de 4,5 a 6,5 s nao conta', RJ.comeco_relevante(jc, 50.0)[0] == 44.0, str(RJ.comeco_relevante(jc, 50.0)))
jc['curves']['vocal_active'] = [1.0 if i < 4300 or i >= 4480 else 0.0 for i in range(10000)]
regista('comeco: a voz que volta ganha da frase, com um sopro antes', abs(RJ.comeco_relevante(jc, 50.0)[0] - (44.8 - J.RESPIRO_S)) < 0.011, str(RJ.comeco_relevante(jc, 50.0)))
ts = json.load(open(ANALISE, encoding='utf8')); regista('comeco: Too Sweet aos 8 s, como o dono ouviu', abs(RJ.comeco_relevante(ts, RJ.escolher_drop(ts)[0])[0] - 7.9) < 0.15, str(RJ.comeco_relevante(ts, RJ.escolher_drop(ts)[0])))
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

# ------------------------------------------------------------ render_spec v0.2: texto e grade (2026-12-12)
import numpy as np
import texto_fx_lib as TFL, grade_ocio as GO
SW_AUDIO = J.ROOT + '/lab/jobs_teste/audio/sweet.wav'
SW_AN = J.ROOT + '/lab/export/SWEET_DISPOSITION__AUDIO_TEST__EDIT.full.v02.json'
RECEITA = dict(v=1, text=dict(value='TESTE'), warp=dict(type='arc', bend=0.2), fx=dict(chromatic=dict(on=True, amount=0.4), glitch=dict(on=True, amount=0.4)), seed=7)
TXT = dict(receita=RECEITA, fonte=dict(arquivo='C:/Windows/Fonts/impact.ttf'), layout=dict(centro_x=0, centro_y=-0.3, largura_rel=0.68))


def b2(**kw):
    s = base(schema=J.SCHEMA_SPEC_V02); s.update(kw); return s


def txt(**kw):
    t = copy.deepcopy(TXT)
    for k, v in kw.items():
        t[k] = v
    return t


valido('v0.2 sem texto nem grade', b2())
valido('v0.2 com texto e grade completos', b2(texto=txt(trechos=[dict(de_s=0, warp='arc'), dict(de_s=1, warp='shellUpper')], reacao=dict(warp=dict(sinal='kick', ganho=0.28), glitch=dict(sinal='caixa', limiar=0.3))),
                                              grade=dict(lut=dict(arquivo=TMP + '/x.cube', forca=0.5))))
valido('v0.2 texto null e grade null', b2(texto=None, grade=None))
invalido('v0.1 nao aceita texto', base(texto=txt()), 'texto')
invalido('v0.1 nao aceita grade', base(grade=None), 'grade')
invalido('texto: receita com campo desconhecido', b2(texto=txt(receita=dict(RECEITA, bobagem=1))), 'bobagem')
invalido('texto: efeito nao suportado (duotone: redundante com a grade)', b2(texto=txt(receita=dict(RECEITA, fx=dict(duotone=dict(on=True))))), 'duotone')
valido('texto: glow, sombra, liquido e scanlines aceitos', b2(texto=txt(receita=dict(RECEITA, glow=dict(on=True, size=40), shadow=dict(on=True), warp=dict(type='arc', liquid=dict(amp=0.5)), fx=dict(scanlines=dict(on=True, amount=0.4))),
                                                                       reacao=dict(glow=dict(sinal='kick', ganho=0.8), liquid=dict(sinal='kick', ganho=2)))))
invalido('texto: liquid.amp fora de 0..1', b2(texto=txt(receita=dict(RECEITA, warp=dict(type='arc', liquid=dict(amp=3))))), 'liquid')
invalido('texto: glow.size fora de 2..200', b2(texto=txt(receita=dict(RECEITA, glow=dict(on=True, size=500)))), 'glow')
invalido('texto: glow.color invalida', b2(texto=txt(receita=dict(RECEITA, glow=dict(on=True, color='ciano')))), 'color')
invalido('texto: shadow.opacity fora de 0..1', b2(texto=txt(receita=dict(RECEITA, shadow=dict(on=True, opacity=2)))), 'opacity')
invalido('texto: scanlines.period fora de 2..20', b2(texto=txt(receita=dict(RECEITA, fx=dict(scanlines=dict(on=True, period=1))))), 'period')
invalido('texto: reacao.glow com ganho fora de -2..2', b2(texto=txt(reacao=dict(glow=dict(sinal='kick', ganho=5)))), 'glow')
valido('texto: raios, pixelate, grao e reacao.glitch com rate e 32 bandas aceitos', b2(texto=txt(receita=dict(RECEITA, bolts=dict(on=True, color='#00f2ff', count=3, intensity=0.6, rate=12), fx=dict(pixelate=dict(on=True, size=0.3), grain=dict(on=True, amount=0.4))), reacao=dict(glitch=dict(sinal='kick', bandas=32, rate=12.5)))))
invalido('texto: bolts.count fora de 1..8', b2(texto=txt(receita=dict(RECEITA, bolts=dict(on=True, count=20)))), 'count')
invalido('texto: bolts.color invalida', b2(texto=txt(receita=dict(RECEITA, bolts=dict(on=True, color='azul')))), 'color')
invalido('texto: pixelate.size fora de 0,05..1', b2(texto=txt(receita=dict(RECEITA, fx=dict(pixelate=dict(on=True, size=2))))), 'size')
invalido('texto: grain.amount fora de 0..1', b2(texto=txt(receita=dict(RECEITA, fx=dict(grain=dict(on=True, amount=3))))), 'grain')
invalido('texto: reacao.glitch.bandas fora de 1..32', b2(texto=txt(reacao=dict(glitch=dict(sinal='kick', bandas=40)))), 'bandas')
invalido('texto: reacao.glitch.rate fora de (0, 60]', b2(texto=txt(reacao=dict(glitch=dict(sinal='kick', rate=0)))), 'rate')
invalido('texto: warp flag sem trechos', b2(texto=txt(receita=dict(RECEITA, warp=dict(type='flag')))), 'flag')
invalido('texto: fonte nao ttf', b2(texto=txt(fonte=dict(arquivo='C:/Windows/Fonts/impact.txt'))), 'fonte')
invalido('texto: fonte relativa', b2(texto=txt(fonte=dict(arquivo='impact.ttf'))), 'fonte')
invalido('texto: layout sem largura_rel', b2(texto=txt(layout=dict(centro_x=0, centro_y=0))), 'largura_rel')
invalido('texto: largura_rel > 1', b2(texto=txt(layout=dict(centro_x=0, centro_y=0, largura_rel=1.2))), 'largura_rel')
invalido('texto: reacao com sinal invalido', b2(texto=txt(reacao=dict(warp=dict(sinal='vocal', ganho=0.1)))), 'sinal')
invalido('texto: ganho de chromatic acima de 0,2', b2(texto=txt(reacao=dict(chromatic=dict(sinal='kick', ganho=0.5)))), 'chromatic')
invalido('texto: 9 trechos', b2(texto=txt(trechos=[dict(de_s=i, warp='arc') for i in range(9)])), 'trechos')
invalido('texto: janela_s com ate <= de', b2(texto=txt(janela_s=dict(de=2, ate=1))), 'janela_s')
invalido('texto: value vazio', b2(texto=txt(receita=dict(RECEITA, text=dict(value='')))), 'value')
invalido('grade: lut e paleta juntos', b2(grade=dict(lut=dict(arquivo=TMP + '/a.cube'), paleta=dict(paradas=[dict(pos=0, cor='#000000'), dict(pos=1, cor='#ffffff')]))), 'exatamente um')
invalido('grade: nem lut nem paleta', b2(grade=dict(escopo='tudo')), 'exatamente um')
invalido('grade: arquivo nao .cube', b2(grade=dict(lut=dict(arquivo=TMP + '/a.png'))), '.cube')
invalido('grade: escopo sem_texto (fora do beta)', b2(grade=dict(lut=dict(arquivo=TMP + '/a.cube'), escopo='sem_texto')), 'escopo')
invalido('grade: forca fora de 0..1', b2(grade=dict(lut=dict(arquivo=TMP + '/a.cube', forca=1.5))), 'forca')
invalido('grade: paleta com 1 parada', b2(grade=dict(paleta=dict(paradas=[dict(pos=0, cor='#000000')]))), 'paradas')
invalido('grade: cor da paleta invalida', b2(grade=dict(paleta=dict(paradas=[dict(pos=0, cor='preto'), dict(pos=1, cor='#ffffff')]))), 'cor')
# normaliza_texto: conversoes do FX Lab -> motor
cfg = TFL.normaliza_texto(txt(trechos=[dict(de_s=1.5, warp='arch')], reacao=dict(warp=dict(sinal='kick', ganho=0.28))), lambda m: (_ for _ in ()).throw(AssertionError(m)), None)
pfx = TFL.params_fx(cfg, 540.0, 540, 0.37, None)
regista('FX Lab: chromatic c = round(amount*30*u) (0,4*30*0,54 = 6) e glitch com 28 faixas inteiras (hash32 bit a bit)', pfx['chroma_px'] == 6 and len(pfx['glitch_dx']) == 28 and all(isinstance(v, int) for v in pfx['glitch_dx']) and cfg['glitch']['rate'] == 10, str(pfx))
import texto_fx_efeitos as FEF
regista('hash32 do motor = recipe.mjs do FX Lab (valores de referencia calculados em Node)', [FEF.hash32(*t) for t in [(3, 3, 7, 1), (27, 11, 7, 2), (5, 29, 7, 1), (0, 0, 0, 0), (12, 123456, 7, 2)]] == [1377744660, 4086405880, 177318441, 0, 4118706929])
regista('hash32 vetorizado (grao) = hash32 escalar, inclusive com x/y negativos', all(int(FEF.hash32_np(a, b, c, d)) == FEF.hash32(a, b, c, d) for a, b, c, d in [(0, 0, 0, 0), (-3, 7, 11, 1414), (1919, -1, 240, 84), (12, 123456, 7, 2)]))
_bp = FEF.bolt_path(7, 4, 0, 256, 256, 400, 90, 0.6, 0.512)
regista('bolt_path = boltPath do FX Lab (15 pontos; 3 conferidos contra o Node)', len(_bp) == 15 and all(abs(_bp[k][0] - x) < 0.01 and abs(_bp[k][1] - y) < 0.01 for k, x, y in [(0, 155.32, 258.82), (1, 177.6, 257.86), (14, 265.66, 242.83)]))
regista('normaliza: trecho que comeca depois de 0 herda o warp da receita antes dele', [(w['de_s'], w['type']) for w in cfg['warps']] == [(0.0, 'arc'), (1.5, 'arch')] and cfg['warps'][0]['audio']['ganho'] == 0.28)
regista('normaliza: ignora text.x/y/size da receita (registra)', 'ignorado' in cfg)
# .cube: validacao
def cube(nome, conteudo):
    p = TMP + '/' + nome + '.cube'; open(p, 'w').write(conteudo); return p
def gerr(f, cod):
    try:
        f(); return False
    except GO.GradeErro as e:
        return e.codigo == cod
ident2 = 'LUT_3D_SIZE 2\n' + ''.join('%d %d %d\n' % (r, g, b) for b in (0, 1) for g in (0, 1) for r in (0, 1))
regista('cube valido 2^3 le', GO.le_cube(cube('ok2', ident2)).shape == (2, 2, 2, 3))
regista('cube 1D rejeitado', gerr(lambda: GO.le_cube(cube('d1', 'LUT_1D_SIZE 4\n0 0 0\n')), 'spec'))
regista('cube com linhas faltando rejeitado', gerr(lambda: GO.le_cube(cube('falta', 'LUT_3D_SIZE 2\n0 0 0\n1 1 1\n')), 'spec'))
regista('cube com DOMAIN fora de 0..1 rejeitado', gerr(lambda: GO.le_cube(cube('dom', 'LUT_3D_SIZE 2\nDOMAIN_MAX 2 2 2\n' + ident2.split('\n', 1)[1])), 'spec'))
regista('cube com lixo rejeitado', gerr(lambda: GO.le_cube(cube('lixo', 'LUT_3D_SIZE 2\nabc def ghi\n')), 'spec'))
regista('cube tamanho > 65 rejeitado', gerr(lambda: GO.le_cube(cube('gigante', 'LUT_3D_SIZE 99\n')), 'spec'))
regista('cube inexistente = midia (3)', gerr(lambda: GO.le_cube(TMP + '/nao_existe.cube'), 'midia'))
pl = GO.paleta_para_cube([dict(pos=0, cor='#000000'), dict(pos=1, cor='#ffffff')]); idn = GO.mistura_identidade(pl, 0.0)
regista('paleta preto-branco = cinza na diagonal; forca 0 = identidade (canto vermelho puro fica vermelho)', abs(pl[32, 32, 32, 0] - 1) < 1e-9 and abs(pl[0, 0, 0, 0]) < 1e-9 and np.allclose(idn[0, 0, 32], [1, 0, 0]))
# folga: bitmap sintetico (nao toca no Blender)
cs = 1.0; Nn = 64
cent = np.zeros((Nn, Nn)); cent[28:36, 8:56] = 1
borda = np.zeros((Nn, Nn)); borda[28:36, 0:64] = 1
w0 = [dict(type='arc', bend=0.2, h=0, v=0, orientation='horizontal', profile='pro', audio=None, de_s=0.0)]
regista('folga: texto centrado cabe', TFL.TextoVideo._folga(cent, w0, dict(), {}, Nn, (0, 0), cs, 1.78)[2] and TFL.TextoVideo._folga(cent, w0, dict(), {}, Nn, (0, 0), cs, 1.78)[3])
r_ = TFL.TextoVideo._folga(borda, w0, dict(), {}, Nn, (0, 0), cs, 1.78)
regista('folga: texto encostando na borda do canvas nao cabe', not r_[2])
r_ = TFL.TextoVideo._folga(cent, w0, dict(), dict(margem=0.07), Nn, (0.5, 0), cs, 1.78)
regista('folga: deslocado para a direita + glitch nao cabe no quadro', r_[2] and not r_[3])
# subprocessos v0.2
ICO = dict(template=dict(id='ico_tunel'), midia=dict(audio=SW_AUDIO), analise=dict(path=SW_AN), kind='preview_stills', estados=['1_calma'], resolucao_pct=10, amostras=4, janela=dict(t0_s=42.733, dur_s=1), fps=30)
def sp2(n, **kw):
    s = base(schema=J.SCHEMA_SPEC_V02, job_id='v02_' + n, saida=dict(pasta=pasta('v02_' + n))); s.update(ICO); s.update(kw); return s
roda('v02_texto_invalido', sp2('ti', texto=txt(receita=dict(RECEITA, fx=dict(duotone=dict(on=True))))), 2, 'E_SPEC')
roda('v02_fonte_inexistente', sp2('fi', texto=txt(fonte=dict(arquivo='C:/Windows/Fonts/nao_existe_xyz.ttf'))), 3, 'E_MIDIA')
roda('v02_receita_inexistente', sp2('ri', texto=txt(receita=dict(path=TMP + '/nao_existe.json'))), 3, 'E_MIDIA')
roda('v02_cube_inexistente', sp2('ci', grade=dict(lut=dict(arquivo=TMP + '/nao_existe.cube'))), 3, 'E_MIDIA')
roda('v02_cube_invalido', sp2('cv', grade=dict(lut=dict(arquivo=cube('ruim', 'LUT_3D_SIZE 2\n0 0 0\n')))), 2, 'E_SPEC')
roda('v02_texto_so_ico', sp2('so', template=dict(id='lua_agua'), texto=txt()), 2, 'E_SPEC')
o = roda('v02_texto_fora_do_quadro', sp2('ff', texto=txt(layout=dict(centro_x=0.9, centro_y=-0.3, largura_rel=0.9))), 2, 'E_SPEC')
regista('folga: erro texto_fora_do_quadro com a largura minima', 'texto_fora_do_quadro' in open(pasta('v02_ff') + '/result.json').read())
# v0.3: letra com janela de tempo (render real pequeno); a linha longa sem quebra exercita a medida que antes cortava o texto
longa = 'UMA LINHA BEM COMPRIDA DE TESTE SEM NENHUMA QUEBRA'
roda('v03_linhas', sp2('ln', schema=J.SCHEMA_SPEC_V03, texto=txt(), textos=[dict(valor=longa, de_s=42.7, ate_s=43.2), dict(valor='CURTA', de_s=43.2, ate_s=44.0), dict(valor='DEPOIS DA JANELA', de_s=60.0, ate_s=61.0)]), 0, None)
try:
    tl = json.load(open(pasta('v02_ln') + '/result.json'))['texto']
    regista('v0.3: result traz as 2 linhas da janela (de 3), em quadros do clipe', tl['linhas_total'] == 3 and [(x['indice'], x['quadro_ini'], x['quadro_fim']) for x in tl['linhas']] == [(0, 1, 14), (1, 15, 30)], json.dumps(tl))
except Exception as ex:
    regista('v0.3: result das linhas', False, str(ex))
# sem texto/grade = identico ao v0.1 (mesmo quadro)
roda('v02_ident_v01', dict(sp2('i1'), schema=J.SCHEMA_SPEC), 0, None)
roda('v02_ident_v02', sp2('i2'), 0, None)
r1 = json.load(open(pasta('v02_i1') + '/result.json')); r2 = json.load(open(pasta('v02_i2') + '/result.json'))
regista('v0.1 mantem result v0.1; v0.2 emite result v0.2 com texto/grade null', r1['schema'] == J.SCHEMA_RESULT and 'texto' not in r1 and r2['schema'] == J.SCHEMA_RESULT_V02 and r2['texto'] is None and r2['grade'] is None)
a1 = RJ._carrega(pasta('v02_i1') + '/estados/1_calma.png'); a2 = RJ._carrega(pasta('v02_i2') + '/estados/1_calma.png')
regista('v0.2 sem texto/grade rende o MESMO quadro do v0.1 (dif max <= 2/255)', a1.shape == a2.shape and float(np.abs(a1 - a2).max()) * 255 <= 2.01, 'max=%.1f' % (float(np.abs(a1 - a2).max()) * 255))
# grade real (reexecucao com OCIO) + cache
CUBO = J.ROOT + '/assets/lut/teal_orange_33.cube'
roda('v02_grade1', sp2('g1', grade=dict(lut=dict(arquivo=CUBO))), 0, None)
roda('v02_grade2', sp2('g2', grade=dict(lut=dict(arquivo=CUBO))), 0, None)
g1 = json.load(open(pasta('v02_g1') + '/result.json'))['grade']; g2 = json.load(open(pasta('v02_g2') + '/result.json'))['grade']
regista('grade: view do template + " + grade", sha1 igual nas duas, 2a vez com cache', g1['view'].endswith(' + grade') and g1['sha1'] == g2['sha1'] and g2['cache_hit'] is True, str(g1) + str(g2))
ag = RJ._carrega(pasta('v02_g1') + '/estados/1_calma.png')
regista('grade: o quadro realmente muda (dif media > 3/255)', float(np.abs(ag[..., :3] - a1[..., :3]).mean()) * 255 > 3, 'dif=%.2f' % (float(np.abs(ag[..., :3] - a1[..., :3]).mean()) * 255))
# paridade FX Lab (Node renderCPU) x Blender dos efeitos: liquido, chromatic, glitch, glow+sombra, scanlines, pixelate, grao, raios (erro medio <= 3/255 no alfa e cor, IoU >= 0,98)
pp = subprocess.run([BIN, '-b', '--factory-startup', '--python', AQUI + '/paridade_fx.py', '--', 'saida=' + TMP + '/paridade'], capture_output=True, text=True, timeout=400)
try:
    pj = json.load(open(TMP + '/paridade/paridade_fx.json'))
    for cn, lst in pj['casos'].items():
        pior = max(max(e['erro_medio_ativo']) for e in lst); iou = min(e['iou_alfa'] for e in lst)
        regista('paridade FX Lab x Blender: %s (erro medio max %.2f/255, IoU min %.4f)' % (cn, pior, iou), pior <= 3.0 and iou >= 0.98)
except Exception as ex:
    regista('paridade FX Lab x Blender executou', False, str(ex) + pp.stdout[-300:])
# fixture do FX Lab como regressao do warp (shader x FX Lab: erro de ponto <= 3e-3 e IoU >= 0,99)
pf = subprocess.run([BIN, '-b', '--factory-startup', '--python', AQUI + '/texto_fx.py', '--', 'spec=' + AQUI + '/exemplos_spec/texto_fx_midnight_city_warps.json', 'modo=fidelidade'], capture_output=True, text=True, timeout=400)
mfid = [l for l in pf.stdout.splitlines() if l.startswith('TEXTOFX_FID_OK')]
fo = json.loads(mfid[-1].split(' ', 1)[1]) if mfid else {}
regista('fixture do FX Lab (18 casos): warp do shader dentro da tolerancia', bool(fo.get('ok')) and fo.get('max_erro_ponto', 1) <= 3e-3 and fo.get('pior_iou', 0) >= 0.99, pf.stdout[-300:])

# result.json dos jobs reais ja gerados (sucesso) tambem seguem o contrato
for n in ('vitrine_ico_9x16', 'vitrine_ico_16x9', 'vitrine_16x9', 'ico_stills916'):
    p = J.ROOT + '/lab/jobs_teste/%s/out/result.json' % n
    if os.path.isfile(p):
        er = checa_result(p); regista('result.json de sucesso conforme contrato: %s' % n, not er, str(er))

# ------------------------------------------------------------ encode CPU: quadros PNG + audio -> MP4 web (H.264 yuv420p + AAC, faststart)
import mp4_util
fr = J.ROOT + '/lab/jobs_teste/j_clip/out/frames'
if not os.path.isfile(fr + '/f_00001.png'):            # quadros sinteticos quando os do job de exemplo foram limpos (o teste e do encode, nao da imagem)
    fr = TMP + '/enc_frames'; os.makedirs(fr, exist_ok=True)
    for i_ in range(1, 49):
        im_ = bpy.data.images.new('e%d' % i_, 270, 480, alpha=False); im_.generated_color = (i_ / 48.0, 0.3, 0.5, 1)
        im_.filepath_raw = fr + '/f_%05d.png' % i_; im_.file_format = 'PNG'; im_.save(); bpy.data.images.remove(im_)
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

# render por faixa: validacao da ZENTRAW_FAIXA
def _faixa(v):
    os.environ['ZENTRAW_FAIXA'] = v
    try:
        return RJ.ler_faixa(150)
    except RJ.JobErro:
        return 'erro'
    finally:
        os.environ.pop('ZENTRAW_FAIXA', None)


regista('ZENTRAW_FAIXA: "1:75" e "76:150" aceitas; invertida, fora do total e texto recusadas', [_faixa(v) for v in ('1:75', '76:150', '80:70', '0:10', '1:151', 'abc', '')] == [(1, 75), (76, 150), 'erro', 'erro', 'erro', 'erro', None])

# lyric video (v0.3 proposta): textos[] = linhas de letra com janela em segundos do audio
import linhas_lib as LL
def _linhas(t):
    def err(m):
        raise ValueError(m)
    try:
        return LL.normaliza_linhas(t, err)
    except ValueError as e:
        return str(e)
def _l(v='A', de=1.0, ate=2.0, **kw):
    return dict(valor=v, de_s=de, ate_s=ate, **kw)
ok_ = _linhas([_l('B', 2.0, 3.0), _l('A', 1.0, 2.0, entrada_s=0)])
regista('linhas: ordena por tempo, linhas coladas aceitas, padroes de fade', [x['valor'] for x in ok_] == ['A', 'B'] and ok_[0]['entrada_s'] == 0 and ok_[1]['saida_s'] == 0.1, str(ok_))
ruins = [[], 'x', [_l('')], [_l('   ')], [_l(ate=1.0)], [_l(de=-1)], [_l(entrada_s=5)], [_l(cor='#fff')], [_l(), _l('B', 1.5, 3)], [_l()] * 201]
regista('linhas: lista vazia, texto vazio, tempo invertido, fade fora, campo extra, sobreposicao e 201 linhas recusados', all(isinstance(_linhas(x), str) for x in ruins), str([_linhas(x) for x in ruins if not isinstance(_linhas(x), str)]))
ag_ = LL.agenda(_linhas([_l('fora', 0.0, 0.5), _l('cortada', 9.0, 10.5), _l('dentro', 11.0, 12.0)]), 10.0, 30, 90)
regista('agenda: fora da janela sai; a cortada no inicio nao refaz o fade; tempos em segundos do audio', [(a['linha'], a['q_ini'], a['q_fim']) for a in ag_] == [(1, -30, 15), (2, 30, 60)] and LL.no_quadro(ag_, 0) == (1, 1.0), str(ag_))
ops = [round(LL.no_quadro(ag_, i)[1], 2) for i in (29, 30, 31, 32, 33, 45, 57, 58, 59, 60)]
regista('agenda: ja visivel no quadro da batida, sobe em 0,1 s, desce no fim e some depois', ops == [0.0, 0.25, 0.5, 0.75, 1.0, 1.0, 0.75, 0.5, 0.25, 0.0], str(ops))

TXT3 = lambda **kw: dict(receita=dict(v=1, text=dict(value='x'), warp=dict(type='arc', bend=0.2)), fonte=dict(arquivo='C:/Windows/Fonts/impact.ttf'), layout=dict(centro_x=0, centro_y=-0.3, largura_rel=0.6), **kw)
def v3(**kw):
    return base(schema=J.SCHEMA_SPEC_V03, texto=TXT3(), textos=[_l()], **kw)
valido('v0.3 com textos', v3())
valido('v0.3 sem textos (igual ao v0.2)', base(schema=J.SCHEMA_SPEC_V03))
invalido('textos num spec v0.2', base(schema=J.SCHEMA_SPEC_V02, texto=TXT3(), textos=[_l()]), 'textos')
invalido('textos sem o estilo (texto)', base(schema=J.SCHEMA_SPEC_V03, textos=[_l()]), 'textos exige texto')
invalido('textos com texto.janela_s', dict(v3(), texto=TXT3(janela_s=dict(de=1))), 'janela_s')
invalido('textos sobrepostos', dict(v3(), textos=[_l(), _l('B', 1.5, 3)]), 'sobrepoem')

# render por faixa (estado por parte, progresso, retomada, juncao, result.json): teste_faixas.py no Python do Blender, com bpy falso
pf_ = subprocess.run([os.path.join(sys.prefix, 'bin', 'python.exe'), AQUI + '/teste_faixas.py'], capture_output=True, text=True, timeout=200)
regista('teste_faixas.py: ' + (pf_.stdout.strip().splitlines() or [pf_.stderr[-200:]])[-1], pf_.returncode == 0, pf_.stdout[-600:] + pf_.stderr[-300:])

# video longo (> 60 s: segmentos, retomada, disco, juncao sem reencodar, v0.4): teste_longo.py, tambem com bpy falso
pl_ = subprocess.run([os.path.join(sys.prefix, 'bin', 'python.exe'), AQUI + '/teste_longo.py'], capture_output=True, text=True, timeout=400)
regista('teste_longo.py: ' + (pl_.stdout.strip().splitlines() or [pl_.stderr[-200:]])[-1], pl_.returncode == 0, pl_.stdout[-600:] + pl_.stderr[-300:])

print('RESUMO: %d ok, %d falhas %s' % (len(OK), len(FALHAS), FALHAS), flush=True)
os._exit(0 if not FALHAS else 1)
