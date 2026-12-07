# FINAL DO ESTUDO item 1 (2026-12-07) - KICKS TRAP/808 REAIS na regua do GT1. EXPERIMENT (so medicao; nada e ajustado).
# One-shots LOCAIS (reference/Audio Reference/Samples/808 = TR-808 bd1-11; Trap and 808 Kicks = KSHMR Trap 808, Simple 808 Family, Trap Top Kick)
# tocados pelos padroes programados do GT1 (gen_trap: 808 longo monofonico com notas + top kick em camada; gen_house: 4x4 com bd 808/top kick)
# sobre o acompanhamento real do GT1 (Sweet 129, Freaky 129, Mambo 74->148). Demais pecas (caixa, hat...) = kits sinteticos do GT1.
# Verdade por construcao = inicio fisico (1a amostra >= -40 dB do pico; o sample e aparado nesse ponto). Divisao FIXA por ARQUIVO (familia de
# sample: Simple 808 'X Hi'/'X Lo' = mesma familia), por classe: ~60% treino / 20% validacao / 20% teste, ordem por CRC32 do nome.
# Uso: blender -b --factory-startup --python scripts/audio/fe808_build.py -- build | pred | eval [teste]
# Saida: lab/fe808/*.wav + *.json (local, fora do Git); placar em assets/audio/fe808/placar_fe808.json. Samples nunca no Git.
import sys, os, json, glob, zlib, time, re
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
import gt1_render as R
from gt1_kits import SynthKit, _load_any, SR, ONSET_DB

ROOT = R.ROOT; SAMP = ROOT + 'reference/Audio Reference/Samples/'
OUT = ROOT + 'lab/fe808/'; OUTJ = ROOT + 'assets/audio/fe808/'
ACC = ('Sweet', 'Freaky', 'Mambo')          # unicas faixas do GT1 com BPM no intervalo do trap (125-160)
N_MIX = {'treino': 16, 'validacao': 8, 'teste': 16}


def inventory():
    C = {'bd808': sorted(glob.glob(SAMP + '808/bd*.wav')),
         'trap808': sorted(glob.glob(SAMP + 'Trap and 808 Kicks/KSHMR Trap 808 *.wav')),
         'simple808': sorted(glob.glob(SAMP + 'Trap and 808 Kicks/KSHMR Simple 808 Family/*.wav')),
         'topkick': sorted(glob.glob(SAMP + 'Trap and 808 Kicks/KSHMR Trap Top Kick *.wav'))}
    inv = {}
    for cls, fs in C.items():
        fam = {}
        for f in fs:
            k = re.sub(r' (Hi|Lo|LoLo)$', '', os.path.basename(f)[:-4]) if cls == 'simple808' else os.path.basename(f)
            fam.setdefault(k, []).append(f)
        ks = sorted(fam, key=lambda k: zlib.crc32(k.encode()))
        n = len(ks); nt = max(1, round(.2 * n)); nv = max(1, round(.2 * n))
        for i, k in enumerate(ks):
            sp = 'teste' if i < nt else 'validacao' if i < nt + nv else 'treino'
            for f in fam[k]: inv[f] = dict(cls=cls, fam=k, split=sp)
    return inv


def load_shot(f):
    y = _load_any(f); pk = np.abs(y).max(); off = int(np.argmax(np.abs(y) >= pk * 10 ** (ONSET_DB / 20)))
    y = y[off:] / pk; y = y[:int(3.0 * SR)]
    n = int(.01 * SR)
    if len(y) > n: y[-n:] *= np.linspace(1, 0, n)
    return y.astype(np.float32)


class Kit808:
    """kick / kick_808 de one-shots reais (1 arquivo por mixagem, como numa producao); resto = SynthKit do GT1."""
    def __init__(self, seed, kick_f, k808_f):
        self.syn = SynthKit(seed); self.bank = {}
        if kick_f: self.bank['kick'] = load_shot(kick_f)
        if k808_f: self.bank['kick_808'] = load_shot(k808_f)
        self.origem = 'syn%d+%s+%s' % (seed, os.path.basename(kick_f or '-'), os.path.basename(k808_f or '-'))
    def hit(self, pc, rng):
        if pc in self.bank: return self.bank[pc], 0
        return self.syn.hit(pc, rng)


def build():
    os.makedirs(OUT, exist_ok=True); inv = inventory(); man = []; t_start = time.time()
    by = lambda sp, *cls: sorted(f for f, d in inv.items() if d['split'] == sp and d['cls'] in cls)
    plan = []
    for sp, N in N_MIX.items():
        for i in range(N): plan.append((ACC[i % 3], sp, i))
    for tname in ACC:
        folder, keys, refk, bpm0, _ = R.TRACKS[tname]
        acc = sum(R.load_st(R.find_stem(folder, k)) for k in keys); ref = R.load_st(R.find_stem(folder, refk)).mean(1)
        env, fps = R.onset_env(ref); del ref
        for (tn, sp, i) in plan:
            if tn != tname: continue
            fid = 'fe808_%s_%s_%02d' % (sp, tname, i); rng = np.random.default_rng(zlib.crc32(fid.encode()))
            genre = 'trap' if i % 2 == 0 else 'house'
            lvl = R.LEVELS[(i * 5 + i // 6) % len(R.LEVELS)]
            k808 = by(sp, 'trap808', 'simple808'); kk = by(sp, 'bd808', 'topkick')
            if genre == 'trap': kit = Kit808(R.KITS[sp][i % len(R.KITS[sp])], kk[int(rng.integers(len(kk)))], k808[int(rng.integers(len(k808)))])
            else: kit = Kit808(R.KITS[sp][i % len(R.KITS[sp])], kk[int(rng.integers(len(kk)))], None)
            L_seg = R.MAX_DRUM_S + 3.5; o = float(rng.uniform(4, max(5, len(acc) / SR - L_seg - 4)))
            score, abpm, aph = R.align(env, fps, o, L_seg, bpm0)
            lo, hi = R.GENRE_RANGE[genre]; dbpm = [abpm * o_ for o_ in (.5, 1, 2) if lo * .97 <= abpm * o_ <= hi * 1.03][0]
            T_acc = 60 / abpm; t0 = aph
            while t0 < .4: t0 += T_acc
            B = int(R.MAX_DRUM_S / (240 / dbpm)); A = R.Arr(dbpm, t0, rng, B); v = R.PROG_VAR[sp][i % len(R.PROG_VAR[sp])]
            nbars = (R.gen_trap if genre == 'trap' else R.gen_house)(A, v, B)
            dur_d = A.tb(nbars); n = int((dur_d + 2.0) * SR)
            rev = dict(send_db=float(rng.uniform(-16, -8)) if rng.random() < .75 else None, rt=float(rng.uniform(.35, 1.1)), seed=int(rng.integers(1e9)))
            D, truth = R.render_drums(A.ev, kit, n, rng, rev); truth = R.dedup(truth)
            seg = acc[int(o * SR):int(o * SR) + n]
            if len(seg) < n: seg = np.vstack([seg, np.zeros((n - len(seg), 2), np.float32)])
            seg = seg * (R.rms_active(D) / R.rms_active(seg) * 10 ** (-lvl / 20)); sc = None
            if rng.random() < .55:
                sc = dict(prof=round(float(rng.uniform(.3, .6)), 2), release_s=round(float(rng.uniform(.12, .22)), 3))
                seg = seg * R.sidechain(n, [t for t, l, p, v_ in truth if R.GROUP.get(l) == 'kick'], sc['prof'], sc['release_s'])[:, None]
            ratio, thr = float(rng.uniform(2, 4)), float(rng.uniform(0, 4)); R.write_wav(OUT + fid + '.wav', R.master(D + seg, ratio, thr, rng))
            rot = {}
            for t, lab, pc, v_ in truth: rot.setdefault(lab, []).append(round(t, 5))
            J = dict(versao='fe808-v1', arquivo=fid + '.wav', conjunto=sp, genero=genre, acompanhamento=tname, kit=kit.origem, bateria_rel_db=lvl,
                     sidechain=sc, bpm=round(float(A.bpm), 3), dur_s=round(n / SR, 3), secoes=sorted(A.sec, key=lambda s: s.get('ini', s.get('t'))),
                     downbeats_s=[round(A.tb(b), 5) for b in range(nbars + 1)], beats_s=[round(A.t0 + k * A.T, 5) for k in range(4 * nbars + 1)], rotulos=rot)
            json.dump(J, open(OUT + fid + '.json', 'w'), separators=(',', ':'))
            man.append(dict(id=fid, conjunto=sp, genero=genre, acompanhamento=tname, kit=kit.origem, lvl=lvl, n_kick=sum(len(rot.get(l, [])) for l in ('kick', 'kick_808', 'kick_soft'))))
            print('FE808', fid, genre, kit.origem, 'lvl', lvl, '(%.0fs)' % (time.time() - t_start), flush=True)
        del acc
    os.makedirs(OUTJ, exist_ok=True)
    json.dump(dict(versao='fe808-v1', divisao={os.path.basename(f): d['split'] for f, d in sorted(inv.items())}, arquivos=man),
              open(OUTJ + 'manifest_fe808.json', 'w'), indent=0)


def pred():
    from analyser import kick2, pipeline
    P4 = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
    for jf in sorted(glob.glob(OUT + 'fe808_*.json')):
        if jf.endswith('_pred.json'): continue
        po = jf[:-5] + '_pred.json'
        if os.path.exists(po): continue
        J = json.load(open(jf)); xs, sr = R.load_st(OUT + J['arquivo']), SR; xm = xs.mean(1)
        K = kick2.detect_kick(xm, sr, xs); r = pipeline.analyse(xm, sr, P4, x_lr=xs)
        json.dump(dict(kick2=[float(e['t']) for e in K], tuned4=[float(e['t']) for e in r['events']['kick']], tuned4_bpm=r['bpm']), open(po, 'w'))
        print('PRED', J['arquivo'], len(K), len(r['events']['kick']), flush=True)


def evaluate(read_test):
    from eval_onsets import match
    KL = ('kick', 'kick_808', 'kick_soft'); acc = {}
    for jf in sorted(glob.glob(OUT + 'fe808_*.json')):
        if jf.endswith('_pred.json'): continue
        J = json.load(open(jf)); sp = J['conjunto']
        if sp == 'teste' and not read_test: continue
        Pd = json.load(open(jf[:-5] + '_pred.json')); T = sorted(t for l in KL for t in J['rotulos'].get(l, []))
        O = sorted(t for l in ('crash',) for t in J['rotulos'].get(l, []))
        cls = 'trap808' if J['genero'] == 'trap' else ('bd808' if '/bd' in ('/' + J['kit'].split('+')[1]) else 'topkick')
        for det in ('kick2', 'tuned4'):
            P = sorted(Pd[det]); pr = match(T, P); used = {j for _, j in pr}
            rest = [P[j] for j in range(len(P)) if j not in used]; fp = len(rest) - len(match(O, rest))
            for key in ('dev' if sp != 'teste' else 'teste', '%s|%s' % ('dev' if sp != 'teste' else 'teste', cls),
                        '%s|lvl%+d' % ('dev' if sp != 'teste' else 'teste', J['bateria_rel_db'])):
                a = acc.setdefault(det, {}).setdefault(key, dict(tp=0, fp=0, fn=0, err=[]))
                a['tp'] += len(pr); a['fp'] += fp; a['fn'] += len(T) - len(pr); a['err'] += [(P[j] - T[i]) * 1000 for i, j in pr]
    out = {}
    for det, d in acc.items():
        for k, a in sorted(d.items()):
            p = a['tp'] / max(1, a['tp'] + a['fp']); r = a['tp'] / max(1, a['tp'] + a['fn'])
            out.setdefault(det, {})[k] = dict(F1=round(2 * p * r / max(1e-9, p + r), 3), P=round(p, 3), R=round(r, 3), n=a['tp'] + a['fn'],
                                              err_med_ms=round(float(np.median(a['err'])), 1) if a['err'] else None)
    os.makedirs(OUTJ, exist_ok=True); fn = OUTJ + 'placar_fe808%s.json' % ('_teste' if read_test else '')
    json.dump(dict(versao='fe808-v1', tolerancia_ms=50, gerado_em=time.strftime('%Y-%m-%d %H:%M'), placar=out), open(fn, 'w'), indent=1)
    for det in out:
        for k, v in out[det].items():
            if '|' not in k or 'lvl' not in k: print(det, k, v)


def solo():
    """Diagnostico: cada sample SOZINHO em 4x4 a 128 BPM (20 s, ruido -50 dB) -> recall do kick2 por arquivo (timbre x detector)."""
    from analyser import kick2
    out = {}
    for f, d in sorted(inventory().items()):
        y = load_shot(f); n = int(20 * SR); x = np.zeros(n, np.float32); T = 60 / 128; ts = np.arange(1, 40) * T
        for t in ts:
            i = int(t * SR); m = min(len(y), n - i, int(T * SR)); x[i:i + m] += 0.7 * y[:m]
        x += 0.003 * np.random.default_rng(0).standard_normal(n).astype(np.float32)
        kt = np.array([e['t'] for e in kick2.detect_kick(x, SR, np.stack([x, x], 1))])
        hit = int(sum(np.any(np.abs(kt - t) < .05) for t in ts)) if len(kt) else 0
        e = np.cumsum(y.astype(float) ** 2); t90 = float(np.argmax(e >= .9 * e[-1]) / SR)
        sp = np.abs(np.fft.rfft(y[:8192], 16384)); fr = np.fft.rfftfreq(16384, 1 / SR)
        out[os.path.relpath(f, SAMP)] = dict(cls=d['cls'], split=d['split'], solo_recall=round(hit / 39, 2), t90_s=round(t90, 3),
                                              frac_grave=round(float((sp[fr < 150] ** 2).sum() / (sp ** 2).sum()), 2))
    json.dump(out, open(OUTJ + 'solo_kick2.json', 'w'), indent=0)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['build']
    if a[0] == 'solo': solo()
    if a[0] == 'build': build()
    elif a[0] == 'pred': pred()
    elif a[0] == 'eval': evaluate(len(a) > 1 and a[1] == 'teste')
