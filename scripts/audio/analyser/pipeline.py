"""Pipeline do Audio Analyser (EXPERIMENT): detector de bateria + BPM/batidas + grade metrica + filtro de perfil por posicao SO para o snare
(validado: F1 teste sintetico 0,741 -> 0,792; para kick/hat o filtro nao ajudou e NAO e aplicado). Saida em segundos (ver docs/DATA_ENGINE_CONTRATO.md)."""
import numpy as np
from .onsets import detect_drums
from . import tempo, grid

SNARE_THETA = 0.5

def analyse(x, sr, params, snare_profile=None, x_lr=None):
    # D1 (2026-12-05): snare_profile=None -> automatico: so no detector antigo (tuned4); no 'nmf_flux' (tuned5) o filtro PIORA o snare
    # (gabarito de stems, ajuste 0,82 -> 0,71). x_lr: estereo opcional (n, 2) repassado ao detector.
    if snare_profile is None: snare_profile = (params or {}).get('method') != 'nmf_flux'
    ev = detect_drums(x, sr, params, x_lr=x_lr); tr = tempo.track(x, sr); dur = len(x) / sr; b = grid.extend_beats(tr['beats'], dur)
    ks = {c: (np.array([t for t, _ in ev[c]]), np.array([s for _, s in ev[c]])) for c in ev}
    ph, conf = grid.bar_phase(b, {'kick': ks['kick'], 'snare': ks['snare']})
    pos = {c: grid.position_index(ks[c][0], b, ph) for c in ev}
    if snare_profile and len(ks['snare'][0]):
        keep, prof = grid.profile_filter(ks['snare'][1], pos['snare'], 16, SNARE_THETA, 1.0); ks['snare'] = (ks['snare'][0][keep], ks['snare'][1][keep]); pos['snare'] = pos['snare'][keep]
    events = {c: [{'t': round(float(t), 4), 'strength': round(float(s), 3), 'bar_pos16': int(p)} for t, s, p in zip(*ks[c], pos[c])] for c in ks}
    return {'bpm': round(tr['bpm'], 2), 'bpm_comb': round(tr['bpm_comb'], 2), 'beats_s': [round(float(v), 4) for v in tr['beats']], 'bar_phase': ph, 'bar_phase_confidence': round(conf, 3), 'events': events}
