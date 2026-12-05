# T1 — carregador tolerante do JSON de analise v0.2 e sinais por quadro (EXPERIMENT)
# - Prefere <slug>.full.v02.json (curvas reais kick_env/snare_env/hat_env/bass_env/lead_env); sem ele, usa <slug>.v02.json
#   e SINTETIZA os envelopes a partir dos eventos (ataque/decaimento por canal, PARAMS['env']).
# - Tempo em segundos -> quadros da cena (FPS). Pre-roll de alguns segundos para o estado das molas nascer natural.
import json, os, math
import numpy as np


def load_analysis(export_dir, slug, overlay_dir=None):
    full = os.path.join(export_dir, slug + '.full.v02.json')
    base = os.path.join(export_dir, slug + '.v02.json')
    path = full if os.path.exists(full) else base
    j = json.load(open(path, encoding='utf-8'))
    j['_path'] = path
    j['_overlay'] = None
    if overlay_dir:
        op = os.path.join(overlay_dir, slug + '.tempo_overlay.json')
        if os.path.exists(op):
            apply_overlay(j, json.load(open(op, encoding='utf-8')))
            j['_overlay'] = op
    return j


def apply_overlay(j, ov):
    """ANIM1: sobreposicao de tempo (batidas/tempo 1/frases/secoes) DENTRO de ov['window_s']; fora da janela vale a exportacao.
    Usada quando a exportacao e anterior a uma correcao validada por escuta (ex.: Hey Ya, T1F). Sem arquivo = nada muda."""
    w0, w1 = ov['window_s']
    out = lambda t: t < w0 or t >= w1
    tp = j.setdefault('tempo', {})
    for k in ('beats_s', 'downbeats_s'):
        tp[k] = sorted([t for t in (tp.get(k) or []) if out(t)] + list(ov['tempo'][k]))
    tp['bpm_overlay'] = ov['tempo'].get('bpm')
    ev = j.setdefault('events', {})
    for k, v in ov.get('events', {}).items():
        ev[k] = sorted([e for e in (ev.get(k) or []) if out(float(e['t']))] + list(v), key=lambda e: float(e['t']))
    mu = j.setdefault('music', {})
    secs = []
    for s in mu.get('sections') or []:
        a, b = float(s['t0']), float(s['t1'])
        if b <= w0 or a >= w1: secs.append(s)
        else:
            if a < w0: secs.append(dict(s, t1=w0))
            if b > w1: secs.append(dict(s, t0=w1))
    mu['sections'] = sorted(secs + list(ov['music']['sections']), key=lambda s: float(s['t0']))


def _events(j, name):
    ev = j.get('events', {}).get(name) or []
    out = []
    for e in ev:
        if isinstance(e, dict) and 't' in e:
            out.append((float(e['t']), float(e.get('strength', 1.0) if e.get('strength') is not None else 1.0), e))
        elif isinstance(e, (int, float)):
            out.append((float(e), 1.0, {}))
    out.sort(key=lambda x: x[0])
    return out


def _curve(j, name, n_key_fps='fps'):
    c = j.get('curves', {})
    v = c.get(name)
    if not isinstance(v, list) or not v:
        return None, None
    fps = float(c.get(name + '_fps', c.get(n_key_fps, 100)))
    return fps, np.asarray(v, dtype=np.float64)


def sample(fps_c, arr, times):
    """Amostra uma curva (fps_c) nos tempos dados (interpolacao linear; 0 fora)."""
    x = times * fps_c
    return np.interp(x, np.arange(len(arr)), arr, left=0.0, right=0.0)


def env_from_events(evts, times, attack, decay, strength_floor=0.35):
    """Envelope 0..1: ataque linear `attack` s, queda exponencial `decay` s; max entre eventos sobrepostos."""
    out = np.zeros_like(times)
    if not evts:
        return out
    ts = np.array([e[0] for e in evts]); ss = np.array([max(strength_floor, min(1.0, e[1])) for e in evts])
    for t0, s in zip(ts, ss):
        dt = times - t0
        m = (dt >= -attack) & (dt < decay * 7)
        if not m.any():
            continue
        d = dt[m]
        if attack > 0:
            shape = np.where(d < 0, 1.0 + d / attack, np.exp(-np.maximum(d, 0) / decay))
        else:
            shape = np.where(d < 0, 0.0, np.exp(-d / decay))
        out[m] = np.maximum(out[m], s * np.clip(shape, 0, 1))
    return out


def asym_smooth(x, dt, attack, decay):
    """Seguidor de envelope assimetrico (sobe com `attack` s, desce com `decay` s)."""
    y = np.zeros_like(x); v = 0.0
    ka = 1.0 - math.exp(-dt / max(attack, 1e-4)); kd = 1.0 - math.exp(-dt / max(decay, 1e-4))
    for i, xi in enumerate(x):
        v += (xi - v) * (ka if xi > v else kd); y[i] = v
    return y


def spring(u, dt, hz, zeta, sub=4):
    """Massa-mola amortecida: x'' = w^2 (u - x) - 2 zeta w x'.  Inercia natural (overshoot se zeta < 1)."""
    w = 2 * math.pi * hz; x = v = 0.0; y = np.zeros_like(u); h = dt / sub
    for i, ui in enumerate(u):
        for _ in range(sub):
            a = w * w * (ui - x) - 2 * zeta * w * v
            v += a * h; x += v * h
        y[i] = x
    return y


def norm_p(x, p=99.0):
    s = np.percentile(x, p) if len(x) else 1.0
    return np.clip(x / s, 0, 1.5) if s > 1e-9 else x * 0


class Signals:
    """Sinais por quadro de um trecho [t0, t0 + nf/fps). Indice 0 = quadro 1 da cena."""

    def __init__(self, export_dir, slug, P, fps=30, t0='auto', nf=300, preroll=3.0):
        self.j = j = load_analysis(export_dir, slug, P.get('tempo_overlay_dir'))
        self.P, self.fps, self.nf = P, fps, nf
        self.full = j['_path'].endswith('.full.v02.json')
        self.sections = (j.get('music') or {}).get('sections') or []
        if t0 == 'auto':
            t0 = self.auto_start(P['drop_lead_s'])
        self.t0 = float(t0)
        self.pre = int(round(preroll * fps))
        n = nf + self.pre
        self.times = self.t0 + (np.arange(n) - self.pre) / fps          # tempo (s) de cada amostra, com pre-roll
        self.dt = 1.0 / fps
        self.used = {}
        self._build()

    # ---------------------------------------------------------- trecho
    def auto_start(self, lead):
        """Primeiro drop com pelo menos `lead` s antes; sem drop, a 1a fronteira de secao apos 20 s; senao 0."""
        for s in self.sections:
            if s.get('label') == 'drop':
                return max(0.0, float(s['t0']) - lead)
        for s in self.sections:
            if float(s['t0']) >= 20.0:
                return float(s['t0']) - lead
        return 0.0

    def label_at(self, t):
        for s in self.sections:
            if float(s['t0']) <= t < float(s['t1']):
                return s.get('label', 'main')
        return 'main'

    # ---------------------------------------------------------- construcao
    def _drum(self, name):
        a, d = self.P['env'][name]
        ev = _events(self.j, name)
        e = env_from_events(ev, self.times, a, d)
        fc, c = _curve(self.j, name + '_env')
        if c is not None:
            real = asym_smooth(sample(fc, c, self.times), self.dt, max(a, 0.004), d)
            real = np.clip((real - 0.25) / 0.75, 0, 1)                     # gate: so o que passa de 25% entra
            m = self.P['curve_mix']; e = np.clip((1 - m) * e + m * real, 0, 1)
            self.used[name] = 'eventos + %s_env (real, mix %.2f)' % (name, m)
        else:
            self.used[name] = 'eventos (envelope sintetizado a %.3f/%.2f s)' % (a, d)
        return e, ev

    def _build(self):
        P, T = self.P, self.times
        self.kick, self.kick_ev = self._drum('kick')
        self.snare, self.snare_ev = self._drum('snare')
        self.hat, self.hat_ev = self._drum('hat')
        # ---- baixo
        a, d = P['env']['bass']
        fc, c = _curve(self.j, 'bass_env')
        if c is not None:
            self.bass = np.clip(asym_smooth(sample(fc, c, T), self.dt, a, d), 0, 1); self.used['bass'] = 'bass_env (real)'
        else:
            bn = _events(self.j, 'bass_note'); out = np.zeros_like(T)
            ss = np.array([e[1] for e in bn]) if bn else np.ones(1); sn = max(np.percentile(ss, 95), 1e-6)
            for t, s, e in bn:
                dur = float(e.get('dur', 0.15)); m = (T >= t) & (T < t + dur + 5 * d)
                if m.any():
                    dd = T[m] - t; sh = np.where(dd < dur, 1.0, np.exp(-(dd - dur) / d))
                    out[m] = np.maximum(out[m], min(1.0, 0.35 + 0.65 * s / sn) * sh)
            self.bass = asym_smooth(out, self.dt, a, d); self.used['bass'] = 'bass_note (envelope sintetizado)'
        fm, bm = _curve(self.j, 'bass_midi')
        midi = sample(fm, bm, T) if bm is not None else np.zeros_like(T)
        held = np.zeros_like(midi); last = 0.0
        for i, m in enumerate(midi):
            if m > 1: last = m
            held[i] = last
        ref = np.median(held[held > 0]) if (held > 0).any() else 40.0
        held[held == 0] = ref
        self.bass_note = (held - ref) / 12.0                               # oitavas em relacao a mediana do trecho
        self.bass_pc = np.mod(np.round(held), 12) / 11.0
        # ---- leads
        a, d = P['env']['lead']
        fcc, ch = _curve(self.j, 'leads_chroma')
        if ch is not None and ch.ndim == 2:
            idx = np.clip(T * fcc, 0, len(ch) - 1)
            chroma = np.array([np.interp(idx, np.arange(len(ch)), ch[:, k]) for k in range(12)]).T
        else:
            chroma = np.zeros((len(T), 12))
        self.chroma = np.stack([asym_smooth(chroma[:, k], self.dt, 0.05, 0.3) for k in range(12)], axis=1)
        lead_name = 'lead_env2' if _curve(self.j, 'lead_env2')[1] is not None else 'lead_env'
        fl, le = _curve(self.j, lead_name)
        if le is not None:
            self.lead = np.clip(asym_smooth(sample(fl, le, T), self.dt, a, d), 0, 1); self.used['lead'] = '%s (real)' % lead_name
        else:
            clar = 1.0 - chroma.mean(axis=1)
            flux = np.r_[0, np.maximum(np.diff(chroma, axis=0), 0).sum(axis=1)]
            self.lead = asym_smooth(np.clip(0.5 * norm_p(clar) + 0.5 * norm_p(flux), 0, 1), self.dt, a, d)
            self.used['lead'] = 'leads_chroma (clareza + fluxo, sintetizado)'
        # ---- estrutura
        self.labels = [self.label_at(t) for t in T]
        g = np.array([P['section_gain'].get(l, 0.85) for l in self.labels])
        self.gain = asym_smooth(g, self.dt, 0.25, 0.6)
        self.drop_starts = []
        for s in self.sections:
            if s.get('label') == 'drop' and T[0] <= float(s['t0']) <= T[-1]:
                self.drop_starts.append(float(s['t0']))
        self.in_drop = np.array([1.0 if l == 'drop' else 0.0 for l in self.labels])
        self.cuts = [e[0] for e in _events(self.j, P['cut_event'])]
        self.chord_ev = _events(self.j, 'chord_change')                   # opcional (contrato novo); ausente = []
        fv, ve = _curve(self.j, 'vocal_env')                              # opcional, FRACO (AUC ~0,88): so reacao de baixa intensidade
        a, d = P['env']['vocal']
        self.vocal = np.clip(asym_smooth(sample(fv, ve, T), self.dt, a, d), 0, 1) if ve is not None else np.zeros_like(T)
        self.used['vocal'] = 'vocal_env (real)' if ve is not None else 'ausente'
        self.used['chord_change'] = '%d eventos' % len(self.chord_ev) if self.chord_ev else 'ausente'
        self._grid()
        self._bands()

    # ---------------------------------------------------------- ANIM1: grade validada (batida + tempo 1) e bandas
    def _grid(self):
        """Sinais da GRADE (validada por escuta): batida, tempo 1, posicao no compasso, contratempo (2 e 4), colcheias,
        frases 4/8 e mudancas de secao. Nada aqui usa o kick/snare individual."""
        P, T, j = self.P, self.times, self.j
        tp = j.get('tempo') or {}
        self.meter = int(tp.get('meter') or 4)
        self.beats = [float(t) for t in (tp.get('beats_s') or [])]
        self.downbeats = sorted(set([e[0] for e in _events(j, 'downbeat')] or [float(t) for t in (tp.get('downbeats_s') or [])]))
        db = np.array(self.downbeats) if self.downbeats else np.array([-1e9])
        pos = []
        for b in self.beats:                                              # posicao da batida no compasso (0 = tempo 1)
            k = np.searchsorted(db, b + 0.06) - 1
            if k < 0: pos.append(-1); continue
            n = sum(1 for x in self.beats if db[k] - 0.06 <= x < b - 0.06)
            pos.append(n)
        self.beat_pos = pos
        a, d = P['env']['beat']
        strong = [(b, 1.0) for b, p in zip(self.beats, pos) if p == 0]
        weak = [(b, P['beat_weak']) for b, p in zip(self.beats, pos) if p != 0]
        self.beat = env_from_events(strong + weak, T, a, d, strength_floor=0.0)
        a, d = P['env']['downbeat']
        self.down = env_from_events([(t, 1.0) for t in self.downbeats], T, a, d)
        bb = [(b, 1.0) for b, p in zip(self.beats, pos) if p > 0 and p % 2 == 1]          # tempos 2 e 4 (contratempo)
        a, d = P['env']['backbeat']
        self.backbeat = env_from_events(bb, T, a, d); self.backbeat_t = [e[0] for e in bb]
        g8 = []                                                           # colcheias da grade (batidas + meios)
        for b0, b1 in zip(self.beats[:-1], self.beats[1:]):
            g8 += [b0, 0.5 * (b0 + b1)]
        self.grid8 = g8
        ph = np.zeros_like(T)                                             # fase do compasso 0..1 (rampa entre tempos 1)
        for k in range(len(db) - 1):
            m = (T >= db[k]) & (T < db[k + 1]); ph[m] = (T[m] - db[k]) / max(db[k + 1] - db[k], 1e-3)
        self.bar_phase = ph
        self.phr4 = [e[0] for e in _events(j, 'phrase_4')]
        self.phr8 = [e[0] for e in _events(j, 'phrase_8')]
        a, d = P['env']['phrase']
        self.phrase = np.maximum(0.6 * env_from_events([(t, 1.0) for t in self.phr4], T, a, d),
                                 env_from_events([(t, 1.0) for t in self.phr8], T, a, d))
        self.sec_changes = [(float(s['t0']), s.get('label', 'main')) for s in self.sections[1:]]
        self.used['grade'] = '%d batidas, %d tempos 1 (meter %d)%s' % (len(self.beats), len(self.downbeats), self.meter,
                                                                       ', SOBREPOSICAO ' + os.path.basename(j['_overlay']) if j.get('_overlay') else '')

    def _bands(self):
        """Energia global e por banda (curvas 0..1, p99,5 da exportacao), seguidor de envelope por PARAMS['env']['band']."""
        a, d = self.P['env']['band']
        self.band = {}
        for k in ('energy', 'sub', 'bass', 'low_mid', 'mid', 'high_mid', 'high'):
            fc, c = _curve(self.j, k)
            self.band[k] = np.clip(asym_smooth(sample(fc, c, self.times), self.dt, a, d), 0, 1) if c is not None else np.zeros_like(self.times)
        self.used['bandas'] = ','.join(k for k in self.band if self.band[k].any())

    # ---------------------------------------------------------- utilidades
    def frame_of(self, t):
        """Quadro da cena (1-based) do tempo t (s)."""
        return 1 + (t - self.t0) * self.fps

    def clip(self, arr):
        """Remove o pre-roll: devolve os nf quadros da cena."""
        return arr[self.pre:self.pre + self.nf]

    def summary(self):
        cnt = lambda ev: sum(1 for e in ev if self.t0 <= e[0] < self.t0 + self.nf / self.fps)
        inc = lambda ts: sum(1 for t in ts if self.t0 <= t < self.t0 + self.nf / self.fps)
        return dict(file=os.path.basename(self.j['_path']), overlay=os.path.basename(self.j['_overlay'] or '') or None,
                    t0=round(self.t0, 2), full=self.full, beats=inc(self.beats), downbeats=inc(self.downbeats),
                    phrase4=inc(self.phr4), sec_changes=[(round(t - self.t0, 2), l) for t, l in self.sec_changes if self.t0 <= t < self.t0 + self.nf / self.fps],
                    kicks=cnt(self.kick_ev), snares=cnt(self.snare_ev), hats=cnt(self.hat_ev),
                    drops=[round(x - self.t0, 2) for x in self.drop_starts],
                    sections=sorted(set(self.labels[self.pre:])), used=self.used)
