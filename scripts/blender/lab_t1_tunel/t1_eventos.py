# T1 — lista os quadros (30 fps) de cada evento no trecho de uma musica (para escolher quadros de verificacao).
# Uso: blender -b --factory-startup --python t1_eventos.py -- <musica> [t0|auto]
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import t1_params as TP, t1_signals
a = sys.argv[sys.argv.index('--') + 1:]
song = a[0]; t0 = a[1] if len(a) > 1 else 'auto'
S = t1_signals.Signals(TP.EXPORT_DIR, TP.SONGS[song]['json'], TP.PARAMS, fps=TP.FPS, t0=('auto' if t0 == 'auto' else float(t0)), nf=300)
fr = lambda ev: [int(round(S.frame_of(e[0]))) for e in ev if 1 <= S.frame_of(e[0]) <= S.nf]
print('[EV]', song, 't0', S.t0)
for nm, ev in (('kick', S.kick_ev), ('snare', S.snare_ev), ('hat', S.hat_ev)): print('[EV]', nm, fr(ev))
print('[EV] downbeat', [int(round(S.frame_of(t))) for t in S.downbeats if 1 <= S.frame_of(t) <= S.nf])
print('[EV] cortes', [int(round(S.frame_of(t))) for t in S.cuts if 1 <= S.frame_of(t) <= S.nf], 'drop', [int(round(S.frame_of(t))) for t in S.drop_starts])
