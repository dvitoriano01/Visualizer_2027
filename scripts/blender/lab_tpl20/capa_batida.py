# A batida pelo bumbo, para as familias capa_*. EXPERIMENT, 2026-12-22 (Zentraw E119). Sem bpy; nao altera nada existente.
# (1) Andamento constante (eletronica): UMA grade reta, com o periodo e a fase em que os bumbos (kick2) mais concordam. Assim os trechos sem bumbo,
#     onde o rastreador anda sozinho e chega meia batida fora, seguem a mesma grade dos trechos com bumbo.
# (2) Se nao ha uma reta que explique os bumbos da musica inteira: a regra local de scripts/audio/fase_kick.py (local_shift, 07/12), sem mudanca.
# (3) Bumbo pouco ou irregular (trap, 808, rock tocado): nada muda.
import os, sys
import numpy as np
AUDIO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'audio'))
if AUDIO not in sys.path: sys.path.insert(0, AUDIO)
import fase_kick as FK
CONCENTRA = 0.6       # quanto os bumbos concordam com a reta (0 a 1): o mesmo R_MIN do fase_kick
COBRE = 0.4           # parte minima das batidas da reta que tem um bumbo em cima; se a concordancia passa de 0,9, basta 0,25
FAIXA = 0.01          # procura o periodo a +-1% do BPM da analise


def bumbos(audio):
    """Instantes do bumbo pelo kick2, o detector novo do Audio Analyser. `audio` = arquivo de musica."""
    import lab_env, librosa  # noqa: F401
    from analyser import kick2
    x, sr = librosa.load(audio, sr=44100, mono=False)
    x = x if x.ndim == 2 else np.vstack([x, x])
    return [float(e['t']) for e in kick2.detect_kick(x.mean(0), sr, x.T)]


def reta(b, k):
    """(periodo, fase, concordancia, cobertura) da grade reta que melhor explica os bumbos."""
    T0 = float(np.median(np.diff(b))); passo = 0.05 * T0 / max(b[-1] - b[0], 1.0)      # no fim da musica o erro fica em 1/20 de batida
    Ts = T0 * (1 + np.arange(-FAIXA, FAIXA + passo, passo))
    z = np.array([np.exp(2j * np.pi * k / T).mean() for T in Ts]); i = int(np.argmax(np.abs(z))); T = float(Ts[i])
    fase = float((np.angle(z[i]) / (2 * np.pi)) % 1) * T
    n = np.round((k - fase) / T); perto = np.abs(k - fase - n * T) <= 0.15 * T
    return T, fase, float(abs(z[i])), len(set(n[perto])) / max((b[-1] - b[0]) / T, 1)


def acerta(batidas, kicks):
    """Devolve (batidas, relato). relato['modo'] = 'reta', 'local' ou 'nada'."""
    b = np.asarray(batidas, float); k = np.sort(np.asarray(kicks, float))
    k = k[(k >= b[0]) & (k < b[-1])] if len(b) else k
    if len(b) < 16 or len(k) < 16: return b, dict(modo='nada', motivo='poucas batidas ou poucos bumbos', mudou=0)
    T, fase, R, cob = reta(b, k); info = dict(concordancia=round(R, 3), cobertura=round(float(cob), 3))
    if cob < (0.25 if R >= 0.9 else COBRE): return b, dict(info, modo='nada', motivo='bumbo em poucas batidas', mudou=0)
    if R >= CONCENTRA:
        v = fase + T * np.arange(np.ceil((b[0] - 0.5 * T - fase) / T), np.floor((b[-1] + 0.5 * T - fase) / T) + 1); v = np.maximum(v[v >= -0.05], 0.0)      # batida no instante 0 nao some por arredondamento
        perto = np.abs(b[:, None] - v[None, :]).min(1)
        return v, dict(info, modo='reta', bpm=round(60 / T, 3), mudou=int((perto > .15 * T).sum()))
    v, n = FK.local_shift(b, k)
    return v, dict(info, modo='local' if n else 'nada', mudou=int(n))


def _na_grade(j, v, st, dur):
    """Analise nova com a grade v e a estrutura st (analyser.structure): batidas, tempo 1, frases, acordes, secoes e bar_pos16. Curvas intactas."""
    from analyser import music as M
    b0 = np.asarray(j['tempo']['beats_s'], float); v = v[(v >= 0) & (v <= dur)]; db = st['downbeats_s']
    n = dict(j, tempo=dict(j['tempo']), events=dict(j['events']), music=dict(j['music']))
    n['tempo'].update(beats_s=[round(float(t), 4) for t in v], downbeats_s=db, meter=st['meter'], meter_scores=st['meter_scores'],
                      bar_phase_confidence=st['bar_phase_confidence'], phase_jumps=st['phase_jumps'], downbeat_fallback=st['downbeat_fallback'])
    n['events'].update(downbeat=[dict(t=t, strength=1.0) for t in db], chord_change=M._chord_events(st['harm_change'], v),
                       **{'phrase_' + q: [dict(t=t) for t in st['phrases'][q]] for q in ('4', '8', '16')})
    for c in ('kick', 'snare', 'hat'):
        e = n['events'].get(c) or []
        n['events'][c] = [dict(d, bar_pos16=p) for d, p in zip(e, M._bar_pos16([d['t'] for d in e], v, db))]
    n['music'].update(sections=[{q: s[q] for q in ('t0', 't1', 'label', 'bar0', 'bar1')} for s in st['sections']], phrase_len=st['phrase_len'], phrase_offset_bars=st['phrase_offset_bars'])
    pc = j['music'].get('bass_beat_pc')
    if pc: n['music']['bass_beat_pc'] = [pc[min(len(pc) - 1, int(np.argmin(np.abs(b0 - t))))] for t in v[:-1]]
    return n


def prepara(audio, analise, saida, ks=None):
    """Passo unico entre a analise e o filme: ouve o bumbo e, se a grade estava fora, grava em `saida` a analise corrigida. Devolve (caminho a usar, relato).
    Grade ja certa: devolve o arquivo original, sem copia. O original nunca muda."""
    import json
    import lab_env, librosa  # noqa: F401
    from analyser import structure as S
    j = json.load(open(analise, encoding='utf-8')); ks = bumbos(audio) if ks is None else ks
    v, r = acerta(j['tempo']['beats_s'], ks)
    if not r['mudou']: return analise, r
    x, sr = librosa.load(audio, sr=S.SR, mono=True); dur = len(x) / sr; v = v[(v >= 0) & (v <= dur)]
    n = _na_grade(j, v, S.analyse_structure(x, sr, v), dur); n['meta'] = dict(j['meta'], batida_pelo_bumbo=r)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, 'w', encoding='utf-8') as f: json.dump(n, f, separators=(',', ':'))
    return saida, r
