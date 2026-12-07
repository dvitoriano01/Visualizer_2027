# FINAL DO ESTUDO item 2 (2026-12-07) - GT2 v1.1: regua de CAIXA/HAT corrigida. EXPERIMENT (so medicao; nada e ajustado).
# Problema do GT2 v1 (handoff GT2 §4.3): clap/hat VEH programados ficaram baixos perante os tops reais do kit -> regua invalida.
# Correcao: nivel dos one-shots programados (clap/caixa no 2/4 e hats) casado com o "Drum Mix 16Bars" do PROPRIO kit (Vengeance, 9 kits):
#   alvo_clap = pico de energia 1-5 kHz no 2/4 (0-60 ms apos o tempo) / pico do grave < 150 Hz no tempo (kick), mediana dos compassos;
#   alvo_hat  = pico 6-16 kHz no contratempo de colcheia (0-40 ms) / mesmo grave. Mesma medida na nossa bateria (kick+caixa+hat+tops,
#   compassos 8-16, antes do master) -> fator = alvo/nosso (2 passadas). Partes reais do kit (Clap Loop, Snare, tops) NAO sao mexidas.
# Reaproveita gt2_build.build_kit (mesmos sorteios; divisao fixa por kit). Mixes v1.1 em lab/gt2v11/ (fora do Git).
# Uso: blender -b --factory-startup --python scripts/audio/gt2v11.py -- build | pred | eval [teste] | listen
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import gt2_build as G
from gt2_common import LAB as LAB2, ROOT, read_wav, write_wav, save_json, check_path

OUT = ROOT + 'lab/gt2v11/'; OUTJ = ROOT + 'assets/audio/gt2v11/'; SR = G.SR
FAC = {'snare': 1.0, 'hat': 1.0}; ONESHOT = set(); LAST = {}
_oneshot0 = G.oneshot


def _oneshot(p):
    x = _oneshot0(p); ONESHOT.add(id(x)); return x


class MixV11(G.Mix):
    def __init__(s, n): super().__init__(n); LAST['M'] = s
    def add(s, grp, sig, t0, gain=1.0):
        if grp in FAC and id(sig) in ONESHOT: gain = gain * FAC[grp]
        super().add(grp, sig, t0, gain)


G.oneshot = _oneshot; G.Mix = MixV11


def _band_env(x, lo, hi, hop=441):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(X, len(x))
    n = len(y) // hop; return np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def levels(x, bpm, b0, b1):
    """x mono; compassos b0..b1 a partir de t=0 -> (clap_db, hat_db) relativos ao grave do kick (dB)."""
    beat = 60.0 / bpm; fps = SR / 441
    lo = _band_env(x, 20, 150); mid = _band_env(x, 1000, 5000); hi = _band_env(x, 6000, 16000)
    def pk(env, t, w):
        i = int(t * fps); return float(env[i:i + max(1, int(w * fps)) + 1].max()) if i < len(env) else np.nan
    K = [pk(lo, b * 4 * beat + q * beat, .06) for b in range(b0, b1) for q in range(4)]
    C = [pk(mid, b * 4 * beat + q * beat, .06) for b in range(b0, b1) for q in (1, 3)]
    H = [pk(hi, b * 4 * beat + (q + .5) * beat, .04) for b in range(b0, b1) for q in range(4)]
    k = np.nanmedian(K); return 20 * np.log10(np.nanmedian(C) / k), 20 * np.log10(np.nanmedian(H) / k)


def drum_mix_target(K):
    W = [w for w in K['wav'] if w.get('cat') == 'drum_mix' and 'drum mix' in w['f'].lower() and '16bar' in w['f'].lower()]
    if not W: return None
    x = G.load(check_path(K['dir'] + '/' + W[0]['f'])).mean(1)
    return levels(x, K['bpm'], 0, 16), W[0]['f']


def ours(M, bpm):
    x = sum(M.x[k] for k in ('kick', 'snare', 'hat', 'top') if k in M.x).mean(1); return levels(x, bpm, 8, 16)


def build():
    os.makedirs(OUT + 'mix', exist_ok=True); os.makedirs(OUT + 'gt', exist_ok=True)
    inv = json.load(open(LAB2 + 'inventario.json', encoding='utf-8')); pairs = G.vuf_pairs(); pools = {s: G.veh_pool(s) for s in G.VEH}
    man = []; rep = {}
    for K in inv:
        sp = G.split_of(K['kit'])
        if sp is None or not K['pack'].startswith('Vengeance'): continue
        tg = drum_mix_target(K)
        if tg is None: print('SEM DRUM MIX', K['kit']); continue
        (tc, th), dmf = tg
        for var in ('A', 'B'):
            FAC['snare'] = FAC['hat'] = 1.0; hist = []
            for it in range(3):
                ONESHOT.clear(); r = G.build_kit(K, sp, var, pools[sp], pairs, rep); oc, oh = ours(LAST['M'], K['bpm']); hist.append((round(oc, 1), round(oh, 1)))
                if it == 2: break
                FAC['snare'] *= float(np.clip(10 ** ((tc - oc) / 20), .25, 8)); FAC['hat'] *= float(np.clip(10 ** ((th - oh) / 20), .25, 8))
                FAC['snare'] = float(np.clip(FAC['snare'], 1 / 16, 16)); FAC['hat'] = float(np.clip(FAC['hat'], 1 / 16, 16))
            J, y, act = r
            J['versao'] = 'gt2-v1.1'; J['niveis_v11'] = dict(drum_mix=dmf, alvo_db=dict(clap=round(tc, 1), hat=round(th, 1)),
                                                         passadas_db=hist, fator_db=dict(snare=round(20 * np.log10(FAC['snare']), 1), hat=round(20 * np.log10(FAC['hat']), 1)))
            write_wav(OUT + 'mix/' + J['arquivo'], y, SR); save_json(OUT + 'gt/' + J['id'] + '.json', J)
            man.append(dict(id=J['id'], conjunto=sp, variante=var, **J['niveis_v11']))
            print('V11', J['id'], sp, 'alvo', (round(tc, 1), round(th, 1)), 'passadas', hist, 'fator_db', J['niveis_v11']['fator_db'], flush=True)
    os.makedirs(OUTJ, exist_ok=True); save_json(OUTJ + 'manifest_v11.json', man)


def det2(xs, sr, ex):
    from analyser import kick2, snare2, hat2, grid
    xm = xs.mean(1); dur = len(xm) / sr
    beats = grid.extend_beats(np.array(ex['tempo']['beats_s']), dur); kicks = np.array([e['t'] for e in ex['events']['kick']])
    S = snare2.detect_snare(xm, sr, beats, kicks, xs); H = hat2.detect_hat(xm, sr, beats, xs)
    return dict(snare=[dict(t=e['t'], camada=e.get('camada')) for e in S['events']], hat=[dict(t=e['t']) for e in H['events']])


def pred():
    import run_export
    os.makedirs(OUT + 'pred', exist_ok=True)
    for m in json.load(open(OUTJ + 'manifest_v11.json', encoding='utf-8')):
        f = OUT + 'mix/' + m['id'] + '.wav'; pe = OUT + 'pred/' + m['id'] + '_export.json'; pd = OUT + 'pred/' + m['id'] + '_det2.json'
        if not os.path.exists(pe): run_export.run(f, pe); print('EXP', m['id'], flush=True)
        if not os.path.exists(pd):
            xs, sr = read_wav(f); save_json(pd, det2(xs, sr, json.load(open(pe)))); print('DET2', m['id'], flush=True)


def match(tr, pr, tol=.05):
    tr = np.asarray(tr, float); pr = np.asarray(pr, float); cand = []; out = []
    for j, p in enumerate(pr):
        i = np.searchsorted(tr, p)
        for k in (i - 1, i, i + 1):
            if 0 <= k < len(tr) and abs(tr[k] - p) <= tol: cand.append((abs(tr[k] - p), k, j))
    ut, up = set(), set()
    for d, k, j in sorted(cand):
        if k in ut or j in up: continue
        ut.add(k); up.add(j); out.append((k, j, pr[j] - tr[k]))
    return out


class Acc:
    def __init__(s): s.tp = s.fp = s.fn = 0; s.err = []
    def add(s, req, pred, neutral=(), excl=()):
        pred = [p for p in sorted(pred) if not any(a <= p < b for a, b in excl)]; req = [t for t in sorted(req) if not any(a <= t < b for a, b in excl)]
        P = match(req, pred); s.tp += len(P); s.fn += len(req) - len(P); s.err += [e for _, _, e in P]
        mp = {j for _, j, _ in P}; rest = [p for j, p in enumerate(pred) if j not in mp]; s.fp += len(rest) - len(match(sorted(neutral), rest))
    def res(s):
        p = s.tp / max(s.tp + s.fp, 1); r = s.tp / max(s.tp + s.fn, 1)
        return dict(F1=round(2 * p * r / max(p + r, 1e-9), 3), P=round(p, 3), R=round(r, 3), n=s.tp + s.fn, erro_ms=round(1000 * float(np.median(s.err)), 1) if s.err else None)


def evaluate(read_test):
    groups = {}
    for m in json.load(open(OUTJ + 'manifest_v11.json', encoding='utf-8')):
        dev = 'teste' if m['conjunto'] == 'teste' else 'dev'
        if dev == 'teste' and not read_test: continue
        J = json.load(open(OUT + 'gt/' + m['id'] + '.json', encoding='utf-8')); X = json.load(open(OUT + 'pred/' + m['id'] + '_export.json'))
        D = json.load(open(OUT + 'pred/' + m['id'] + '_det2.json')); L = J['rotulos']; sec = {s['nome']: (s['ini'], s['fim']) for s in J['secoes']}
        bar = 240.0 / J['bpm']; tl = lambda *ks: [t for k in ks for t in L.get(k, [])]; win_fill = [(sec['groove'][1] - 2 * bar, sec['groove'][1]), sec['buildup']]
        for key in (dev, dev + ':var' + J['variante']):
            g = groups.setdefault(key, {}); acc = lambda n: g.setdefault(n, Acc())
            req = tl('snare_backbeat', 'clap'); neu = tl('perc_top', 'crash', 'ghost')
            acc('caixa_backbeat|tuned4').add(req, [e['t'] for e in X['events']['snare']], neu, excl=win_fill)
            acc('caixa_backbeat|snare2_c1').add(req, [e['t'] for e in D['snare'] if e['camada'] == 1], neu, excl=win_fill)
            reqh = tl('hat_closed', 'hat_open'); neuh = tl('perc_top', 'crash')
            acc('hat|tuned4').add(reqh, [e['t'] for e in X['events']['hat']], neuh); acc('hat|hat2').add(reqh, [e['t'] for e in D['hat']], neuh)
    out = {k: {n: a.res() for n, a in sorted(g.items())} for k, g in sorted(groups.items())}
    save_json(OUTJ + 'placar_v11%s.json' % ('_teste' if read_test else ''), dict(versao='gt2-v1.1', tol_ms=50, placar=out))
    for k, g in out.items():
        for n, d in g.items(): print(k, n, d)


ESCUTA = [('VDX1_134BPM_You_Me_Kit_Dminor_A', 4, 12), ('VDX1_128BPM_Frontline_Kit_D_minor_A', 4, 12), ('VDX1_138BPM_Awake_Kit_Fminor_B', 4, 12)]   # so dev


def listen():
    """Escuta E3 (hat em destaque): compassos 4-12 (intro so com kick + hats -> entrada do groove com tops), musica -12 dB + bip 2,5 kHz
    em cada hat. Teste cego A/B por kit: um = verdade (hats programados), outro = hat2 (ordem por CRC; chave em info.json)."""
    import zlib
    os.makedirs(OUT + 'escuta', exist_ok=True); info = {}
    def bip(sr, f=2500, d=.05): t = np.arange(int(d * sr)) / sr; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))
    def render(x, sr, ts, t0, t1):
        seg = x[int(t0 * sr):int(t1 * sr)] * 10 ** (-12 / 20); bb = bip(sr)
        for t in ts:
            if t0 <= t < t1:
                i = int((t - t0) * sr); m = min(len(bb), len(seg) - i); seg[i:i + m] += bb[:m, None]
        return np.clip(seg / max(1.0, np.abs(seg).max() / .95), -1, 1)
    for kid, b0, b1 in ESCUTA:
        J = json.load(open(OUT + 'gt/' + kid + '.json', encoding='utf-8')); D = json.load(open(OUT + 'pred/' + kid + '_det2.json'))
        x, sr = read_wav(OUT + 'mix/' + J['arquivo']); bar = 240.0 / J['bpm']; a, b = b0 * bar, b1 * bar
        tr = sorted(J['rotulos'].get('hat_closed', []) + J['rotulos'].get('hat_open', [])); det = [e['t'] for e in D['hat']]
        flip = zlib.crc32(kid.encode()) % 2; A, B = (det, tr) if flip else (tr, det); s = kid[:24]
        write_wav(OUT + 'escuta/' + s + '_hat_A.wav', render(x.copy(), sr, A, a, b), sr); write_wav(OUT + 'escuta/' + s + '_hat_B.wav', render(x.copy(), sr, B, a, b), sr)
        n = lambda v: len([t for t in v if a <= t < b])
        info[s] = dict(id=kid, trecho_s=[round(a, 2), round(b, 2)], A='hat2' if flip else 'verdade', B='verdade' if flip else 'hat2', n_verdade=n(tr), n_hat2=n(det))
    save_json(OUT + 'escuta/info.json', info); print(json.dumps(info))


if __name__ == '__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--') + 1] == 'listen': listen()
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['build']
    {'build': build, 'pred': pred}.get(a[0], lambda: None)()
    if a[0] == 'eval': evaluate(len(a) > 1 and a[1] == 'teste')
