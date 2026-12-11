# LEAD4: cache por faixa (F de _lean_v3, env lead3all@100fps, stems Other/Leads e Vocals rms 300-4000 @100fps, pan/largura da mix). Uso: ... -- [faixas]
import sys, os, json, glob, pickle
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, librosa
from analyser import vocal as V
ROOT = 'F:/Projetos_2/Visualizer_2027/'; A = ROOT + 'assets/audio/analysis/'; SR = 44100
SW = 'C:/Projetos/SpaceAndTime/reference/audio_stems/SWEET DISPOSITION EDIT/'; ST = ROOT + 'reference/Audio Reference/Stems/'
D = {'Sweet': (SW + 'SWEET DISPOSITION [AUDIO TEST] EDIT.wav', SW, 'Leads'), 'Candy_Shop': (None, 'Candy Shop _Sample_-Gb minor-98bpm-441hz', 'Other'), 'Freaky_1': (None, 'Freaky 1 _Sample_-D minor-129bpm-440hz', 'Other'),
     'Love_Missile': (None, 'Love Missile F111 _Re-Recording Part II_-E major-96bpm-440hz', 'Other'), 'Mambo': (None, 'Mambo _Sample_-B major-74bpm-443hz', 'Other'), 'Private_Idaho': (None, 'Private Idaho _Remix _-E minor-166bpm-442hz', 'Other')}
def L(d, k):
    g = [p for p in glob.glob(d + '/*') if ('-' + k + '-') in os.path.basename(p) or os.path.basename(p).startswith(k + '-')]; return librosa.load(g[0], sr=SR, mono=True)[0]
def rms_band(x, lo, hi):
    S = np.abs(librosa.stft(x, n_fft=2048, hop_length=441, center=True)); f = np.fft.rfftfreq(2048, 1 / SR); m = (f >= lo) & (f < hi); return np.sqrt((S[m] ** 2).sum(0))
a = sys.argv[sys.argv.index('--') + 1:] or list(D)
for nm in a:
    mix, d, ok = D[nm]
    if nm != 'Sweet': mix = json.load(open(A + 'gt_%s.json' % nm))['mix']; d = ST + d
    y, sr = librosa.load(mix, sr=V.SR_AN, mono=False); y = y if y.ndim == 2 else np.vstack([y, y])
    F, mid, n = V._lean_v3(y, sr); env = V.lead_activity(y, sr, 100, _F=(F, mid, n), variant='lead3all')['env']; env0 = V.lead_activity(y, sr, 100, _F=(F, mid, n))['env']
    G = rms_band(L(d, ok), 300, 4000); Vo = rms_band(L(d, 'Vocals'), 300, 3400)
    pickle.dump(dict(F=F, n=n, env=env, env0=env0, G=G, Vo=Vo), open(ROOT + 'lab/lead4/c_%s.pkl' % nm, 'wb')); print(nm, len(env), len(G), flush=True)
