# FINAL DO ESTUDO item 4 (2026-12-07) - BUILD-UP por DENSIDADE + CRESCENDO e INSTANTE DO DROP. EXPERIMENT (nada integrado ao export).
# Molde (estudo dos 20 rolls MIDI de 8 compassos do GT2): densidade de caixa sobe ~2x do 1o ao ultimo compasso e a intensidade cresce.
# Regra geral (nenhum valor por faixa):
#  1. IMPACTO = batida em que a energia GRAVE (30-150 Hz: kick + baixo) volta de forma SUSTENTADA: media de 2 batidas depois / 2 antes >= J_MIN dB.
#     (num groove 4x4 cada kick tem vizinhos iguais -> razao ~0 dB; so a volta do grave depois de um trecho sem grave dispara).
#  2. BUILD-UP antes do impacto: nos blocos de 4 batidas anteriores (2 a 8 blocos), eventos de caixa (snare2, todas as camadas) crescem
#     (ultimo bloco >= D_RATIO x primeiro e >= D_MIN eventos; correlacao com o tempo >= C_MIN) e a energia 1-5 kHz cresce (>= E_MIN dB).
#  3. INSTANTE: a batida do impacto e refinada para o pico de fluxo grave mais forte a +-60 ms (ataque do kick/baixo do drop).
#  Impacto COM build-up = 'drop' (clarao do drop); impacto SEM build-up = 'entrada' (mudanca de secao forte).
# Uso: blender -b --factory-startup --python scripts/audio/buildup_drop.py -- gt2 [teste] | faixa <audio> <overlay_json_ou_export_json>
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from gt2_common import LAB, ROOT, read_wav, save_json

J_MIN, D_RATIO, D_MIN, C_MIN, E_MIN = 6.0, 1.6, 4, 0.6, 2.0
FPS = 100; OUTJ = ROOT + 'assets/audio/fase/'


def bands(x, sr):
    from analyser.dsp import stft_mag
    S, fr = stft_mag(x, sr, 2048, sr // FPS); P = S.astype(np.float64) ** 2
    lo = P[:, (fr >= 30) & (fr < 150)].sum(1) + 1e-10; mid = P[:, (fr >= 1000) & (fr < 5000)].sum(1) + 1e-10
    flux = np.maximum(np.diff(np.log(lo), prepend=np.log(lo[0])), 0)
    off = 1024 / sr   # centro da janela
    return dict(lo=lo, mid=mid, flux=flux, t=np.arange(len(lo)) / FPS + off)


def _mean(E, t, a, b):
    i0 = max(0, int(round((a - E['t'][0]) * FPS))); i1 = max(i0 + 1, int(round((b - E['t'][0]) * FPS))); return float(E['lo'][i0:i1].mean()) if i0 < len(E['lo']) else 1e-10


def impacts(E, beats):
    b = np.asarray(beats, float); jump = np.zeros(len(b))
    for j in range(2, len(b) - 2):
        jump[j] = 10 * np.log10(_mean(E, b, b[j], b[j + 2]) / _mean(E, b, b[j - 2], b[j]))
    cand = [j for j in range(2, len(b) - 2) if jump[j] >= J_MIN and jump[j] == jump[max(0, j - 4):j + 5].max()]
    return cand, jump


def buildup_before(j, beats, snare_t, E):
    """Melhor build-up terminando na batida j: blocos de 4 batidas (2..8 blocos). -> dict ou None."""
    b = np.asarray(beats, float); best = None
    for nb in (8, 6, 4, 3, 2):
        a = j - 4 * nb
        if a < 0: continue
        edges = b[a:j + 1:4]; cnt = np.histogram(snare_t, bins=edges)[0].astype(float)
        if len(cnt) < 2 or cnt[-1] < D_MIN or cnt[-1] < D_RATIO * max(cnt[0], 1): continue
        c = np.corrcoef(np.arange(len(cnt)), cnt)[0, 1] if cnt.std() > 0 else 0
        mid = [10 * np.log10(E['mid'][int(edges[k] * FPS):int(edges[k + 1] * FPS)].mean() + 1e-12) for k in range(len(cnt))]
        if c >= C_MIN and mid[-1] - mid[0] >= E_MIN:
            best = dict(ini=float(b[a]), blocos=nb, densidade=cnt.tolist(), corr=round(float(c), 2), crescendo_db=round(mid[-1] - mid[0], 1)); break
    return best


def refine(E, t):
    i0 = int((t - .06 - E['t'][0]) * FPS); i1 = int((t + .06 - E['t'][0]) * FPS) + 1; i0 = max(i0, 0)
    if i1 <= i0: return t
    return float(E['t'][i0 + int(np.argmax(E['flux'][i0:i1]))])


SNAP_W, SNAP_J, SNAP_GAIN = 8, 2.0, 1.5   # batidas de cada lado; salto grave minimo (dB); vantagem minima sobre a fronteira original (dB)


def snap(E, beats, t_bound, jump=None):
    """INSTANTE de uma fronteira de secao (vinda da analise de estrutura): move para a batida de maior salto grave sustentado a
    +-SNAP_W batidas, se esse salto for >= SNAP_J dB e superar o da batida original em >= SNAP_GAIN dB; depois refina no ataque.
    Sem impacto claro (fronteira suave, ex.: breakdown) -> fica onde estava."""
    b = np.asarray(beats, float)
    if jump is None: _, jump = impacts(E, b)
    j0 = int(np.argmin(np.abs(b - t_bound))); lo, hi = max(2, j0 - SNAP_W), min(len(b) - 3, j0 + SNAP_W)
    if hi <= lo: return t_bound, 0.0
    # so fronteira de ENTRADA (o grave da secao seguinte, 8 batidas, e maior que o da anterior): breakdown/queda nao se move
    if _mean(E, b, b[j0], b[min(len(b) - 1, j0 + 8)]) <= _mean(E, b, b[max(0, j0 - 8)], b[j0]): return t_bound, float(jump[j0])
    j = lo + int(np.argmax(jump[lo:hi + 1]))
    if jump[j] >= SNAP_J and jump[j] - jump[j0] >= SNAP_GAIN: return refine(E, b[j]), float(jump[j])
    return t_bound, float(jump[j0])


def detect(x, sr, beats, snare_t):
    E = bands(x, sr); cand, jump = impacts(E, beats); out = []
    for j in cand:
        bu = buildup_before(j, beats, np.asarray(snare_t, float), E)
        out.append(dict(t=round(refine(E, beats[j]), 3), t_batida=round(float(beats[j]), 3), salto_grave_db=round(float(jump[j]), 1),
                        tipo='drop' if bu else 'entrada', buildup=bu))
    return out


def run_gt2(read_test):
    import fase_kick as FK
    man = json.load(open(ROOT + 'assets/audio/gt2/manifest.json', encoding='utf-8')); res = {}; rows = []
    for m in man:
        sp = 'teste' if m['conjunto'] == 'teste' else 'dev'
        if sp == 'teste' and not read_test: continue
        J = json.load(open(ROOT + 'assets/audio/gt2/' + m['id'] + '.json', encoding='utf-8'))
        X = json.load(open(LAB + 'pred/export/' + m['id'] + '.json')); D = json.load(open(LAB + 'pred/det2/' + m['id'] + '.json'))
        b, _ = FK.local_shift(np.asarray(X['tempo']['beats_s'], float), [e['t'] for e in D['kick']])
        xs, sr = read_wav(LAB + 'mix/' + J['arquivo']); R = detect(xs.mean(1), sr, b, [e['t'] for e in D['snare']])
        sec = {s['nome']: s for s in J['secoes']}; t_drop = sec['drop']['ini']; t_bu = sec['buildup']['ini']; bar = 240 / J['bpm']
        g = res.setdefault(sp, dict(n=0, drop_ok=0, drop_falsos=0, entradas=0, erro_ms=[], bu_ini_erro_compassos=[], antigo_snare2_ok=0))
        g['n'] += 1; hit = None
        for r in R:
            if r['tipo'] != 'drop': g['entradas'] += 1; continue
            if abs(r['t'] - t_drop) <= .5 * 60 / J['bpm'] and hit is None: hit = r
            else: g['drop_falsos'] += 1
        if hit:
            g['drop_ok'] += 1; g['erro_ms'].append(round(1000 * (hit['t'] - t_drop), 1)); g['bu_ini_erro_compassos'].append(round((hit['buildup']['ini'] - t_bu) / bar, 2))
        g['antigo_snare2_ok'] += int(any(abs(u['ini'] - t_bu) <= bar for u in D.get('buildups', [])))
        # INSTANTE: fronteiras de secao da exportacao -> snap no impacto; erro da fronteira mais proxima do drop (+-2 compassos)
        E = bands(xs.mean(1), sr); _, jump = impacts(E, b); bd = [s['t0'] for s in X['music']['sections'][1:]]
        starts = [s['ini'] for s in J['secoes'][1:]]; beat = 60 / J['bpm']
        for tb in bd:
            ts, _ = snap(E, b, tb, jump); near = lambda t: min(abs(t - s) for s in starts) <= .5 * beat
            if abs(ts - tb) > 1e-3:
                g['snap_movidas'] = g.get('snap_movidas', 0) + 1; g['snap_ok_antes'] = g.get('snap_ok_antes', 0) + near(tb); g['snap_ok_depois'] = g.get('snap_ok_depois', 0) + near(ts)
        c = [tb for tb in bd if abs(tb - t_drop) <= 2 * bar]
        if c:
            tb = min(c, key=lambda t: abs(t - t_drop)); ts, _ = snap(E, b, tb, jump)
            g.setdefault('drop_fronteira_erro_ms_antes', []).append(round(1000 * (tb - t_drop))); g.setdefault('drop_fronteira_erro_ms_depois', []).append(round(1000 * (ts - t_drop)))
        rows.append(dict(id=m['id'], conj=sp, drop_verdade=t_drop, achados=R))
        print('BU', m['id'], sp, 'drop', round(t_drop, 2), [(r['t'], r['tipo'], r['salto_grave_db']) for r in R], flush=True)
    for g in res.values():
        e = g.pop('erro_ms'); bu = g.pop('bu_ini_erro_compassos')
        g['erro_drop_ms_mediana'] = float(np.median(e)) if e else None; g['erro_drop_ms_max'] = float(np.max(np.abs(e))) if e else None
        g['buildup_ini_erro_compassos'] = dict(mediana=float(np.median(bu)) if bu else None, dentro_1=int(sum(abs(v) <= 1 for v in bu)))
        for k in ('drop_fronteira_erro_ms_antes', 'drop_fronteira_erro_ms_depois'):
            v = np.abs(g.pop(k, [])); g[k] = dict(n=len(v), mediana_abs=float(np.median(v)) if len(v) else None, ate_33ms=int((v <= 33).sum()), ate_100ms=int((v <= 100).sum()))
    save_json(OUTJ + 'buildup_drop_gt2%s.json' % ('_teste' if read_test else ''),
              dict(regra=dict(J_MIN=J_MIN, D_RATIO=D_RATIO, D_MIN=D_MIN, C_MIN=C_MIN, E_MIN=E_MIN), placar=res, arquivos=rows))
    print(json.dumps(res))


def run_faixa(audio, tempo_json, t0=0.0, t1=None):
    """Faixa real: batidas do JSON (overlay ou exportacao), kick2 e snare2 calculados aqui. Imprime impactos/drops."""
    import librosa
    from analyser import kick2, snare2
    x, sr = librosa.load(audio, sr=44100, mono=False); x = x.T if x.ndim == 2 else np.stack([x, x], 1)
    T = json.load(open(tempo_json, encoding='utf-8')); b = np.asarray(T['tempo']['beats_s'], float)
    xm = x.mean(1).astype(np.float32); xs = x.astype(np.float32)
    K = [e['t'] for e in kick2.detect_kick(xm, sr, xs)]; S = snare2.detect_snare(xm, sr, b, np.asarray(K), xs)
    R = detect(xm, sr, b, [e['t'] for e in S['events']])
    for r in R: print('IMPACTO', r['t'], r['tipo'], r['salto_grave_db'], (r['buildup'] or {}).get('ini'), (r['buildup'] or {}).get('densidade'))
    E = bands(xm, sr); _, jump = impacts(E, b); out = []
    for s in (T.get('music') or {}).get('sections', [])[1:]:
        if b[0] + 4 < s['t0'] < b[-1] - 4:
            ts, jd = snap(E, b, s['t0'], jump); out.append(dict(fronteira=s['t0'], instante=round(ts, 3), salto_db=round(jd, 1), label=s.get('label')))
            print('SNAP', s['t0'], '->', round(ts, 3), 'salto %.1f dB' % jd, s.get('label'))
    return dict(impactos=R, snaps=out)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['gt2']
    if a[0] == 'gt2': run_gt2(len(a) > 1 and a[1] == 'teste')
    elif a[0] == 'faixa': run_faixa(a[1], a[2])
