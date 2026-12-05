# T2 — carregador tolerante do JSON de analise v0.2 e sinais por quadro (EXPERIMENT, frente S2)
# Origem: copia de scripts/blender/lab_t1_tunel/t1_signals.py (frente S, 2026-12-05), adaptada para o T2:
# - trecho automatico pela MAIOR SUBIDA DE ENERGIA numa fronteira de secao/frase (as faixas longas quase so tem 'main');
# - 'entrada forte' (entry) = drop rotulado OU essa subida -> verbo de drop; chord_change opcional; energia lenta (calmaria).
# - Prefere <slug>.full.v02.json; sem curva *_env, SINTETIZA o envelope a partir dos eventos (ataque/decaimento por canal).
import json, os, math
import numpy as np


def load_analysis(export_dir, slug):
    full = os.path.join(export_dir, slug + '.full.v02.json')
    base = os.path.join(export_dir, slug + '.v02.json')
    path = full if os.path.exists(full) else base
    j = json.load(open(path, encoding='utf-8'))
    j['_path'] = path
    return j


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
        self.j = j = load_analysis(export_dir, slug)
        self.P, self.fps, self.nf = P, fps, nf
        self.full = j['_path'].endswith('.full.v02.json')
        self.sections = (j.get('music') or {}).get('sections') or []
        self.entry_t = None
        if t0 == 'auto':
            t0 = self.auto_start(P['entry_lead_s'])
        self.t0 = float(t0)
        self.pre = int(round(preroll * fps))
        n = nf + self.pre
        self.times = self.t0 + (np.arange(n) - self.pre) / fps          # tempo (s) de cada amostra, com pre-roll
        self.dt = 1.0 / fps
        self.used = {}
        self._build()

    # ---------------------------------------------------------- trecho
    def energy_jumps(self, win=4.0):
        """Candidatos (t, salto) = energia media [t, t+win] - [t-win, t] em fronteiras de secao e de phrase_4/8."""
        fe, en = _curve(self.j, 'energy')
        dur = float((self.j.get('source') or {}).get('duration_s') or 0) or (len(en) / fe if en is not None else 0)
        cands = set(round(float(s['t0']), 2) for s in self.sections)
        for name in ('phrase_8', 'phrase_4'):
            cands.update(round(e[0], 2) for e in _events(self.j, name))
        out = []
        if en is None:
            return out
        for t in sorted(cands):
            if t < 8.0 or t > dur - 12.0:
                continue
            a = en[int(max(0, (t - win) * fe)):int(t * fe)]; b = en[int(t * fe):int((t + win) * fe)]
            if len(a) and len(b):
                out.append((t, float(b.mean() - a.mean())))
        return out

    def auto_start(self, lead):
        """Drop rotulado (1o) com `lead` s antes; senao a maior subida de energia (fronteira de secao/frase); senao 0."""
        for s in self.sections:
            if s.get('label') == 'drop' and float(s['t0']) >= lead:
                self.entry_t = float(s['t0']); self.entry_src = 'drop rotulado'
                return float(s['t0']) - lead
        js = self.energy_jumps()
        if js:
            t, g = max(js, key=lambda x: x[1])
            self.entry_t = t; self.entry_src = 'maior subida de energia (+%.3f)' % g
            return max(0.0, t - lead)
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
        fl, le = _curve(self.j, 'lead_env')
        if le is not None:
            self.lead = np.clip(asym_smooth(sample(fl, le, T), self.dt, a, d), 0, 1); self.used['lead'] = 'lead_env (real)'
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
        # entrada forte (T2): drop rotulado ou a subida de energia escolhida no trecho
        if self.entry_t is not None and T[0] <= self.entry_t <= T[-1] and not any(abs(self.entry_t - d) < 1.0 for d in self.drop_starts):
            self.drop_starts.append(self.entry_t)
        self.drop_starts.sort()
        self.in_drop = np.array([1.0 if l == 'drop' else 0.0 for l in self.labels])
        if self.entry_t is not None:
            self.in_drop = np.maximum(self.in_drop, (T >= self.entry_t).astype(float))
        self.downbeats = [e[0] for e in _events(self.j, 'downbeat')] or list(((self.j.get('tempo') or {}).get('downbeats_s') or []))
        self.cuts = [e[0] for e in _events(self.j, P['cut_event'])]
        lo, hi = T[0] + self.pre / self.fps + 1.5, T[-1] - 1.5
        if not [c for c in self.cuts if lo <= c <= hi]:
            self.cuts = [e[0] for e in _events(self.j, P['cut_fallback'])]; self.used['cuts'] = P['cut_fallback'] + ' (fallback)'
        else:
            self.used['cuts'] = P['cut_event']
        # troca de acorde (opcional no JSON)
        self.chord_ev = _events(self.j, 'chord_change')
        self.used['chord'] = 'chord_change (%d eventos)' % len(self.chord_ev) if self.chord_ev else 'ausente (paleta fixa)'
        # energia lenta (calmaria -> nevoa): 1 = cheio, 0 = vazio, relativo ao proprio trecho
        fe, en = _curve(self.j, 'energy')
        if en is not None:
            e = asym_smooth(sample(fe, en, T), self.dt, 0.6, 1.2)
            ref = np.percentile(e[self.pre:], 90) if len(e) > self.pre else e.max()
            self.energy = np.clip(e / max(ref, 1e-6), 0, 1)
        else:
            self.energy = np.clip(self.gain, 0, 1)
        self.chord_ev = _events(self.j, 'chord_change')                   # opcional (contrato novo); ausente = []
        fv, ve = _curve(self.j, 'vocal_env')                              # opcional, FRACO: reservado (nao usado no T1 por regra 8)
        self.vocal = np.clip(sample(fv, ve, T), 0, 1) if ve is not None else np.zeros_like(T)

    # ---------------------------------------------------------- utilidades
    def frame_of(self, t):
        """Quadro da cena (1-based) do tempo t (s)."""
        return 1 + (t - self.t0) * self.fps

    def clip(self, arr):
        """Remove o pre-roll: devolve os nf quadros da cena."""
        return arr[self.pre:self.pre + self.nf]

    def summary(self):
        cnt = lambda ev: sum(1 for e in ev if self.t0 <= e[0] < self.t0 + self.nf / self.fps)
        return dict(file=os.path.basename(self.j['_path']), t0=round(self.t0, 2), full=self.full,
                    kicks=cnt(self.kick_ev), snares=cnt(self.snare_ev), hats=cnt(self.hat_ev),
                    drops=[round(x - self.t0, 2) for x in self.drop_starts],
                    entry=(round(self.entry_t, 2) if self.entry_t is not None else None), entry_src=getattr(self, 'entry_src', None),
                    chords=cnt(self.chord_ev), downbeats=sum(1 for t in self.downbeats if self.t0 <= t < self.t0 + self.nf / self.fps),
                    sections=sorted(set(self.labels[self.pre:])), used=self.used)
