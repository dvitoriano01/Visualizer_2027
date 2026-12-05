# Diagnostico do TEMPO 1 pela BATERIA (frente A, continuacao, EXPERIMENT 2026-12-05).
# Pergunta: o kick (e o snare) distinguem as 4 posicoes do compasso, e nao so par x impar? Gabarito = stem Drums (limpo); produto = MIX.
# Para cada faixa com gabarito (Sweet + 5 do usuario): forca media de kick/snare/hat em cada posicao do compasso (0 = tempo 1 do gabarito),
# no STEM e na MIX, usando as batidas do gabarito; e um perfil de 16 avos (kick por posicao de semicolcheia no compasso).
# Uso: blender -b --factory-startup --python test_music_downbeat_drums.py      -> assets/audio/analysis/music_downbeat_drums_eval.json
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser.onsets import detect_drums
ROOT = r'F:/Projetos_2/Visualizer_2027/'; P = json.load(open(ROOT + 'assets/audio/bench/tuned4.json'))
SW = json.load(open(ROOT + 'assets/audio/analysis/sweet_music_gt.json')); SD = r'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'
SETS = [dict(name='Sweet', mix=SD + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', drums=glob.glob(SD + 'Drums-*')[0], beats_s=SW['beats_s'], downbeats_s=SW['downbeats_s'], bar_phase_margin=0.7)]
for f in sorted(glob.glob(ROOT + 'assets/audio/analysis/gt_*.json')):
    g = json.load(open(f)); d = [p for p in glob.glob(ROOT + 'reference/Audio Reference/Stems/*') if os.path.basename(p).startswith(g['name'])][0]
    g['drums'] = glob.glob(os.path.join(d, '*-Drums-*'))[0]; SETS.append(g)

def profile(ev, beats, pos, tol=0.05):
    """forca media (max na janela +-tol) por posicao 0..3 e por 16 avos 0..15 (semicolcheia interpolada entre batidas)."""
    t = np.array([e[0] for e in ev]); s = np.array([e[1] for e in ev]); beats = np.asarray(beats)
    def at(tt):
        m = np.abs(t - tt) <= tol; return float(s[m].max()) if m.any() else 0.0
    q = np.array([at(b) for b in beats]); p4 = [round(float(q[pos == p].mean()), 3) for p in range(4)]
    six = np.zeros(16); cnt = np.zeros(16)
    for i in range(len(beats) - 1):
        for k in range(4):
            j = pos[i] * 4 + k; six[j] += at(beats[i] + k * (beats[i + 1] - beats[i]) / 4); cnt[j] += 1
    return p4, [round(float(v), 2) for v in six / np.maximum(cnt, 1)], q

out = {}
for g in SETS:
    beats = np.asarray(g['beats_s']); db = np.asarray(g['downbeats_s']); i0 = int(np.argmin(np.abs(beats - db[0]))); pos = (np.arange(len(beats)) - i0) % 4
    r = dict(gt_margin=g['bar_phase_margin'])
    for src, path in (('stem', g['drums']), ('mix', g['mix'])):
        x, sr = librosa.load(path, sr=44100, mono=True); ev = detect_drums(x, sr, P)
        for c in ('kick', 'snare', 'hat'):
            p4, six, _ = profile(ev[c], beats, pos); r['%s_%s_pos' % (src, c)] = p4
            if c == 'kick': r['%s_kick_16' % src] = six
    out[g['name']] = r; print('DBDRUMS %-13s' % g['name'], json.dumps(r))
json.dump(out, open(ROOT + 'assets/audio/analysis/music_downbeat_drums_eval.json', 'w'), indent=1)
