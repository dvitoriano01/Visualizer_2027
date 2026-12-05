"""Avaliador de eventos (EXPERIMENT). Python puro (sem numpy/scipy). Timestamps em SEGUNDOS.
Pareamento um-para-um por janela +-tol (varredura em duas listas ordenadas: maximiza o numero de pares). Metricas por classe:
tp/fp/fn, precision, recall, F1, falsos positivos por minuto, e erro de tempo (pred - verdade, ms): media, mediana, |media|, desvio.
Confusao entre classes: pareia os eventos de TODAS as classes por tempo (ignorando rotulo) e conta verdade x predito.
Uso como modulo: from eval_onsets import evaluate, confusion, format_report
Uso CLI:  python eval_onsets.py verdade.json predito.json [tol=0.05] [dur_s]   (json: {"kick":[t,...] ou [{"t":..},..], "snare":[...]})
"""
import json, sys, statistics as st

def _times(v): return sorted(float(e['t'] if isinstance(e, dict) else e) for e in v)

def match(truth, pred, tol=0.05):
    """Retorna lista de pares (i_truth, j_pred) e as sobras. Listas devem estar ordenadas."""
    i = j = 0; pairs = []
    while i < len(truth) and j < len(pred):
        d = pred[j] - truth[i]
        if abs(d) <= tol: pairs.append((i, j)); i += 1; j += 1
        elif d < -tol: j += 1          # predito antes da janela: falso positivo
        else: i += 1                   # verdade sem predito: falso negativo
    return pairs

def evaluate(truth, pred, dur_s=None, tol=0.05):
    out = {}
    for c in truth:
        T, P = _times(truth[c]), _times(pred.get(c, []))
        pr = match(T, P, tol); tp = len(pr); fp, fn = len(P) - tp, len(T) - tp
        prec = tp / (tp + fp) if tp + fp else 0.0; rec = tp / (tp + fn) if tp + fn else 0.0
        err = [(P[j] - T[i]) * 1000 for i, j in pr]
        out[c] = dict(n_truth=len(T), n_pred=len(P), tp=tp, fp=fp, fn=fn, precision=round(prec, 3), recall=round(rec, 3),
                      f1=round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0,
                      fp_per_min=round(fp / (dur_s / 60), 2) if dur_s else None, tol_ms=tol * 1000,
                      err_ms=dict(mean=round(st.mean(err), 1), median=round(st.median(err), 1), mean_abs=round(st.mean(abs(e) for e in err), 1),
                                  std=round(st.pstdev(err), 1)) if err else None)
    return out

def confusion(truth, pred, tol=0.05):
    """Matriz verdade x predito (inclui 'perdido' e 'extra'). Evento de verdade pareia com o predito mais proximo (qualquer classe)."""
    T = sorted((t, c) for c in truth for t in _times(truth[c])); P = sorted((t, c) for c in pred for t in _times(pred[c]))
    pairs = match([t for t, _ in T], [t for t, _ in P], tol); M = {}; used_t = set(); used_p = set()
    for i, j in pairs:
        M.setdefault(T[i][1], {}).setdefault(P[j][1], 0); M[T[i][1]][P[j][1]] += 1; used_t.add(i); used_p.add(j)
    for i, (t, c) in enumerate(T):
        if i not in used_t: M.setdefault(c, {}).setdefault('perdido', 0); M[c]['perdido'] += 1
    for j, (t, c) in enumerate(P):
        if j not in used_p: M.setdefault('extra', {}).setdefault(c, 0); M['extra'][c] += 1
    return M

def format_report(res):
    lines = ['classe   verdade pred   tp   fp   fn   prec  rec    F1   fp/min  erro_med(ms)  |erro|(ms)']
    for c, r in res.items():
        e = r['err_ms'] or {}
        lines.append(f"{c:8s} {r['n_truth']:6d} {r['n_pred']:5d} {r['tp']:4d} {r['fp']:4d} {r['fn']:4d} {r['precision']:5.2f} {r['recall']:5.2f} {r['f1']:5.2f} {r['fp_per_min'] if r['fp_per_min'] is not None else '-':>7} {e.get('median', '-'):>12} {e.get('mean_abs', '-'):>10}")
    return '\n'.join(lines)

if __name__ == '__main__':
    a = sys.argv[1:]; T = json.load(open(a[0])); P = json.load(open(a[1]))
    tol = float(a[2]) if len(a) > 2 else 0.05; dur = float(a[3]) if len(a) > 3 else None
    r = evaluate(T, P, dur, tol); print(format_report(r)); print(json.dumps(confusion(T, P, tol)))
