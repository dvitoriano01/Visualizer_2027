# MEL1 (EXPERIMENT 2026-12-05): melodia dos leads. Acerto da classe dominante (mesma selecao de test_vocal_leads.chroma_score) e F1 de mudanca de nota (+-100 ms)
# contra o stem Other (gt_oth_chroma). Variantes: base (argmax chroma CQT), a (salience+Viterbi altura), a_fold (salience dobrada em chroma + Viterbi 12), b (chroma base + Viterbi 12).
# Ajuste de parametros: deixa-uma-faixa-fora. Uso: blender -b --factory-startup --python scripts/audio/test_melody.py -- <cache_v1> [faixa ...]
import sys, os, json, time, itertools
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
import test_vocal as T, test_vocal_leads as TL
from analyser import vocal as V, melody as M
CACHE_DIR = T.ROOT + 'lab/mel/'; os.makedirs(CACHE_DIR, exist_ok=True)
SD = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'; MIX = {'Sweet': SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav'}
for _n in ('Candy_Shop', 'Freaky_1', 'Love_Missile', 'Mambo', 'Private_Idaho'): MIX[_n] = json.load(open(T.ROOT + 'assets/audio/analysis/gt_%s.json' % _n))['mix']
a = sys.argv[sys.argv.index('--') + 1:]; cache = a[0]; names = a[1:] or T.NAMES

def get(nm):
    p = CACHE_DIR + nm + '.npz'
    if os.path.exists(p): z = np.load(p); return z['S'], z['grid'], z['C']
    y, _ = librosa.load(MIX[nm], sr=V.SR_AN, mono=False); t0 = time.time(); S, grid = M.salience(y); ts = time.time() - t0
    mid = y.mean(0); t0 = time.time()
    C = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(mid, margin=2.0), sr=V.SR_AN, hop_length=512, fmin=librosa.note_to_hz('C3'), n_octaves=5)
    tc = librosa.frames_to_time(np.arange(C.shape[1]), sr=V.SR_AN, hop_length=512); tg = np.arange(S.shape[1]) / 50.0
    C = np.array([np.interp(tg, tc, r) for r in C]); C = C / (C.sum(0, keepdims=True) + 1e-9); tc_ = time.time() - t0
    np.savez(p, S=S, grid=grid, C=C); print('cache', nm, 'salience %.1fs (dur %.0fs) cqt %.1fs' % (ts, y.shape[1] / V.SR_AN, tc_), flush=True); return S, grid, C

def evaluate(pc, D):
    """pc int[n] a 50 qps -> acerto da dominante + F1 de mudanca (+-1 quadro a 10 qps)."""
    G = D['gt_oth_chroma'][:, ::5]; m = min(G.shape[1], len(pc[::5])); G = G[:, :m]; p = pc[::5][:m]
    go = T.pool10(D['gt_oth']); go = np.r_[go, np.zeros(m)][:m]
    sel = (go > 0.15 * np.percentile(T.pool10(D['gt_oth']), 95)) & (G.max(0) / (G.sum(0) + 1e-9) > 0.15); g = G.argmax(0)
    acc = float(np.mean(p[sel] == g[sel]))
    both = sel[1:] & sel[:-1]; cg = np.where(both & (g[1:] != g[:-1]))[0]; cp = np.where(both & (p[1:] != p[:-1]))[0]
    hit_g = sum(np.any(np.abs(cp - i) <= 1) for i in cg); hit_p = sum(np.any(np.abs(cg - i) <= 1) for i in cp)
    rec = hit_g / max(len(cg), 1); prec = hit_p / max(len(cp), 1); f1 = 2 * rec * prec / (rec + prec + 1e-9)
    return dict(acc=round(acc, 3), f1=round(float(f1), 3), rec=round(float(rec), 3), prec=round(float(prec), 3), nchg_gt=len(cg), nchg_pred=len(cp))

# grade de parametros
LAMS = [0.15, 0.3, 0.6, 1.2]; B = [(sm, lam) for sm in (1, 3, 5, 9) for lam in (0.3, 0.6, 1.2)]
data = {}
for nm in names:
    S, grid, C = get(nm); D = dict(np.load(os.path.join(cache, nm + '.npz'))); R = {}
    R['base'] = evaluate(C.argmax(0), D)
    for lam in LAMS:
        path = M.viterbi_pitch(S, lam=lam); R['a|%s' % lam] = evaluate(np.round(grid[path]).astype(int) % 12, D)
        R['af|%s' % lam] = evaluate(M.viterbi_chroma(M.fold_chroma(S, grid), lam=lam * 2, sm=3), D)
    Fo = M.fold_chroma(S, grid); Fu = np.sqrt(Fo * C); Fu = Fu / (Fu.sum(0, keepdims=True) + 1e-9); R['fus_nov'] = evaluate(Fu.argmax(0), D)
    for sm, lam in ((1, 0.3), (3, 0.3), (3, 0.6)): R['fus|%d|%s' % (sm, lam)] = evaluate(M.viterbi_chroma(Fu, lam=lam, sm=sm), D)
    R['a_noviterbi'] = evaluate(M.fold_chroma(S, grid).argmax(0), D)
    for sm, lam in B: R['b|%d|%s' % (sm, lam)] = evaluate(M.viterbi_chroma(C, lam=lam, sm=sm), D)
    data[nm] = R; print(nm, 'base', R['base'], 'a_nov', R['a_noviterbi'], flush=True)

keys = [k for k in data[names[0]] if k not in ('base', 'a_noviterbi', 'fus_nov')]
fam = lambda k: k.split('|')[0]
out = dict(por_faixa={}, ajuste={}, teste={})
for fm in ('a', 'af', 'b', 'fus'):
    ks = [k for k in keys if fam(k) == fm]; res = {}
    for nm in names:
        oth = [x for x in names if x != nm]
        best = max(ks, key=lambda k: np.mean([data[x][k]['acc'] + 0.5 * data[x][k]['f1'] for x in oth]))
        res[nm] = dict(escolha=best, **data[nm][best])
    allbest = max(ks, key=lambda k: np.mean([data[x][k]['acc'] + 0.5 * data[x][k]['f1'] for x in names]))
    out['teste'][fm] = res; out['ajuste'][fm] = dict(escolha=allbest, **{nm: data[nm][allbest] for nm in names})
out['base'] = {nm: data[nm]['base'] for nm in names}; out['a_noviterbi'] = {nm: data[nm]['a_noviterbi'] for nm in names}; out['grade'] = data
mean = lambda d, k: round(float(np.mean([d[n][k] for n in names])), 3)
print('\nMEDIA base acc %.3f f1 %.3f | a_noviterbi acc %.3f f1 %.3f' % (mean(out['base'], 'acc'), mean(out['base'], 'f1'), mean(out['a_noviterbi'], 'acc'), mean(out['a_noviterbi'], 'f1')))
for fm in ('a', 'af', 'b', 'fus'):
    t = out['teste'][fm]; print('TESTE %-3s acc %.3f f1 %.3f | por faixa acc %s | escolhas %s' % (fm, mean(t, 'acc'), mean(t, 'f1'), [t[n]['acc'] for n in names], sorted(set(t[n]['escolha'] for n in names))))
print('fus_nov acc', mean({n: data[n]['fus_nov'] for n in names}, 'acc'))
print('BASE por faixa acc', [out['base'][n]['acc'] for n in names], 'f1', [out['base'][n]['f1'] for n in names])
json.dump(out, open(T.ROOT + 'assets/audio/analysis/melody_eval.json', 'w'), indent=1)
