"""Leitor minimo de MIDI padrao (SMF formato 0/1), Python puro. EXPERIMENT. Para extrair eventos de bateria (GMD/E-GMD).
notes(path) -> [(tempo_s, nota, velocidade, canal)] com mapa de andamento aplicado. drum_events(path, mapa) -> {classe: [tempos]}.
O mapa GM abaixo e o padrao General MIDI; CONFERIR contra a documentacao de cada dataset antes de usar como gabarito.
"""
import struct
GM = {'kick': (35, 36), 'snare': (38, 40), 'sidestick': (37,), 'clap': (39,), 'hat_closed': (42, 44), 'hat_open': (46,),
      'tom': (41, 43, 45, 47, 48, 50), 'crash': (49, 55, 57), 'ride': (51, 52, 53, 59)}

def _vlq(b, p):
    v = 0
    while True:
        c = b[p]; p += 1; v = (v << 7) | (c & 0x7F)
        if not c & 0x80: return v, p

def notes(path):
    b = open(path, 'rb').read()
    if b[:4] != b'MThd': raise ValueError('nao e MIDI')
    fmt, ntrk, div = struct.unpack('>HHH', b[8:14])
    if div & 0x8000: raise ValueError('divisao SMPTE nao suportada')
    p = 8 + struct.unpack('>I', b[4:8])[0]; tracks = []
    for _ in range(ntrk):
        if b[p:p + 4] != b'MTrk': raise ValueError('trilha invalida')
        n = struct.unpack('>I', b[p + 4:p + 8])[0]; q = p + 8; end = q + n; tick = 0; run = None; ev = []
        while q < end:
            d, q = _vlq(b, q); tick += d; s = b[q]
            if s == 0xFF:
                typ = b[q + 1]; ln, q2 = _vlq(b, q + 2); data = b[q2:q2 + ln]; q = q2 + ln
                if typ == 0x51 and ln == 3: ev.append((tick, 'tempo', int.from_bytes(data, 'big')))
                if typ == 0x2F: break
            elif s in (0xF0, 0xF7): ln, q = _vlq(b, q + 1); q += ln
            else:
                if s & 0x80: run = s; q += 1
                st = run; k = st & 0xF0
                if k in (0xC0, 0xD0): q += 1
                else:
                    d1, d2 = b[q], b[q + 1]; q += 2
                    if k == 0x90 and d2 > 0: ev.append((tick, 'on', (d1, d2, st & 0x0F)))
        tracks.append(ev); p = end
    tempos = sorted([(t, v) for ev in tracks for t, k, v in ev if k == 'tempo']) or [(0, 500000)]
    if tempos[0][0] != 0: tempos.insert(0, (0, 500000))
    def secs(tick):
        s = 0.0; last_t, last_v = tempos[0]
        for t, v in tempos[1:]:
            if t >= tick: break
            s += (t - last_t) * last_v / (div * 1e6); last_t, last_v = t, v
        return s + (tick - last_t) * last_v / (div * 1e6)
    return sorted((secs(t), v[0], v[1], v[2]) for ev in tracks for t, k, v in ev if k == 'on')

def drum_events(path, mapa=GM):
    inv = {n: c for c, ns in mapa.items() for n in ns}; out = {c: [] for c in mapa}
    for t, n, v, ch in notes(path):
        if n in inv: out[inv[n]].append(round(t, 4))
    return out

def write_smf(path, evs, ppq=480, tempo=500000):
    """So para testes: evs = [(tick, nota, vel)] no canal 10, com running status."""
    def vlq(n):
        o = [n & 0x7F]; n >>= 7
        while n: o.append((n & 0x7F) | 0x80); n >>= 7
        return bytes(reversed(o))
    t = b'\x00\xFF\x51\x03' + tempo.to_bytes(3, 'big'); last = 0; first = True
    for tick, nota, vel in sorted(evs):
        t += vlq(tick - last) + (b'\x99' if first else b'') + bytes([nota, vel]); last = tick; first = False
    t += b'\x00\xFF\x2F\x00'
    open(path, 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 1, 1, ppq) + b'MTrk' + struct.pack('>I', len(t)) + t)
