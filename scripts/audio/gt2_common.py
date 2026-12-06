# GT2 (2026-12-06) - utilitarios comuns: leitura dos packs do usuario (SOMENTE LEITURA, E:), wav PCM/float, MIDI com duracao. EXPERIMENT.
# Regras: so os caminhos de PACKS_SELECAO; nada e gravado no E:. Saidas em lab/gt2/ (fora do Git).
import os, re, struct, json
import numpy as np

ROOT = 'F:/Projetos_2/Visualizer_2027/'
LAB = ROOT + 'lab/gt2/'
E = 'E:/Banco de Samples/'
NIVEL1 = [E + 'Vengeance/Vengeance - Dance Explosion Vol 1',
          E + 'Vandalism/Vandalism Shocking Construction Kits 1 (WAV, MIDI)',
          E + 'Vandalism/Vandalism.Shocking.Construction.Kits.3.SCD-DISCOVER']
ALLOWED = (E + 'Vandalism', E + 'Vengeance')
KEYS = {'c': 0, 'c#': 1, 'db': 1, 'd': 2, 'd#': 3, 'eb': 3, 'e': 4, 'f': 5, 'f#': 6, 'gb': 6, 'g': 7, 'g#': 8, 'ab': 8, 'a': 9, 'a#': 10, 'bb': 10, 'b': 11}

def check_path(p):
    q = p.replace('\\', '/')
    if q.lower().startswith('e:') and not any(q.lower().startswith(a.lower()) for a in ALLOWED):
        raise PermissionError('caminho fora dos packs autorizados: ' + q)
    return q

def wav_info(p):
    """Le so o cabecalho RIFF: (sr, canais, bits, formato, n_amostras)."""
    with open(check_path(p), 'rb') as f:
        h = f.read(12)
        if h[:4] != b'RIFF' or h[8:12] != b'WAVE': raise ValueError('nao e WAV: ' + p)
        fmt = None
        while True:
            c = f.read(8)
            if len(c) < 8: break
            cid, n = c[:4], struct.unpack('<I', c[4:])[0]
            if cid == b'fmt ':
                d = f.read(n); tag, ch, sr = struct.unpack('<HHI', d[:8]); bits = struct.unpack('<H', d[14:16])[0]
                if tag == 0xFFFE and n >= 26: tag = struct.unpack('<H', d[24:26])[0]
                fmt = (sr, ch, bits, tag)
                if n % 2: f.read(1)
            elif cid == b'data':
                return fmt + (n // (fmt[1] * fmt[2] // 8),)
            else:
                f.seek(n + (n % 2), 1)
    raise ValueError('sem bloco data: ' + p)

def read_wav(p, mono=False):
    """-> (x[n, canais] float32, sr). PCM 16/24/32 e float 32."""
    with open(check_path(p), 'rb') as f: b = f.read()
    pos = 12; fmt = None
    while pos + 8 <= len(b):
        cid = b[pos:pos + 4]; n = struct.unpack('<I', b[pos + 4:pos + 8])[0]; d0 = pos + 8
        if cid == b'fmt ':
            tag, ch, sr = struct.unpack('<HHI', b[d0:d0 + 8]); bits = struct.unpack('<H', b[d0 + 14:d0 + 16])[0]
            if tag == 0xFFFE and n >= 26: tag = struct.unpack('<H', b[d0 + 24:d0 + 26])[0]
            fmt = (sr, ch, bits, tag)
        elif cid == b'data':
            sr, ch, bits, tag = fmt; raw = b[d0:d0 + n]; nb = bits // 8; raw = raw[:len(raw) // (nb * ch) * nb * ch]
            if tag == 3 and bits == 32: x = np.frombuffer(raw, '<f4').astype(np.float32)
            elif bits == 16: x = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
            elif bits == 24:
                a = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
                v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16); v = np.where(v >= 1 << 23, v - (1 << 24), v); x = v.astype(np.float32) / (1 << 23)
            elif bits == 32: x = np.frombuffer(raw, '<i4').astype(np.float32) / 2 ** 31
            elif bits == 8: x = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128
            else: raise ValueError('bits %d' % bits)
            x = x.reshape(-1, ch)
            return (x.mean(1) if mono else x), sr
        pos = d0 + n + (n % 2)
    raise ValueError('wav invalido: ' + p)

def write_wav(p, x, sr):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = x[:, None]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    pc = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(); ch = x.shape[1]
    with open(p, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(pc)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, ch, sr, sr * ch * 2, ch * 2, 16))
        f.write(b'data' + struct.pack('<I', len(pc)) + pc)

def resample(x, sr, sr2):
    if sr == sr2: return x
    n2 = int(round(len(x) * sr2 / sr)); t = np.arange(n2) * (sr / sr2)
    if x.ndim == 1: return np.interp(t, np.arange(len(x)), x).astype(np.float32)
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1).astype(np.float32)

def _vlq(b, p):
    v = 0
    while True:
        c = b[p]; p += 1; v = (v << 7) | (c & 0x7F)
        if not c & 0x80: return v, p

def midi_notes(path, bpm_default=120.0):
    """-> (notas [(ini_s, fim_s, nota, vel, canal)], tem_tempo, ppq, ticks_fim). Sem meta de andamento: usa bpm_default."""
    b = open(check_path(path), 'rb').read()
    if b[:4] != b'MThd': raise ValueError('nao e MIDI')
    fmt, ntrk, div = struct.unpack('>HHH', b[8:14])
    p = 8 + struct.unpack('>I', b[4:8])[0]; evs = []; tempos = []; tmax = 0
    for _ in range(ntrk):
        if b[p:p + 4] != b'MTrk': break
        n = struct.unpack('>I', b[p + 4:p + 8])[0]; q = p + 8; end = q + n; tick = 0; run = None
        while q < end:
            d, q = _vlq(b, q); tick += d; s = b[q]
            if s == 0xFF:
                typ = b[q + 1]; ln, q2 = _vlq(b, q + 2); data = b[q2:q2 + ln]; q = q2 + ln
                if typ == 0x51 and ln == 3: tempos.append((tick, int.from_bytes(data, 'big')))
                if typ == 0x2F: break
            elif s in (0xF0, 0xF7): ln, q = _vlq(b, q + 1); q += ln
            else:
                if s & 0x80: run = s; q += 1
                k = run & 0xF0
                if k in (0xC0, 0xD0): q += 1
                else:
                    d1, d2 = b[q], b[q + 1]; q += 2
                    if k == 0x90 and d2 > 0: evs.append((tick, 1, d1, d2, run & 0x0F))
                    elif k == 0x80 or (k == 0x90 and d2 == 0): evs.append((tick, 0, d1, 0, run & 0x0F))
        tmax = max(tmax, tick); p = end
    has_tempo = bool(tempos)
    tempos = sorted(tempos) or [(0, int(round(60e6 / bpm_default)))]
    if tempos[0][0] != 0: tempos.insert(0, (0, tempos[0][1]))
    def secs(tick):
        s = 0.0; lt, lv = tempos[0]
        for t, v in tempos[1:]:
            if t >= tick: break
            s += (t - lt) * lv / (div * 1e6); lt, lv = t, v
        return s + (tick - lt) * lv / (div * 1e6)
    evs.sort(key=lambda e: (e[0], e[1])); openn = {}; out = []
    for tick, on, nota, vel, ch in evs:
        key = (nota, ch)
        if on:
            if key in openn: t0, v0 = openn.pop(key); out.append((secs(t0), secs(tick), nota, v0, ch))
            openn[key] = (tick, vel)
        elif key in openn:
            t0, v0 = openn.pop(key); out.append((secs(t0), secs(tick), nota, v0, ch))
    for (nota, ch), (t0, v0) in openn.items(): out.append((secs(t0), secs(max(tmax, t0 + div // 4)), nota, v0, ch))
    out.sort()
    return out, has_tempo, div, tmax

def parse_kit_name(name):
    """BPM e tonalidade a partir do nome da pasta do kit."""
    bpm = None; key = None
    m = re.search(r'(\d{2,3})\s*BPM', name, re.I) or re.search(r'(\d{2,3})\s*bpm', name)
    if m: bpm = float(m.group(1))
    m = re.search(r'\b([A-G](?:#|b)?)\s*[-_ ]?\s*(major|minor|maj|min|m)\b', name, re.I)
    if m:
        root = KEYS.get(m.group(1).lower()); mode = 'minor' if m.group(2).lower() in ('minor', 'min', 'm') else 'major'
        if root is not None: key = (root, mode)
    return bpm, key

def save_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
