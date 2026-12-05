# Benchmark SINTETICO com gabarito exato (EXPERIMENT). Bateria sintetizada por padrao rítmico (tempos reais tocados = verdade) somada a
# acompanhamento real (stems Bass+Leads+Vocals da Sweet) em varios niveis. Sem downloads. Reprodutivel pela semente.
# Uso: blender -b --factory-startup --python synth_bench.py -- <pasta_stems_sweet> <pasta_saida>
import sys, os, json, glob, wave
import numpy as np, aud
a = sys.argv[sys.argv.index('--') + 1:]; STEMS, OUT = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
SR = 44100; DUR = 40.0; rng = np.random.default_rng(2027)

def hp(x, f): X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[fr < f] = 0; return np.fft.irfft(X, len(x))
def bp(x, lo, hi): X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[(fr < lo) | (fr > hi)] = 0; return np.fft.irfft(X, len(x))
def kick(p):
    t = np.arange(int(.45 * SR)) / SR; f = p['f1'] + (p['f0'] - p['f1']) * np.exp(-t / p['sw'])
    ph = 2 * np.pi * np.cumsum(f) / SR; y = np.sin(ph) * np.exp(-t / p['dec']); y[:int(.002 * SR)] += 0.3 * rng.standard_normal(int(.002 * SR)); return y
def snare(p):
    t = np.arange(int(.35 * SR)) / SR; n = bp(rng.standard_normal(len(t)), p['lo'], 9000) * np.exp(-t / p['ndec'])
    return 0.6 * n / np.abs(n).max() + 0.5 * np.sin(2 * np.pi * p['tone'] * t) * np.exp(-t / .07)
def clap(p):
    t = np.arange(int(.3 * SR)) / SR; env = sum(np.exp(-np.clip(t - d, 0, None) / .02) * (t >= d) for d in (0, .01, .02)) * np.exp(-t / .1)
    n = bp(rng.standard_normal(len(t)), 900, 6000) * env; return n / np.abs(n).max() * .8
def hat(p, open_=False):
    t = np.arange(int((.35 if open_ else .08) * SR)) / SR; n = hp(rng.standard_normal(len(t)), p['hf']) * np.exp(-t / (.12 if open_ else .02)); return .5 * n / np.abs(n).max()
PAT = {  # 16 passos por compasso (1=toca); h=hat fechado; ho=hat aberto
 'four_floor': dict(bpm=128, k='1000100010001000', s='0000100000001000', h='0010001000100010', ho='', clap=True),
 'house16':    dict(bpm=124, k='1000100010001000', s='0000100000001000', h='1111111111111111', ho='0010001000100010', clap=True, swing=.12),
 'breakbeat':  dict(bpm=100, k='1000001000100000', s='0000100000001000', h='1010101010101010', ho='', clap=False),
 'synco':      dict(bpm=112, k='1001001000100100', s='0000100100001000', h='1011101110111011', ho='', clap=False),
 'trap':       dict(bpm=140, k='1000000100100000', s='0000000010000000', h='1111111111111111', ho='', clap=False, roll=True),
 'dnb':        dict(bpm=170, k='1000000000100000', s='0000100000001000', h='1010101010101010', ho='', clap=False),
}
SPLIT = {'four_floor': 'treino', 'breakbeat': 'treino', 'synco': 'treino', 'house16': 'teste', 'trap': 'teste', 'dnb': 'teste'}
def make_drums(name):
    P = PAT[name]; bpm = P['bpm']; step = 60 / bpm / 4; y = np.zeros(int((DUR + 1) * SR), np.float32); truth = {'kick': [], 'snare': [], 'hat': []}
    kp = dict(f0=rng.uniform(140, 200), f1=rng.uniform(42, 58), sw=rng.uniform(.02, .04), dec=rng.uniform(.10, .18))
    sp = dict(lo=rng.uniform(1200, 2200), ndec=rng.uniform(.07, .13), tone=rng.uniform(170, 230)); hp_ = dict(hf=rng.uniform(6000, 8500))
    n = int(DUR / step)
    def put(cls, snd, t, v):
        t = max(t, 0.0); i = int(round(t * SR)); m = min(len(snd), len(y) - i)
        if m <= 0 or t >= DUR - .05: return
        y[i:i + m] += v * snd[:m]; truth[cls].append(round(t, 5))
    for i in range(n):
        s16 = i % 16; t = i * step + (P.get('swing', 0) * step if i % 2 else 0) + rng.uniform(-.004, .004)
        if P['k'][s16] == '1': put('kick', kick(kp), t, rng.uniform(.8, 1.0))
        if P['s'][s16] == '1': put('snare', clap(sp) if P['clap'] else snare(sp), t, rng.uniform(.8, 1.0))
        if P['h'][s16] == '1': put('hat', hat(hp_), t, rng.uniform(.35, .7))
        if P['ho'] and P['ho'][s16] == '1': put('hat', hat(hp_, True), t, .6)
        if P.get('roll') and s16 in (7, 15) and (i // 16) % 2: put('hat', hat(hp_), t + step / 2, .45)     # rolos de 32 avos
        if P['s'][s16] == '1' and P['clap']: put('snare', snare(sp), t, .35)                                  # camada snare+clap: 1 evento (dedup abaixo)
    for c in truth:                                                                                         # dedup (eventos a <20 ms contam como um)
        T = sorted(truth[c]); truth[c] = [t for k, t in enumerate(T) if k == 0 or t - T[k - 1] > .02]
    return y[:int(DUR * SR)], truth
def load_acc():
    acc = 0
    for nm in ('Bass', 'Leads', 'Vocals'):
        f = glob.glob(os.path.join(STEMS, nm + '*'))[0]; x = aud.Sound(f).resample(SR, False).data().astype(np.float32).mean(1); acc = acc + x
    return acc
ACC = load_acc(); meta = []
LEVELS = {'solo': None, 'acc_m6dB': -6.0, 'acc_0dB': 0.0, 'acc_p6dB': 6.0}
for name in PAT:
    d, truth = make_drums(name); rms_d = np.sqrt(np.mean(d[d != 0] ** 2)) if np.any(d) else 1
    off = int(rng.uniform(0, max(1, len(ACC) - len(d) - 1))); acc = ACC[off:off + len(d)]; rms_a = np.sqrt(np.mean(acc ** 2)) + 1e-9
    for lv, db in LEVELS.items():
        mix = d.copy() if db is None else d + acc * (rms_d / rms_a) * 10 ** (db / 20) * .5
        mix = (mix / np.abs(mix).max() * .9)
        fn = f'bench_{name}_{lv}'; w = wave.open(os.path.join(OUT, fn + '.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype('<i2').tobytes()); w.close()
        json.dump({'arquivo': fn + '.wav', 'padrao': name, 'bpm': PAT[name]['bpm'], 'nivel': lv, 'conjunto': SPLIT[name], 'dur_s': DUR, 'verdade': truth}, open(os.path.join(OUT, fn + '.json'), 'w'))
        meta.append(fn)
print('gerados', len(meta), 'arquivos em', OUT, '| eventos por padrao:', {n: {c: len(make_drums(n)[1][c]) for c in ('kick', 'snare', 'hat')} for n in ('four_floor', 'trap')})
