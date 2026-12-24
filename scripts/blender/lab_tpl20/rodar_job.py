# PONTO DE ENTRADA UNICO do motor para a plataforma Zentraw (frente C, 2026-12-11). EXPERIMENT.
# Contrato (somente leitura): F:/Projetos_2/Zentraw_2027/contracts/README.md + render_spec.v0.1.schema.json
#   blender -b --factory-startup --python <ENGINE>/scripts/blender/lab_tpl20/rodar_job.py -- spec=<ABS>/spec.json
# Le o spec (3dv.render_spec.v0.1), valida, usa a analise informada ou analisa o audio (scripts/audio/analisar_job.py),
# monta o template TPL20, renderiza por kind e grava <saida.pasta>/result.json (3dv.render_result.v0.1).
# stdout: ZPROGRESS / ZLOG / ZRESULT / ZERROR (uma linha por evento). Saida do processo: 0 ok, 1 inesperado, 2 spec, 3 midia, 4 render, 5 timeout.
# SEGURANCA: o spec e tratado so como DADO (nada de eval/exec/subprocess com valores do spec; caminhos so lidos/gravados; flags por lista branca).
import bpy, sys, os, json, time, shutil, subprocess, traceback, re, importlib, math
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.dont_write_bytecode = True
import job_params as J
import mp4_util
import faixas_lib as FX
import longo_lib as LG
import capa_motor as CM
import projeto_lib as PJ
from tpl_params import CYCLES_MAX

T_INICIO = time.perf_counter()
SHA_MOTOR = FX.sha_motor(J.ROOT, J.MOTOR_PASTAS, J.MOTOR_IGNORA)     # lido no inicio: e o codigo que este processo carrega
PARCIAL = {}            # estado parcial (timings, analise) para o result.json de erro
PARTE = {}              # render por faixa (ZENTRAW_FAIXA): pasta e estado desta parte; vazio no render inteiro


# ---------------------------------------------------------------- protocolo de stdout
def _emit(prefixo, obj):
    sys.stdout.write('%s %s\n' % (prefixo, json.dumps(obj, ensure_ascii=False, separators=(',', ':'))))
    sys.stdout.flush()


def zprogress(stage, done, total, **extra):
    _emit('ZPROGRESS', dict(stage=stage, done=int(done), total=int(total), **extra))


def zlog(msg, level='info'):
    _emit('ZLOG', dict(level=level, msg=str(msg)))


class JobErro(Exception):
    def __init__(self, codigo, msg, saida):
        super().__init__(msg)
        self.codigo, self.msg, self.saida = codigo, msg, saida


def _barra(p):
    return str(p).replace('\\', '/')


# ---------------------------------------------------------------- validacao do spec (espelha contracts/render_spec.v0.1.schema.json)
def _tipo(v, t):
    if t == 'string':
        return isinstance(v, str)
    if t == 'integer':
        return isinstance(v, int) and not isinstance(v, bool)
    if t == 'number':
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == 'boolean':
        return isinstance(v, bool)
    if t == 'null':
        return v is None
    if t == 'object':
        return isinstance(v, dict)
    return False


def validar(sp):
    """Levanta JobErro(E_SPEC, ..., 2) no primeiro problema. Retorna o spec com padroes aplicados (copia)."""
    def err(m):
        raise JobErro('E_SPEC', m, J.SAIDA['validacao'])

    def so(d, permitidos, onde):
        for k in d:
            if k not in permitidos:
                err('%s: campo desconhecido "%s"' % (onde, k))

    if not isinstance(sp, dict):
        err('spec deve ser um objeto JSON')
    v02 = isinstance(sp.get('schema'), str) and sp['schema'] in J.SCHEMAS_V02
    v03 = v02 and sp['schema'] in J.SCHEMAS_TEXTOS
    dmax = LG.DUR_MAX_S if sp.get('schema') in J.SCHEMAS_LONGOS else LG.DUR_CURTA_S      # > 60 s so no v0.4
    so(sp, ('schema', 'job_id', 'kind', 'template', 'formato', 'fps', 'resolucao_pct', 'amostras', 'motor', 'estados', 'janela',
            'midia', 'analise', 'saida') + (('texto', 'grade') if v02 else ()) + (('textos',) if v03 else ()), 'spec')
    for k in ('schema', 'job_id', 'kind', 'template', 'formato', 'fps', 'motor', 'midia', 'saida'):
        if k not in sp:
            err('campo obrigatorio ausente: %s' % k)
    if sp['schema'] not in (J.SCHEMA_SPEC,) + J.SCHEMAS_V02:
        err('schema deve ser %s' % ' ou '.join((J.SCHEMA_SPEC,) + J.SCHEMAS_V02))
    if not (_tipo(sp['job_id'], 'string') and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', sp['job_id'])):
        err('job_id invalido')
    if sp['kind'] not in ('preview_stills', 'preview_clip', 'final'):
        err('kind invalido')
    t = sp['template']
    if not _tipo(t, 'object'):
        err('template deve ser objeto')
    so(t, ('id', 'paleta', 'semente', 'flags'), 'template')
    if not (_tipo(t.get('id'), 'string') and re.fullmatch(r'[a-z0-9_]{1,48}', t['id'])):
        err('template.id invalido')
    if t.get('paleta') is not None and not _tipo(t['paleta'], 'string'):
        err('template.paleta deve ser texto ou null')
    if 'semente' in t and not (_tipo(t['semente'], 'integer') and 0 <= t['semente'] <= 999999):
        err('template.semente fora de 0..999999')
    if 'flags' in t:
        if not _tipo(t['flags'], 'object'):
            err('template.flags deve ser objeto')
        for k, v in t['flags'].items():
            if not (_tipo(v, 'boolean') or _tipo(v, 'number') or _tipo(v, 'string')):
                err('template.flags.%s: tipo invalido' % k)
    if sp['formato'] not in ('9x16', '16x9'):
        err('formato invalido')
    if sp['fps'] not in (24, 25, 30) or isinstance(sp['fps'], bool):
        err('fps deve ser 24, 25 ou 30')
    if 'resolucao_pct' in sp and not (_tipo(sp['resolucao_pct'], 'integer') and 10 <= sp['resolucao_pct'] <= 100):
        err('resolucao_pct fora de 10..100')
    elif sp.get('kind') in ('preview_clip', 'final') and any(int(v * sp.get('resolucao_pct', 100) / 100) % 2 for v in J.T1_RES['9x16']):
        # o MP4 (H.264, yuv420p) so aceita largura e altura pares; antes o pedido renderizava tudo e so falhava ao gravar
        err('resolucao_pct %d da largura ou altura impar no video: use multiplo de 5' % sp['resolucao_pct'])
    if 'amostras' in sp and not (_tipo(sp['amostras'], 'integer') and 4 <= sp['amostras'] <= 256):
        err('amostras fora de 4..256')
    if sp['motor'] not in ('EEVEE', 'CYCLES'):
        err('motor invalido')
    if sp['motor'] == 'CYCLES' and sp.get('amostras', 0) > CYCLES_MAX:
        err('amostras %d acima do teto de %d no Cycles (dono, 24/12)' % (sp['amostras'], CYCLES_MAX))
    if 'estados' in sp:
        e = sp['estados']
        if not (isinstance(e, list) and all(x in J.ESTADOS_PADRAO for x in e) and len(set(e)) == len(e)):
            err('estados invalidos')
    if 'janela' in sp:
        w = sp['janela']
        if w != 'auto_drop':
            if not _tipo(w, 'object'):
                err('janela deve ser "auto_drop", {auto_drop:true, dur_s} ou {t0_s, dur_s}')
            if 'auto_drop' in w:                      # {"auto_drop": true, "dur_s": N}
                so(w, ('auto_drop', 'dur_s'), 'janela')
                if w['auto_drop'] is not True:
                    err('janela.auto_drop deve ser true')
                if not ('dur_s' in w and _tipo(w['dur_s'], 'number')):
                    err('janela {auto_drop} precisa de dur_s numerico')
                if not math.isfinite(w['dur_s']) or not (0 < w['dur_s'] <= dmax):
                    err('janela.dur_s fora dos limites (0 < dur_s <= %g)' % dmax)
            else:
                so(w, ('t0_s', 'dur_s'), 'janela')
                if not ('t0_s' in w and 'dur_s' in w and _tipo(w['t0_s'], 'number') and _tipo(w['dur_s'], 'number')):
                    err('janela precisa de t0_s e dur_s numericos')
                if not (math.isfinite(w['t0_s']) and math.isfinite(w['dur_s'])):
                    err('janela com valor nao finito')
                if w['t0_s'] < 0 or not (0 < w['dur_s'] <= dmax):
                    err('janela fora dos limites (t0_s >= 0; 0 < dur_s <= %g)' % dmax)
    m = sp['midia']
    if not _tipo(m, 'object'):
        err('midia deve ser objeto')
    dados = ('capa', 'foto') + (('kit',) if CM.acha(t['id']) else ())            # kit: pasta do kit visual, so nos templates de capa
    so(m, ('audio',) + dados, 'midia')
    if not _tipo(m.get('audio'), 'string'):
        err('midia.audio obrigatorio (texto)')
    for k in dados:
        if m.get(k) is not None and not _tipo(m[k], 'string'):
            err('midia.%s deve ser texto ou null' % k)
    if sp.get('analise') is not None:            # null = analisar o audio (contrato 6c57a6d)
        a = sp['analise']
        if not _tipo(a, 'object'):
            err('analise deve ser objeto')
        so(a, ('schema', 'path'), 'analise')
        if 'schema' in a and a['schema'] != J.SCHEMA_ANALISE:
            err('analise.schema deve ser %s' % J.SCHEMA_ANALISE)
        if a.get('path') is not None and not _tipo(a['path'], 'string'):
            err('analise.path deve ser texto ou null')
    s = sp['saida']
    if not _tipo(s, 'object'):
        err('saida deve ser objeto')
    so(s, ('pasta', 'mux_audio', 'marca_dagua'), 'saida')
    if not _tipo(s.get('pasta'), 'string'):
        err('saida.pasta obrigatorio (texto)')
    for k in ('mux_audio', 'marca_dagua'):
        if k in s and not _tipo(s[k], 'boolean'):
            err('saida.%s deve ser booleano' % k)
    caminhos = [('midia.audio', m['audio']), ('saida.pasta', s['pasta'])] + [('midia.' + k, m[k]) for k in dados if m.get(k)]
    if (sp.get('analise') or {}).get('path'):
        caminhos.append(('analise.path', sp['analise']['path']))
    for nome, c in caminhos:
        if not os.path.isabs(c):
            err('%s deve ser caminho ABSOLUTO' % nome)
        if ' ' in c:
            zlog('%s contem espaco: o contrato pede caminhos sem espacos' % nome, 'warn')
    if v02:                                       # campos novos do v0.2: so a FORMA aqui (arquivos no disco sao conferidos em rodar(): saida 3)
        if sp.get('texto') is not None:
            import texto_fx_lib as TFL
            TFL.normaliza_texto(sp['texto'], err, None)
        if sp.get('textos') is not None:
            import linhas_lib
            linhas_lib.normaliza_linhas(sp['textos'], err)
            if not isinstance(sp.get('texto'), dict):
                err('textos exige texto (o estilo das linhas: receita, fonte, layout)')
            if sp['texto'].get('janela_s') is not None:
                err('com textos o tempo vem de cada linha: texto.janela_s nao e permitido')
        import grade_ocio as GO
        try:
            GO.valida_forma(sp.get('grade'))
        except GO.GradeErro as e:
            err(e.msg)
    out = json.loads(json.dumps(sp))
    out.setdefault('resolucao_pct', J.PADRAO['resolucao_pct'])
    out.setdefault('amostras', J.PADRAO['amostras'])
    out['saida'].setdefault('mux_audio', J.PADRAO['mux_audio'])
    out['saida'].setdefault('marca_dagua', J.PADRAO['marca_dagua'])
    return out


# ---------------------------------------------------------------- analise
def resolver_analise(sp, pasta):
    """Devolve (caminho_usavel, segundos, reutilizada). O leitor de sinais exige <slug>.full.v02.json."""
    t = time.perf_counter()
    audio = sp['midia']['audio']
    alvo = (sp.get('analise') or {}).get('path')
    suf = J.ANALISE_SUFIXO
    if alvo and os.path.isfile(alvo):
        try:
            j = json.load(open(alvo, encoding='utf-8'))
        except Exception as e:
            raise JobErro('E_ANALISE', 'analise ilegivel: %s' % str(e)[:120], J.SAIDA['midia'])
        if j.get('schema') != J.SCHEMA_ANALISE:
            raise JobErro('E_ANALISE', 'analise com schema diferente de %s' % J.SCHEMA_ANALISE, J.SAIDA['midia'])
        if alvo.endswith(suf):
            return _barra(alvo), time.perf_counter() - t, True
        cp = _barra(os.path.join(pasta, 'analise' + suf))
        shutil.copyfile(alvo, cp)
        return cp, time.perf_counter() - t, True
    destino = _barra(alvo) if (alvo and alvo.endswith(suf)) else _barra(os.path.join(pasta, 'analise' + suf))
    # opcionais por ambiente (nao fazem parte do contrato): ZENTRAW_ANALISE_RAPIDA=1 (mono, sem estereo/voz; ~2,5x mais rapida, mesmos eventos e secoes)
    # e ZENTRAW_CACHE_ANALISE=<pasta> (reaproveita a analise da mesma faixa+modo entre jobs: stills -> clipe -> final)
    rapida = os.environ.get('ZENTRAW_ANALISE_RAPIDA', '0') == '1'
    cache = os.environ.get('ZENTRAW_CACHE_ANALISE')
    chave = None
    if cache:
        try:
            import hashlib
            h = hashlib.sha1()
            with open(audio, 'rb') as fh:
                for blk in iter(lambda: fh.read(1 << 20), b''):
                    h.update(blk)
            chave = os.path.join(cache, h.hexdigest()[:20] + ('_rapida' if rapida else '_completa') + suf)
            if os.path.isfile(chave):
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                shutil.copyfile(chave, destino)
                zlog('analise reaproveitada do cache (%s)' % os.path.basename(chave))
                return destino, time.perf_counter() - t, True
        except OSError as e:
            zlog('cache de analise indisponivel: %s' % str(e)[:80], 'warn')
            chave = None
    zlog('analisando o audio (%s)%s' % (os.path.basename(audio), ' [modo rapido]' if rapida else ''))
    zprogress('analysing', 0, 1)
    try:
        sys.path.insert(0, J.ROOT + '/scripts/audio')
        if rapida:
            import analisar_rapido as _an
        else:
            import analisar_job as _an
        importlib.reload(_an)
        dur, el = _an.analisar(audio, destino, J.ANALISE_PARAMS)
    except Exception as e:
        raise JobErro('E_AUDIO', 'falha ao analisar o audio: %s' % str(e)[:160], J.SAIDA['midia'])
    zprogress('analysing', 1, 1)
    zlog('analise concluida: %.1fs de audio em %.1fs' % (dur, el))
    if chave:
        try:
            os.makedirs(cache, exist_ok=True)
            shutil.copyfile(destino, chave)
        except OSError as e:
            zlog('nao gravou no cache: %s' % str(e)[:80], 'warn')
    return destino, time.perf_counter() - t, False


def salto_energia(j, t, janela_s=None):
    """Razao entre a energia media DEPOIS e ANTES de t (curva 'energy' da analise, 100 qps). Antes <= 0,5 s de dados -> usa o piso 5% do maximo."""
    janela_s = janela_s or J.DROP_JANELA_S
    cv = (j.get('curves') or {})
    e = cv.get('energy')
    if not e:
        return None
    fps = float(cv.get('fps') or 100)
    n = len(e)
    i = int(round(t * fps)); w = int(janela_s * fps)
    dep = e[min(i, n):min(i + w, n)]
    ant = e[max(0, i - w):min(i, n)]
    if not dep:
        return None
    piso = 0.05 * (max(e) or 1.0)
    return (sum(dep) / len(dep)) / max(sum(ant) / len(ant) if len(ant) > 0.5 * fps else 0.0, piso)


def escolher_drop(j):
    """(t_do_drop, descricao). Candidatos = secoes rotuladas 'drop'; com varios, o de MAIOR salto de energia (empate/sem curva -> o primeiro).
    Com um so, comportamento anterior (o proprio). Sem candidatos -> (None, ...)."""
    cand = [float(s['t0']) for s in (j.get('music') or {}).get('sections', []) if s.get('label') == 'drop']
    if not cand:
        return None, 'nenhum drop'
    if len(cand) == 1:
        return cand[0], 'drop em %.2fs' % cand[0]
    sc = [salto_energia(j, t) for t in cand]
    if any(v is None for v in sc):
        return cand[0], '%d drops, sem curva de energia: primeiro em %.2fs' % (len(cand), cand[0])
    k = max(range(len(cand)), key=lambda i: (sc[i], -i))      # maior salto; empate -> o mais cedo
    return cand[k], '%d drops; maior salto de energia (x%.2f) em %.2fs' % (len(cand), sc[k], cand[k])


def comeco_relevante(j, drop):
    """(t, descricao): onde uma parte da musica se inicia, uns 5 ou 6 s antes do drop (dono, 24/12): a voz que volta depois de um silencio; sem ela, a frase; sem frase, o compasso."""
    a, alvo, z = J.ANTES_DO_DROP; cv, ev = j.get('curves') or {}, j.get('events') or {}; fps = float(cv.get('fps') or 100); v = cv.get('vocal_active') or []
    q, d = lambda s: int(s * fps), lambda x: a <= drop - x <= z
    voz = [i / fps for i in range(max(1, q(drop - z)), min(len(v), q(drop - a) + 1)) if v[i] > 0.5 >= v[i - 1] and sum(v[max(0, i - q(0.3)):i]) < 0.1 * q(0.3) and sum(v[i:i + q(0.5)]) > 0.7 * q(0.5)]
    for nome, ts, folga in (('voz', voz, J.RESPIRO_S), ('frase', [e['t'] for e in ev.get('phrase_4') or []], 0.0), ('compasso', [e['t'] for e in ev.get('downbeat') or []], 0.0)):
        ts = [float(x) for x in ts if d(float(x))]
        if ts:
            t = min(ts, key=lambda x: abs(drop - x - alvo))
            return t - folga, '%s em %.2fs' % (nome, t)
    return drop - alvo, '%.1f s antes' % alvo


def escolher_janela(sp, caminho_analise, fps):
    """Retorna (t0_s, dur_s) ja ajustados ao audio e ao relogio de quadros."""
    j = json.load(open(caminho_analise, encoding='utf-8'))
    total = float((j.get('source') or {}).get('duration_s') or 0.0)
    if total <= 0:
        total = float(max([float(s.get('t1', 0)) for s in (j.get('music') or {}).get('sections', [])] or [0]))
    if total <= 0:
        raise JobErro('E_ANALISE', 'analise sem duracao do audio', J.SAIDA['midia'])
    w = sp.get('janela', J.JANELA_PADRAO) if sp.get('janela') is not None else J.JANELA_PADRAO
    if sp.get('janela') is None and sp.get('kind') == 'preview_stills':
        w = 'auto_drop'          # stills sem janela: estados tirados em volta do drop (o inicio da faixa costuma ser calmo)
    if w == 'auto_drop' or (isinstance(w, dict) and w.get('auto_drop')):
        # duracao: janela.dur_s (contrato) > env ZENTRAW_AUTO_DROP_DUR_S (so quando dur_s nao vem) > padrao do motor
        if isinstance(w, dict):
            dur = float(w['dur_s'])
        else:
            dur = float(os.environ.get('ZENTRAW_AUTO_DROP_DUR_S') or J.AUTO_DROP_DUR_S)
        dur = min(dur, total)
        drop, info = escolher_drop(j)
        if drop is not None:
            t0, onde = (drop - J.AUTO_DROP_FRAC * dur, 'drop no meio') if J.AUTO_DROP_FRAC * dur < J.ANTES_DO_DROP[2] else comeco_relevante(j, drop)
            zlog('auto_drop: %s; comeca em: %s; janela %.2fs..%.2fs' % (info, onde, max(0.0, t0), max(0.0, t0) + dur))
        else:
            t0 = 0.0
            zlog('auto_drop: nenhum drop detectado; usando o inicio do audio', 'warn')
    else:
        t0, dur = float(w['t0_s']), float(w['dur_s'])
        if t0 >= total:
            raise JobErro('E_JANELA', 'janela comeca em %.1fs mas o audio tem %.1fs' % (t0, total), J.SAIDA['validacao'])
    t0 = min(max(0.0, t0), max(0.0, total - dur))
    if t0 + dur > total + 1e-6:
        dur = total - t0
        zlog('janela ajustada ao fim do audio (%.1fs)' % dur, 'warn')
    t0 = round(t0 * fps) / fps                       # t0 na grade de quadros: audio e sinais ficam exatamente alinhados
    return t0, dur, total


# ---------------------------------------------------------------- utilidades de imagem (sem PIL: so bpy + numpy)
def _carrega(caminho):
    im = bpy.data.images.load(caminho, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def _grava(arr, caminho, formato='PNG', qualidade=None):
    h, w = arr.shape[:2]
    im = bpy.data.images.new('tmp_out', w, h, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    a = np.ascontiguousarray(arr, dtype=np.float32)
    a[..., 3] = 1.0
    im.pixels.foreach_set(a.ravel())
    im.file_format = formato
    im.filepath_raw = caminho
    if qualidade is not None and formato == 'JPEG':
        bpy.context.scene.render.image_settings.quality = qualidade
    im.save()
    bpy.data.images.remove(im)


def _redimensiona(arr, largura):
    h, w = arr.shape[:2]
    novo_h = max(1, int(round(h * largura / w)))
    ys = (np.arange(novo_h) * h / novo_h).astype(int)
    xs = (np.arange(largura) * w / largura).astype(int)
    # media de blocos (antialias simples): reduz por caixa antes de amostrar
    f = max(1, w // largura)
    if f > 1:
        arr = arr[:h - h % f, :w - w % f].reshape(h // f, f, w // f, f, 4).mean(axis=(1, 3))
        h, w = arr.shape[:2]
        ys = (np.arange(novo_h) * h / novo_h).astype(int)
        xs = (np.arange(largura) * w / largura).astype(int)
    return arr[ys][:, xs]


def folha(pngs, saida, colunas=None):
    colunas = colunas or J.FOLHA_COLUNAS
    imgs = [_carrega(p) for p in pngs]
    lin = (len(imgs) + colunas - 1) // colunas
    cw = J.FOLHA_LARGURA_MAX // colunas
    cel = [_redimensiona(a, cw) for a in imgs]
    ch = max(c.shape[0] for c in cel)
    G = np.zeros((lin * ch, colunas * cw, 4), np.float32); G[..., 3] = 1
    for i, c in enumerate(cel):
        r, k = divmod(i, colunas)
        y0 = (lin - 1 - r) * ch                      # origem das imagens do Blender = canto inferior esquerdo
        G[y0:y0 + c.shape[0], k * cw:k * cw + c.shape[1]] = c
    _grava(G, saida, 'PNG')


def miniaturas(pngs, pasta, prefixo):
    saidas = []
    for p in pngs:
        a = _redimensiona(_carrega(p), J.MINIATURA_LARGURA)
        s = _barra(os.path.join(pasta, '%s_%s.jpg' % (prefixo, os.path.splitext(os.path.basename(p))[0])))
        _grava(a, s, 'JPEG', J.MINIATURA_QUALIDADE)
        saidas.append(s)
    return saidas


# ---------------------------------------------------------------- montagem e render
class Relogio:
    def __init__(self, limite):
        self.limite = limite

    def checa(self, onde=''):
        if time.perf_counter() - T_INICIO > self.limite:
            raise JobErro('E_TIMEOUT', 'tempo interno excedido (%.0fs) em %s' % (self.limite, onde), J.SAIDA['timeout'])


def achar_template(tid):
    import tpl_params as C
    cat = [t for t in list(C.TEMPLATES) + list(J.CATALOGO_EXTRA) + CM.CATALOGO if t['id'] == tid]      # CM: familias capa_* (templates de capa da Zentraw)
    if not cat:
        raise JobErro('E_TEMPLATE', 'template "%s" nao existe no catalogo' % tid, J.SAIDA['validacao'])
    return dict(cat[0])


def montar(sp, nf_hint=0):
    import tpl_params as C
    import tpl_core as K
    tpl = achar_template(sp['template']['id'])
    t = sp['template']
    if t.get('paleta'):
        if t['paleta'] not in C.PALETAS:
            raise JobErro('E_TEMPLATE', 'paleta "%s" desconhecida (validas: %s)' % (t['paleta'], ', '.join(C.PALETAS)), J.SAIDA['validacao'])
        tpl['paleta'] = t['paleta']
    if 'semente' in t:
        tpl['semente'] = int(t['semente'])
    for k, v in (t.get('flags') or {}).items():
        if k in J.FLAGS_PERMITIDAS:
            tpl[k] = v
        else:
            zlog('flag "%s" ignorada (nao esta na lista permitida)' % k, 'warn')
    C.P['amostras'] = sp['amostras']
    C.P['fps'] = sp['fps']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K.render_setup(sp['formato'], sp['motor'])
    sc = bpy.context.scene
    sc.render.resolution_percentage = sp['resolucao_pct']
    cam = importlib.import_module('fam_' + tpl['familia']).build(tpl, sp['formato'])
    try:
        import core_realismo
        core_realismo.aplicar(tpl, cam)
    except ImportError:
        pass
    if C.P.get('cinema', True):
        K.cinema(cam, spec=tpl)
    return tpl, cam, C, K


def ler_faixa(nf):
    """ZENTRAW_FAIXA="ini:fim" (quadros 1-based, inclusivos) -> (ini, fim) ou None. Fora de 1..nf e erro de validacao."""
    v = os.environ.get('ZENTRAW_FAIXA')
    if not v:
        return None
    m = re.fullmatch(r'(\d+):(\d+)', v.strip())
    if not m or not (1 <= int(m.group(1)) <= int(m.group(2)) <= nf):
        raise JobErro('E_SPEC', 'ZENTRAW_FAIXA invalida (use "ini:fim" dentro de 1..%d): %s' % (nf, v), J.SAIDA['validacao'])
    return int(m.group(1)), int(m.group(2))


POR_CIMA = None


def renderiza_quadro(caminho, q=None):
    falha = os.environ.get('ZENTRAW_FALHA_SIMULADA')                # so para testes: 'render' (todo quadro) ou 'quadro:N' (so o quadro N)
    if falha == 'render' or (q is not None and falha == 'quadro:%d' % q):
        raise RuntimeError('falha simulada no render')
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 15
    sc.render.filepath = caminho
    bpy.ops.render.render(write_still=True)
    if POR_CIMA:                      # so familias capa_*: acabamento da capa sobre o quadro pronto
        POR_CIMA(caminho, q or sc.frame_current)


def encode(pasta_frames, nf, fps, w, h, audio, t0, saida_mp4, com_audio, marca, primeiro_q=1):
    """PNGs + trecho do audio -> MP4 (H.264 + AAC) pelo sequenciador (sem ffmpeg externo). Video longo: primeiro_q = 1o PNG do segmento;
    pasta_frames None = quadros pretos (so para codificar o audio do clipe inteiro). Devolve a cena usada."""
    mux = bpy.data.scenes.new('mux')
    r = mux.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, fps
    mux.frame_start, mux.frame_end = 1, nf
    mux.view_settings.view_transform = 'Standard'
    mux.view_settings.look = 'None'
    mux.display_settings.display_device = 'sRGB'
    se = mux.sequence_editor_create()
    colecao = se.strips if hasattr(se, 'strips') else se.sequences
    if pasta_frames is None:
        colecao.new_effect('preto', 'COLOR', 1, 1, length=nf).color = (0, 0, 0)
    else:
        primeiro = 'f_%05d.png' % primeiro_q
        st = colecao.new_image('quadros', _barra(os.path.join(pasta_frames, primeiro)), 1, 1)
        for i in range(primeiro_q + 1, primeiro_q + nf):
            st.elements.append('f_%05d.png' % i)
        if hasattr(st, 'colorspace_settings'):
            st.colorspace_settings.name = 'sRGB'
    if marca:
        try:
            tx = colecao.new_effect('marca', 'TEXT', 3, 1, length=nf)
            tx.text = J.MARCA_DAGUA_TEXTO
            tx.font_size = max(16, int(min(h * 0.035, w * 0.032))); tx.color = (1, 1, 1, 0.55)
            tx.location = (0.97, 0.04); tx.anchor_x = 'RIGHT'; tx.use_shadow = True        # presa pela direita: o texto nunca sai do quadro
        except Exception as e:
            zlog('marca dagua nao aplicada: %s' % str(e)[:80], 'warn')
    if com_audio:
        off = int(round(t0 * fps))
        snd = colecao.new_sound('musica', audio, 2, 1 - off)
        snd.frame_offset_start = off
        snd.frame_final_end = nf + 1
    try:
        r.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    r.image_settings.file_format = 'FFMPEG'
    f = r.ffmpeg
    f.format, f.codec, f.constant_rate_factor = 'MPEG4', 'H264', J.ENC['crf']
    f.gopsize = J.ENC['gop']
    if com_audio:
        f.audio_codec, f.audio_bitrate, f.audio_channels = J.ENC['audio_codec'], J.ENC['audio_bitrate'], J.ENC['audio_canais']
    r.filepath = saida_mp4
    bpy.ops.render.render(animation=True, scene=mux.name)
    return mux


# ---------------------------------------------------------------- video longo (> 60 s): segmentos (longo_lib.py)
def renderizar_longo(sp, sc, TX, caminho_analise, nf, fps, W, H, audio, t0, pasta, mp4, relogio, env_seg):
    sig = FX.assinatura(sp, dict(nf=nf, fps=fps, w=W, h=H, t0=t0, analise=FX.sha_analise(caminho_analise), blender=bpy.app.version_string, motor=SHA_MOTOR))
    com_audio, marca = sp['saida']['mux_audio'], sp['saida']['marca_dagua']

    def quadro(q, caminho):
        sc.frame_set(q)
        p = TX.quadro_i(q - 1) if TX else None
        renderiza_quadro(caminho, q)
        return bool(p and p.get('glitch_on'))

    def codifica_video(pasta_quadros, ini, n, saida):
        bpy.data.scenes.remove(encode(pasta_quadros, n, fps, W, H, audio, t0, saida, False, marca, ini))

    def codifica_audio(saida):
        bpy.data.scenes.remove(encode(None, nf, fps, 64, 64, audio, t0, saida, True, False))

    r = LG.renderizar(pasta, mp4, nf, fps, W, H, LG.seg_quadros(fps, env_seg), sig, com_audio, quadro, codifica_video, codifica_audio,
                      progresso=lambda f, t: zprogress('rendering', f, t), log=zlog, checa=relogio.checa,
                      manter=os.environ.get('ZENTRAW_KEEP_FRAMES', '0') == '1')
    if TX:                                       # inclui os segmentos retomados de uma tentativa anterior
        TX.glitch_ativos = r['glitch_quadros']
    return r


# ---------------------------------------------------------------- render por faixa (uma parte do job)
def iniciar_parte(sp, pasta_job):
    """Parte pedida em ZENTRAW_FAIXA: passa a gravar tudo em <saida.pasta>/partes/<ini>_<fim> (faixa.json = estado e progresso). Guarda o estado anterior
    para retomar. Devolve a pasta da parte, ou None (sem faixa ou forma invalida: ler_faixa acusa depois)."""
    par = FX.faixa_texto(os.environ.get('ZENTRAW_FAIXA'))
    if not par:
        return None
    pdir = FX.pasta_parte(pasta_job, *par)
    ant = FX.le_estado(pdir)
    est = dict(ant or {}, ini=par[0], fim=par[1], job_id=sp['job_id'], status=FX.PREPARANDO, erro=None,
               total=par[1] - par[0] + 1, tentativas=(ant or {}).get('tentativas', 0) + 1)
    est.setdefault('feitos', 0)
    FX.grava_estado(pdir, est)
    if os.path.isfile(os.path.join(pdir, 'result.json')):      # erro de uma tentativa anterior
        os.remove(os.path.join(pdir, 'result.json'))
    PARTE.update(pasta=pdir, estado=est, nova=ant is None)
    return pdir


def cancelar_parte():
    """Faixa fora do total de quadros e erro do pedido, nao de uma parte: nao deixa parte falsa para a juncao cobrar."""
    if PARTE.get('nova'):
        try:
            os.remove(os.path.join(PARTE['pasta'], FX.ARQ_ESTADO)); os.rmdir(PARTE['pasta'])
        except OSError:
            pass
    PARTE.clear()


def renderizar_parte(sp, sc, TX, tpl, tm, relogio, info_grade, caminho_analise, faixa, nf, fps, W, H, audio, t0, detalhe):
    """Renderiza os quadros que ainda faltam da faixa e encerra o processo (sem encode nem result.json de video: junta_faixas.py)."""
    ini, fim = faixa
    pdir, est = PARTE['pasta'], PARTE['estado']
    git = git_sha()
    sig = FX.assinatura(sp, dict(nf=nf, fps=fps, w=W, h=H, t0=t0, analise=FX.sha_analise(caminho_analise), blender=bpy.app.version_string, motor=SHA_MOTOR))
    if est.get('assinatura') != sig:
        n = FX.apaga_quadros(pdir)
        if n:
            zlog('parte %d:%d: o pedido mudou desde a ultima tentativa, %d quadros antigos descartados' % (ini, fim, n), 'warn')
        est.update(render_s=0.0, glitch_quadros=[])
    prontos = set(FX.quadros_prontos(pdir, ini, fim, W, H))
    glitch = set(est.get('glitch_quadros') or [])
    total, rotulo = fim - ini + 1, '%d:%d' % faixa
    est.update(assinatura=sig, nf=nf, fps=fps, w=W, h=H, audio=audio, t0=t0, mux_audio=sp['saida']['mux_audio'], marca=sp['saida']['marca_dagua'],
               status=FX.RENDERIZANDO, feitos=len(prontos), reaproveitados=len(prontos), render_s=est.get('render_s', 0.0))
    FX.grava_estado(pdir, est)
    if prontos:
        zlog('parte %s: %d de %d quadros ja prontos, renderizando %d' % (rotulo, len(prontos), total, total - len(prontos)))
    zprogress('rendering', len(prontos), total, faixa=rotulo)
    for q in range(ini, fim + 1):
        if q in prontos:
            continue
        relogio.checa('render')
        sc.frame_set(q)
        p = TX.quadro_i(q - 1) if TX else None
        parcial = _barra(os.path.join(pdir, 'f_%05d.parcial.png' % q))
        tq = time.perf_counter()
        renderiza_quadro(parcial, q)
        os.replace(parcial, os.path.join(pdir, FX.nome_quadro(q)))        # o nome final so existe com o quadro inteiro
        dt = time.perf_counter() - tq
        detalhe['por_quadro_s'].append(round(dt, 2))
        glitch.discard(q)
        if p and p.get('glitch_on'):
            glitch.add(q)
        est.update(feitos=est['feitos'] + 1, render_s=est['render_s'] + dt, glitch_quadros=sorted(glitch))
        FX.grava_estado(pdir, est)
        zprogress('rendering', est['feitos'], total, faixa=rotulo)
    v02 = sp['schema'] in J.SCHEMAS_V02
    est.update(status=FX.OK, meta=dict(
        schema=J.SCHEMA_RESULT_V02 if v02 else J.SCHEMA_RESULT, v02=v02, template=tpl['id'], motor=sp['motor'], blender=bpy.app.version_string, git=git,
        texto=TX.info() if TX else None, grade=info_grade, analise=caminho_analise,
        timings=dict(analysis=tm['analysis'], build=tm['build'], render=est['render_s'], encode=0.0),
        quadro_mediana_s=float(np.median(detalhe['por_quadro_s'])) if detalhe['por_quadro_s'] else None,
        total_s=round(time.perf_counter() - T_INICIO, 2)))
    FX.grava_estado(pdir, est)
    info = {k: est[k] for k in ('ini', 'fim', 'nf', 'fps', 'w', 'h', 'audio', 't0', 'mux_audio', 'marca', 'job_id', 'reaproveitados', 'tentativas')}
    print('ZFAIXA ' + json.dumps(dict(info, pasta=pdir, renderizados=total - est['reaproveitados'], render_s=round(est['render_s'], 2))), flush=True)
    os._exit(0)


# ---------------------------------------------------------------- principal
def git_sha():
    try:
        return subprocess.run(['git', '-C', J.ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, timeout=10).stdout.strip() or 'unknown'
    except Exception:
        return 'unknown'


def escreve_resultado(pasta, corpo):
    os.makedirs(pasta, exist_ok=True)
    p = _barra(os.path.join(pasta, 'result.json'))
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(corpo, f, ensure_ascii=False, indent=2)
    return p


def _blender_cm():
    return _barra(os.path.join(bpy.utils.system_resource('DATAFILES'), 'colormanagement'))


def preparar_texto_grade(sp):
    """v0.2: confere arquivos (saida 3), normaliza o texto e prepara a config OCIO da grade (saida 2/3). Retorna (cfg_texto|None, info_grade|None)."""
    import grade_ocio as GO
    def err(m):
        raise JobErro('E_SPEC', m, J.SAIDA['validacao'])
    cfg, ig = None, None
    if sp.get('texto') is not None:
        import texto_fx_lib as TFL
        if achar_template(sp['template']['id']).get('familia') != 'ico_t1':
            err('texto: por enquanto so no ico_tunel (T1); os demais templates ainda nao tem integracao do texto')
        def ler(p):
            if not os.path.isfile(p):
                raise JobErro('E_MIDIA', 'receita do FX Lab nao encontrada: %s' % p, J.SAIDA['midia'])
            try:
                return json.load(open(p, encoding='utf-8'))
            except Exception as e:
                err('receita ilegivel: %s' % str(e)[:80])
        cfg = TFL.normaliza_texto(sp['texto'], err, ler)
        if sp.get('textos') is not None:
            import linhas_lib
            cfg['linhas'] = linhas_lib.normaliza_linhas(sp['textos'], err)
            if cfg.get('bolts'):
                err('receita.bolts nao e suportado com textos[]')
        if not os.path.isfile(cfg['texto']['fonte']):
            raise JobErro('E_MIDIA', 'fonte nao encontrada: %s' % cfg['texto']['fonte'], J.SAIDA['midia'])
    if sp.get('grade') is not None:
        try:
            ig = GO.preparar(sp['grade'], _blender_cm())
        except GO.GradeErro as e:
            raise JobErro('E_SPEC' if e.codigo == 'spec' else 'E_MIDIA', e.msg, J.SAIDA['validacao'] if e.codigo == 'spec' else J.SAIDA['midia'])
        ig['escopo'] = 'tudo'
    return cfg, ig


def aplica_grade(sc, ig):
    import grade_ocio as GO
    ativo = _barra(os.environ.get('OCIO', '')).lower()
    if ativo != ig['config'].lower():
        raise JobErro('E_RENDER', 'grade: OCIO ativo (%s) nao e a config do job (%s); use a auto-reexecucao (main) ou exporte OCIO antes de iniciar o Blender' % (os.environ.get('OCIO'), ig['config']), J.SAIDA['render'])
    vt = sc.view_settings.view_transform
    try:
        sc.view_settings.view_transform = vt + GO.SUFIXO_VIEW
    except Exception:
        raise JobErro('E_RENDER', 'grade: a view "%s" do template nao tem versao com LUT' % vt, J.SAIDA['render'])
    ig['view'] = sc.view_settings.view_transform
    zlog('grade %s (sha1 %s, forca %.2f): view "%s"' % (ig['tipo'], ig['sha1'][:10], ig['forca'], ig['view']))


def salva_projeto(sp, audio, t0, nf, faixa):
    """Dono, 21/12 e 23/12: todo video montado deixa UM .blend por projeto para conferir ou editar (projeto_lib). Render em partes: so a parte do quadro 1 salva
    (a cena e a mesma em todas). Falha aqui nao perde o render, mas aparece no registro como erro."""
    t = time.perf_counter()
    try:
        arq = PJ.destino(_barra(os.path.abspath(sp['saida']['pasta'])), sp['template']['id'], sp['kind'] != 'preview_stills')
        if not arq or (faixa and faixa[0] != 1): return
        arq = PJ.salva(arq, sp['formato'], audio, t0, nf)
        zlog('projeto do Blender: %s (%.0f MB, %.1fs)' % (arq, os.path.getsize(arq) / 1e6, time.perf_counter() - t))
    except Exception as e:
        zlog(traceback.format_exc()[-600:], 'warn'); zlog('PROJETO NAO SALVO: %s' % str(e)[:160], 'error')


def rodar(sp_bruto, caminho_spec):
    limite = float(os.environ.get('ZENTRAW_TIMEOUT_S', J.TIMEOUT_S))
    relogio = Relogio(limite)
    sp = validar(sp_bruto)
    if os.environ.get('ZENTRAW_FALHA_SIMULADA') == 'inesperado':      # so para testes: simula bug inesperado (saida 1)
        raise RuntimeError('falha inesperada simulada')
    pasta = _barra(os.path.abspath(sp['saida']['pasta']))
    os.makedirs(pasta, exist_ok=True)
    audio = _barra(sp['midia']['audio'])
    kind, fps = sp['kind'], sp['fps']
    cfg_texto, info_grade = None, None
    if sp.get('texto') is not None or sp.get('grade') is not None:
        cfg_texto, info_grade = preparar_texto_grade(sp)
    if kind != 'preview_stills':
        pasta = iniciar_parte(sp, pasta) or pasta          # render por faixa: tudo desta parte fica na pasta dela
    tm = dict(analysis=0.0, build=0.0, render=0.0, encode=0.0, per_frame_avg=0.0)
    saidas = dict(video=None, frames_dir=None, sheet=None, thumbs=[], analysis=None)
    detalhe = dict(por_etapa={}, por_quadro_s=[])
    PARCIAL['tm'] = tm
    nf = 0
    ico = achar_template(sp['template']['id']).get('familia') == 'ico_t1'       # T1/ANIM1: pipeline proprio (job_t1.py); a animacao nasce com a cena
    capa = CM.eh_capa(achar_template(sp['template']['id']))                     # familias capa_*: a animacao tambem nasce com a cena
    if capa:
        try:
            CM.dados(sp, achar_template(sp['template']['id']))                   # foto e kit conferidos antes da analise
        except CM.CapaErro as e:
            raise JobErro(e.codigo, e.msg, J.SAIDA['midia' if e.codigo == 'E_MIDIA' else 'validacao'])
    precisa_analise = kind != 'preview_stills' or ico or capa

    if precisa_analise or (sp.get('analise') or {}).get('path'):
        if not os.path.isfile(audio):
            raise JobErro('E_AUDIO', 'audio nao encontrado: %s' % audio, J.SAIDA['midia'])
        if not audio.lower().endswith(J.AUDIO_EXT):
            raise JobErro('E_AUDIO', 'extensao de audio nao suportada', J.SAIDA['midia'])
    # --- analise (so quando ha video; os estados de preview_stills usam canais fixos)
    caminho_analise = None
    if precisa_analise:
        caminho_analise, tm['analysis'], reus = resolver_analise(sp, pasta)
        saidas['analysis'] = caminho_analise; PARCIAL['analise'] = caminho_analise
        zlog('analise %s (%.1fs)' % ('reutilizada' if reus else 'gerada', tm['analysis']))
        t0, dur, total_audio = escolher_janela(sp, caminho_analise, fps)
        nf = max(1, int(round(dur * fps)))
        zlog('janela: t0=%.3fs dur=%.2fs (%d quadros a %d fps; audio total %.1fs)' % (t0, dur, nf, fps, total_audio))
    elif (sp.get('analise') or {}).get('path') and os.path.isfile(sp['analise']['path']):
        saidas['analysis'] = _barra(sp['analise']['path'])
    relogio.checa('analise')
    faixa = None
    if kind != 'preview_stills':
        try:
            faixa = ler_faixa(nf)       # opcional (ZENTRAW_FAIXA="ini:fim"): renderiza so esses quadros; junta_faixas.py monta o mp4
        except JobErro:
            cancelar_parte()
            raise

    env_seg = os.environ.get('ZENTRAW_SEGMENTO_S')           # so teste/ajuste: forca o caminho em segmentos com esse tamanho
    longo = kind != 'preview_stills' and not faixa and LG.eh_longo(nf, fps, env_seg)
    if longo and not os.environ.get('ZENTRAW_TIMEOUT_S'):
        relogio.limite = LG.limite_tempo(relogio.limite, nf)
    # --- montagem
    zprogress('building', 0, 1)
    t = time.perf_counter()
    S_ico = None
    if ico:
        import job_t1
        tpl = achar_template(sp['template']['id']); cam = C = K = None
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S_ico, _ctx, _rel = job_t1.montar(sp, os.path.dirname(caminho_analise), os.path.basename(caminho_analise)[:-len(J.ANALISE_SUFIXO)], audio, t0, nf, fps, pasta)
        zlog('ico_tunel: ouvido %s' % S_ico.ouvido)
        for k in (sp['template'].get('flags') or {}):
            zlog('flag "%s" ignorada (ico_tunel nao tem flags)' % k, 'warn')
        if sp['template'].get('paleta') or 'semente' in sp['template']:
            zlog('ico_tunel: paleta/semente fixas no T1 (ignoradas)', 'warn')
    elif capa:
        global POR_CIMA
        tpl = achar_template(sp['template']['id']); cam = C = K = None
        try:
            filme = CM.montar(sp, tpl, audio, caminho_analise, t0, nf, fps, pasta)
        except CM.CapaErro as e:
            raise JobErro(e.codigo, e.msg, J.SAIDA['midia' if e.codigo == 'E_MIDIA' else 'validacao'])
        POR_CIMA = filme.pos
        zlog('capa: %s; ouvido %s' % (filme.resumo(), filme.S.ouvido))
    else:
        tpl, cam, C, K = montar(sp)
    sc = bpy.context.scene
    tm['build'] = time.perf_counter() - t
    sc.frame_set(1)
    if info_grade:
        aplica_grade(sc, info_grade)
    zprogress('building', 1, 1)
    zlog('template %s montado em %.1fs (%s, %s, %d%% x %d amostras)' % (tpl['id'], tm['build'], sp['formato'], sp['motor'], sp['resolucao_pct'], sp['amostras']))
    relogio.checa('montagem')
    W = int(sc.render.resolution_x * sc.render.resolution_percentage / 100)
    H = int(sc.render.resolution_y * sc.render.resolution_percentage / 100)
    TX = None
    if cfg_texto is not None:
        import texto_fx_lib as TFL
        if cfg_texto.get('linhas'):
            cfg_texto.update(t0=t0, nf=nf)          # linhas em segundos do audio -> quadros do clipe
        TX = TFL.TextoVideo(cfg_texto, sc, W, H, fps, S_ico, pasta, lambda m: (_ for _ in ()).throw(JobErro('E_SPEC', m, J.SAIDA['validacao'])))
        zlog('texto: largura_rel pedida %.3f, efetiva %.3f (%d passos de folga); efeitos %s' % (TX.largura_pedida, TX.largura_efetiva, TX.passos, TX.info()['efeitos']))

    if ico or capa:
        salva_projeto(sp, audio, t0, nf, faixa)
    try:
        if kind == 'preview_stills':
            estados = sp.get('estados') or list(J.ESTADOS_PADRAO)
            pdir = _barra(os.path.join(pasta, 'estados')); os.makedirs(pdir, exist_ok=True)
            pngs = []
            t = time.perf_counter()
            q_est = job_t1.quadros_por_estado(S_ico, estados) if ico else filme.estados() if capa else {}
            if q_est:
                zlog('estados do %s (quadro da animacao): %s' % (tpl['id'], q_est))
            for n, est in enumerate(estados):
                relogio.checa('render')
                zprogress('rendering', n, len(estados))
                if q_est:
                    sc.frame_set(q_est[est])
                    if capa:
                        sc.camera = [m for m in sorted(sc.timeline_markers, key=lambda m: m.frame) if m.frame <= q_est[est]][-1].camera
                else:
                    K.estado(est); sc.frame_set(1)
                p = _barra(os.path.join(pdir, est + '.png'))
                if TX:
                    TX.quadro_i(q_est[est] - 1)
                tq = time.perf_counter(); renderiza_quadro(p); detalhe['por_quadro_s'].append(round(time.perf_counter() - tq, 2))
                pngs.append(p)
            zprogress('rendering', len(estados), len(estados))
            tm['render'] = time.perf_counter() - t
            tm['per_frame_avg'] = tm['render'] / len(estados)
            t = time.perf_counter()
            zprogress('encoding', 0, 1)
            saidas['sheet'] = _barra(os.path.join(pasta, 'folha_estados.png'))
            folha(pngs, saidas['sheet'])
            saidas['thumbs'] = miniaturas(pngs, pasta, 'thumb')
            zprogress('encoding', 1, 1)
            tm['encode'] = time.perf_counter() - t
            saidas['frames_dir'] = pdir
            nf = len(estados)
        else:
            if not ico and not capa:
                import job_anim
                ch, S = job_anim.sinais(os.path.dirname(caminho_analise), os.path.basename(caminho_analise)[:-len(J.ANALISE_SUFIXO)], fps, t0, nf, audio, pasta)
                tt = time.perf_counter()
                cortes = job_anim.animar(tpl, cam, ch, S, fps, t0, nf)
                zlog('animacao pronta em %.1fs; cortes: %s' % (time.perf_counter() - tt, cortes))
                tm['build'] += time.perf_counter() - tt
                salva_projeto(sp, audio, t0, nf, faixa)
            if faixa:
                renderizar_parte(sp, sc, TX, tpl, tm, relogio, info_grade, caminho_analise, faixa, nf, fps, W, H, audio, t0, detalhe)
            mp4 = _barra(os.path.join(pasta, sp['job_id'] + '.mp4'))
            fdir = _barra(os.path.join(pasta, 'frames'))
            if longo:           # render e encode por segmento; os PNGs de um segmento sao apagados antes do proximo
                t = time.perf_counter()
                rl = renderizar_longo(sp, sc, TX, caminho_analise, nf, fps, W, H, audio, t0, pasta, mp4, relogio, env_seg)
                tm['render'], enc_seg = rl['render_s'], rl['encode_s']
                detalhe['por_quadro_s'] = [round(x, 2) for x in rl['por_quadro_s']]
                detalhe['segmentos'] = dict(n=len(rl['segmentos']), reaproveitados=rl['reaproveitados_seg'], itens=rl['segmentos'])
                fdir = rl['dir'] + '/frames'
                zprogress('encoding', 0, 1)
                t = time.perf_counter()
            else:
                os.makedirs(fdir, exist_ok=True)
                t = time.perf_counter()
                for q in range(1, nf + 1):
                    relogio.checa('render')
                    sc.frame_set(q)
                    if TX:
                        TX.quadro_i(q - 1)
                    tq = time.perf_counter()
                    renderiza_quadro(_barra(os.path.join(fdir, 'f_%05d.png' % q)), q)
                    detalhe['por_quadro_s'].append(round(time.perf_counter() - tq, 2))
                    zprogress('rendering', q, nf)
                tm['render'] = time.perf_counter() - t
                enc_seg = 0.0
            tm['per_frame_avg'] = tm['render'] / nf
            # --- encode
            if not longo:
                t = time.perf_counter()
                zprogress('encoding', 0, 1)
                try:
                    encode(fdir, nf, fps, W, H, audio, t0, mp4, sp['saida']['mux_audio'], sp['saida']['marca_dagua'])
                except Exception as e:
                    raise JobErro('E_ENCODE', 'falha ao codificar o video: %s' % str(e)[:160], J.SAIDA['render'])
            if not os.path.isfile(mp4) or os.path.getsize(mp4) < 1000:
                raise JobErro('E_ENCODE', 'video nao gerado', J.SAIDA['render'])
            try:
                mp4_util.faststart(mp4)                          # moov no inicio: toca na web antes de baixar tudo
            except Exception as e:
                zlog('faststart falhou (video mantido): %s' % str(e)[:80], 'warn')
            info = mp4_util.inspeciona(mp4)
            detalhe['mp4'] = info
            vf = next((f for f in info.get('faixas', []) if f.get('tipo') == 'vide'), {})
            af = next((f for f in info.get('faixas', []) if f.get('tipo') == 'soun'), None)
            if vf.get('codec') != 'avc1' or vf.get('pix_fmt') != 'yuv420p' or (sp['saida']['mux_audio'] and not (af and af.get('codec') == 'mp4a')):
                raise JobErro('E_ENCODE', 'video fora do padrao web (H.264/yuv420p/AAC): %s' % json.dumps(info.get('faixas')), J.SAIDA['render'])
            zlog('mp4: %s %s %dx%d, %s, faststart=%s, %d bytes' % (vf.get('codec'), vf.get('pix_fmt'), vf.get('largura', 0), vf.get('altura', 0), (af or {}).get('codec', 'sem audio'), info.get('faststart'), info.get('bytes', 0)))
            zprogress('encoding', 1, 1)
            saidas['video'] = mp4
            # folha de quadros e miniaturas a partir dos quadros ja renderizados
            pngs = rl['amostras'] if longo else [_barra(os.path.join(fdir, 'f_%05d.png' % i)) for i in LG.amostras_folha(nf)]
            saidas['sheet'] = _barra(os.path.join(pasta, 'folha_quadros.png'))
            folha(pngs, saidas['sheet'])
            saidas['thumbs'] = miniaturas(pngs[:3], pasta, 'thumb')
            tm['encode'] = time.perf_counter() - t + enc_seg
            if os.environ.get('ZENTRAW_KEEP_FRAMES', '0') == '1':
                saidas['frames_dir'] = fdir
            else:
                shutil.rmtree(rl['dir'] if longo else fdir, ignore_errors=True)     # video pronto: os intermediarios nao sao mais necessarios
                saidas['frames_dir'] = None
    except JobErro:
        if os.environ.get('ZENTRAW_KEEP_FRAMES', '0') != '1':
            shutil.rmtree(os.path.join(pasta, 'frames'), ignore_errors=True)
        raise
    except Exception as e:
        if os.environ.get('ZENTRAW_KEEP_FRAMES', '0') != '1':
            shutil.rmtree(os.path.join(pasta, 'frames'), ignore_errors=True)
        zlog(traceback.format_exc()[-600:], 'warn')
        raise JobErro('E_RENDER', 'falha no render: %s' % str(e)[:160], J.SAIDA['render'])

    res = dict(schema=J.SCHEMA_RESULT, job_id=sp['job_id'], status='ok', error=None, outputs=saidas,
               timings_s={k: round(v, 3) for k, v in tm.items()},
               frames=dict(count=nf, width=W, height=H, fps=fps),
               engine=dict(blender=bpy.app.version_string, template=tpl['id'], motor=sp['motor'], git=git_sha()))
    if sp['schema'] in J.SCHEMAS_V02:                     # render_result.v0.2: campos novos (texto, grade), null quando nao usados
        res['schema'] = J.SCHEMA_RESULT_V02
        res['texto'] = TX.info() if TX else None
        res['grade'] = info_grade
    detalhe['total_s'] = round(time.perf_counter() - T_INICIO, 2)
    detalhe['por_quadro_s_primeiro'] = detalhe['por_quadro_s'][:1]
    if detalhe['por_quadro_s']:
        a = np.array(detalhe['por_quadro_s']); detalhe['quadro_mediana_s'] = float(np.median(a)); detalhe['quadro_max_s'] = float(a.max())
    detalhe['por_quadro_s'] = detalhe['por_quadro_s'][:5]
    with open(os.path.join(pasta, 'timings.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(timings_s=res['timings_s'], detalhe=detalhe), f, indent=2)
    return pasta, res


def reexec_se_grade(sp_bruto):
    """Grade (OCIO): o OCIO so e lido na partida do Blender. Se o spec tem grade e OCIO nao aponta para a config do job, gera a config e relanca o MESMO comando
    com OCIO definido (stdout herdado: ZPROGRESS/ZLOG/ZRESULT seguem iguais) e encerra com o codigo do filho."""
    if not (isinstance(sp_bruto, dict) and sp_bruto.get('schema') in J.SCHEMAS_V02 and sp_bruto.get('grade') is not None):
        return
    sp = validar(sp_bruto)
    _cfg, ig = preparar_texto_grade(dict(sp, texto=None))
    if _barra(os.environ.get('OCIO', '')).lower() == ig['config'].lower():
        return
    if os.environ.get('ZENTRAW_REEXEC') == '1':
        raise JobErro('E_RENDER', 'grade: OCIO nao pegou apos a reexecucao', J.SAIDA['render'])
    import subprocess
    zlog('grade: relancando o Blender com OCIO=%s (cache %s)' % (ig['config'], 'hit' if ig['cache_hit'] else 'miss'))
    sys.stdout.flush()
    rc = subprocess.run([bpy.app.binary_path] + sys.argv[1:], env=dict(os.environ, OCIO=ig['config'], ZENTRAW_REEXEC='1')).returncode
    sys.stdout.flush(); os._exit(rc)


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kv = dict(x.split('=', 1) for x in a if '=' in x)
    pasta_erro, job_id, sp_bruto = None, 'unknown', None
    try:
        if 'spec' not in kv:
            raise JobErro('E_SPEC', 'uso: -- spec=<ABS>/spec.json', J.SAIDA['validacao'])
        try:
            sp_bruto = json.load(open(kv['spec'], encoding='utf-8'))
        except Exception as e:
            raise JobErro('E_SPEC', 'spec ilegivel: %s' % str(e)[:120], J.SAIDA['validacao'])
        if isinstance(sp_bruto, dict):
            job_id = sp_bruto.get('job_id') if isinstance(sp_bruto.get('job_id'), str) else 'unknown'
            s = sp_bruto.get('saida')
            if isinstance(s, dict) and isinstance(s.get('pasta'), str) and os.path.isabs(s['pasta']):
                pasta_erro = s['pasta']
        reexec_se_grade(sp_bruto)
        pasta, res = rodar(sp_bruto, kv['spec'])
        p = escreve_resultado(pasta, res)
        _emit('ZRESULT', dict(status='ok', result=p))
        sys.stdout.flush(); os._exit(J.SAIDA['ok'])
    except JobErro as e:
        _falha(e.codigo, e.msg, e.saida, job_id, pasta_erro, sp_bruto if isinstance(sp_bruto, dict) else None)
    except Exception as e:
        sys.stderr.write(traceback.format_exc())
        _falha('E_UNEXPECTED', str(e)[:200], J.SAIDA['inesperado'], job_id, pasta_erro, sp_bruto if isinstance(sp_bruto, dict) else None)


def _falha(codigo, msg, saida, job_id, pasta_erro, sp):
    """Grava result.json de erro (conforme contracts/README.md secao 3), emite ZERROR e encerra com o codigo do contrato."""
    sp = sp or {}
    tpl = (sp.get('template') or {}).get('id') if isinstance(sp.get('template'), dict) else None
    fps = sp.get('fps') if sp.get('fps') in (24, 25, 30) else 0
    tm = PARCIAL.get('tm') or dict(analysis=0.0, build=0.0, render=0.0, encode=0.0, per_frame_avg=0.0)
    corpo = dict(schema=J.SCHEMA_RESULT, job_id=job_id, status='error', error=dict(code=codigo, message=msg),
                 outputs=dict(video=None, frames_dir=None, sheet=None, thumbs=[], analysis=PARCIAL.get('analise')),
                 timings_s={k: round(float(v), 3) for k, v in tm.items()},
                 frames=dict(count=0, width=0, height=0, fps=fps),
                 engine=dict(blender=bpy.app.version_string, template=tpl, motor=sp.get('motor') if sp.get('motor') in ('EEVEE', 'CYCLES') else None, git=git_sha()))
    if PARTE:                                   # falha de UMA parte: o erro fica na pasta dela (o job segue retomavel)
        pasta_erro = PARTE['pasta']
        try:
            FX.grava_estado(pasta_erro, dict(PARTE['estado'], status=FX.ERRO, erro=corpo['error']))
        except OSError:
            pass
    if pasta_erro:
        try:
            escreve_resultado(pasta_erro, corpo)
        except Exception:
            pass
    _emit('ZERROR', dict(code=codigo, msg=msg))
    sys.stdout.flush(); os._exit(saida)


if __name__ == '__main__':
    main()
