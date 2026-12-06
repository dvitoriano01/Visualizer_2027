# GT2 (2026-12-06) - PLACAR contra a verdade dos packs (so mede; nada e ajustado). EXPERIMENT.
# Uso: blender -b --factory-startup --python scripts/audio/gt2_eval.py
# Saida: assets/audio/gt2/placar_gt2.json (dev = treino+validacao; teste lido UMA vez nesta execucao) + resumo no console.
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
import numpy as np
from gt2_common import LAB, ROOT, save_json

TOL = 0.05; NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

def match(tr, pr, tol=TOL):
    """Pareamento 1-1 guloso pelo mais proximo. -> lista de (i_tr, i_pr, erro)."""
    tr = np.asarray(tr, float); pr = np.asarray(pr, float); pairs = []
    if not len(tr) or not len(pr): return pairs
    cand = []
    for j, p in enumerate(pr):
        i = np.searchsorted(tr, p)
        for k in (i - 1, i, i + 1):
            if 0 <= k < len(tr) and abs(tr[k] - p) <= tol: cand.append((abs(tr[k] - p), k, j))
    used_t, used_p = set(), set()
    for d, k, j in sorted(cand):
        if k in used_t or j in used_p: continue
        used_t.add(k); used_p.add(j); pairs.append((k, j, pr[j] - tr[k]))
    return pairs

class Acc:
    def __init__(s): s.tp = s.fp = s.fn = 0; s.err = []
    def add(s, req, pred, neutral=(), excl=()):
        pred = [p for p in sorted(pred) if not any(a <= p < b for a, b in excl)]
        req = [t for t in sorted(req) if not any(a <= t < b for a, b in excl)]
        P = match(req, pred); s.tp += len(P); s.fn += len(req) - len(P); s.err += [e for _, _, e in P]
        mp = {j for _, j, _ in P}; rest = [p for j, p in enumerate(pred) if j not in mp]
        Q = match(sorted(neutral), rest); s.fp += len(rest) - len(Q)
    def res(s):
        p = s.tp / max(s.tp + s.fp, 1); r = s.tp / max(s.tp + s.fn, 1); f = 2 * p * r / max(p + r, 1e-9)
        return dict(F1=round(f, 3), P=round(p, 3), R=round(r, 3), n=s.tp + s.fn, erro_ms=round(1000 * float(np.median(s.err)), 1) if s.err else None)

def corr_auc(pred, truth, thr_db=-25.0):
    n = min(len(pred), len(truth)); a = np.asarray(pred[:n], float); b = np.asarray(truth[:n], float)
    if n < 10 or b.max() <= 0: return None, None
    b = b / max(np.percentile(b, 99.5), 1e-9); c = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 else 0.0
    act = 20 * np.log10(b + 1e-9) >= thr_db
    if act.all() or not act.any(): return round(c, 3), None
    r = np.argsort(np.argsort(a)); n1 = act.sum(); auc = (r[act].sum() - n1 * (n1 - 1) / 2) / (n1 * (len(a) - n1))
    return round(c, 3), round(float(auc), 3)

def key_score(pred, truth):
    """MIREX: exato 1; quinta 0,5; relativo 0,3; paralelo 0,2. truth=(tonica, modo|None)."""
    pt = NAMES.index(pred['tonic']); pm = pred['mode']; tt, tm = truth
    if tm is None:   # modo desconhecido (Vandalism): tonica, ou relativo
        if pt == tt: return 1.0, 'tonica'
        if (pm == 'major' and pt == (tt + 3) % 12) or (pm == 'minor' and pt == (tt - 3) % 12): return 0.3, 'relativo?'
        return 0.0, 'erro'
    if pt == tt and pm == tm: return 1.0, 'exato'
    if pm == tm and (pt - tt) % 12 in (5, 7): return 0.5, 'quinta'
    if tm == 'minor' and pm == 'major' and pt == (tt + 3) % 12: return 0.3, 'relativo'
    if tm == 'major' and pm == 'minor' and pt == (tt - 3) % 12: return 0.3, 'relativo'
    if pt == tt: return 0.2, 'paralelo'
    return 0.0, 'erro'

def bpm_class(p, t):
    r = p / t
    for name, k in (('ok', 1.0), ('x2', 2.0), ('/2', 0.5), ('x1.5', 1.5), ('x2/3', 2 / 3)):
        if abs(r / k - 1) <= 0.02: return name
    return 'outro'

def notes_f1(tr, pr, pc=False):
    """tr/pr = [(t0, t1, midi)]; onset +-50 ms (e classe de altura se pc)."""
    tp = 0; used = set(); trs = sorted(tr); prs = sorted(pr)
    for a in trs:
        best = None
        for j, b in enumerate(prs):
            if j in used or abs(b[0] - a[0]) > TOL: continue
            if pc and (b[2] - a[2]) % 12: continue
            if best is None or abs(b[0] - a[0]) < abs(prs[best][0] - a[0]): best = j
        if best is not None: used.add(best); tp += 1
    p = tp / max(len(prs), 1); r = tp / max(len(trs), 1); return tp, len(prs), len(trs)

def fmt(d): return '%.3f (P %.2f / R %.2f, n %d)' % (d['F1'], d['P'], d['R'], d['n']) if d else '-'

def main():
    man = json.load(open(ROOT + 'assets/audio/gt2/manifest.json', encoding='utf-8'))
    groups = {}
    def G(*keys):
        for k in keys: groups.setdefault(k, {})
        return [groups[k] for k in keys]
    for m in man:
        J = json.load(open(ROOT + 'assets/audio/gt2/' + m['id'] + '.json', encoding='utf-8'))
        pe = LAB + 'pred/export/' + m['id'] + '.json'; pd = LAB + 'pred/det2/' + m['id'] + '.json'
        if not (os.path.exists(pe) and os.path.exists(pd)): continue
        X = json.load(open(pe)); D = json.load(open(pd)); A = np.load(LAB + 'mix/' + m['id'] + '_act.npz')
        L = J['rotulos']; sec = {s['nome']: (s['ini'], s['fim']) for s in J['secoes']}; bar = 240.0 / J['bpm']
        dev = 'teste' if J['conjunto'] == 'teste' else 'dev'; pack = 'vengeance' if J['pack'].startswith('Vengeance') else 'vandalism'
        keys = [dev, dev + ':' + pack, dev + ':var' + J['variante']]
        tl = lambda *ks: [t for k in ks for t in L.get(k, [])]
        win_fill = [(sec['groove'][1] - 2 * bar, sec['groove'][1]), sec['buildup']]
        for g in [groups.setdefault(k, {}) for k in keys]:
            def acc(name): return g.setdefault(name, Acc())
            # ---- KICK (arquivos com kick com verdade) ----
            if L.get('kick') or L.get('kick_soft'):
                req = tl('kick', 'kick_soft'); neu = tl('kick_nv', 'crash')
                acc('kick|tuned4').add(req, [e['t'] for e in X['events']['kick']], neu)
                acc('kick|kick2').add(req, [e['t'] for e in D['kick']], neu)
            # ---- CAIXA / HAT (so Vengeance: one-shots programados e partes isoladas) ----
            if J['fontes'].get('caixa_hat_com_verdade'):
                req = tl('snare_backbeat', 'clap'); neu = tl('perc_top', 'crash', 'ghost')
                acc('caixa_backbeat|tuned4').add(req, [e['t'] for e in X['events']['snare']], neu, excl=win_fill)
                acc('caixa_backbeat|snare2_c1').add(req, [e['t'] for e in D['snare'] if e['camada'] == 1], neu, excl=win_fill)
                reqh = tl('hat_closed', 'hat_open'); neuh = tl('perc_top', 'crash')
                acc('hat|tuned4').add(reqh, [e['t'] for e in X['events']['hat']], neuh)
                acc('hat|hat2').add(reqh, [e['t'] for e in D['hat']], neuh)
                ins = lambda ts: [t for t in ts if any(a <= t < b for a, b in win_fill)]
                acc('fills_rolls|tuned4').add(ins(tl('snare_fill', 'snare_roll')), ins([e['t'] for e in X['events']['snare']]), ins(tl('ghost', 'snare_backbeat', 'clap', 'perc_top')))
                acc('fills_rolls|snare2_c2').add(ins(tl('snare_fill', 'snare_roll')), ins([e['t'] for e in D['snare'] if e['camada'] == 2 or e['rotulo'] in ('snare_fill', 'snare_roll')]), ins(tl('ghost', 'snare_backbeat', 'clap', 'perc_top')))
            # ---- ROLL do build-up (todos os arquivos: no build-up so tocam roll + riser + lead) ----
            a, b = sec['buildup']; inb = lambda ts: [t for t in ts if a <= t < b]
            acc('roll_buildup|tuned4').add(inb(tl('snare_roll')), inb([e['t'] for e in X['events']['snare']]), inb(tl('ghost')))
            acc('roll_buildup|snare2').add(inb(tl('snare_roll')), inb([e['t'] for e in D['snare']]), inb(tl('ghost')))
            # ---- BUILD-UP (snare2) e estrutura ----
            bu = g.setdefault('buildup_snare2', dict(acerto=0, n=0, falsos=0))
            bu['n'] += 1; ok = False
            for x in D.get('buildups', []):
                t0 = x.get('ini', x.get('t0', x[0] if isinstance(x, (list, tuple)) else None))
                if t0 is None: continue
                if abs(t0 - a) <= bar: ok = True
                else: bu['falsos'] += 1
            bu['acerto'] += int(ok)
            db = g.setdefault('downbeat', Acc()); db.add(J['downbeats_s'], X['tempo']['downbeats_s'], tol=0.07) if False else db.add(J['downbeats_s'], X['tempo']['downbeats_s'])
            bt = 60.0 / J['bpm']; pbeats = np.asarray(X['tempo']['beats_s'], float)
            if len(pbeats):   # fase da batida: mediana do desvio (fracao de batida) -> em fase / contratempo / outra
                off = np.median(((pbeats / bt) + 0.5) % 1 - 0.5); fb = g.setdefault('fase_batida', {})
                c = 'em_fase' if abs(off) < 0.15 else ('contratempo' if abs(off) > 0.35 else 'outra'); fb[c] = fb.get(c, 0) + 1
                pdb = np.asarray(X['tempo']['downbeats_s'], float)
                if len(pdb) and c == 'em_fase':   # tempo 1 (so com batida em fase): deslocamento em batidas mod 4
                    k = int(np.median(np.round(pdb / bt).astype(int) % 4)); fd = g.setdefault('tempo1_desloc_batidas', {}); fd[str(k)] = fd.get(str(k), 0) + 1
            bnd = [s['ini'] for s in J['secoes'][1:]]; pb = [e['t'] for e in X['events'].get('phrase_8', [])]
            sb = g.setdefault('fronteiras_phrase8', dict(tp=0, np=0, nt=0)); P = match(bnd, pb, tol=bar)
            sb['tp'] += len(P); sb['np'] += len(pb); sb['nt'] += len(bnd)
            # ---- BPM ----
            bc = g.setdefault('bpm', {}); c = bpm_class(X['tempo']['bpm'], J['bpm']); bc[c] = bc.get(c, 0) + 1
            # ---- TONALIDADE ----
            ks = g.setdefault('key', dict(soma=0.0, n=0, tipos={})); sc, ty = key_score(X['music']['key'], J['key'])
            ks['soma'] += sc; ks['n'] += 1; ks['tipos'][ty] = ks['tipos'].get(ty, 0) + 1
            # ---- BAIXO: notas (MIDI validado) e atividade ----
            if J['notas'].get('bass'):
                tr = [tuple(n) for n in J['notas']['bass']]; pr = [(e['t'], e['t'] + e['dur'], e['midi']) for e in X['events']['bass_note']]
                bn = g.setdefault('baixo_notas', dict(on=[0, 0, 0], pc=[0, 0, 0]))
                for k, pc in (('on', False), ('pc', True)):
                    r = notes_f1(tr, pr, pc); bn[k] = [bn[k][i] + r[i] for i in range(3)]
            for cv, grp in (('bass_env', 'bass'), ('lead_env2', 'lead'), ('vocal_env', 'vocal')):
                if grp in A.files and X['curves'].get(cv):
                    c, au = corr_auc(X['curves'][cv], A[grp]); e = g.setdefault(cv, dict(corr=[], auc=[]))
                    if c is not None: e['corr'].append(c)
                    if au is not None: e['auc'].append(au)
            if 'vocal' not in A.files and X['curves'].get('vocal_env'):
                g.setdefault('vocal_env_sem_voz_media', []).append(round(float(np.mean(X['curves']['vocal_env'])), 3))
            # ---- LEADS: classe de altura (chroma) vs MIDI ----
            if J['notas'].get('lead') and X['curves'].get('leads_chroma'):
                C = np.asarray(X['curves']['leads_chroma'], float); fps = X['curves'].get('leads_chroma_fps', 25.0)
                lc = g.setdefault('leads_chroma', dict(top1=0, top3=0, n=0))
                for i in range(0, len(C)):
                    t = i / fps; pcs = {n[2] % 12 for n in J['notas']['lead'] if n[0] <= t < n[1]}
                    if not pcs or C[i].max() <= 0: continue
                    o = np.argsort(-C[i]); lc['n'] += 1; lc['top1'] += int(o[0] in pcs); lc['top3'] += int(bool(set(o[:3]) & pcs))
    # ---- MIXAGENS DO PRODUTOR: BPM e tonalidade ----
    inv = {}
    for K in json.load(open(LAB + 'inventario.json', encoding='utf-8')): inv[K['kit']] = K
    prod = []
    import run_export
    for K in inv.values():
        for p in glob.glob(LAB + 'pred/produtor/' + run_export.slug_of(K['kit'] + '_')[:20] + '*.json'):
            X = json.load(open(p)); sc, ty = key_score(X['music']['key'], K['key']) if K['key'] else (None, None)
            prod.append(dict(kit=K['kit'], bpm=K['bpm'], bpm_pred=X['tempo']['bpm'], bpm_classe=bpm_class(X['tempo']['bpm'], K['bpm']),
                             alternativas=X['tempo'].get('octave_alternatives'), key=K['key'], key_pred=X['music']['key']['key'], key_score=sc, key_tipo=ty,
                             conjunto=next((s for s, L in __import__('gt2_build').SPLIT.items() if any((k == K['kit']) if len(k) == 2 else (k in K['kit']) for k in L)), None)))
    out = {}
    for k, g in sorted(groups.items()):
        o = {}
        for n, v in g.items():
            if isinstance(v, Acc): o[n] = v.res()
            elif n == 'baixo_notas':
                o[n] = {}
                for kk in ('on', 'pc'):
                    tp, npr, ntr = v[kk]; p = tp / max(npr, 1); r = tp / max(ntr, 1); o[n][kk] = dict(F1=round(2 * p * r / max(p + r, 1e-9), 3), P=round(p, 3), R=round(r, 3), n=ntr)
            elif n in ('bass_env', 'lead_env2', 'vocal_env'): o[n] = dict(corr=round(float(np.mean(v['corr'])), 3) if v['corr'] else None, auc=round(float(np.mean(v['auc'])), 3) if v['auc'] else None, n=len(v['corr']))
            elif n == 'key': o[n] = dict(mirex=round(v['soma'] / max(v['n'], 1), 3), n=v['n'], tipos=v['tipos'])
            elif n == 'leads_chroma': o[n] = dict(top1=round(v['top1'] / max(v['n'], 1), 3), top3=round(v['top3'] / max(v['n'], 1), 3), quadros=v['n'])
            elif n == 'fronteiras_phrase8':
                p = v['tp'] / max(v['np'], 1); r = v['tp'] / max(v['nt'], 1); o[n] = dict(F1=round(2 * p * r / max(p + r, 1e-9), 3), P=round(p, 3), R=round(r, 3), n=v['nt'])
            elif n == 'vocal_env_sem_voz_media': o[n] = round(float(np.mean(v)), 3)
            else: o[n] = v
        out[k] = o
    pk = {}
    for s in ('dev', 'teste'):
        P = [p for p in prod if (p['conjunto'] == 'teste') == (s == 'teste')]
        cl = {}
        for p in P: cl[p['bpm_classe']] = cl.get(p['bpm_classe'], 0) + 1
        ks = [p['key_score'] for p in P if p['key_score'] is not None]
        pk[s] = dict(n=len(P), bpm=cl, key_mirex=round(float(np.mean(ks)), 3) if ks else None, key_tipos={t: sum(1 for p in P if p['key_tipo'] == t) for t in set(p['key_tipo'] for p in P)})
    out['produtor'] = pk; out['produtor_lista'] = prod
    save_json(ROOT + 'assets/audio/gt2/placar_gt2.json', out)
    for k in ('dev', 'teste', 'dev:vengeance', 'dev:vandalism', 'dev:varA', 'dev:varB', 'teste:vengeance', 'teste:vandalism'):
        if k not in out: continue
        o = out[k]; print('==', k)
        for n in sorted(o):
            v = o[n]; print('  %-24s %s' % (n, fmt(v) if isinstance(v, dict) and 'F1' in v and 'n' in v and 'P' in v else json.dumps(v, ensure_ascii=False)[:150]))
    print('== produtor', json.dumps(pk, ensure_ascii=False))

main()
