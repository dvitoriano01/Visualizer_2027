# Render por faixa: pasta e estado de cada parte, retomada e conferencia antes da juncao. So biblioteca padrao (sem bpy): testavel fora do Blender.
# Situacao de um job em partes:  python faixas_lib.py <saida.pasta>
#   <saida.pasta>/partes/<ini>_<fim>/{faixa.json, f_00001.png...}
import hashlib, json, os, re, struct, sys, time, zlib

ARQ_ESTADO = 'faixa.json'
PREPARANDO, RENDERIZANDO, OK, ERRO = 'preparando', 'renderizando', 'ok', 'erro'


def faixa_texto(v):
    """"ini:fim" -> (ini, fim) ou None se a forma for invalida (o total de quadros e conferido depois, pelo motor)."""
    m = re.fullmatch(r'(\d+):(\d+)', (v or '').strip())
    if not m or not (1 <= int(m.group(1)) <= int(m.group(2))):
        return None
    return int(m.group(1)), int(m.group(2))


def pasta_parte(pasta_job, ini, fim):
    return '%s/partes/%05d_%05d' % (str(pasta_job).replace('\\', '/').rstrip('/'), ini, fim)


def nome_quadro(q):
    return 'f_%05d.png' % q


# ---------------------------------------------------------------- estado
def le_estado(pasta):
    try:
        with open(os.path.join(pasta, ARQ_ESTADO), encoding='utf-8') as f:
            e = json.load(f)
        return e if isinstance(e, dict) else None
    except (OSError, ValueError):
        return None


def grava_estado(pasta, estado):
    """Grava por troca atomica (quem le nunca ve arquivo pela metade). No Windows o rename falha se um leitor esta com o arquivo aberto: repete."""
    os.makedirs(pasta, exist_ok=True)
    estado['atualizado_em'] = round(time.time(), 2)
    alvo = os.path.join(pasta, ARQ_ESTADO); tmp = '%s.%d.tmp' % (alvo, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(estado, f, ensure_ascii=False)
    for k in range(10):
        try:
            os.replace(tmp, alvo)
            return estado
        except PermissionError:
            time.sleep(0.02 * (k + 1))
    os.replace(tmp, alvo)
    return estado


# ---------------------------------------------------------------- quadros
def png_valido(caminho, w=None, h=None):
    """PNG inteiro (assinatura, CRC de cada bloco, IEND no fim) e, se pedido, do tamanho certo. Um quadro cortado por queda reprova."""
    try:
        with open(caminho, 'rb') as f:
            b = f.read()
    except OSError:
        return False
    if b[:8] != b'\x89PNG\r\n\x1a\n':
        return False
    i, primeiro = 8, True
    while i + 12 <= len(b):
        n = struct.unpack('>I', b[i:i + 4])[0]; tipo = b[i + 4:i + 8]; fim = i + 12 + n
        if fim > len(b) or zlib.crc32(b[i + 4:fim - 4]) != struct.unpack('>I', b[fim - 4:fim])[0]:
            return False
        if primeiro:
            if tipo != b'IHDR' or n != 13:
                return False
            lw, lh = struct.unpack('>II', b[i + 8:i + 16])
            if (w and lw != w) or (h and lh != h):
                return False
            primeiro = False
        if tipo == b'IEND':
            return fim == len(b)
        i = fim
    return False


def quadros_prontos(pasta, ini, fim, w=None, h=None):
    return [q for q in range(ini, fim + 1) if png_valido(os.path.join(pasta, nome_quadro(q)), w, h)]


def apaga_quadros(pasta):
    """Remove os quadros (e restos .parcial.png) de uma parte cujo pedido mudou. So arquivos f_NNNNN*.png."""
    n = 0
    for nome in (os.listdir(pasta) if os.path.isdir(pasta) else []):
        if re.fullmatch(r'f_\d{5}(\.parcial)?\.png', nome):
            os.remove(os.path.join(pasta, nome)); n += 1
    return n


# ---------------------------------------------------------------- assinatura do pedido
def sha_arquivo(caminho):
    h = hashlib.sha1()
    with open(caminho, 'rb') as f:
        for bloco in iter(lambda: f.read(1 << 20), b''):
            h.update(bloco)
    return h.hexdigest()


def sha_analise(caminho):
    """Conteudo da analise sem o nome do arquivo de origem: partes que analisaram o mesmo audio em pastas/maquinas diferentes batem."""
    with open(caminho, encoding='utf-8') as f:
        j = json.load(f)
    if isinstance(j.get('source'), dict):
        j['source'].pop('filename', None)
    return hashlib.sha1(json.dumps(j, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def _arquivo(v):
    return sha_arquivo(v) if isinstance(v, str) and os.path.isfile(v) else v


def sha_motor(raiz, pastas, ignora=()):
    """Identidade do motor pelo conteudo dos arquivos (CRLF = LF nos textos), nao pelo commit."""
    h = hashlib.sha1()
    for pasta in pastas:
        base = os.path.join(raiz, pasta)
        for d, subs, nomes in os.walk(base):
            subs[:] = sorted(s for s in subs if s != '__pycache__')
            for n in sorted(nomes):
                if n.startswith(tuple(ignora)) or n.endswith(('.pyc', '.md')):
                    continue
                p = os.path.join(d, n)
                with open(p, 'rb') as f:
                    dado = f.read()
                if n.endswith(('.py', '.json', '.sh', '.mjs', '.txt')):
                    dado = dado.replace(b'\r\n', b'\n')
                h.update(os.path.relpath(p, raiz).replace('\\', '/').encode('utf-8') + b'\0' + hashlib.sha1(dado).digest())
    return h.hexdigest()


def assinatura(spec, extra):
    """Identidade do que sera renderizado, SEM o que muda de maquina para maquina (pastas) e sem a faixa: todas as partes de um job tem a mesma.
    Arquivos citados no spec entram pelo CONTEUDO; `extra` traz o que o motor resolveu (nf, fps, w, h, t0, analise, versao...)."""
    s = json.loads(json.dumps(spec))
    s.get('saida', {}).pop('pasta', None)
    s.pop('analise', None)                              # o conteudo da analise vem em extra
    for k, v in list((s.get('midia') or {}).items()):
        s['midia'][k] = _arquivo(v)
    tx = s.get('texto') or {}
    for bloco, chave in (('receita', 'path'), ('fonte', 'arquivo')):
        if isinstance(tx.get(bloco), dict) and tx[bloco].get(chave):
            tx[bloco][chave] = _arquivo(tx[bloco][chave])
    lut = (s.get('grade') or {}).get('lut')
    if isinstance(lut, dict) and lut.get('arquivo'):
        lut['arquivo'] = _arquivo(lut['arquivo'])
    return hashlib.sha1(json.dumps([s, extra], sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


# ---------------------------------------------------------------- conjunto de partes
def achar_partes(pasta_job):
    base = os.path.join(pasta_job, 'partes')
    if not os.path.isdir(base):
        return []
    return [(base + '/' + n).replace('\\', '/') for n in sorted(os.listdir(base)) if os.path.isfile(os.path.join(base, n, ARQ_ESTADO))]


def _intervalos(qs):
    """[1,2,3,7,8] -> ['1:3', '7:8']"""
    out, a = [], None
    for i, q in enumerate(qs):
        a = q if a is None else a
        if i + 1 == len(qs) or qs[i + 1] != q + 1:
            out.append('%d:%d' % (a, q)); a = None
    return out


def situacao(pasta_job, pastas=None):
    """Progresso por parte e do job. `falta` = faixas sem parte 'ok'."""
    partes, nf, cobertos = [], 0, set()
    for p in (pastas or achar_partes(pasta_job)):
        e = le_estado(p)
        if not e:
            partes.append(dict(pasta=p, status='sem_estado', feitos=0, total=0)); continue
        nf = max(nf, int(e.get('nf') or 0))
        if e.get('status') == OK:
            cobertos.update(range(e['ini'], e['fim'] + 1))
        partes.append(dict(pasta=p, ini=e.get('ini'), fim=e.get('fim'), status=e.get('status'), feitos=e.get('feitos', 0), total=e.get('total', 0),
                           tentativas=e.get('tentativas'), erro=e.get('erro'), parado_ha_s=round(max(0.0, time.time() - e.get('atualizado_em', 0)), 1)))
    feitos = set(cobertos)
    for x in partes:
        if x['status'] != OK and x.get('ini'):
            feitos.update(range(x['ini'], x['ini'] + x['feitos']))          # aproximado: quadros contados, nao conferidos
    return dict(nf=nf, feitos=len(feitos), prontos=len(cobertos), falta=_intervalos([q for q in range(1, nf + 1) if q not in cobertos]), partes=partes)


def confere_partes(pastas):
    """-> (partes_ordenadas [(estado, pasta)], problemas [str]). Sem problemas = pode juntar. Parte nao concluida cujo intervalo outras partes 'ok'
    ja cobrem (retomada com outra divisao) e ignorada."""
    lidas, problemas = [], []
    for p in pastas:
        e = le_estado(p)
        if not e or not all(k in e for k in ('ini', 'fim', 'status')):
            problemas.append('sem faixa.json legivel em %s' % p)
        else:
            lidas.append((e, p))
    cobertos = set()
    for e, _ in lidas:
        if e['status'] == OK:
            cobertos.update(range(e['ini'], e['fim'] + 1))
    boas = sorted([(e, p) for e, p in lidas if e['status'] == OK], key=lambda x: x[0]['ini'])
    for e, p in lidas:
        if e['status'] != OK and not all(q in cobertos for q in range(e['ini'], e['fim'] + 1)):
            er = e.get('erro') or {}
            problemas.append('parte %d:%d com status %s (%d/%d)%s: rode de novo com ZENTRAW_FAIXA=%d:%d' % (
                e['ini'], e['fim'], e['status'], e.get('feitos', 0), e.get('total', 0), (', %s %s' % (er.get('code'), er.get('message'))) if er else '', e['ini'], e['fim']))
    if not boas:
        problemas.append('nenhuma parte concluida')
        return [], problemas
    ref = boas[0][0]; prox = 1
    for e, p in boas:
        if e.get('assinatura') != ref.get('assinatura'):
            problemas.append('parte %d:%d foi renderizada com outro pedido (spec, midia, analise ou versao do motor): %s' % (e['ini'], e['fim'], p))
        if e['ini'] > prox:
            problemas.append('faltam os quadros %d:%d' % (prox, e['ini'] - 1))
        elif e['ini'] < prox:
            problemas.append('faixas sobrepostas no quadro %d' % e['ini'])
        prox = max(prox, e['fim'] + 1)
    if prox <= ref['nf']:
        problemas.append('faltam os quadros %d:%d' % (prox, ref['nf']))
    if not problemas:
        for e, p in boas:
            ruins = [q for q in range(e['ini'], e['fim'] + 1) if not png_valido(os.path.join(p, nome_quadro(q)), e.get('w'), e.get('h'))]
            if ruins:
                problemas.append('quadros ausentes ou corrompidos em %s: %s (rode de novo com ZENTRAW_FAIXA=%d:%d)' % (p, ', '.join(_intervalos(ruins)), e['ini'], e['fim']))
    return boas, problemas


def resultado_junto(partes, outputs, encode_s, git, erro=None):
    """render_result do job inteiro a partir do estado das partes. Tempos = SOMA das partes (tempo de maquina, nao de parede)."""
    ref = partes[0][0]; m = ref['meta']
    soma = lambda k: sum((e.get('meta', {}).get('timings') or {}).get(k, 0.0) for e, _ in partes)
    tm = dict(analysis=soma('analysis'), build=soma('build'), render=soma('render'), encode=encode_s, per_frame_avg=0.0)
    tm['per_frame_avg'] = tm['render'] / ref['nf']
    res = dict(schema=m['schema'], job_id=ref['job_id'], status='ok', error=erro, outputs=outputs,
               timings_s={k: round(v, 3) for k, v in tm.items()},
               frames=dict(count=ref['nf'], width=ref['w'], height=ref['h'], fps=ref['fps']),
               engine=dict(blender=m['blender'], template=m['template'], motor=m['motor'], git=git))
    if m.get('v02'):
        tx = dict(m['texto']) if m.get('texto') else None
        if tx is not None:                              # contagem por quadro: soma das partes
            tx['glitch_quadros_ativos'] = len({q for e, _ in partes for q in e.get('glitch_quadros', [])})
        res['texto'] = tx
        res['grade'] = m.get('grade')
    return res


if __name__ == '__main__':
    print(json.dumps(situacao(sys.argv[1]), ensure_ascii=False, indent=1))
