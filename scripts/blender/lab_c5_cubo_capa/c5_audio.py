# C5 / audio — canais por quadro (kick, caixa, hat, baixo, drop) lidos da analise v0.2. REUSO: t1_signals.Signals (T1)
# com os envelopes de t1_params.PARAMS. Nada aqui depende da musica: trocar AUDIO['slug'] e o WAV basta.
import os, importlib.util, numpy as np


def _mod(path, nome):
    sp = importlib.util.spec_from_file_location(nome, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def _ataques(e, salto=0.25):
    return [i for i in range(len(e)) if e[i] - (e[i - 1] if i else 0.0) > salto]


def hierarquia(kick, beat, G, cheio):
    """Decisao de ANIMACAO (nao muda o detector): em faixa 4x4, batida fora da grade reage menos.
    So age se a maioria dos tempos tiver kick e parte dos ataques cair fora; em batida quebrada nada muda."""
    ks, bs = _ataques(kick), _ataques(beat)
    if not ks or len(bs) < 4:
        return kick, 'sem grade'
    na = [min(abs(k - b) for b in bs) <= G['tol'] for k in ks]
    ref = [b for b in bs if cheio[b] > 0.5]; ref = ref if len(ref) >= 4 else bs   # o teste de 4x4 e feito no drop (no breakdown nao ha kick)
    cobre = sum(any(abs(k - b) <= G['tol'] for k in ks) for b in ref) / len(ref)
    if cobre < G['tempos_min']:
        return kick, 'batida quebrada (kick em %.0f%% dos tempos): sem hierarquia' % (100 * cobre)
    peso = np.ones_like(kick)
    for j, (k, dentro) in enumerate(zip(ks, na)):
        if not dentro:
            peso[k:(ks[j + 1] if j + 1 < len(ks) else len(kick))] = G['fora']
    return kick * peso, '%d ataques, %d fora da grade x%.2f' % (len(ks), len(ks) - sum(na), G['fora'])


def canais(P):
    """Devolve dict de arrays (nf quadros, quadro 1 = indice 0) + resumo."""
    A = P.AUDIO; S_ = _mod(P.T1 + '/t1_signals.py', 'c5_t1_signals'); TP = _mod(P.T1 + '/t1_params.py', 'c5_t1_params')
    nf = int(round(A['seg'] * A['fps']))
    S = S_.Signals(TP.EXPORT_DIR, A['slug'], TP.PARAMS, fps=A['fps'], t0=A['t0'], nf=nf, preroll=A['preroll'])
    c = {k: S.clip(getattr(S, k)).astype(np.float32) for k in ('kick', 'snare', 'hat', 'bass', 'beat', 'down', 'in_drop')}
    T = S.clip(S.times); imp = np.zeros_like(T)
    pontos = list(S.drop_starts) or [t for t, l in S.sec_changes if l == 'drop' and T[0] <= t <= T[-1]]
    for t in pontos:   # clarao no IMPACTO do drop (12-07: o clarao certo e no impacto)
        m = T >= t; imp[m] = np.maximum(imp[m], np.exp(-(T[m] - t) / A['drop_decai']))
    c['kick'], nota = hierarquia(c['kick'], c['beat'], A['kick_grade'], c['in_drop']); print('C5 kick:', nota, flush=True)
    c['drop'] = imp.astype(np.float32); c['nf'] = nf
    c['resumo'] = dict(S.summary(), usados=S.used, drops_no_trecho=[round(t - A['t0'], 2) for t in pontos],
                       picos={k: round(float(c[k].max()), 2) for k in ('kick', 'snare', 'hat', 'bass', 'drop')})
    return c
