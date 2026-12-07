# FINAL DO ESTUDO item 3 (2026-12-07) - FASE DA BATIDA ANCORADA NO KICK + BPM x4/3. EXPERIMENT (nada integrado ao export).
# Regra geral (qualquer musica; nenhum valor por faixa):
#  (a) FASE: posicao fracionaria de cada kick (kick2) dentro da batida -> media circular (off, concentracao R). Se o kick e regular
#      (R >= R_MIN e >= RATE_MIN kicks por batida) e cai longe do tempo (|off| >= OFF_MIN), as batidas sao deslocadas por off*T e o tempo 1
#      e recalculado (analyser.structure.analyse_structure, so IMPORTADO) sobre a grade nova. Trap/breakbeat (kick sincopado): R baixo -> nada muda.
#  (b) BPM x4/3: se os intervalos entre kicks (IOI) tem um modo claro (>= SHARE_MIN dos IOI a +-3% do modo) e o BPM do modo bate com
#      BPM*{3/4, 4/3, 2/3, 3/2} (+-3%), troca o BPM pelo do kick e refaz a grade (tempo.dp_beats). Oitavas (x2, /2) ficam com a regra atual.
# Uso: blender -b --factory-startup --python scripts/audio/fase_kick.py -- gt2 [teste] | produtor
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from gt2_common import LAB, ROOT, read_wav, save_json, check_path

R_MIN, RATE_MIN, OFF_MIN = 0.6, 0.5, 0.25
SHARE_MIN, IOI_TOL = 0.5, 0.03
OUTJ = ROOT + 'assets/audio/fase/'


def kick_phase(beats, kicks):
    b = np.asarray(beats, float); k = np.asarray(kicks, float)
    k = k[(k >= b[0]) & (k < b[-1])]
    if len(k) < 8 or len(b) < 8: return dict(off=0.0, R=0.0, rate=0.0, shift=False)
    i = np.searchsorted(b, k, 'right') - 1; fr = (k - b[i]) / (b[i + 1] - b[i])
    z = np.exp(2j * np.pi * fr).mean(); off = float(np.angle(z) / (2 * np.pi)); R = float(abs(z)); rate = len(k) / (len(b) - 1)
    return dict(off=round(off, 3), R=round(R, 3), rate=round(rate, 3), shift=bool(R >= R_MIN and rate >= RATE_MIN and abs(off) >= OFF_MIN))


def shift_beats(beats, off):
    b = np.asarray(beats, float); d = np.diff(b); d = np.append(d, d[-1]); return b + off * d


W_LOCAL = 8   # batidas de cada lado: a grade da exportacao as vezes SALTA meia batida no meio da musica -> media circular LOCAL


def local_shift(beats, kicks, W=W_LOCAL):
    """Versao local da regra (a): deslocamento por batida pela media circular dos kicks em +-W batidas. Batida sem evidencia herda o
    deslocamento da batida com evidencia mais proxima (ate 2W). Depois: ordena, funde batidas a < 0,5 T e preenche buracos > 1,5 T."""
    b = np.asarray(beats, float); k = np.asarray(kicks, float); k = k[(k >= b[0]) & (k < b[-1])]
    if len(k) < 8 or len(b) < 8: return b, 0
    i = np.searchsorted(b, k, 'right') - 1; fr = (k - b[i]) / (b[i + 1] - b[i]); z = np.exp(2j * np.pi * fr)
    sh = np.full(len(b), np.nan)
    for j in range(len(b)):
        m = (i >= j - W) & (i < j + W)
        if m.sum() < W: continue                                  # >= 0,5 kick por batida na janela
        zz = z[m].mean(); off = np.angle(zz) / (2 * np.pi)
        sh[j] = off if (abs(zz) >= R_MIN and abs(off) >= OFF_MIN) else 0.0
    ok = np.where(~np.isnan(sh))[0]
    if not len(ok): return b, 0
    for j in np.where(np.isnan(sh))[0]:
        n = ok[np.argmin(np.abs(ok - j))]; sh[j] = sh[n] if abs(n - j) <= 2 * W else 0.0
    d = np.diff(b); d = np.append(d, d[-1]); nb = np.sort(b + sh * d); T = np.median(d); out = [nb[0]]
    for t in nb[1:]:
        if t - out[-1] < .5 * T: continue
        while t - out[-1] > 1.5 * T: out.append(out[-1] + T)
        out.append(t)
    return np.array(out), int((sh != 0).sum())


def kick_bpm(kicks, bpm):
    k = np.sort(np.asarray(kicks, float)); ioi = np.diff(k); ioi = ioi[(ioi > 60 / 200) & (ioi < 60 / 60)]
    if len(ioi) < 16: return None, 0.0
    best = (0, None)
    for c in ioi:
        n = int(np.sum(np.abs(ioi / c - 1) <= IOI_TOL))
        if n > best[0]: best = (n, c)
    P = float(np.median(ioi[np.abs(ioi / best[1] - 1) <= IOI_TOL])); share = best[0] / len(ioi); kb = 60 / P
    while kb < 70: kb *= 2
    while kb > 180: kb /= 2
    for r in (3 / 4, 4 / 3, 2 / 3, 3 / 2):
        if share >= SHARE_MIN and abs(bpm * r / kb - 1) <= IOI_TOL: return kb, share
    return None, share


RATIOS = (1.0, 3 / 4, 4 / 3, 2 / 3, 3 / 2); R_GAIN, R_ABS = 0.2, 0.5


def kick_bpm_comb(kicks, bpm):
    """Regra (b) robusta a kicks extras: para cada razao r, concentracao circular R dos kicks na grade de periodo 60/(bpm*r)
    (melhor de +-1% em passos de 0,05%). Troca se a melhor razao != 1 supera R(1) em >= R_GAIN e tem R >= R_ABS."""
    k = np.sort(np.asarray(kicks, float))
    if len(k) < 16: return None, {}
    Rs = {}
    for r in RATIOS:
        best = (0.0, None)
        for c in bpm * r * (1 + np.linspace(-.01, .01, 41)):
            R = float(abs(np.exp(2j * np.pi * k * c / 60).mean()))
            if R > best[0]: best = (R, float(c))
        Rs[round(r, 3)] = best
    r1 = Rs[1.0][0]; rb = max(Rs, key=lambda r: Rs[r][0])
    info = {str(r): round(v[0], 3) for r, v in Rs.items()}
    if rb != 1.0 and Rs[rb][0] >= r1 + R_GAIN and Rs[rb][0] >= R_ABS: return Rs[rb][1], info
    return None, info


def classify(pb, bt):
    off = np.median(((np.asarray(pb) / bt) + 0.5) % 1 - 0.5)
    return 'em_fase' if abs(off) < 0.15 else ('contratempo' if abs(off) > 0.35 else 'outra')


def db_f(tr, pr, tol=.05):
    tr = np.asarray(tr, float); pr = np.asarray(pr, float); used = set(); tp = 0
    for t in tr:
        j = np.argmin(np.abs(pr - t)) if len(pr) else None
        if j is not None and abs(pr[j] - t) <= tol and j not in used: used.add(j); tp += 1
    p = tp / max(len(pr), 1); r = tp / max(len(tr), 1); return tp, len(pr), len(tr)


def run_gt2(read_test):
    from analyser import structure as S
    man = json.load(open(ROOT + 'assets/audio/gt2/manifest.json', encoding='utf-8')); res = {}; rows = []
    for m in man:
        sp = 'teste' if m['conjunto'] == 'teste' else 'dev'
        if sp == 'teste' and not read_test: continue
        J = json.load(open(ROOT + 'assets/audio/gt2/' + m['id'] + '.json', encoding='utf-8'))
        X = json.load(open(LAB + 'pred/export/' + m['id'] + '.json')); D = json.load(open(LAB + 'pred/det2/' + m['id'] + '.json'))
        bt = 60.0 / J['bpm']; b0 = np.asarray(X['tempo']['beats_s'], float); kp = kick_phase(b0, [e['t'] for e in D['kick']])
        c0 = classify(b0, bt); db0 = X['tempo']['downbeats_s']
        b1, nsh = local_shift(b0, [e['t'] for e in D['kick']]); kp['batidas_deslocadas'] = nsh; kp['shift'] = nsh > 0
        if nsh:
            xs, sr = read_wav(LAB + 'mix/' + J['arquivo']); st = S.analyse_structure(xs.mean(1), sr, b1); db1 = st['downbeats_s']
        else: db1 = db0
        c1 = classify(b1, bt)
        g = res.setdefault(sp, dict(fase_antes={}, fase_depois={}, db_antes=[0, 0, 0], db_depois=[0, 0, 0], deslocados=0))
        g['fase_antes'][c0] = g['fase_antes'].get(c0, 0) + 1; g['fase_depois'][c1] = g['fase_depois'].get(c1, 0) + 1; g['deslocados'] += int(kp['shift'])
        for key, db in (('db_antes', db0), ('db_depois', db1)):
            a = db_f(J['downbeats_s'], db); g[key] = [g[key][i] + a[i] for i in range(3)]
        kb, _ = kick_bpm_comb([e["t"] for e in D["kick"]], X["tempo"]["bpm"]); g['bpm_trocado_indevido'] = g.get('bpm_trocado_indevido', 0) + int(kb is not None and abs(kb / J['bpm'] - 1) > .02)
        rows.append(dict(id=m['id'], conj=sp, antes=c0, depois=c1, bpm_kick=kb, **kp))
        print('FASE', m['id'], sp, c0, '->', c1, kp, flush=True)
    for g in res.values():
        for key in ('db_antes', 'db_depois'):
            tp, npred, nt = g[key]; p = tp / max(npred, 1); r = tp / max(nt, 1); g[key] = dict(F=round(2 * p * r / max(p + r, 1e-9), 3), P=round(p, 3), R=round(r, 3))
    save_json(OUTJ + 'fase_gt2%s.json' % ('_teste' if read_test else ''), dict(regra=dict(R_MIN=R_MIN, RATE_MIN=RATE_MIN, OFF_MIN=OFF_MIN), placar=res, arquivos=rows))
    print(json.dumps(res))


def run_produtor():
    """kick2 nas mixagens do produtor (E: somente leitura) + regra do BPM pelo kick. Verdade = BPM do nome do kit."""
    from analyser import kick2
    import run_export
    inv = json.load(open(LAB + 'inventario.json', encoding='utf-8')); out = []
    os.makedirs(ROOT + 'lab/fase/', exist_ok=True)
    for K in inv:
        mixes = [w for w in K['wav'] if w.get('cat') == 'mix']
        if not mixes: continue
        mixes.sort(key=lambda w: (0 if ('complete mix.wav' in w['f'].lower() or 'full mix' in w['f'].lower() or w['f'].lower().endswith('/mix.wav')) else 1, w['f']))
        w = mixes[0]; slug = run_export.slug_of(K['kit'] + '_' + os.path.basename(w['f'])); po = LAB + 'pred/produtor/' + slug + '.json'
        if not os.path.exists(po): continue
        X = json.load(open(po)); ck = ROOT + 'lab/fase/' + slug + '_kick2.json'
        if os.path.exists(ck): kt = json.load(open(ck))
        else:
            xs, sr = read_wav(check_path(K['dir'] + '/' + w['f'])); kt = [float(e['t']) for e in kick2.detect_kick(xs.mean(1), sr, xs)]; json.dump(kt, open(ck, 'w'))
        import gt2_build as G
        bpm0 = X['tempo']['bpm']; fonte = 'kick2'; n_k2 = len(kt)
        # reserva tuned4 TESTADA e DESLIGADA (2026-12-07): kicks do tuned4 sao ruidosos (R 0,06-0,4) e trocaram Drive Me Mad 128 -> 96 (erro)
        kb, share = kick_bpm_comb(kt, bpm0); bpm1 = kb if kb else bpm0
        cls = lambda p: next((n for n, r in (('ok', 1), ('x2', 2), ('/2', .5), ('x4/3', 4 / 3), ('x3/4', .75), ('x1.5', 1.5), ('x2/3', 2 / 3)) if abs(p / K['bpm'] / r - 1) <= .02), 'outro')
        out.append(dict(kit=K['kit'], bpm=K['bpm'], antes=round(bpm0, 2), depois=round(bpm1, 2), classe_antes=cls(bpm0), classe_depois=cls(bpm1), R_por_razao=share, fonte_kick=fonte, n_kick2=n_k2,
                        conjunto=G.split_of(K['kit'])))
        print('BPM', K['kit'], K['bpm'], round(bpm0, 1), '->', round(bpm1, 1), cls(bpm0), '->', cls(bpm1), 'R', share, flush=True)
    save_json(OUTJ + 'bpm_kick_produtor.json', dict(regra=dict(SHARE_MIN=SHARE_MIN, IOI_TOL=IOI_TOL), arquivos=out))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['gt2']
    if a[0] == 'gt2': run_gt2(len(a) > 1 and a[1] == 'teste')
    elif a[0] == 'produtor': run_produtor()
