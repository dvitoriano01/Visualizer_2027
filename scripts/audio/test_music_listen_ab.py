# Escuta A/B/C do TEMPO 1 numa faixa de gabarito AMBIGUO (frente A, continuacao, EXPERIMENT 2026-12-05).
# Gera lab/escuta/<nome>_tempo1_<X>.wav (LOCAL, ignorado pelo Git): mix -6 dB + clique forte (1,5 kHz) no candidato a tempo 1 e fraco (1 kHz) nas
# outras batidas, batidas do gabarito (stem Drums). Os candidatos sao posicoes do compasso RELATIVAS ao gabarito atual (0 = gabarito).
# Uso: blender -b --factory-startup --python test_music_listen_ab.py -- "<Nome do gt>" 1:A 3:B 0:C
import sys, os, json, glob
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa, soundfile as sf
ROOT = r'F:/Projetos_2/Visualizer_2027/'
a = sys.argv[sys.argv.index('--') + 1:]; name = a[0]; cands = [(int(s.split(':')[0]), s.split(':')[1]) for s in a[1:]]
g = [json.load(open(f)) for f in glob.glob(ROOT + 'assets/audio/analysis/gt_*.json') if json.load(open(f))['name'] == name][0]
x, sr = librosa.load(g['mix'], sr=44100, mono=True); gb = np.asarray(g['beats_s']); i0 = int(np.argmin(np.abs(gb - g['downbeats_s'][0]))); pos = (np.arange(len(gb)) - i0) % 4
def click(f, n=0.035, amp=0.5):
    t = np.arange(int(n * sr)) / sr; return amp * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008)
slug = ''.join(c if c.isalnum() else '_' for c in name)
for p, lab in cands:
    y = 0.5 * x.copy()
    for b, q in zip(gb, pos):
        c = click(1500, amp=0.6) if q == p else click(1000, amp=0.25); i = int(b * sr)
        if 0 <= i < len(y): y[i:i + len(c)] += c[:len(y) - i]
    fn = ROOT + 'lab/escuta/%s_tempo1_%s.wav' % (slug, lab); sf.write(fn, np.clip(y, -1, 1), sr); print('ESCUTA', fn, 'posicao', p)
