"""GT1 (2026-12-05) - kits de bateria para o gabarito independente. EXPERIMENT.
Interface unica: kit.hit(peca, rng) -> (amostra mono float32 com pico 1, deslocamento_inicio_fisico em amostras).
- SynthKit(seed): timbres sinteticos NOSSOS (variacao de timbre/afinacao/decaimento pela semente). Ataque na amostra 0 => deslocamento 0.
- SampleKit(pasta): one-shots do usuario (packs reais, quando vierem). Le wav/mp3/flac/aif, faz mono, reamostra, normaliza pico e mede
  o INICIO FISICO = 1a amostra com |x| >= pico * 10^(-40/20) (-40 dB do pico). O renderizador posiciona a amostra para que esse ponto caia
  exatamente no tempo do gabarito. Pecas que faltarem no pack caem num SynthKit de reserva (registrado em kit.origem).
Pecas: kick, kick_soft (grave sem ataque, rampa 8-20 ms), kick_808 (longo, com glide), snare, clap, rim, hat_closed, hat_open, hat_pedal,
ride, crash, tom_hi, tom_mid, tom_lo.
Nomes de arquivo aceitos no pack (prefixo, sem caixa): ver PACK_NAMES."""
import os, glob
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
PIECES = ('kick', 'kick_soft', 'kick_808', 'snare', 'clap', 'rim', 'hat_closed', 'hat_open', 'hat_pedal', 'ride', 'crash', 'tom_hi', 'tom_mid', 'tom_lo')
PACK_NAMES = {'kick': ('kick', 'bd', 'bassdrum'), 'kick_soft': ('kicksoft', 'kick_soft', 'softkick', 'subkick'), 'kick_808': ('808', 'kick808', 'kick_808'),
              'snare': ('snare', 'sd'), 'clap': ('clap', 'cp'), 'rim': ('rim', 'sidestick', 'rs'), 'hat_closed': ('hat_closed', 'hh_closed', 'chh', 'closedhat', 'ch'),
              'hat_open': ('hat_open', 'hh_open', 'ohh', 'openhat', 'oh'), 'hat_pedal': ('hat_pedal', 'hh_pedal', 'phh', 'pedal'), 'ride': ('ride',),
              'crash': ('crash', 'cymbal'), 'tom_hi': ('tom_hi', 'hitom', 'tom1'), 'tom_mid': ('tom_mid', 'midtom', 'tom2'), 'tom_lo': ('tom_lo', 'lowtom', 'floortom', 'tom3')}
N_VAR = 6
ONSET_DB = -40.0

def _filt(x, kind, f, order=4):
    f = np.atleast_1d(f) / (SR / 2); f = np.clip(f, 1e-4, 0.999)
    return sosfilt(butter(order, f if kind != 'band' else f, btype={'hp': 'highpass', 'lp': 'lowpass', 'band': 'bandpass'}[kind], output='sos'), x)

def _t(sec): return np.arange(int(sec * SR)) / SR

def _norm(y):
    y = np.asarray(y, np.float64); m = np.abs(y).max(); return (y / m if m > 0 else y).astype(np.float32)

def _metal(t, base, r):
    ratios = np.array([2, 3, 4.16, 5.43, 6.79, 8.21]) * r.uniform(.97, 1.03, 6)
    return sum(np.sign(np.sin(2 * np.pi * base * q * t + r.uniform(0, 6.28))) for q in ratios)

class SynthKit:
    def __init__(self, seed):
        self.seed = seed; self.origem = 'synth_k%d' % seed; r = np.random.default_rng(10_000 + seed)
        self.p = p = dict(
            k_f0=r.uniform(110, 230), k_f1=r.uniform(42, 64), k_sw=r.uniform(.012, .045), k_dec=r.uniform(.12, .34), k_click=r.uniform(.05, .45), k_drive=r.uniform(1, 3.5),
            ks_f=r.uniform(44, 60), ks_att=r.uniform(.008, .020), ks_dec=r.uniform(.20, .38),
            b_f=r.uniform(36, 55), b_dec=r.uniform(.6, 1.6), b_drive=r.uniform(1.5, 4.5), b_glide=r.uniform(1.4, 2.4),
            s_tone=r.uniform(160, 260), s_lo=r.uniform(700, 2300), s_hi=r.uniform(6500, 10500), s_ndec=r.uniform(.07, .20), s_tdec=r.uniform(.03, .09), s_mix=r.uniform(.3, .7),
            c_n=int(r.integers(3, 5)), c_sp=r.uniform(.006, .014), c_lo=r.uniform(700, 1600), c_hi=r.uniform(4500, 8500), c_tail=r.uniform(.06, .18),
            h_base=r.uniform(300, 480), h_hp=r.uniform(6000, 9500), h_cdec=r.uniform(.018, .06), h_odec=r.uniform(.2, .45), h_noise=r.uniform(.2, .7),
            t_f=r.uniform(90, 140), t_dec=r.uniform(.15, .35))
        self.bank = {pc: [_norm(self._make(pc, np.random.default_rng(seed * 1000 + i * 31 + PIECES.index(pc)))) for i in range(N_VAR)] for pc in PIECES}

    def _make(self, pc, r):
        p = self.p; j = lambda v, s=.04: v * r.uniform(1 - s, 1 + s)
        if pc == 'kick':
            t = _t(.6); f = j(p['k_f1']) + (j(p['k_f0']) - p['k_f1']) * np.exp(-t / j(p['k_sw'])); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / j(p['k_dec']))
            n = int(.003 * SR); y[:n] += p['k_click'] * _filt(r.standard_normal(n), 'hp', 1500) * np.linspace(1, 0, n); g = p['k_drive']; return np.tanh(g * y) / np.tanh(g)
        if pc == 'kick_soft':   # pulso grave sem ataque (Mambo 8-23 s, confirmado pelo usuario): rampa senoidal, sem clique, quase sem varredura
            t = _t(.6); a = j(p['ks_att'], .15); f = j(p['ks_f']) * (1 + .25 * np.exp(-t / .04)); y = np.sin(2 * np.pi * np.cumsum(f) / SR)
            env = np.where(t < a, np.sin(np.pi / 2 * t / a) ** 2, np.exp(-(t - a) / j(p['ks_dec']))); return y * env
        if pc == 'kick_808':
            t = _t(2.2); f1 = j(p['b_f'], .02); f = f1 * (1 + (p['b_glide'] - 1) * np.exp(-t / .045)); y = np.sin(2 * np.pi * np.cumsum(f) / SR)
            env = np.exp(-t / j(p['b_dec'], .1)) * (1 - np.exp(-t / .0015)); y = y * env; n = int(.002 * SR); y[:n] += .15 * r.standard_normal(n) * np.linspace(1, 0, n)
            g = p['b_drive']; return np.tanh(g * y) / np.tanh(g)
        if pc == 'snare':
            t = _t(.5); tone = (np.sin(2 * np.pi * j(p['s_tone']) * t) + .5 * np.sin(2 * np.pi * 1.52 * p['s_tone'] * t)) * np.exp(-t / j(p['s_tdec']))
            nz = _filt(r.standard_normal(len(t)), 'band', [j(p['s_lo']), p['s_hi']], 2) * np.exp(-t / j(p['s_ndec'])); nz /= np.abs(nz).max() + 1e-9
            return (1 - p['s_mix']) * tone + p['s_mix'] * nz * 1.6
        if pc == 'clap':
            t = _t(.45); env = np.zeros_like(t)
            for k in range(p['c_n']): d = k * j(p['c_sp'], .15); env += (t >= d) * np.exp(-np.clip(t - d, 0, None) / .006) * (.8 if k < p['c_n'] - 1 else 1)
            d = (p['c_n'] - 1) * p['c_sp']; env += (t >= d) * np.exp(-np.clip(t - d, 0, None) / j(p['c_tail'])) * .7
            return _filt(r.standard_normal(len(t)), 'band', [j(p['c_lo']), j(p['c_hi'])], 2) * env
        if pc == 'rim':
            t = _t(.12); return _filt(r.standard_normal(len(t)), 'band', [1500, 4500], 2) * np.exp(-t / .008) + .6 * np.sin(2 * np.pi * j(520) * t) * np.exp(-t / .025)
        if pc in ('hat_closed', 'hat_open', 'hat_pedal', 'ride'):
            dec = {'hat_closed': p['h_cdec'], 'hat_open': p['h_odec'], 'hat_pedal': .012, 'ride': 1.0}[pc]; t = _t(min(2.0, dec * 6 + .05))
            m = _metal(t, j(p['h_base'] * (1.35 if pc == 'ride' else 1), .02), r) / 6 + p['h_noise'] * r.standard_normal(len(t))
            y = _filt(m, 'hp', j(p['h_hp'] * (.6 if pc == 'ride' else 1)), 4) * np.exp(-t / j(dec, .1)) * (1 - np.exp(-t / .0004))
            if pc == 'ride': y = y + .5 * _filt(_metal(t, 1.9 * p['h_base'], r), 'band', [3000, 9000], 2) * np.exp(-t / .08) / 6
            return y
        if pc == 'crash':
            t = _t(2.0); return _filt(r.standard_normal(len(t)) + .4 * _metal(t, p['h_base'] * .8, r) / 6, 'hp', 2500, 2) * np.exp(-t / j(1.1, .2)) * (1 - np.exp(-t / .0008))
        if pc.startswith('tom'):
            f0 = p['t_f'] * {'tom_hi': 1.6, 'tom_mid': 1.2, 'tom_lo': .85}[pc]; t = _t(.7); f = j(f0) * (1 + .5 * np.exp(-t / .03))
            y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / j(p['t_dec'])); n = int(.004 * SR); y[:n] += .2 * _filt(r.standard_normal(n), 'hp', 1000); return y
        raise KeyError(pc)

    def hit(self, pc, rng): b = self.bank[pc]; return b[int(rng.integers(len(b)))], 0


def _load_any(f):
    """Le um one-shot (wav/aiff/flac/mp3) -> mono float32 em SR. Usa soundfile/librosa do laboratorio (import lab_env antes)."""
    import librosa
    y, _ = librosa.load(f, sr=SR, mono=True); return y.astype(np.float32)

class SampleKit:
    """Pack de one-shots do usuario. pasta/<qualquer subpasta>/<prefixo>*.wav (prefixos em PACK_NAMES). Faltou peca -> reserva sintetica."""
    def __init__(self, pasta, reserva_seed=0):
        self.pasta = pasta; self.reserva = SynthKit(reserva_seed); self.bank = {}; self.origem = {}
        files = [f for e in ('wav', 'aif', 'aiff', 'flac', 'mp3') for f in glob.glob(os.path.join(pasta, '**', '*.' + e), recursive=True)]
        for pc in PIECES:   # prefixos mais longos primeiro evita 'kick' capturar 'kick_808'
            got = []
            for f in files:
                nm = os.path.basename(f).lower().replace(' ', '_').replace('-', '_')
                best = max(((len(q), c) for c, qs in PACK_NAMES.items() for q in qs if nm.startswith(q)), default=(0, None))[1]
                if best == pc: got.append(f)
            if got:
                L = []
                for f in sorted(got):
                    y = _load_any(f); pk = np.abs(y).max()
                    if pk <= 0: continue
                    off = int(np.argmax(np.abs(y) >= pk * 10 ** (ONSET_DB / 20)))   # inicio fisico (-40 dB do pico)
                    L.append((y / pk, off))
                if L: self.bank[pc] = L; self.origem[pc] = 'pack'
            if pc not in self.bank: self.origem[pc] = self.reserva.origem
        self.descr = 'pack:%s' % os.path.basename(os.path.normpath(pasta))

    def hit(self, pc, rng):
        if pc in self.bank: y, off = self.bank[pc][int(rng.integers(len(self.bank[pc])))]; return y, off
        return self.reserva.hit(pc, rng)
