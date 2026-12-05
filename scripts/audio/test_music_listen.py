# Integracao (analyse_music ponta a ponta, contrato v0.2) + PACOTE DE ESCUTA + figura de linha do tempo. EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_music_listen.py -- <faixa> [<faixa> ...] [--trecho=0:90]
# Saidas: assets/audio/analysis/music_<nome>.json (resumo, sem curvas longas; curvas so para faixas <= 120 s); lab/escuta/<nome>_cliques.wav (LOCAL, ignorado
# pelo Git: mix -6 dB + clique 1,5 kHz forte no TEMPO 1, 1 kHz fraco nas outras batidas, bip 3 kHz no inicio de cada frase de 8 compassos);
# renders/iterations/music_<nome>_timeline.svg (secoes, frases, tempo 1, classe de altura do baixo por batida; gabarito da Sweet quando existir).
import sys, os, json, time
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, soundfile as sf
from analyser import tempo, music
from analyser.pipeline import analyse
ROOT = r'F:/Projetos_2/Visualizer_2027/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
args = sys.argv[sys.argv.index('--') + 1:]; tr_ = [a for a in args if a.startswith('--trecho=')]; files = [a for a in args if not a.startswith('--')]; SO1 = '--so1' in args   # --so1: bip SO no tempo 1 (2,5 kHz alto, mix -12 dB), sem bips de frase: o formato forte/fraco nao foi distinguivel pelo usuario (2026-12-05)
t_lo, t_hi = (float(v) for v in tr_[0].split('=')[1].split(':')) if tr_ else (0.0, 1e9)
os.makedirs(ROOT + 'lab/escuta', exist_ok=True)
GT = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json'))
COL = dict(main='#4c78a8', breakdown='#9d9d9d', build='#f2a541', drop='#e4572e')
PCC = ['#e6194b', '#f58231', '#ffe119', '#bfef45', '#3cb44b', '#42d4f4', '#4363d8', '#911eb4', '#f032e6', '#a9a9a9', '#9a6324', '#800000']

def click(sr, f, n=0.035, amp=0.5):
    t = np.arange(int(n * sr)) / sr; return amp * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008)

def svg(name, r, dur, gt=None):
    W, H, X = 1600, 300 if gt else 220, lambda t: 20 + (W - 40) * t / dur; s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12">' % (W, H), '<rect width="100%" height="100%" fill="#111"/>']
    s.append('<text x="20" y="18" fill="#eee" font-size="14">%s | BPM %s (alt %s) | tonalidade %s | frase %d compassos</text>' % (name, r['tempo']['bpm'], r['tempo']['octave_alternatives'], r['music']['key']['key'], r['music']['phrase_len']))
    y = 30; s.append('<text x="20" y="%d" fill="#aaa">secoes (estimado)</text>' % (y + 12)); y += 16
    for sec in r['music']['sections']:
        s.append('<rect x="%.1f" y="%d" width="%.1f" height="26" fill="%s" stroke="#111"/><text x="%.1f" y="%d" fill="#fff">%s c%d</text>' % (X(sec['t0']), y, X(sec['t1']) - X(sec['t0']), COL.get(sec['label'], '#666'), X(sec['t0']) + 3, y + 17, sec['label'], sec['bar0']))
    y += 34; s.append('<text x="20" y="%d" fill="#aaa">tempo 1 (traco) | frases de 8 (traco alto) | baixo por batida (cor = classe de altura)</text>' % (y + 12)); y += 16
    for e in r['events']['downbeat']: s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#ddd" stroke-width="1"/>' % (X(e['t']), X(e['t']), y, y + 14))
    for e in r['events']['phrase_8']: s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#ffe119" stroke-width="3"/>' % (X(e['t']), X(e['t']), y - 4, y + 34))
    bt = r['tempo']['beats_s']
    for i, pc in enumerate(r['music']['bass_beat_pc']):
        if pc and i + 1 < len(bt): k = music.NOTE.index(pc); s.append('<rect x="%.1f" y="%d" width="%.1f" height="12" fill="%s"/>' % (X(bt[i]), y + 18, max(1, X(bt[i + 1]) - X(bt[i])), PCC[k]))
    y += 44
    if gt:
        s.append('<text x="20" y="%d" fill="#aaa">GABARITO (stems): atividade Bass/Leads/Vocals/Drums por compasso; tempo 1; fronteiras 8/16/24</text>' % (y + 12)); y += 16
        db = gt['downbeats_s'] + [gt['downbeats_s'][-1] + 4 * 60 / gt['bpm']]
        for j, (nm, act) in enumerate(gt['bar_activity'].items()):
            for i, v in enumerate(act):
                if v: s.append('<rect x="%.1f" y="%d" width="%.1f" height="9" fill="%s"/>' % (X(db[i]), y + 11 * j, X(db[i + 1]) - X(db[i]) - 1, ['#3cb44b', '#4363d8', '#f032e6', '#e6194b'][j]))
            s.append('<text x="%d" y="%d" fill="#ccc" font-size="10">%s</text>' % (W - 60, y + 11 * j + 9, nm))
        for i in (8, 16, 24): s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#fff" stroke-dasharray="4,3"/>' % (X(db[i]), X(db[i]), y - 4, y + 48))
        y += 50
    for t in range(0, int(dur) + 1, 10): s.append('<text x="%.1f" y="%d" fill="#777" font-size="10">%ds</text>' % (X(t), H - 6, t))
    s.append('</svg>'); return '\n'.join(s)

for f in files:
    t0 = time.time(); nm = os.path.splitext(os.path.basename(f))[0]; slug = ''.join(c if c.isalnum() else '_' for c in nm)[:40].strip('_')
    x, sr = librosa.load(f, sr=44100, mono=True, offset=t_lo, duration=None if t_hi > 1e8 else t_hi - t_lo); dur = len(x) / sr
    base = analyse(x, sr, P); tr = tempo.track(x, sr)
    ev = {c: [dict(t=e['t'], strength=e['strength']) for e in base['events'][c]] for c in base['events']}
    r = music.analyse_music(x, sr, tr, None, ev); el = time.time() - t0
    summ = dict(source=dict(filename=os.path.basename(f), duration_s=round(dur, 3), sample_rate=sr, trecho_s=[t_lo, round(t_lo + dur, 3)]), elapsed_s=round(el, 1), tempo=r['tempo'], music=r['music'],
                events={k: (v if k != 'bass_note' else v) for k, v in r['events'].items()})
    if dur <= 120: summ['curves'] = r['curves']
    json.dump(summ, open(ROOT + 'assets/audio/analysis/music_%s.json' % slug, 'w'))
    y = (0.25 if SO1 else 0.5) * x.copy(); bt = np.array(r['tempo']['beats_s']); db = np.array([e['t'] for e in r['events']['downbeat']]); ph8 = np.array([e['t'] for e in r['events']['phrase_8']])
    for b in bt:
        c = (click(sr, 2500, n=0.06, amp=0.9) if SO1 else click(sr, 1500, amp=0.6)) if np.min(np.abs(db - b)) < 0.02 else (click(sr, 1000, amp=0.0 if SO1 else 0.25)); i = int(b * sr); y[i:i + len(c)] += c[:max(0, len(y) - i)]
    for b in ([] if SO1 else ph8): c = click(sr, 3000, n=0.08, amp=0.4); i = int(b * sr); y[i:i + len(c)] += c[:max(0, len(y) - i)]
    sf.write(ROOT + 'lab/escuta/%s_%s.wav' % (slug, 'tempo1_so1' if SO1 else 'cliques'), np.clip(y, -1, 1), sr)
    open(ROOT + 'renders/iterations/music_%s_timeline.svg' % slug, 'w', encoding='utf-8').write(svg(nm, r, dur, GT if nm.startswith('SWEET') else None))
    print('LISTEN %-34s %.0fs bpm %s alt %s key %s secs %s phrase %d jumps %d (%.1fs)' % (nm[:34], dur, r['tempo']['bpm'], r['tempo']['octave_alternatives'], r['music']['key']['key'],
          [(s_['bar0'], s_['label'][:4]) for s_ in r['music']['sections']], r['music']['phrase_len'], r['tempo']['phase_jumps'], el))
