# Junta segmentos MP4 (mesmo encoder/resolucao/fps) SEM reencodar, em Python puro (sem ffmpeg): copia as amostras de video de cada
# segmento, na ordem, e a faixa de audio de um arquivo unico (o audio do clipe inteiro, para nao haver estalo nas emendas).
# Saida ja em faststart (moov antes de mdat). Uso: junta(['seg1.mp4', 'seg2.mp4'], 'audio.mp4' ou None, 'saida.mp4')
#   python mp4_concat.py <saida.mp4> <audio.mp4|-> <seg1.mp4> <seg2.mp4> ...
import struct, os, sys
import mp4_util as M

BLOCO_S = 0.5                      # intercalacao video/audio dentro do mdat
CONTEINERES = ('moov', 'trak', 'mdia', 'minf', 'stbl', 'edts')


class ErroConcat(Exception):
    pass


def _le(caminho):
    """-> (moov: bytes da caixa inteira, ftyp: bytes). Le so o que precisa (os segmentos podem ser grandes)."""
    ftyp = moov = None
    total = os.path.getsize(caminho)
    with open(caminho, 'rb') as f:
        pos = 0
        while pos + 8 <= total:
            f.seek(pos); cab = f.read(16)
            tam, tipo = struct.unpack('>I4s', cab[:8])
            if tam == 1:
                tam = struct.unpack('>Q', cab[8:16])[0]
            elif tam == 0:
                tam = total - pos
            if tam < 8 or pos + tam > total:
                raise ErroConcat('MP4 truncado: %s' % caminho)
            if tipo in (b'moov', b'ftyp'):
                f.seek(pos); d = f.read(tam)
                if tipo == b'moov':
                    moov = d
                else:
                    ftyp = d
            pos += tam
    if moov is None:
        raise ErroConcat('MP4 sem moov: %s' % caminho)
    return moov, ftyp


def _filhos(b, ini, fim):
    return [(t, b[i:i + tam], cab) for t, i, tam, cab in M._caixas(b, ini, fim)]


def _caixa(tipo, corpo):
    if len(corpo) + 8 > 0xFFFFFFFF:
        raise ErroConcat('caixa %s grande demais' % tipo)
    return struct.pack('>I4s', len(corpo) + 8, tipo.encode('latin1')) + corpo


def _acha(b, caminho):
    """Caixa completa (bytes) em `caminho` a partir do CORPO de b (caixa inteira). None se nao existir."""
    atual = b
    for t in caminho:
        achada = next((x for tipo, x, _c in _filhos(atual, 8, len(atual)) if tipo == t), None)
        if achada is None:
            return None
        atual = achada
    return atual


def _sem_btrt(stsd):
    """stsd de video sem a caixa btrt (taxa media: muda de segmento para segmento e nao afeta a decodificacao)."""
    entrada = stsd[16:16 + struct.unpack_from('>I', stsd, 16)[0]]
    corpo, filhos = entrada[8:86], b''.join(x for t, x, _c in _filhos(entrada, 86, len(entrada)) if t != 'btrt')
    return _caixa('stsd', stsd[8:16] + _caixa(entrada[4:8].decode('latin1'), corpo + filhos))


def _u32s(box, pos, n):
    return list(struct.unpack_from('>%dI' % n, box, pos))


def le_faixa(caminho, tipo_hdlr):
    """Faixa 'vide' ou 'soun' de um MP4 -> dict com as tabelas expandidas por amostra. None se nao houver."""
    moov, _ftyp = _le(caminho)
    for t, trak, _c in _filhos(moov, 8, len(moov)):
        if t != 'trak':
            continue
        hdlr = _acha(trak, ['mdia', 'hdlr'])
        if not hdlr or hdlr[16:20].decode('latin1') != tipo_hdlr:
            continue
        stbl = _acha(trak, ['mdia', 'minf', 'stbl'])
        cx = {tipo: x for tipo, x, _c in _filhos(stbl, 8, len(stbl))}
        for nec in ('stsd', 'stts', 'stsc', 'stsz'):
            if nec not in cx:
                raise ErroConcat('faixa %s sem %s: %s' % (tipo_hdlr, nec, caminho))
        uniforme, n = _u32s(cx['stsz'], 12, 2)
        tams = [uniforme] * n if uniforme else _u32s(cx['stsz'], 20, n)
        deltas = []
        for k in range(_u32s(cx['stts'], 12, 1)[0]):
            c, d = _u32s(cx['stts'], 16 + 8 * k, 2); deltas += [d] * c
        ctts = None
        if 'ctts' in cx:
            ctts = []
            sinal = 'i' if cx['ctts'][8] == 1 else 'I'
            for k in range(_u32s(cx['ctts'], 12, 1)[0]):
                c = _u32s(cx['ctts'], 16 + 8 * k, 1)[0]; o = struct.unpack_from('>' + sinal, cx['ctts'], 20 + 8 * k)[0]
                ctts += [o] * c
        chaves = None
        if 'stss' in cx:
            chaves = [x - 1 for x in _u32s(cx['stss'], 16, _u32s(cx['stss'], 12, 1)[0])]
        if 'co64' in cx:
            m = _u32s(cx['co64'], 12, 1)[0]; blocos = list(struct.unpack_from('>%dQ' % m, cx['co64'], 16))
        elif 'stco' in cx:
            blocos = _u32s(cx['stco'], 16, _u32s(cx['stco'], 12, 1)[0])
        else:
            raise ErroConcat('faixa %s sem stco/co64: %s' % (tipo_hdlr, caminho))
        ent = [_u32s(cx['stsc'], 16 + 12 * k, 3) for k in range(_u32s(cx['stsc'], 12, 1)[0])]
        offs, i = [], 0
        for c, base in enumerate(blocos, 1):
            por = next(e[1] for e in reversed(ent) if e[0] <= c)
            p = base
            for _ in range(por):
                if i >= n:
                    break
                offs.append(p); p += tams[i]; i += 1
        if len(offs) != n or len(deltas) != n or (ctts is not None and len(ctts) != n):
            raise ErroConcat('tabelas de amostras inconsistentes: %s' % caminho)
        mdhd = _acha(trak, ['mdia', 'mdhd'])
        escala = _u32s(mdhd, 28 if mdhd[8] == 1 else 20, 1)[0]
        media_t = 0
        elst = _acha(trak, ['edts', 'elst'])
        if elst:
            if _u32s(elst, 12, 1)[0] != 1:
                raise ErroConcat('lista de edicao com mais de uma entrada: %s' % caminho)
            media_t = struct.unpack_from('>q' if elst[8] == 1 else '>i', elst, 24 if elst[8] == 1 else 20)[0]
            if media_t < 0:
                raise ErroConcat('edicao vazia (atraso inicial) nao suportada: %s' % caminho)
        return dict(arquivo=caminho, moov=moov, trak=trak, stsd=_sem_btrt(cx['stsd']) if tipo_hdlr == 'vide' else cx['stsd'], extras=[cx[k] for k in ('sgpd', 'sbgp') if k in cx], tams=tams,
                    offs=offs, deltas=deltas, ctts=ctts, chaves=chaves, escala=escala, media_t=media_t)
    return None


def _rle(seq):
    out = []
    for v in seq:
        if out and out[-1][1] == v:
            out[-1][0] += 1
        else:
            out.append([1, v])
    return out


def _tabelas(faixa, por_bloco, offsets):
    """stbl novo a partir das amostras concatenadas; por_bloco/offsets = amostras e posicao de cada chunk no arquivo final."""
    n = len(faixa['tams'])
    b = faixa['stsd']
    st = _rle(faixa['deltas'])
    b += _caixa('stts', struct.pack('>II', 0, len(st)) + b''.join(struct.pack('>II', c, v) for c, v in st))
    if faixa['ctts'] is not None:
        ct = _rle(faixa['ctts'])
        neg = any(v < 0 for _c, v in ct)
        b += _caixa('ctts', struct.pack('>II', 0x01000000 if neg else 0, len(ct)) + b''.join(struct.pack('>Ii' if neg else '>II', c, v) for c, v in ct))
    if faixa['chaves'] is not None:
        b += _caixa('stss', struct.pack('>II', 0, len(faixa['chaves'])) + struct.pack('>%dI' % len(faixa['chaves']), *[k + 1 for k in faixa['chaves']]))
    ent = []
    for c, por in enumerate(por_bloco, 1):
        if not ent or ent[-1][1] != por:
            ent.append((c, por))
    b += _caixa('stsc', struct.pack('>II', 0, len(ent)) + b''.join(struct.pack('>III', c, por, 1) for c, por in ent))
    b += _caixa('stsz', struct.pack('>III', 0, 0, n) + struct.pack('>%dI' % n, *faixa['tams']))
    if offsets and max(offsets) > 0xFFFFFFFF:
        b += _caixa('co64', struct.pack('>II', 0, len(offsets)) + struct.pack('>%dQ' % len(offsets), *offsets))
    else:
        b += _caixa('stco', struct.pack('>II', 0, len(offsets)) + struct.pack('>%dI' % len(offsets), *offsets))
    b += b''.join(faixa['extras'])
    return _caixa('stbl', b)


def _dur_caixa(box, pos0, pos1, valor):
    """Grava a duracao numa caixa mvhd/tkhd/mdhd (versao 0 em pos0 = 32 bits; versao 1 em pos1 = 64 bits)."""
    d = bytearray(box)
    if d[8] == 1:
        struct.pack_into('>Q', d, pos1, valor)
    else:
        if valor > 0xFFFFFFFF:
            raise ErroConcat('duracao grande demais para a caixa de 32 bits')
        struct.pack_into('>I', d, pos0, valor)
    return bytes(d)


def _monta_trak(faixa, stbl, id_faixa, esc_filme):
    dur_media = sum(faixa['deltas'])
    dur_filme = int(round((dur_media - faixa['media_t']) * esc_filme / faixa['escala']))
    saida = b''
    for t, x, _c in _filhos(faixa['trak'], 8, len(faixa['trak'])):
        if t == 'tkhd':
            d = bytearray(x)
            struct.pack_into('>I', d, 28 if d[8] == 1 else 20, id_faixa)
            saida += _dur_caixa(bytes(d), 28, 36, dur_filme)
            saida += _caixa('edts', _caixa('elst', struct.pack('>IIIiI', 0, 1, dur_filme, faixa['media_t'], 0x00010000)))
        elif t == 'edts':
            continue
        elif t == 'mdia':
            corpo = b''
            for t2, y, _c2 in _filhos(x, 8, len(x)):
                if t2 == 'mdhd':
                    corpo += _dur_caixa(y, 24, 32, dur_media)
                elif t2 == 'minf':
                    corpo += _caixa('minf', b''.join(stbl if t3 == 'stbl' else z for t3, z, _c3 in _filhos(y, 8, len(y))))
                else:
                    corpo += y
            saida += _caixa('mdia', corpo)
        else:
            saida += x
    return _caixa('trak', saida), dur_filme


def _blocos(faixa, indice):
    """Grupos de amostras consecutivas de ~BLOCO_S -> [(tempo_s, indice_da_faixa, primeira, n)]."""
    out, t, ini = [], 0, 0
    lim = BLOCO_S * faixa['escala']; acum = 0
    for i, d in enumerate(faixa['deltas']):
        acum += d
        if acum >= lim or i == len(faixa['deltas']) - 1:
            out.append((t / faixa['escala'], indice, ini, i + 1 - ini)); t += acum; ini = i + 1; acum = 0
    return out


def junta(segmentos, audio, saida):
    """Concatena o video de `segmentos` e, se `audio`, a faixa de som desse arquivo. -> dict(amostras_video, duracao_s, bytes)."""
    if not segmentos:
        raise ErroConcat('nenhum segmento')
    partes = []
    for s in segmentos:
        f = le_faixa(s, 'vide')
        if f is None:
            raise ErroConcat('segmento sem video: %s' % s)
        partes.append(f)
    ref = partes[0]
    for p in partes[1:]:
        if p['stsd'] != ref['stsd'] or p['escala'] != ref['escala'] or p['media_t'] != ref['media_t']:
            raise ErroConcat('segmento com parametros de video diferentes do primeiro (encoder/resolucao/fps): %s' % p['arquivo'])
    v = dict(ref, tams=[], deltas=[], ctts=None if all(p['ctts'] is None for p in partes) else [], chaves=None if all(p['chaves'] is None for p in partes) else [])
    origem = []                                    # (arquivo, offset) por amostra de video
    for p in partes:
        base, n = len(v['tams']), len(p['tams'])
        v['tams'] += p['tams']; v['deltas'] += p['deltas']
        origem += [(p['arquivo'], o) for o in p['offs']]
        if v['ctts'] is not None:
            v['ctts'] += p['ctts'] if p['ctts'] is not None else [0] * n
        if v['chaves'] is not None:
            v['chaves'] += [base + k for k in (p['chaves'] if p['chaves'] is not None else range(n))]
    v['extras'] = []
    faixas, origens = [v], [origem]
    if audio:
        a = le_faixa(audio, 'soun')
        if a is None:
            raise ErroConcat('arquivo de audio sem faixa de som: %s' % audio)
        faixas.append(a); origens.append([(a['arquivo'], o) for o in a['offs']])

    ordem = sorted([b for k, f in enumerate(faixas) for b in _blocos(f, k)], key=lambda b: (b[0], b[1]))
    tam_dados = sum(sum(f['tams']) for f in faixas)
    moov0, ftyp = _le(ref['arquivo'])
    ftyp = ftyp or _caixa('ftyp', b'isom\x00\x00\x02\x00isomiso2avc1mp41')
    mvhd = _acha(moov0, ['mvhd'])
    esc_filme = _u32s(mvhd, 28 if mvhd[8] == 1 else 20, 1)[0]
    grande = tam_dados + 64 > 0xFFFFFFFF
    cab_mdat = struct.pack('>I4sQ', 1, b'mdat', tam_dados + 16) if grande else struct.pack('>I4s', tam_dados + 8, b'mdat')

    def monta_moov(inicio):
        por_bloco = [[] for _ in faixas]; offs = [[] for _ in faixas]; pos = inicio
        for _t, k, i, n in ordem:
            por_bloco[k].append(n); offs[k].append(pos); pos += sum(faixas[k]['tams'][i:i + n])
        traks, durs = [], []
        for k, f in enumerate(faixas):
            x, d = _monta_trak(f, _tabelas(f, por_bloco[k], offs[k]), k + 1, esc_filme)
            traks.append(x); durs.append(d)
        cab = bytearray(_dur_caixa(mvhd, 24, 32, max(durs)))
        struct.pack_into('>I', cab, len(cab) - 4, len(faixas) + 1)          # next_track_ID
        return _caixa('moov', bytes(cab) + b''.join(traks)), max(durs) / esc_filme

    # o tamanho do moov nao depende dos valores de offset (so de 32/64 bits): mede com uma base alta do mesmo tipo e monta de novo
    base_teste = 0x100000000 if grande else 0
    tam_moov = len(monta_moov(base_teste)[0])
    moov, duracao = monta_moov(len(ftyp) + tam_moov + len(cab_mdat))
    if len(moov) != tam_moov:
        raise ErroConcat('moov mudou de tamanho entre as passagens')
    tmp = saida + '.concat.tmp'
    abertos = {}
    try:
        with open(tmp, 'wb') as out:
            out.write(ftyp); out.write(moov); out.write(cab_mdat)
            for _t, k, i, n in ordem:
                for j in range(i, i + n):
                    arq, off = origens[k][j]
                    fh = abertos.get(arq)
                    if fh is None:
                        fh = abertos[arq] = open(arq, 'rb')
                    fh.seek(off); d = fh.read(faixas[k]['tams'][j])
                    if len(d) != faixas[k]['tams'][j]:
                        raise ErroConcat('amostra truncada em %s' % arq)
                    out.write(d)
        os.replace(tmp, saida)
    finally:
        for fh in abertos.values():
            fh.close()
        if os.path.exists(tmp):
            os.remove(tmp)
    return dict(amostras_video=len(v['tams']), duracao_s=round(duracao, 3), bytes=os.path.getsize(saida))


if __name__ == '__main__':
    a = sys.argv[1:]
    print(junta(a[2:], None if a[1] == '-' else a[1], a[0]))
