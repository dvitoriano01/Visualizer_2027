# Utilitarios de MP4 em Python puro (sem ffmpeg/ffprobe): inspecao (codec, perfil, croma, audio, faststart) e remux "faststart".
# Uso (Blender ou qualquer Python):  blender -b --factory-startup --python mp4_util.py -- inspeciona <mp4> | faststart <mp4>
# faststart: move a caixa 'moov' para antes de 'mdat' e corrige stco/co64 (o Blender grava o moov no FIM; players web so tocam apos baixar tudo).
import struct, os, sys, json


def _caixas(b, ini, fim):
    out = []
    while ini + 8 <= fim:
        tam, tipo = struct.unpack('>I4s', b[ini:ini + 8]); cab = 8
        if tam == 1:
            tam = struct.unpack('>Q', b[ini + 8:ini + 16])[0]; cab = 16
        elif tam == 0:
            tam = fim - ini
        if tam < cab:
            break
        out.append((tipo.decode('latin1'), ini, tam, cab))
        ini += tam
    return out


def _acha(b, ini, fim, caminho):
    """Primeira caixa em `caminho` (lista de tipos aninhados). Retorna (ini, tam, cab) ou None."""
    for t, i, tam, cab in _caixas(b, ini, fim):
        if t == caminho[0]:
            if len(caminho) == 1:
                return i, tam, cab
            r = _acha(b, i + cab, i + tam, caminho[1:])
            if r:
                return r
    return None


class _Bits:
    def __init__(self, d):
        self.d, self.p = d, 0

    def ler(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.d[self.p >> 3] >> (7 - (self.p & 7))) & 1); self.p += 1
        return v

    def ue(self):
        z = 0
        while self.ler(1) == 0:
            z += 1
        return (1 << z) - 1 + (self.ler(z) if z else 0)

    def se(self):
        k = self.ue()
        return (k + 1) // 2 if k % 2 else -(k // 2)


def _sps_croma(sps):
    """chroma_format_idc do SPS H.264 (sem o byte de cabecalho NAL). 1 = 4:2:0."""
    d = bytearray()
    i = 0
    while i < len(sps):                                  # remove bytes de prevencao de emulacao 00 00 03
        if i >= 2 and sps[i] == 3 and sps[i - 1] == 0 and sps[i - 2] == 0:
            i += 1; continue
        d.append(sps[i]); i += 1
    b = _Bits(bytes(d))
    perfil = b.ler(8); b.ler(8); b.ler(8); b.ue()
    if perfil in (100, 110, 122, 244, 44, 83, 86, 118, 128, 138, 139, 134, 135):
        return b.ue()
    return 1


def inspeciona(caminho):
    b = open(caminho, 'rb').read()
    topo = _caixas(b, 0, len(b))
    ordem = [t for t, *_ in topo]
    r = dict(arquivo=caminho, bytes=len(b), caixas_topo=ordem,
             faststart=('moov' in ordem and 'mdat' in ordem and ordem.index('moov') < ordem.index('mdat')))
    mo = next(((i, tam, cab) for t, i, tam, cab in topo if t == 'moov'), None)
    if not mo:
        r['erro'] = 'sem moov'; return r
    ini, fim = mo[0] + mo[2], mo[0] + mo[1]
    faixas = []
    for t, i, tam, cab in _caixas(b, ini, fim):
        if t != 'trak':
            continue
        hdlr = _acha(b, i + cab, i + tam, ['mdia', 'hdlr'])
        tipo = b[hdlr[0] + hdlr[2] + 8:hdlr[0] + hdlr[2] + 12].decode('latin1') if hdlr else '?'
        stsd = _acha(b, i + cab, i + tam, ['mdia', 'minf', 'stbl', 'stsd'])
        f = dict(tipo=tipo)
        if stsd:
            e0 = stsd[0] + stsd[2] + 8                      # apos versao/flags(4) + n_entradas(4)
            et, ei, etam, ecab = _caixas(b, e0, stsd[0] + stsd[1])[0]
            f['codec'] = et
            if et in ('avc1', 'avc3'):
                f['largura'], f['altura'] = struct.unpack('>HH', b[ei + 8 + 24:ei + 8 + 28])
                av = _acha(b, ei + 8 + 78, ei + etam, ['avcC'])
                if av:
                    c = av[0] + av[2]
                    f['perfil_idc'], f['nivel_idc'] = b[c + 1], b[c + 3]
                    nsps = b[c + 5] & 31
                    ln = struct.unpack('>H', b[c + 6:c + 8])[0]
                    sps = b[c + 8:c + 8 + ln]
                    f['croma_format_idc'] = _sps_croma(sps[1:])
                    f['pix_fmt'] = {0: 'gray', 1: 'yuv420p', 2: 'yuv422p', 3: 'yuv444p'}.get(f['croma_format_idc'], '?')
            elif et == 'mp4a':
                f['canais'] = struct.unpack('>H', b[ei + 8 + 16:ei + 8 + 18])[0]
                f['taxa'] = struct.unpack('>I', b[ei + 8 + 24:ei + 8 + 28])[0] >> 16
        mdhd = _acha(b, i + cab, i + tam, ['mdia', 'mdhd'])
        if mdhd:
            o = mdhd[0] + mdhd[2]
            ver = b[o]
            if ver == 0:
                esc, dur = struct.unpack('>II', b[o + 12:o + 20])
            else:
                esc, dur = struct.unpack('>IQ', b[o + 20:o + 32])
            f['duracao_s'] = round(dur / esc, 3)
        faixas.append(f)
    r['faixas'] = faixas
    return r


def _ajusta_offsets(b, ini, fim, delta):
    for t, i, tam, cab in _caixas(b, ini, fim):
        if t in ('trak', 'mdia', 'minf', 'stbl', 'edts'):
            _ajusta_offsets(b, i + cab, i + tam, delta)
        elif t == 'stco':
            n = struct.unpack('>I', b[i + cab + 4:i + cab + 8])[0]
            for k in range(n):
                p = i + cab + 8 + 4 * k
                b[p:p + 4] = struct.pack('>I', struct.unpack('>I', b[p:p + 4])[0] + delta)
        elif t == 'co64':
            n = struct.unpack('>I', b[i + cab + 4:i + cab + 8])[0]
            for k in range(n):
                p = i + cab + 8 + 8 * k
                b[p:p + 8] = struct.pack('>Q', struct.unpack('>Q', b[p:p + 8])[0] + delta)


def faststart(caminho):
    """Reescreve o MP4 com moov antes de mdat. Retorna True se alterou, False se ja era faststart. Atomico (tmp + replace)."""
    b = bytearray(open(caminho, 'rb').read())
    topo = _caixas(b, 0, len(b))
    ordem = [t for t, *_ in topo]
    if 'moov' not in ordem or 'mdat' not in ordem:
        raise ValueError('MP4 sem moov/mdat')
    if ordem.index('moov') < ordem.index('mdat'):
        return False
    _, mi, mtam, _ = next(x for x in topo if x[0] == 'moov')
    moov = bytearray(b[mi:mi + mtam])
    _ajusta_offsets(moov, 8, len(moov), mtam)               # mdat passa a ficar `mtam` bytes adiante
    resto = [x for x in topo if x[0] != 'moov']
    saida = bytearray()
    colocado = False
    for t, i, tam, cab in resto:
        if t == 'mdat' and not colocado:
            saida += moov; colocado = True
        saida += b[i:i + tam]
    tmp = caminho + '.fs.tmp'
    open(tmp, 'wb').write(saida)
    os.replace(tmp, caminho)
    return True


if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'inspeciona':
        print('MP4', json.dumps(inspeciona(a[1]), indent=1))
    elif a[0] == 'faststart':
        print('MP4 faststart alterou:', faststart(a[1]))
        print('MP4', json.dumps(inspeciona(a[1]), indent=1))
