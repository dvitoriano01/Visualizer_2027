# GT1 (2026-12-05) - LINHA DE BASE no gabarito independente (SO MEDIR; nada e ajustado aqui). EXPERIMENT.
# Roda analyser.pipeline.analyse (o mesmo da exportacao; tuned4 aplica o filtro de posicao da caixa automaticamente; tuned9 = nmf_flux, sem filtro)
# nos arquivos de um conjunto do GT1 e mede F1 por rotulo/grupo, erro de tempo mediano, por genero e por nivel de mixagem.
# Uso: blender -b --factory-startup --python scripts/audio/gt1_baseline.py -- [conjunto=teste] [cfg1,cfg2=tuned4,tuned9] [--solo]
# Predicoes em cache: lab/gt1/pred/<cfg>/<id>.json. Resumo: assets/audio/gt1/baseline_<conjunto>.json (+ _solo).
import sys, os, json, glob, wave, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import match
from analyser import pipeline

ROOT = 'F:/Projetos_2/Visualizer_2027/'; GT = ROOT + 'assets/audio/gt1/'; WAV = ROOT + 'lab/gt1/'
GROUPS = {'kick': ('kick', 'kick_soft', 'kick_808'), 'snare': ('snare_backbeat', 'snare_fill', 'snare_roll', 'clap', 'clap_offbeat'), 'hat': ('hat_closed', 'hat_open', 'hat_roll')}
OPTIONAL = {'kick': (), 'snare': ('ghost',), 'hat': ()}            # detectar nao e FP; perder nao e FN (ghost: animacao pode ignorar)
NEUTRAL = ('tom', 'rim', 'ride', 'crash', 'hat_pedal')               # pecas fora das 3 classes do detector: detectar nao e FP, perder nao e FN
ROWS = {'kick': ('kick', 'kick_soft', 'kick_808'), 'caixa_backbeat': ('snare_backbeat', 'clap'), 'fills_rolls': ('snare_fill', 'snare_roll'),
        'clap': ('clap', 'clap_offbeat'), 'hat': ('hat_closed', 'hat_open', 'hat_roll')}

def read(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; w.close()
    return x.reshape(-1, ch), sr

def predict(cfg, J, solo=False):
    fn = J['solo'] if solo else J['arquivo']; cache = os.path.join(WAV, 'pred', cfg + ('_solo' if solo else ''), fn[:-4] + '.json')
    if os.path.exists(cache): return json.load(open(cache))
    P = json.load(open(ROOT + 'assets/audio/bench/%s.json' % cfg)); xs, sr = read(os.path.join(WAV, fn)); t0 = time.time()
    r = pipeline.analyse(xs.mean(1), sr, P, x_lr=xs)
    out = {c: [e['t'] for e in r['events'][c]] for c in r['events']}; out['_proc_s'] = round(time.time() - t0, 2); out['_bpm'] = r['bpm']
    os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(out, open(cache, 'w')); return out

def in_sections(t, secs, kinds=('virada', 'buildup')):
    return any(s.get('tipo') in kinds and 'ini' in s and s['ini'] - .05 <= t < s['fim'] + .05 for s in secs)

def eval_file(J, pred, tol):
    """Por classe do detector: 1o pareia com os rotulos exigidos; sobras pareiam com opcionais/neutros (descartadas); o resto e FP.
    Devolve contagens por rotulo (tp, fn, erros) e FP por classe separados em dentro/fora de virada+buildup."""
    R = J['rotulos']; secs = J['secoes']; out = {'lab': {}, 'fp': {}}
    for c, labs in GROUPS.items():
        T = sorted((t, l) for l in labs for t in R.get(l, [])); P = sorted(pred.get(c, []))
        pr = match([t for t, _ in T], P, tol); used = {j for _, j in pr}; hit = {i: j for i, j in pr}
        for i, (t, l) in enumerate(T):
            d = out['lab'].setdefault(l, dict(tp=0, fn=0, err=[]))
            if i in hit: d['tp'] += 1; d['err'].append((P[hit[i]] - t) * 1000)
            else: d['fn'] += 1
        rest = [P[j] for j in range(len(P)) if j not in used]
        O = sorted(t for l in OPTIONAL[c] + NEUTRAL for t in R.get(l, []))
        pr2 = match(O, rest, tol); used2 = {j for _, j in pr2}
        for l in OPTIONAL[c]:   # recall dos opcionais (ghost): pareamento proprio, so informativo
            To = sorted(R.get(l, [])); m = match(To, P, tol); d = out['lab'].setdefault(l, dict(tp=0, fn=0, err=[])); d['tp'] += len(m); d['fn'] += len(To) - len(m)
        fp = [rest[j] for j in range(len(rest)) if j not in used2]
        out['fp'][c] = dict(dentro=sum(in_sections(t, secs) for t in fp), fora=sum(not in_sections(t, secs) for t in fp))
    return out

def add(acc, e):
    for l, d in e['lab'].items():
        a = acc['lab'].setdefault(l, dict(tp=0, fn=0, err=[])); a['tp'] += d['tp']; a['fn'] += d['fn']; a['err'] += d['err']
    for c, d in e['fp'].items():
        a = acc['fp'].setdefault(c, dict(dentro=0, fora=0)); a['dentro'] += d['dentro']; a['fora'] += d['fora']

def f1(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0; return round(p, 3), round(r, 3), round(2 * p * r / (p + r), 3) if p + r else 0.0

def summarize(acc):
    L, F = acc['lab'], acc['fp']; g = lambda ls, k: sum(L.get(l, {}).get(k, 0) for l in ls); errs = lambda ls: [x for l in ls for x in L.get(l, {}).get('err', [])]
    med = lambda e: round(float(np.median(e)), 1) if e else None; S = {}
    for c, labs in GROUPS.items():
        tp, fn = g(labs, 'tp'), g(labs, 'fn'); fp = F.get(c, {}).get('dentro', 0) + F.get(c, {}).get('fora', 0)
        S['grupo_' + c] = dict(zip(('prec', 'rec', 'f1'), f1(tp, fp, fn)), n=tp + fn, fp=fp, err_med_ms=med(errs(labs)))
    fs = F.get('snare', {})
    for row, labs in (('caixa_backbeat', ROWS['caixa_backbeat']), ('fills_rolls', ROWS['fills_rolls'])):   # FP: fora (backbeat) / dentro (fills) de virada+buildup
        tp, fn = g(labs, 'tp'), g(labs, 'fn'); fp = fs.get('fora' if row == 'caixa_backbeat' else 'dentro', 0)
        S[row] = dict(zip(('prec', 'rec', 'f1'), f1(tp, fp, fn)), n=tp + fn, fp=fp, err_med_ms=med(errs(labs)))
    S['recall_por_rotulo'] = {l: dict(n=d['tp'] + d['fn'], rec=round(d['tp'] / max(1, d['tp'] + d['fn']), 3), err_med_ms=med(d['err'])) for l, d in sorted(L.items())}
    return S

def main():
    a = [x for x in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])]; solo = '--solo' in a; a = [x for x in a if x != '--solo']
    split = a[0] if a else 'teste'; cfgs = (a[1] if len(a) > 1 else 'tuned4,tuned9').split(',')
    files = sorted(glob.glob(GT + 'gt1_%s_*.json' % split)); Js = [json.load(open(f)) for f in files]
    if solo: Js = [J for J in Js if J.get('solo')]
    print('GT1 linha de base | conjunto', split, '| arquivos', len(Js), '| configs', cfgs, '| solo' if solo else '', flush=True); res = {}
    for cfg in cfgs:
        tot = {}; t0 = time.time(); proc = 0; dur = 0
        for k, J in enumerate(Js):
            pred = predict(cfg, J, solo); proc += pred.get('_proc_s', 0); dur += J['dur_s']
            for tol in (.05, .033):
                e = eval_file(J, pred, tol)
                for key in ('todos', 'genero:' + J['genero'], 'nivel:%+d' % J['bateria_rel_db'], 'acc:' + J['acompanhamento']):
                    add(tot.setdefault((tol, key), dict(lab={}, fp={})), e)
            print('  %s %2d/%d %s  (%.0fs)' % (cfg, k + 1, len(Js), J['arquivo'], time.time() - t0), flush=True)
        res[cfg] = {'%s|tol%d' % (key, round(tol * 1000)): summarize(acc) for (tol, key), acc in tot.items()}
        res[cfg]['_proc_por_duracao'] = round(proc / max(dur, 1e-9), 3)
    out = GT + 'baseline_%s%s.json' % (split, '_solo' if solo else ''); json.dump(res, open(out, 'w'), indent=1)
    # tabela
    keys = sorted({k for cfg in res for k in res[cfg] if k.endswith('tol50')}, key=lambda k: (k.split('|')[0] != 'todos', k))
    rows = ('grupo_kick', 'caixa_backbeat', 'fills_rolls', 'grupo_snare', 'grupo_hat')
    print('\nF1 (+-50 ms) por rotulo; [F1 +-33 ms no total]; erro mediano assinado (ms) no total')
    print('%-22s %-7s ' % ('recorte', 'cfg') + ' '.join('%14s' % r for r in rows))
    for k in keys:
        for cfg in cfgs:
            S = res[cfg][k]; print('%-22s %-7s ' % (k.replace('|tol50', ''), cfg) + ' '.join('%14s' % ('%.3f (n%d)' % (S[r]['f1'], S[r]['n'])) for r in rows))
    for cfg in cfgs:
        S = res[cfg]['todos|tol50']; S3 = res[cfg]['todos|tol33']
        print(cfg, '| F1@33ms:', {r: S3[r]['f1'] for r in rows}, '| erro med (ms):', {r: S[r]['err_med_ms'] for r in rows})
        print(cfg, '| recall por rotulo:', {l: (d['rec'], d['n']) for l, d in S['recall_por_rotulo'].items()}, '| proc/dur', res[cfg]['_proc_por_duracao'])
    print('salvo', out)

if __name__ == '__main__':
    main()
