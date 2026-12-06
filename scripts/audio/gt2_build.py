# GT2 (2026-12-06) - MIXAGENS com verdade por instrumento a partir dos construction kits (Nivel 1) + build-ups/rolls com MIDI (Nivel 2)
# + timbres reais de bateria (Nivel 3: one-shots VEH). EXPERIMENT. Packs no E: SOMENTE LEITURA; wavs gerados em lab/gt2/mix (fora do Git).
# Uso: blender -b --factory-startup --python scripts/audio/gt2_build.py -- [--only treino|validacao|teste] [--kit filtro] [--check]
# Arranjo (40 compassos no BPM do kit): intro 8 | groove 8 (+ virada no compasso 16) | breakdown 8 | buildup 8 (roll de caixa MIDI + riser) | drop 8.
# Verdade: kick = parte "Kick 4_4" isolada (Vengeance) ou kick do loop de bateria pelo grave < 150 Hz (Vandalism, metodo validado em --check);
# caixa/clap/hat = one-shots VEH programados (tempo exato) ou partes isoladas do kit; roll = MIDI do produtor (VUF1 MIDI Fills);
# baixo/leads = notas do MIDI do kit validadas contra a parte (onsets + chroma); atividade = RMS da parte isolada colocada; secoes por construcao.
import sys, os, re, glob, json, zlib
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from gt2_common import *
from gt2_truth import onsets_clean, activity, midi_wav_lag, peak_amp

SR = 44100; NB = 40; FPS = 100
SPLIT = {'treino': ['Frontline', 'Discotheque', 'Awake', 'Babe', 'Dominator', 'Ibiza', 'Crazy Girls', 'Sun&Love', 'Beautiful Life', 'Palma', '01', '02', '03'],
         'validacao': ['You & Me', 'Dr. Rude', 'Inception', 'Drive Me Mad', '04'],
         'teste': ['Forever', 'Hold Me', 'Feelings', 'Revolution', 'District', '05', '06']}
VEH = {'treino': E + 'Vengeance/Vengeance Essential House Vol1', 'validacao': E + 'Vengeance/Vengeance Essential House Vol2',
       'teste': E + 'Vengeance/Vengeance - Essential House 4'}
VUF = E + 'Vengeance/Vengeance Ultimate Fills Vol 1/'
BUP = E + 'Vandalism/Vandalism.Shocking.Build.Up.Effects.SCD-DISCOVER/Loops/Upfilters/'

def split_of(kit):
    for s, L in SPLIT.items():
        for k in L:
            if (k == kit) if len(k) == 2 else (k in kit): return s
    return None

def h(s): return zlib.crc32(s.encode('utf-8')) & 0xffffffff

def lp(x, sr, fc=150.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); X[f > fc * 1.5] = 0; m = (f > fc) & (f <= fc * 1.5)
    X[m] *= 0.5 * (1 + np.cos(np.pi * (f[m] - fc) / (fc * 0.5))); return np.fft.irfft(X, len(x)).astype(np.float32)

def load(p, b_src=None, b_dst=None):
    x, sr = read_wav(p)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    x = x[:, :2]
    if sr != SR: x = resample(x, sr, SR)
    if b_src and b_dst and abs(b_src - b_dst) > 0.01: x = resample(x, SR * b_dst / b_src, SR)   # muda andamento (e altura) por reamostragem
    return x

def nominal_bars(dur_s, bpm):
    b = dur_s * bpm / 240                       # loops com cauda (4,05 / 5,01 compassos) -> maior potencia de 2 que cabe
    ok = [n for n in (0.25, 0.5, 1, 2, 4, 8, 16, 32) if n <= b * 1.03 + 0.02]
    return ok[-1] if ok else 0.25

def veh_pool(split):
    root = VEH[split]; P = {'clap': [], 'snare': [], 'hat_closed': [], 'hat_open': [], 'crash': []}
    for w in sorted(glob.glob(root + '/**/*.wav', recursive=True)):
        n = w.replace('\\', '/').lower(); b = os.path.basename(n)
        if 'loop' in n or 'reverse' in n or 'shifted' in n: continue
        if re.search(r'closed hihat|hihats? closed', b): P['hat_closed'].append(w)
        elif re.search(r'open hihat|hihats? open', b): P['hat_open'].append(w)
        elif 'crash' in n and 'cymbal' in n: P['crash'].append(w)
        elif 'clap' in b: P['clap'].append(w)
        elif 'snare' in b and 'clap' not in b: P['snare'].append(w)
    for k in P: P[k] = P[k][:: max(1, len(P[k]) // 20)][:20]       # no maximo ~20 por classe (PACKS_SELECAO)
    return P

def oneshot(p):
    x = load(p); a = np.abs(x).max(1); pk = a.max()
    i0 = int(np.argmax(a >= pk * 10 ** (-40 / 20)))                # convencao GT1: 1a amostra >= -40 dB do pico
    x = x[i0:i0 + int(SR * 1.2)]; return x / max(pk, 1e-6)

def vuf_pairs():
    mids = {re.sub(r'\.mid$', '', os.path.basename(m), flags=re.I).replace('VUF1 ', '').lower(): m for m in glob.glob(VUF + 'VUF1 MIDI Fills/*') if m.lower().endswith('.mid')}
    out = []
    for w in sorted(glob.glob(VUF + 'VUF1 Snares&FX Pairs 140BPM/*SNARE*.wav')):
        key = os.path.basename(w).replace('VUF1 140BPM ', '').replace('.wav', '').lower()
        if key in mids:   # obs.: 1 dos 44 .MID nao e SMF valido (nunca sorteado no GT2 v1; o estudo de rolls o ignora)
            fx = w.replace(' SNARE ', ' FX ')
            out.append(dict(snare=w, midi=mids[key], fx=fx if os.path.exists(fx) else None, bars=int(re.search(r'(\d+)Bar', w).group(1))))
    return out

def pair_split(name):
    r = h(name) % 10; return 'treino' if r < 6 else ('validacao' if r < 8 else 'teste')

def part_name(f):
    n = os.path.basename(f).lower().replace('.wav', '').replace('.mid', '')
    n = re.sub(r'^vdx1 .*? kit \d+bpm ', '', n); n = re.sub(r'^vdx1 .*? \d+bpm ', '', n)
    n = re.sub(r'\b(dry|wet|clean|fx)\b', '', n); n = re.sub(r'[_\s]+0?\d\b', '', n); n = re.sub(r'[_\s]+', ' ', n).strip()
    return n

def chroma_of(x, sr, hop=2048):
    S = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.r_[x, np.zeros(8192)], 8192)[::hop] * np.hanning(8192), axis=1))
    f = np.fft.rfftfreq(8192, 1 / sr); ok = (f > 50) & (f < 2000); pc = (np.round(12 * np.log2(f[ok] / 440.0)) + 69) % 12
    C = np.zeros((S.shape[0], 12))
    for k in range(12): C[:, k] = S[:, ok][:, pc == k].sum(1)
    return C, hop / sr

def midi_match(notes, x, sr, L_s):
    """Valida o par MIDI x parte: (score, lag). score = media de (fracao de notas com onset da parte a 40 ms) e corr de chroma."""
    nt = [n for n in notes if n[0] < L_s - 0.01]
    if len(nt) < 2: return 0.0, 0.0, nt
    m = x.mean(1)[:int(L_s * sr) + int(0.1 * sr)]; lag = midi_wav_lag(nt, m, sr)
    on = np.array(onsets_clean(m, sr, jump_db=6.0, gap_s=0.04))
    starts = sorted(set(round(n[0], 3) for n in nt)); hit = np.mean([np.any(np.abs(on - (s + lag)) < 0.04) for s in starts]) if len(on) else 0.0
    C, dt = chroma_of(m, sr); R = np.zeros_like(C)
    for n in nt:
        R[int((n[0] + lag) / dt):int((n[1] + lag) / dt) + 1, n[2] % 12] += 1
    a = C / (C.sum(1, keepdims=True) + 1e-9); b = R / (R.sum(1, keepdims=True) + 1e-9); v = R.sum(1) > 0
    cc = float(np.corrcoef(a[v].ravel(), b[v].ravel())[0, 1]) if v.sum() > 3 else 0.0
    return 0.5 * (hit + max(cc, 0)), lag, nt

class Mix:
    def __init__(s, nsamp): s.x = {}; s.n = nsamp; s.lab = {}; s.notes = {'bass': [], 'lead': []}
    def add(s, grp, sig, t0, gain=1.0):
        i = int(round(t0 * SR));
        if i >= s.n: return
        if grp not in s.x: s.x[grp] = np.zeros((s.n, 2), np.float32)
        k = min(len(sig), s.n - i); s.x[grp][i:i + k] += sig[:k] * gain
    def ev(s, lab, t, v=1.0):
        if t < s.n / SR - 0.05: s.lab.setdefault(lab, []).append((round(float(t), 5), round(float(v), 3)))

def tile(mix, grp, sig, nom_s, t0, t1, gain=1.0, events=None, lab=None, notes=None, ngrp=None, lag=0.0):
    t = t0
    while t < t1 - 1e-6:
        seg = sig[:int(min(len(sig), (t1 - t + 0.5) * SR))]; mix.add(grp, seg, t, gain)
        for e in (events or []):
            if e < nom_s - 0.005 and t + e < t1: mix.ev(lab, t + e)
        for n in (notes or []):
            if n[0] + lag < nom_s - 0.005 and t + n[0] + lag < t1: mix.notes[ngrp].append((round(t + n[0] + lag, 4), round(min(t + n[1] + lag, t1), 4), int(n[2])))
        t += nom_s

def pick(lst, seed, k=0):
    return lst[(seed + k) % len(lst)] if lst else None

def build_kit(K, split, var, P, pairs, rep):
    bpm = K['bpm']; bar = 240.0 / bpm; beat = bar / 4; nsamp = int((NB * bar + 2.0) * SR); seed = h(K['kit'] + var)
    M = Mix(nsamp); S = {'intro': (0, 8), 'groove': (8, 16), 'breakdown': (16, 24), 'buildup': (24, 32), 'drop': (32, 40)}
    T = lambda b: b * bar
    W = [w for w in K['wav'] if 'cat' in w and 'Unlooped' not in w['f']]; path = lambda w: K['dir'] + '/' + w['f']
    veng = K['pack'].startswith('Vengeance')
    gdr = 1.0 if var == 'A' else 10 ** (-6 / 20)                     # B: bateria 6 dB mais baixa
    # ---------- KICK ----------
    k44 = [w for w in W if w['cat'] == 'kick' and '4_4' in w['f']]
    if veng and k44:
        x = load(path(k44[0])); ev = onsets_clean(x.mean(1), SR); kpk = np.abs(x).max()
        for a, b in ((0, 8), (8, 16), (32, 40)): tile(M, 'kick', x, bar, T(a), T(b), gdr, ev, 'kick')
        soft = [w for w in W if w['cat'] == 'kick' and 'soft' in w['f'].lower()]
        if soft and var == 'A':     # intro com kick soft (Hold Me) no lugar do kick normal nos 4 primeiros compassos
            M.x['kick'][:int(T(4) * SR)] = 0; M.lab['kick'] = [e for e in M.lab['kick'] if e[0] >= T(4) - 0.01]
            xs = load(path(soft[0])); es = onsets_clean(xs.mean(1), SR)
            tile(M, 'kick', xs, beat, 0, T(4), gdr, es[:1], 'kick_soft')
        src_kick = 'parte isolada Kick 4_4'
    else:
        loops = [w for w in W if w['cat'] == 'drum_mix' and 'fx' not in w['f'].lower()]
        if not loops: return None
        lfe = [(float(np.mean(lp(load(path(w)).mean(1), SR) ** 2)), w) for w in loops]; w = max(lfe, key=lambda a: a[0])[1]
        x = load(path(w)); nom = nominal_bars(len(x) / SR, bpm) * bar; ev = onsets_clean(lp(x.mean(1), SR), SR, jump_db=9.0, floor_db=25.0, gap_s=0.09)
        kpk = np.abs(x).max(); ev = [e for e in ev if e < nom - 0.005]
        ph = np.array([(e / beat) % 1 for e in ev]); onb = float(np.mean(np.minimum(ph, 1 - ph) * beat < 0.03)) if ev else 0.0
        valid = onb >= 0.95 and 3.5 <= len(ev) / (nom / bar) <= 4.5      # so aceita o kick derivado se for 4x4 limpo (todos na batida)
        for a, b in ((0, 8), (8, 16), (32, 40)): tile(M, 'drumloop', x, nom, T(a), T(b), gdr, ev, 'kick' if valid else 'kick_nv')
        src_kick = 'grave < 150 Hz do loop %s (derivado; %s: %.2f na batida, %.2f/compasso)' % (os.path.basename(w['f']), 'VALIDO' if valid else 'NEUTRO', onb, len(ev) / (nom / bar))
    # ---------- CAIXA/CLAP backbeat + HATS (Vengeance: one-shots VEH programados; Vandalism: so o loop -> caixa/hat SEM verdade) ----------
    drums_known = veng
    if veng:
        cl = oneshot(pick(P['clap'] + P['snare'], seed)); lab_bb = 'clap' if 'clap' in os.path.basename(pick(P['clap'] + P['snare'], seed)).lower() else 'snare_backbeat'
        own = [w for w in W if w['cat'] in ('clap', 'snare') and re.search(r'clap loop|snare\.wav$', w['f'], re.I)]
        for a, b in ((8, 16), (32, 40)):
            if own and var == 'A':
                x = load(path(own[0])); ev = onsets_clean(x.mean(1), SR); nom = nominal_bars(len(x) / SR, bpm) * bar
                tile(M, 'snare', x, nom, T(a), T(b), gdr, ev, 'clap' if 'clap' in own[0]['f'].lower() else 'snare_backbeat')
            else:
                for bb in range(a, b):
                    for q in (1, 3): M.add('snare', cl, T(bb) + q * beat, gdr * kpk * 0.8); M.ev(lab_bb, T(bb) + q * beat)
        hc = oneshot(pick(P['hat_closed'], seed)); ho = oneshot(pick(P['hat_open'], seed)); dens = 2 if var == 'A' else 4
        for a, b in ((0, 16), (32, 40)):
            for bb in range(a, b):
                for q in range(4 * dens):
                    t = T(bb) + q * beat / dens
                    if dens == 2 and q % 2 == 0: continue                    # A: so contratempo (colcheia)
                    if q % dens == dens // 2 and bb % 2 == 1 and a == 32:     # drop: hat aberto no contratempo de compasso impar
                        M.add('hat', ho, t, gdr * kpk * 0.3); M.ev('hat_open', t)
                    else:
                        v = 1.0 if q % dens == dens // 2 else 0.6; M.add('hat', hc, t, gdr * kpk * 0.25 * v); M.ev('hat_closed', t, v)
        tops = [w for w in W if w['cat'] == 'outro' and re.search(r'loop 0\d\.wav$', w['f'], re.I)]
        if tops and var == 'A':
            x = load(path(pick(tops, seed))); ev = onsets_clean(x.mean(1), SR); nom = nominal_bars(len(x) / SR, bpm) * bar
            tile(M, 'top', x, nom, T(8), T(16), gdr, ev, 'perc_top'); tile(M, 'top', x, nom, T(32), T(40), gdr, ev, 'perc_top')
        cr = oneshot(pick(P['crash'], seed)); M.add('crash', cr, T(32), gdr * kpk * 0.5); M.ev('crash', T(32))
    # ---------- VIRADA (compasso 16) e BUILD-UP (24-32): rolls de caixa com MIDI do produtor (VUF1 Snares&FX Pairs, 140 BPM -> BPM do kit) ----------
    mine = [p for p in pairs if pair_split(os.path.basename(p['snare'])) == split]
    p8 = [p for p in mine if p['bars'] == 8] or [p for p in pairs if p['bars'] == 8]
    p2 = [p for p in mine if p['bars'] in (1, 2)] or [p for p in pairs if p['bars'] in (1, 2)]
    def put_fill(p, b0, lab, gain):
        x = load(p['snare'], 140.0, bpm); nt, _, _, _ = midi_notes(p['midi'], 140.0); r = 140.0 / bpm
        nt = [(a * r, b * r, n, v, c) for a, b, n, v, c in nt]; lag = midi_wav_lag(nt, x.mean(1), SR)
        on = np.array(onsets_clean(x.mean(1), SR, jump_db=6.0, gap_s=0.03)); st = sorted(set(round(n[0] + lag, 4) for n in nt))
        rep.setdefault('fill_midi_vs_onset', []).append(round(float(np.mean([np.any(np.abs(on - s) < 0.03) for s in st])) if len(on) else 0.0, 3))
        M.add('fill', x, T(b0), gain); last = -1
        for n in sorted(nt):
            t = T(b0) + n[0] + lag
            if t - last < 0.025: continue
            M.ev(lab if n[3] >= 40 else 'ghost', t, n[3] / 127); last = t
        if p.get('fx') and lab == 'snare_roll': M.add('fx', load(p['fx'], 140.0, bpm), T(b0), 0.5)
        return os.path.basename(p['snare'])
    fill16 = put_fill(pick(p2, seed), 15 if pick(p2, seed)['bars'] == 1 else 14, 'snare_fill', gdr * kpk * 0.9) if p2 else None
    roll = put_fill(pick(p8, seed, 1), 24, 'snare_roll', gdr * kpk * 0.9) if p8 else None
    ups = sorted(glob.glob(BUP + '8bars/*.wav'));
    if ups and var == 'B': M.add('fx', load(pick(ups, seed), 128.0, bpm), T(24), 0.35)
    # ---------- BAIXO / LEADS / VOZ (partes do kit; MIDI validado) ----------
    mids = [(m, part_name(m['f'])) for m in K['mid'] if 'n' in m]
    def with_midi(w):
        x = load(path(w)); nom = nominal_bars(len(x) / SR, bpm) * bar; best = (0.0, 0.0, None, None)
        pn = part_name(w['f'])
        for m, mn in mids:
            if not (mn in pn or pn in mn or mn.split(' ')[0] == pn.split(' ')[0]): continue
            nt, _, _, _ = midi_notes(K['dir'] + '/' + m['f'], bpm)
            sc, lag, nt2 = midi_match(nt, x, SR, nom)
            if sc > best[0]: best = (sc, lag, nt2, m['f'])
        return x, nom, best
    def choose(cats, rx_avoid=r'break|end|fx|blipper wet'):
        c = [w for w in W if w['cat'] in cats and not re.search(rx_avoid, w['f'], re.I) and w['dur'] * bpm / 240 >= 0.9]
        wet = [w for w in c if 'dry' not in w['f'].lower()]; return wet or c
    info = {}
    bs = choose(('bass',))
    if bs:
        w = pick(bs, seed); x, nom, (sc, lag, nt, mf) = with_midi(w); ok = sc >= 0.55
        for a, b in (((4 if var == 'A' else 0), 16), (32, 40)) + (((16, 24),) if var == 'B' else ()):
            tile(M, 'bass', x, nom, T(a), T(b), 1.0, notes=nt if ok else None, ngrp='bass', lag=lag)
        info['bass'] = dict(parte=w['f'], midi=mf, score=round(sc, 3), lag_ms=round(lag * 1000, 1), notas_validas=bool(ok))
    ld = choose(('lead',))
    if ld:
        w1 = pick(ld, seed); x, nom, (sc, lag, nt, mf) = with_midi(w1); ok = sc >= 0.55
        for a, b in ((8, 32), (32, 40)): tile(M, 'lead', x, nom, T(a), T(b), 1.0, notes=nt if ok else None, ngrp='lead', lag=lag)
        info['lead1'] = dict(parte=w1['f'], midi=mf, score=round(sc, 3), lag_ms=round(lag * 1000, 1), notas_validas=bool(ok))
        if len(ld) > 1:
            w2 = pick(ld, seed, 1); x, nom, (sc, lag, nt, mf) = with_midi(w2); ok = sc >= 0.55
            tile(M, 'lead', x, nom, T(16), T(24), 0.8, notes=nt if ok else None, ngrp='lead', lag=lag)
            info['lead2'] = dict(parte=w2['f'], midi=mf, score=round(sc, 3), lag_ms=round(lag * 1000, 1), notas_validas=bool(ok))
    vc = [w for w in W if w['cat'] == 'vocal' and 'wet' in w['f'].lower()] or [w for w in W if w['cat'] == 'vocal']
    if vc:
        w = pick(vc, seed); x = load(path(w))
        M.add('vocal', x[:int(T(8) * SR)], T(16)); M.add('vocal', x[:int(T(8) * SR)], T(32)); info['vocal'] = w['f']
    # ---------- MASTER ----------
    tot = sum(M.x.values()); pk = np.percentile(np.abs(tot), 99.95); g = 0.89 / max(pk, 1e-6)
    y = np.tanh(tot * g / 0.95) * 0.95
    act = {}
    for grp, keys in (('bass', ('bass',)), ('lead', ('lead',)), ('vocal', ('vocal',)), ('drums', ('kick', 'snare', 'hat', 'top', 'crash', 'fill', 'drumloop')), ('fx', ('fx',))):
        sig = sum(M.x[k] for k in keys if k in M.x) if any(k in M.x for k in keys) else None
        if sig is not None: act[grp] = activity(sig.mean(1) * g, SR, FPS)
    lab = {k: sorted(v) for k, v in M.lab.items()}
    J = dict(id='%s_%s' % (re.sub(r'[^A-Za-z0-9]+', '_', K['kit']).strip('_'), var), kit=K['kit'], pack=K['pack'], conjunto=split, variante=var,
             bpm=bpm, key=K['key'], compasso=4, dur_s=round(nsamp / SR, 3), bateria_db=0 if var == 'A' else -6,
             downbeats_s=[round(T(b), 4) for b in range(NB)], beats_s=[round(T(b) + q * beat, 4) for b in range(NB) for q in range(4)],
             secoes=[dict(nome=k, ini=round(T(a), 4), fim=round(T(b), 4)) for k, (a, b) in S.items()],
             rotulos={k: [e[0] for e in v] for k, v in lab.items()}, vel={k: [e[1] for e in v] for k, v in lab.items()},
             notas={k: sorted(v) for k, v in M.notes.items()}, fontes=dict(kick=src_kick, caixa_hat_com_verdade=drums_known, virada=fill16, roll=roll, **info))
    J['arquivo'] = J['id'] + '.wav'
    return J, y, act

def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = a[a.index('--only') + 1] if '--only' in a else None; flt = a[a.index('--kit') + 1] if '--kit' in a else ''
    inv = json.load(open(LAB + 'inventario.json', encoding='utf-8')); pairs = vuf_pairs(); print('pares VUF com MIDI:', len(pairs))
    pools = {s: veh_pool(s) for s in VEH}; print('VEH:', {s: {k: len(v) for k, v in P.items()} for s, P in pools.items()})
    man = []; rep = {}
    for K in inv:
        sp = split_of(K['kit'])
        if sp is None or (only and sp != only) or (flt and flt not in K['kit']): continue
        for var in ('A', 'B'):
            r = build_kit(K, sp, var, pools[sp], pairs, rep)
            if r is None: print('PULADO', K['kit']); continue
            J, y, act = r
            write_wav(LAB + 'mix/' + J['arquivo'], y, SR); np.savez_compressed(LAB + 'mix/' + J['id'] + '_act.npz', **act)
            save_json(ROOT + 'assets/audio/gt2/' + J['id'] + '.json', J)
            man.append(dict(id=J['id'], conjunto=sp, kit=K['kit'], bpm=J['bpm'], n={k: len(v) for k, v in J['rotulos'].items()},
                            notas={k: len(v) for k, v in J['notas'].items()}, fontes=J['fontes']))
            print('OK', J['id'], sp, {k: len(v) for k, v in J['rotulos'].items()}, {k: len(v) for k, v in J['notas'].items()}, flush=True)
    if not only and not flt: save_json(ROOT + 'assets/audio/gt2/manifest.json', man)
    else: save_json(LAB + 'manifest_parcial.json', man)
    print('fill MIDI x onset (fracao de notas MIDI com onset na parte a 30 ms): media %.3f n %d' % (np.mean(rep.get('fill_midi_vs_onset', [0])), len(rep.get('fill_midi_vs_onset', []))))

if __name__ == '__main__': main()
