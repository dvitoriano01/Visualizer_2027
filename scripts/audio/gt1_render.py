# GT1 (2026-12-05) - GABARITO DE BATERIA INDEPENDENTE (EXPERIMENT). Misturas controladas com tempo EXATO de cada evento:
# grooves humanos do GMD (MIDI, Magenta, CC BY 4.0) + padroes programados (house/techno, trap/808, pop eletronico, dnb) com viradas,
# rolls acelerando em build-ups, contratempos de clap, ghost notes, kicks graves sem ataque e 808 longo; tocados por kits sinteticos NOSSOS
# (gt1_kits.py; pack real do usuario via --kit pack:<pasta>) sobre acompanhamento REAL (stems Bass/Other(Leads)/Vocals, SEM Drums) das 6 faixas,
# alinhado em BPM/fase ao acompanhamento, estereo, sidechain opcional, reverb de sala, compressor + limitador no master.
# Verdade = inicio fisico do evento (amostra). Divisao fixa treino/validacao/teste por groove, por faixa de acompanhamento e por kit.
# Uso: blender -b --factory-startup --python scripts/audio/gt1_render.py -- [--only teste] [--kit pack:<pasta>] [--tag sufixo] [--limit N]
# Saida: wavs em lab/gt1/ (fora do Git); JSON por arquivo + manifest em assets/audio/gt1/ (no Git).
import sys, os, json, glob, csv, wave, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, aud
from scipy.signal import fftconvolve, sosfilt, butter
from midi_reader import notes as midi_notes
from gt1_kits import SynthKit, SampleKit, SR

ROOT = 'F:/Projetos_2/Visualizer_2027/'; GMD = ROOT + 'reference/datasets/groove/'
OUT_WAV = ROOT + 'lab/gt1/'; OUT_JSON = ROOT + 'assets/audio/gt1/'
ST = ROOT + 'reference/Audio Reference/Stems/'
# faixa: (pasta, stems do acompanhamento, stem SO para alinhar fase/BPM, BPM do titulo, conjunto)
TRACKS = {
 'Sweet':       ('C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT', ('Bass-', 'Leads-', 'Vocals-'), 'Metronome-', 129, 'treino'),
 'Candy':       (ST + 'Candy Shop _Sample_-Gb minor-98bpm-441hz', ('-Bass-', '-Other-', '-Vocals-'), '-Drums-', 98, 'treino'),
 'Idaho':       (ST + 'Private Idaho _Remix _-E minor-166bpm-442hz', ('-Bass-', '-Other-', '-Vocals-'), '-Drums-', 166, 'treino'),
 'LoveMissile': (ST + 'Love Missile F111 _Re-Recording Part II_-E major-96bpm-440hz', ('-Bass-', '-Other-', '-Vocals-'), '-Drums-', 96, 'validacao'),
 'Freaky':      (ST + 'Freaky 1 _Sample_-D minor-129bpm-440hz', ('-Bass-', '-Other-', '-Vocals-'), '-Drums-', 129, 'teste'),
 'Mambo':       (ST + 'Mambo _Sample_-B major-74bpm-443hz', ('-Bass-', '-Other-', '-Vocals-'), '-Drums-', 74, 'teste'),
}
N_PER_TRACK = {'treino': 32, 'validacao': 24, 'teste': 18}
KITS = {'treino': list(range(0, 6)), 'validacao': [6, 7], 'teste': [8, 9, 10]}
PROG_VAR = {'treino': list(range(0, 6)), 'validacao': [6, 7], 'teste': [8, 9]}      # variante de padrao programado = "groove" programado
GMD_SPLIT = {'train': 'treino', 'validation': 'validacao', 'test': 'teste'}          # divisao oficial do GMD (Magenta), por performance
GENRE_RANGE = {'house': (118, 150), 'trap': (125, 160), 'pop': (88, 130), 'dnb': (158, 178)}
LEVELS = [-12, -9, -6, -3, 0, 3]                                                      # bateria relativa ao acompanhamento (dB RMS)
MAX_DRUM_S = 52.0
# GMD (Roland TD-11; conferido pelo histograma de notas, ver handoff GT1): nota -> peca
GMD_MAP = {36: 'kick', 35: 'kick', 38: 'snare', 40: 'snare', 37: 'rim', 42: 'hat_closed', 22: 'hat_closed', 44: 'hat_pedal', 46: 'hat_open', 26: 'hat_open',
           48: 'tom_hi', 50: 'tom_hi', 45: 'tom_mid', 47: 'tom_mid', 43: 'tom_lo', 58: 'tom_lo', 49: 'crash', 55: 'crash', 57: 'crash', 52: 'crash',
           51: 'ride', 59: 'ride', 53: 'ride'}
GROUP = {'kick': 'kick', 'kick_soft': 'kick', 'kick_808': 'kick', 'snare_backbeat': 'snare', 'snare_fill': 'snare', 'snare_roll': 'snare', 'clap': 'snare',
         'clap_offbeat': 'snare', 'ghost': 'snare', 'hat_closed': 'hat', 'hat_open': 'hat', 'hat_roll': 'hat'}
NEUTRAL = ('tom', 'rim', 'ride', 'crash', 'hat_pedal')
LEVEL = {'kick': 1.0, 'kick_soft': .55, 'kick_808': .9, 'snare': .75, 'clap': .7, 'rim': .45, 'hat_closed': .32, 'hat_open': .3, 'hat_pedal': .2, 'ride': .26,
         'crash': .3, 'tom_hi': .6, 'tom_mid': .6, 'tom_lo': .65}
SEND = ('snare', 'clap', 'rim', 'tom_hi', 'tom_mid', 'tom_lo')
GHOST_VN = 50          # GMD: velocidade normalizada (p90 da peca no arquivo -> 110) abaixo disso = ghost


def find_stem(folder, key):
    f = [p for p in glob.glob(os.path.join(folder, '*.mp3')) if key in os.path.basename(p)]
    assert len(f) == 1, (folder, key, f); return f[0]

def load_st(f):
    x = aud.Sound(f).resample(SR, False).data().astype(np.float32)
    return np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]

def onset_env(x, hop=220):
    """Envelope de onset barato (fluxo de log-energia em 2 bandas), so para ALINHAR o acompanhamento (nunca e verdade)."""
    env = 0
    for sos in (butter(4, 150 / (SR / 2), 'low', output='sos'), butter(4, 2000 / (SR / 2), 'high', output='sos')):
        y = sosfilt(sos, x); n = len(y) // hop; e = np.log(1e-7 + (y[:n * hop].reshape(n, hop) ** 2).mean(1)); env = env + np.maximum(0, np.diff(e, prepend=e[0]))
    return env, SR / hop

def align(env, fps, o, L, bpm0):
    best = (-1, None, None); k = None
    for bpm in bpm0 * (1 + np.linspace(-.006, .006, 25)):
        T = 60 / bpm; ph = np.arange(0, T, 1 / fps); kk = np.arange(int(L / T) - 1)
        idx = np.round((o + ph[:, None] + T * kk[None, :]) * fps).astype(int); idx = np.clip(idx, 0, len(env) - 1); sc = env[idx].sum(1)
        i = int(np.argmax(sc)); r = sc[i] / (sc.mean() + 1e-9)
        if r > best[0]: best = (r, bpm, ph[i])
    return best   # (razao pico/media do pente, bpm refinado, fase do 1o tempo relativa a o)


# ----------------------------------------------------------------- arranjo -----------------------------------------------------------------
class Arr:
    def __init__(self, bpm, t0, rng, nbars):
        self.bpm, self.T, self.t0, self.rng, self.nb = bpm, 60 / bpm, t0, rng, nbars; self.bar = 4 * self.T; self.ev = []; self.sec = []
    def tb(self, b): return self.t0 + b * self.bar
    def tt(self, b, step, sub=16, swing=0.0):
        st = self.bar / sub; t = self.tb(b) + step * st
        return t + (swing * st if swing and sub == 16 and step % 2 else 0)
    def add(self, t, piece, vel, label, pan=0.0, jit=.003, semi=0):
        if jit: t += float(np.clip(self.rng.normal(0, jit), -2.5 * jit, 2.5 * jit))
        self.ev.append([max(t, .05), piece, int(np.clip(vel, 1, 127)), label, pan, semi])
    def section(self, tipo, b0, b1): self.sec.append(dict(tipo=tipo, ini=round(self.tb(b0), 5), fim=round(self.tb(b1), 5)))
    def mark(self, tipo, b): self.sec.append(dict(tipo=tipo, t=round(self.tb(b), 5)))
    def clear(self, t0, t1, keep=()):
        self.ev = [e for e in self.ev if not (t0 - 1e-3 <= e[0] < t1 - 1e-3) or e[1] in keep]

def buildup(A, b0, nb, piece, label, kick_until=None, kick_piece='kick', pan=0.0):
    """Roll acelerando (caixa ou clap) com crescendo; termina no drop (b0+nb) com crash + kick."""
    divs = {1: [16], 2: [8, 16], 3: [4, 8, 16], 4: [4, 8, 16, 16]}[nb]
    tot = sum(divs); k = 0
    for i, d in enumerate(divs):
        for s in range(d):
            v = 45 + 75 * (k / max(1, tot - 1)); k += 1; A.add(A.tt(b0 + i, s, d), piece, v, label, pan, jit=.002)
        if i == nb - 1 and d == 16:   # ultima metade do ultimo compasso em 32 avos
            for s in range(16, 32):
                if s % 2: A.add(A.tt(b0 + i, s, 32), piece, 100 + 20 * s / 32, label, pan, jit=.0015)
    if kick_until is not None:
        for b in range(b0, min(b0 + nb, kick_until)):
            for q in range(4): A.add(A.tt(b, 4 * q), kick_piece, 105, 'kick' if kick_piece == 'kick' else kick_piece, 0)
    A.section('buildup', b0, b0 + nb); A.mark('drop', b0 + nb); A.add(A.tb(b0 + nb), 'crash', 110, 'crash', A.rng.uniform(-.3, .3))

def hats_line(A, b, pat, vel, pan, swing=0.0, piece='hat_closed', label='hat_closed'):
    for s, c in enumerate(pat):
        if c == '1': A.add(A.tt(b, s, 16, swing), piece, vel * A.rng.uniform(.8, 1.05) * (1.1 if s % 4 == 0 else 1), label, pan)

def hat_roll(A, b, beat, div, vel, pan, beats=1.0):
    """Rolo de hat: 'div' notas por tempo (6 = tercina de 16, 8 = 32 avos, 12 = metralhadora)."""
    n = int(div * beats); t0 = A.tb(b) + beat * A.T
    for i in range(n): A.add(t0 + i * A.T / div, 'hat_closed', vel * (.75 + .25 * i / n), 'hat_roll', pan, jit=.001)

def gen_house(A, v, B):
    r = np.random.default_rng(5000 + v); sw = float(r.choice([0, 0, .08, .14])); hat16 = r.random() < .5; soft_intro = A.rng.random() < .5
    roll_piece = 'clap' if r.random() < .4 else 'snare'; offp = r.uniform(.12, .35); ph = A.rng.uniform(-.3, .3); pc = A.rng.uniform(-.15, .15)
    nA = 8; nI = 4; nBu = 4 if B >= 20 else 2; nB = max(2, B - nI - nA - nBu)
    def bar(b, kick=True, kp='kick', off=False):
        if kick:
            for q in range(4): A.add(A.tt(b, 4 * q), kp, 108 if kp == 'kick' else 90, kp, 0)
        for q in (1, 3): A.add(A.tt(b, 4 * q), 'clap', 112, 'clap', pc)
        hats_line(A, b, '1111111111111111' if hat16 else '1010101010101010', 70, ph, sw)
        for q in range(4): A.add(A.tt(b, 4 * q + 2), 'hat_open', 80, 'hat_open', -ph)
        if off:
            for s in (3, 7, 10, 11, 14, 15):
                if A.rng.random() < offp: A.add(A.tt(b, s, 16, sw), 'clap', 85, 'clap_offbeat', pc)
    for b in range(nI):
        kp = 'kick_soft' if soft_intro else 'kick'
        for q in range(4): A.add(A.tt(b, 4 * q), kp, 100, kp, 0)
        hats_line(A, b, '1010101010101010', 60, ph, sw)
    A.section('intro', 0, nI)
    for b in range(nI, nI + nA): bar(b, off=b >= nI + 4)
    A.section('groove', nI, nI + nA)
    fb = nI + nA - 1; A.clear(A.tt(fb, 8), A.tb(fb + 1), keep=('kick', 'hat_closed', 'hat_open'))   # virada curta: caixa 16 avos na 2a metade
    for s in range(8, 16): A.add(A.tt(fb, s), 'snare', 70 + 5 * (s - 8), 'snare_fill', 0)
    A.section('virada', fb + .5, fb + 1)
    b0 = nI + nA; buildup(A, b0, nBu, roll_piece, 'snare_roll', kick_until=b0 + nBu // 2, pan=pc)
    for b in range(b0, b0 + nBu): hats_line(A, b, '0010001000100010', 55, ph)
    for b in range(b0 + nBu, b0 + nBu + nB): bar(b, off=True)
    A.section('groove', b0 + nBu, b0 + nBu + nB); return b0 + nBu + nB

def gen_trap(A, v, B):
    r = np.random.default_rng(6000 + v); pats = ['1000000100100000', '1000001000100100', '1001000000100010', '1000000000100100', '1000000100000010']
    kp = pats[int(r.integers(len(pats)))]; layer = r.random() < .5; sp = ['clap', 'snare', 'both'][int(r.integers(3))]; hb = '1111111111111111' if r.random() < .5 else '1010101010101010'
    rollp = r.uniform(.08, .2); offs = r.uniform(.1, .3); semis = [0, 0, 0, 3, 5, 7, -2, -5]; ph = A.rng.uniform(-.3, .3)
    nI = 2 if B < 18 else 4; nA = 8; nBu = 2 if r.random() < .6 else 0; nB = max(2, B - nI - nA - nBu)
    def bar(b, snare=True, k808=True):
        if k808:
            for s, c in enumerate(kp):
                if c == '1':
                    A.add(A.tt(b, s), 'kick_808', 105, 'kick_808', 0, semi=int(semis[int(A.rng.integers(len(semis)))]))
                    if layer and s == 0: A.add(A.tt(b, s), 'kick', 90, None, 0, jit=0)      # camada no mesmo evento (sem rotulo proprio)
        if snare:
            t = A.tt(b, 8); lab = 'clap' if sp == 'clap' else 'snare_backbeat'
            A.add(t, 'clap' if sp == 'clap' else 'snare', 115, lab, 0)
            if sp == 'both': A.add(t, 'clap', 100, None, 0)
            for s in (11, 14, 15):
                if A.rng.random() < offs: A.add(A.tt(b, s), 'clap' if sp == 'clap' else 'snare', 80, 'clap_offbeat' if sp == 'clap' else 'snare_fill', 0)
        for q in range(4):
            if A.rng.random() < rollp:
                hat_roll(A, b, q + (.5 if A.rng.random() < .5 else 0), int(A.rng.choice([6, 8, 12])), 65, ph, beats=.5 if A.rng.random() < .6 else 1.0)
            else:
                for s in range(4):
                    if hb[4 * q + s] == '1': A.add(A.tt(b, 4 * q + s), 'hat_closed', 62 * A.rng.uniform(.8, 1.05), 'hat_closed', ph)
        if A.rng.random() < .25: A.add(A.tt(b, 14), 'hat_open', 70, 'hat_open', -ph)
    for b in range(nI): bar(b, snare=False, k808=b >= nI // 2)
    A.section('intro', 0, nI)
    for b in range(nI, nI + nA): bar(b)
    A.section('groove', nI, nI + nA); b0 = nI + nA
    if nBu: buildup(A, b0, nBu, 'snare' if sp != 'clap' else 'clap', 'snare_roll')
    for b in range(b0 + nBu, b0 + nBu + nB): bar(b)
    if not nBu: A.mark('drop', b0)
    A.section('groove', b0 + nBu, b0 + nBu + nB); return b0 + nBu + nB

def gen_pop(A, v, B):
    r = np.random.default_rng(7000 + v); pats = ['1000000010100000', '1000001000100000', '1000000110000000', '1000000010000100', '1000000010100100']
    kp = pats[int(r.integers(len(pats)))]; gp = r.uniform(.15, .35); soft_intro = A.rng.random() < .4; ph = A.rng.uniform(-.3, .3); oh = int(r.choice([6, 14]))
    nI = 2; nA = 8; nBu = 2; nB = max(2, B - nI - nA - nBu)
    def bar(b, hat16=False):
        for s, c in enumerate(kp):
            if c == '1': A.add(A.tt(b, s), 'kick', 108 if s in (0, 8) else 92, 'kick', 0)
        for q in (1, 3): A.add(A.tt(b, 4 * q), 'snare', 112, 'snare_backbeat', 0); A.add(A.tt(b, 4 * q), 'clap', 95, None, 0, jit=0)
        for s in (3, 6, 7, 9, 11, 14, 15):
            if A.rng.random() < gp: A.add(A.tt(b, s), 'snare', A.rng.uniform(22, 40), 'ghost', 0)
        hats_line(A, b, '1111111111111111' if hat16 else '1010101010101010', 66, ph)
        A.add(A.tt(b, oh), 'hat_open', 75, 'hat_open', ph)
    for b in range(nI):
        kps = 'kick_soft' if soft_intro else 'kick'
        for q in (0, 2): A.add(A.tt(b, 4 * q), kps, 100, kps, 0)
        hats_line(A, b, '1010101010101010', 55, ph)
    A.section('intro', 0, nI)
    for b in range(nI, nI + nA): bar(b)
    A.section('groove', nI, nI + nA); fb = nI + nA - 1; A.clear(A.tb(fb) + 2 * A.T, A.tb(fb + 1), keep=('kick',))
    toms = ['tom_hi', 'tom_hi', 'tom_mid', 'tom_mid', 'tom_lo', 'tom_lo']
    for s in range(8, 16):
        if s < 10 or A.rng.random() < .4: A.add(A.tt(fb, s), 'snare', 85 + 3 * (s - 8), 'snare_fill', 0)
        else: A.add(A.tt(fb, s), toms[min(5, s - 10)], 95, 'tom', [-.3, -.3, 0, 0, .3, .3][min(5, s - 10)])
    A.section('virada', fb + .5, fb + 1); b0 = nI + nA
    for b in range(b0, b0 + nBu):   # build-up de caixa em 8 -> 16 avos
        d = 8 if b == b0 else 16
        for s in range(d): A.add(A.tt(b, s, d), 'snare', 50 + 60 * ((b - b0) * d + s) / (nBu * 12), 'snare_roll', 0, jit=.002)
        hats_line(A, b, '1000100010001000', 50, ph)
    A.section('buildup', b0, b0 + nBu); A.mark('drop', b0 + nBu); A.add(A.tb(b0 + nBu), 'crash', 110, 'crash', .25)
    for b in range(b0 + nBu, b0 + nBu + nB): bar(b, hat16=True)
    A.section('groove', b0 + nBu, b0 + nBu + nB); return b0 + nBu + nB

def gen_dnb(A, v, B):
    r = np.random.default_rng(8000 + v); kp = ['1000000000100000', '1000000000100100', '1010000000100000'][int(r.integers(3))]; gp = r.uniform(.1, .3); ph = A.rng.uniform(-.3, .3)
    ride = r.random() < .3; nI = 4; nA = 8; nBu = 4 if B >= 24 else 2; nB = max(2, B - nI - nA - nBu)
    def bar(b):
        for s, c in enumerate(kp):
            if c == '1': A.add(A.tt(b, s), 'kick', 105, 'kick', 0)
        for s in (4, 12): A.add(A.tt(b, s), 'snare', 115, 'snare_backbeat', 0)
        for s in (7, 9, 14, 15):
            if A.rng.random() < gp: A.add(A.tt(b, s), 'snare', A.rng.uniform(25, 42), 'ghost', 0)
        if ride: hats_line(A, b, '1010101010101010', 60, ph, piece='ride', label='ride')
        else: hats_line(A, b, '1011101010111010', 62, ph)
    for b in range(nI): hats_line(A, b, '1010101010101010', 55, ph); A.add(A.tt(b, 0), 'kick_soft', 90, 'kick_soft', 0)
    A.section('intro', 0, nI)
    for b in range(nI, nI + nA): bar(b)
    A.section('groove', nI, nI + nA); fb = nI + nA - 1; A.clear(A.tt(fb, 8), A.tb(fb + 1))
    for s in range(8, 16): A.add(A.tt(fb, s), 'snare' if s % 3 else 'tom_lo', 90, 'snare_fill' if s % 3 else 'tom', 0)
    A.section('virada', fb + .5, fb + 1); b0 = nI + nA; buildup(A, b0, nBu, 'snare', 'snare_roll')
    for b in range(b0 + nBu, b0 + nBu + nB): bar(b)
    A.section('groove', b0 + nBu, b0 + nBu + nB); return b0 + nBu + nB


# ----------------------------------------------------------------- GMD -----------------------------------------------------------------
def gmd_index():
    rows = [r for r in csv.DictReader(open(GMD + 'info.csv')) if r['time_signature'] == '4-4']
    beats = {s: [] for s in GMD_SPLIT.values()}; fills = {s: [] for s in GMD_SPLIT.values()}
    for r in rows:
        sp = GMD_SPLIT[r['split']]; d = float(r['duration']); bpm = float(r['bpm'])
        if r['beat_type'] == 'beat' and d * bpm / 240 >= 16: beats[sp].append(r)
        if r['beat_type'] == 'fill' and d * bpm / 60 <= 9: fills[sp].append(r)
    return beats, fills

def gmd_events(r):
    """Eventos (t, peca, vel_norm) e T nominal (CSV). vel normalizada por peca: p90 do arquivo -> 110. A grade e ajustada por janela (gmd_take)."""
    bpm = float(r['bpm']); T = 60 / bpm; ev = [(t, GMD_MAP[p], v) for t, p, v, ch in midi_notes(GMD + r['midi_filename']) if p in GMD_MAP]
    out = []
    for pc in set(e[1] for e in ev):
        vs = np.array([e[2] for e in ev if e[1] == pc]); p90 = max(np.percentile(vs, 90), 1)
        out += [(t, p, min(127, v * 110 / p90)) for t, p, v in ev if p == pc]
    return sorted(out), T

def gmd_take(ev, T, bar_from, nbars, fit=True):
    """Recorta ~nbars compassos a partir de bar_from (grade nominal, fase 0 = clique do GMD) e AJUSTA a grade local: tempo (+-3%) e fase pelo
    pente de kick + caixa forte (|soma exp(2 pi i t/T')| maxima); compasso pelo escore kick no 1/3 + caixa no 2/4. O MIDI do GMD deriva do
    BPM nominal ao longo de tomadas longas (diagnostico gt1_check_gmd.py), por isso o ajuste e por janela. Retorna ([(pos_tempos, peca, vel)], razao T'/T)."""
    a = bar_from * 4 * T; b = a + nbars * 4 * T; W = [e for e in ev if a - T <= e[0] < b + T]
    anc = np.array([t for t, p, v in W if p == 'kick' or (p == 'snare' and v >= GHOST_VN)]); Tl, phi = T, 0.0
    if fit and len(anc) >= 8:
        best = -1
        for Tc in T * (1 + np.linspace(-.03, .03, 61)):
            z = np.exp(2j * np.pi * anc / Tc).sum()
            if abs(z) > best: best, Tl, phi = abs(z), Tc, (np.angle(z) / (2 * np.pi) * Tc) % Tc
    base = phi + np.ceil((a - Tl / 2 - phi) / Tl) * Tl; sc = []
    for k in range(4):
        d = base + k * Tl; bi = lambda t: int(round((t - d) / Tl)) % 4
        sc.append(sum(2 * (bi(t) == 0) + (bi(t) == 2) for t, p, v in W if p == 'kick') + sum(bi(t) in (1, 3) for t, p, v in W if p == 'snare' and v >= GHOST_VN))
    d = base + int(np.argmax(sc)) * Tl
    return [((t - d) / Tl, p, v) for t, p, v in W if -1 / 8 <= (t - d) / Tl < nbars * 4 - 1 / 8], Tl / T

def backbeat_frac(tk):
    q = np.array([p for p, pc, v in tk if pc == 'snare' and v >= GHOST_VN])
    return float(np.mean((np.abs(q - np.round(q)) <= .2) & np.isin(np.round(q).astype(int) % 4, (1, 3)))) if len(q) >= 4 else 0.0

def gmd_layout(br, B, rng, need_bb):
    """Sorteia a janela do groove. need_bb: exige caixa forte no 2/4 >= 0,6 na janela (groove de backbeat; 70% dos arquivos GMD)."""
    ev, T0 = gmd_events(br); nbars_file = int(ev[-1][0] / (4 * T0)) - 1
    nA = 8 if B >= 18 else 6; nBu = (4 if B >= 22 else 2) if rng.random() < .5 else 0; nB = max(2, B - nA - nBu); need = nA + nB
    start = int(rng.integers(0, max(1, nbars_file - need))) if nbars_file > need else 0
    bb = backbeat_frac(gmd_take(ev, T0, start, need)[0])
    return (ev, T0, nA, nBu, nB, start, bb) if (bb >= .6 or not need_bb) else None

def gen_gmd(A, split, B, rng, br, FI, lay):
    ev, T0, nA, nBu, nB, start, bb = lay; tl = []
    def place(take, b0, label_section=None):
        for pos, p, v in take:
            t = A.tb(b0) + pos * A.T
            A.ev.append([max(t, .05), p, int(np.clip(v, 1, 127)), ('gmd', label_section), 0.0, 0])
    tk, q = gmd_take(ev, T0, start, nA); tl.append(q); place(tk, 0); A.section('groove', 0, nA)
    fr = FI[split][int(rng.integers(len(FI[split])))]; fev, fT = gmd_events(fr)   # virada: grade nominal, fase 0 (clique), sem ajuste
    fbar0 = int((fev[0][0] + fT / 8) // (4 * fT)); fbars = max(1, min(2, int(np.ceil((fev[-1][0] - fbar0 * 4 * fT) / (4 * fT) - .1))))
    fb = nA - fbars; A.clear(A.tb(fb), A.tb(nA)); place(gmd_take(fev, fT, fbar0, fbars, fit=False)[0], fb, 'virada'); A.section('virada', fb, nA)
    b0 = nA
    if nBu:   # breakdown: so pratos/hats do groove + roll programado acelerando
        hat_take = [e for e in gmd_take(ev, T0, start + nA, nBu)[0] if e[1] in ('hat_closed', 'hat_pedal', 'ride', 'hat_open')]
        place(hat_take, b0); buildup(A, b0, nBu, 'snare', 'snare_roll')
    else: A.add(A.tb(b0), 'crash', 105, 'crash', .2)
    tk, q = gmd_take(ev, T0, start + nA + nBu, nB); tl.append(q); place(tk, b0 + nBu); A.section('groove', b0 + nBu, b0 + nBu + nB)
    tend = A.tb(b0 + nBu + nB); A.ev = [e for e in A.ev if e[0] < tend]
    # rotulos do GMD (anotacao simbolica exata: peca pelo MIDI; papel pela posicao na grade e pela secao)
    ph = rng.uniform(-.3, .3); soft = rng.random() < .3   # 30%: kicks dos 4 primeiros compassos viram kick_soft (grave sem ataque, como Mambo 8-23 s)
    for e in sorted(A.ev, key=lambda e: e[0]):
        if not (isinstance(e[3], tuple) and e[3][0] == 'gmd'): continue
        t, p, v, sect = e[0], e[1], e[2], e[3][1]
        if p == 'kick':
            e[3] = 'kick'
            if soft and t < A.tb(4): e[1] = e[3] = 'kick_soft'
        elif p == 'snare':
            q = (t - A.t0) / A.T; d = abs(q - round(q)); bi = int(round(q)) % 4
            e[3] = 'ghost' if v < GHOST_VN else ('snare_fill' if sect == 'virada' else ('snare_backbeat' if d <= .2 and bi in (1, 3) else 'snare_fill'))
        elif p in ('hat_closed', 'hat_open'):
            e[3] = p; e[4] = ph
        elif p.startswith('tom'): e[3] = 'tom'; e[4] = {'tom_hi': -.3, 'tom_mid': 0, 'tom_lo': .3}[p]
        else: e[3] = p; e[4] = {'ride': -ph, 'crash': .25, 'rim': 0, 'hat_pedal': ph}.get(p, 0)
    hats = sorted([e for e in A.ev if e[3] in ('hat_closed',)], key=lambda e: e[0])
    for i in range(len(hats)):   # rolo de hat = intervalo < 60% de uma semicolcheia com o vizinho
        g = [abs(hats[j][0] - hats[i][0]) for j in (i - 1, i + 1) if 0 <= j < len(hats)]
        if g and min(g) < .6 * A.T / 4: hats[i][3] = 'hat_roll'
    return b0 + nBu + nB, dict(groove=br['id'], estilo=br['style'], bpm_original=float(br['bpm']), virada=fr['id'], compasso_inicial=start, caixa_forte_no_2e4=round(bb, 2), tempo_local_razao=[round(float(x), 4) for x in tl])


# ----------------------------------------------------------------- render / mix -----------------------------------------------------------------
def render_drums(ev, kit, n, rng, rev):
    D = np.zeros((n, 2), np.float32); send = np.zeros(n, np.float32); fade = int(.005 * SR)
    evs = sorted(ev, key=lambda e: e[0]); placed = []
    choke = {'kick_808': '808', 'hat_open': 'hh', 'hat_closed': 'hh', 'hat_pedal': 'hh'}
    nxt = {}
    for k in range(len(evs) - 1, -1, -1):   # proximo onset do mesmo grupo de corte (808 monofonico; hat aberto cortado pelo fechado/pedal)
        g = choke.get(evs[k][1]); evs[k] = evs[k] + [nxt.get(g)] if g else evs[k] + [None]
        if g: nxt[g] = int(round(evs[k][0] * SR))
    truth = []
    for t, pc, vel, lab, pan, semi, nx in evs:
        y, off = kit.hit(pc, rng)
        if semi: y = np.interp(np.arange(0, len(y) - 1, 2 ** (semi / 12)), np.arange(len(y)), y).astype(np.float32)
        i0 = int(round(t * SR)); i = i0 - off; g = (vel / 127) ** 1.7 * LEVEL[pc]
        m = len(y)
        if nx is not None and pc in ('kick_808', 'hat_open'): m = max(fade, min(m, nx - i))
        m = min(m, n - i)
        if m <= 0 or i < 0: continue
        s = y[:m] * g
        if m < len(y): s = s.copy(); s[-min(fade, m):] *= np.linspace(1, 0, min(fade, m))
        a = (pan + 1) * np.pi / 4; D[i:i + m, 0] += s * np.cos(a) * 1.4142; D[i:i + m, 1] += s * np.sin(a) * 1.4142
        if pc in SEND: send[i:i + m] += s
        if lab: truth.append((i0 / SR, lab, pc, vel))
    if rev['send_db'] is not None:
        L = int(rev['rt'] * SR); tt = np.arange(L) / SR; r2 = np.random.default_rng(rev['seed'])
        for c in range(2):
            ir = r2.standard_normal(L) * np.exp(-6.9 * tt / rev['rt']); ir[:int(.008 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
            D[:, c] += (fftconvolve(send, ir)[:n] * 10 ** (rev['send_db'] / 20)).astype(np.float32)
    return D, truth

def rms_active(x):
    m = x.mean(1) if x.ndim == 2 else x; f = 2205; k = len(m) // f; e = (m[:k * f].reshape(k, f) ** 2).mean(1); act = e > e.max() * 1e-4
    return np.sqrt(e[act].mean()) if act.any() else 1e-9

def sidechain(n, kick_t, depth, rel):
    imp = np.zeros(n, np.float32); idx = (np.array(kick_t) * SR).astype(int); imp[idx[(idx >= 0) & (idx < n)]] = 1
    L = int(4 * rel * SR); t = np.arange(L) / SR; ker = np.minimum(1, t / .002) * np.exp(-t / rel)
    return 1 - depth * np.minimum(1, fftconvolve(imp, ker)[:n]).astype(np.float32)

def master(x, ratio, thr_off, rng):
    blk = 441; nb = len(x) // blk; xb = x[:nb * blk].reshape(nb, blk, 2); lv = 10 * np.log10(1e-10 + (xb ** 2).mean((1, 2)))
    thr = 10 * np.log10(1e-10 + (x ** 2).mean()) + thr_off; want = np.where(lv > thr, (lv - thr) * (1 - 1 / ratio), 0.0)
    gr = np.zeros(nb); a_att, a_rel = np.exp(-1 / 1.0), np.exp(-1 / 15.0); g = 0.0   # ataque ~10 ms, release ~150 ms (blocos de 10 ms)
    for i in range(nb): g = a_att * g + (1 - a_att) * want[i] if want[i] > g else a_rel * g + (1 - a_rel) * want[i]; gr[i] = g
    gain = 10 ** (-np.interp(np.arange(len(x)), np.arange(nb) * blk + blk / 2, gr) / 20); y = x * gain[:, None].astype(np.float32)
    c = .89; y *= c / max(np.percentile(np.abs(y), 99.95), 1e-9)   # limitador: pico em -1 dB, ~0,05% das amostras acima -> reduzidas
    b = 32; nb = len(y) // b + 1; pad = np.zeros((nb * b, 2), np.float32); pad[:len(y)] = y; pk = np.abs(pad).reshape(nb, b * 2).max(1)
    need = np.minimum(1, c / np.maximum(pk, 1e-9)); need = np.minimum(need, np.roll(need, -1)); gs = np.ones(nb); g = 1.0; rel = 1 - np.exp(-1 / (0.08 * SR / b))
    for i in range(nb): g = need[i] if need[i] < g else g + (min(1.0, need[i]) - g) * rel; gs[i] = g
    y = y * np.interp(np.arange(len(y)), np.arange(nb) * b, gs)[:, None].astype(np.float32)
    return np.clip(y, -.99, .99)

def write_wav(path, x):
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()

def dedup(truth, gap=.025):
    """Eventos do MESMO grupo de detector a < 25 ms contam como um (tempo do 1o, rotulo do mais forte). Neutros nao sao fundidos."""
    out = []; last = {}
    for t, lab, pc, vel in sorted(truth):
        g = GROUP.get(lab)
        if g and g in last and t - out[last[g]][0] < gap:
            if vel > out[last[g]][3]: out[last[g]] = (out[last[g]][0], lab, pc, vel)
            continue
        out.append((t, lab, pc, vel))
        if g: last[g] = len(out) - 1
    return out


# ----------------------------------------------------------------- main -----------------------------------------------------------------
def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = a[a.index('--only') + 1] if '--only' in a else None; kitarg = a[a.index('--kit') + 1] if '--kit' in a else None
    tag = a[a.index('--tag') + 1] if '--tag' in a else ''; limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    os.makedirs(OUT_WAV, exist_ok=True); os.makedirs(OUT_JSON, exist_ok=True)
    BI, FI = gmd_index(); pack = SampleKit(kitarg[5:]) if kitarg and kitarg.startswith('pack:') else None
    kits = {}; manifest = []; t_start = time.time()
    # garantias da divisao: nenhum groove/virada GMD, variante programada, kit ou faixa em dois conjuntos
    for s1 in BI:
        for s2 in BI:
            if s1 < s2:
                assert not ({r['id'] for r in BI[s1] + FI[s1]} & {r['id'] for r in BI[s2] + FI[s2]})
                assert not (set(PROG_VAR[s1]) & set(PROG_VAR[s2])) and not (set(KITS[s1]) & set(KITS[s2]))
    for tname, (folder, keys, refk, bpm0, split) in TRACKS.items():
        if only and split != only: continue
        acc = sum(load_st(find_stem(folder, k)) for k in keys); ref = load_st(find_stem(folder, refk)).mean(1)
        env, fps = onset_env(ref); del ref
        comp = [g for g, (lo, hi) in GENRE_RANGE.items() if any(lo * .97 <= bpm0 * o <= hi * 1.03 for o in (.5, 1, 2))]
        cycle = [x for g in comp for x in ('gmd', g)]
        rng_t = np.random.default_rng(sum(map(ord, tname)) * 7919)
        N = N_PER_TRACK[split] if not limit else min(limit, N_PER_TRACK[split])
        for i in range(N):
            fid = 'gt1_%s_%s_%02d%s' % (split, tname, i, tag); rng = np.random.default_rng(int(rng_t.integers(2 ** 31)))
            genre = cycle[i % len(cycle)]; rd = i // len(cycle); lvl = LEVELS[(i * 5 + rd + len(tname)) % len(LEVELS)]   # rd: desfaz a confusao genero x nivel x kit
            kid = KITS[split][(i + rd) % len(KITS[split])]; kit = pack or kits.setdefault(kid, SynthKit(kid))
            L_seg = MAX_DRUM_S + 3.5; o = float(rng.uniform(4, max(5, len(acc) / SR - L_seg - 4)))
            score, abpm, aph = align(env, fps, o, L_seg, bpm0)
            if genre == 'gmd':
                # oitava do BPM mais proxima do BPM original do groove: decidido depois de sortear o groove (gen_gmd); aqui so a grade do acompanhamento
                dbpm = None
            else:
                lo, hi = GENRE_RANGE[genre]; c = [abpm * o_ for o_ in (.5, 1, 2) if lo * .97 <= abpm * o_ <= hi * 1.03]; dbpm = c[0]
            T_acc = 60 / abpm; t0 = aph
            while t0 < .4: t0 += T_acc
            if genre == 'gmd':   # sorteia o groove; oitava do BPM do acompanhamento mais proxima do BPM original do groove
                st = np.random.default_rng(int(rng.integers(2 ** 31))); need_bb = st.random() < .7; lay = None
                for _ in range(40):
                    br = BI[split][int(st.integers(len(BI[split])))]; nb = float(br['bpm'])
                    dbpm = min((abpm * o_ for o_ in (.5, 1, 2)), key=lambda b: abs(np.log2(b / nb))); B = int(MAX_DRUM_S / (240 / dbpm))
                    lay = gmd_layout(br, B, st, need_bb)
                    if lay: break
                A = Arr(dbpm, t0, rng, B); nbars, info = gen_gmd(A, split, B, rng, br, FI, lay)
                fonte = 'GMD:' + info['groove']; gid = 'gmd:' + info['groove']
            else:
                B = int(MAX_DRUM_S / (240 / dbpm)); A = Arr(dbpm, t0, rng, B); v = PROG_VAR[split][rd % len(PROG_VAR[split])]
                nbars = {'house': gen_house, 'trap': gen_trap, 'pop': gen_pop, 'dnb': gen_dnb}[genre](A, v, B); info = dict(variante=v)
                fonte = 'programado'; gid = '%s:v%d' % (genre, v)
            dur_d = A.tb(nbars); n = int((dur_d + 2.0) * SR)
            rev = dict(send_db=float(rng.uniform(-16, -8)) if rng.random() < .75 else None, rt=float(rng.uniform(.35, 1.1)), seed=int(rng.integers(1e9)))
            D, truth = render_drums(A.ev, kit, n, rng, rev); truth = dedup(truth)
            seg = acc[int(o * SR):int(o * SR) + n]
            if len(seg) < n: seg = np.vstack([seg, np.zeros((n - len(seg), 2), np.float32)])
            g_acc = rms_active(D) / rms_active(seg) * 10 ** (-lvl / 20); seg = seg * g_acc
            sc = None
            if rng.random() < (.2 if genre == 'gmd' else .55):
                sc = dict(prof=round(float(rng.uniform(.3, .6)), 2), release_s=round(float(rng.uniform(.12, .22)), 3))
                seg = seg * sidechain(n, [t for t, l, p, v in truth if GROUP.get(l) == 'kick'], sc['prof'], sc['release_s'])[:, None]
            ratio, thr = float(rng.uniform(2, 4)), float(rng.uniform(0, 4)); mix = master(D + seg, ratio, thr, rng)
            write_wav(os.path.join(OUT_WAV, fid + '.wav'), mix)
            if split == 'teste': write_wav(os.path.join(OUT_WAV, fid + '_solo.wav'), master(D.copy(), ratio, thr, rng))
            rot = {}; vel = {}
            for t, lab, pc, v_ in truth: rot.setdefault(lab, []).append(round(t, 5)); vel.setdefault(lab, []).append(int(v_))
            secs = sorted(A.sec, key=lambda s: s.get('ini', s.get('t')))
            J = dict(versao='gt1-v1', arquivo=fid + '.wav', solo=fid + '_solo.wav' if split == 'teste' else None, conjunto=split, genero=genre, groove_id=gid, fonte=fonte, info=info,
                     acompanhamento=tname, acc_offset_s=round(o, 3), acc_bpm_refinado=round(float(abpm), 3), acc_alinhamento_pente=round(float(score), 2),
                     kit=kit.origem if not pack else pack.descr, bateria_rel_db=lvl, sidechain=sc, reverb=None if rev['send_db'] is None else dict(send_db=round(rev['send_db'], 1), rt_s=round(rev['rt'], 2)),
                     master=dict(ratio=round(ratio, 2), thr_off_db=round(thr, 1), limitador_teto=.89), sr=SR, dur_s=round(n / SR, 3), bpm=round(float(A.bpm), 3), compasso='4/4',
                     downbeats_s=[round(A.tb(b), 5) for b in range(nbars + 1)], beats_s=[round(A.t0 + k * A.T, 5) for k in range(4 * nbars + 1)],
                     convencao_tempo='inicio fisico do evento em s (amostra onde o one-shot comeca; pack: 1a amostra >= -40 dB do pico)',
                     secoes=secs, rotulos=rot, vel=vel)
            json.dump(J, open(os.path.join(OUT_JSON, fid + '.json'), 'w'), separators=(',', ':'))
            manifest.append(dict(id=fid, conjunto=split, genero=genre, groove_id=gid, acompanhamento=tname, kit=J['kit'], bateria_rel_db=lvl, dur_s=J['dur_s'],
                                 n=dict((k, len(v_)) for k, v_ in rot.items())))
            print('GT1 %-32s %-5s %-24s bpm %6.1f lvl %+3d pente %.2f  %s  (%.0fs)' % (fid, genre, gid[:24], A.bpm, lvl, score,
                  ' '.join('%s:%d' % (k, len(v_)) for k, v_ in sorted(rot.items())), time.time() - t_start), flush=True)
        del acc
    mf = os.path.join(OUT_JSON, 'manifest%s%s.json' % ('_' + only if only else '', tag))
    json.dump(dict(versao='gt1-v1', gerado_em=time.strftime('%Y-%m-%d %H:%M'), arquivos=manifest), open(mf, 'w'), indent=0)
    print('FIM', len(manifest), 'arquivos', '%.0fs' % (time.time() - t_start))

if __name__ == '__main__':
    main()
