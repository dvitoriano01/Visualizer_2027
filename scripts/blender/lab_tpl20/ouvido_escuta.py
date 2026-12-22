# Escuta numerada de 22/12 (Zentraw E119): batida e snare/clap das familias capa_*. Musica -8 dB + UM bip por marcacao. Saida local, fora do Git.
import json, os, sys, wave
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.normpath(os.path.join(AQUI, '../../..')); sys.path[:0] = [AQUI, R + '/scripts/audio']; sys.dont_write_bytecode = True
import lab_env, librosa  # noqa: F401
import capa_lib as CL
SR = 44100; SAI = R + '/lab/gt2/escuta/22-12/'; os.makedirs(SAI, exist_ok=True); REF = R + '/reference/Audio Reference/'; EXP = R + '/lab/export/'
tt = np.arange(int(.06 * SR)) / SR; BIP = .9 * np.sin(2 * np.pi * 2500 * tt) * np.exp(-tt / .02)


def grava(nome, audio, marcas, a, d):
    x, _ = librosa.load(audio, sr=SR, mono=True, offset=a, duration=d); x = x / (np.abs(x).max() + 1e-9) * .4; n = 0
    for t in marcas:
        i = int((t - a) * SR)
        if 0 <= i < len(x) - len(BIP): x[i:i + len(BIP)] += BIP; n += 1
    w = wave.open(SAI + nome + '.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32000).astype('<i2').tobytes()); w.close()
    print(nome, os.path.basename(audio)[:30], 'de %.1f a %.1f s' % (a, a + d), n, 'bips', flush=True); return dict(arquivo=nome + '.wav', musica=os.path.basename(audio), inicio_s=round(a, 2), dur_s=d, bips=n)


le = lambda p: json.load(open(p, encoding='utf-8')); info = []
# 1 e 2: batida, antes e depois, em ordem sorteada e anotada em respostas.json
g3 = le(R + '/assets/audio/gt2/03_A.json'); m3 = R + '/lab/gt2/mix/' + g3['arquivo']; antes3, dep3 = (le(R + p)['tempo']['beats_s'] for p in ('/lab/gt2/pred/export/03_A.json', '/lab/capa_batida/gt2/03_A.json'))
fk = REF + 'Freaky 1 [Sample].mp3'; af = EXP + 'Freaky_1__Sample' + CL.SUFIXO; uf, cf, _ = CL.ouve(fk, af, R + '/lab/capa_batida/job_Freaky_1__Sample'); antesf, depf = le(af)['tempo']['beats_s'], le(uf)['tempo']['beats_s']
ini3 = next(s['ini'] for s in g3['secoes'] if s['nome'] == 'drop')
for nome, au, m, a, q in (('1A', m3, dep3, ini3, 'nova'), ('1B', m3, antes3, ini3, 'antiga'), ('2A', fk, antesf, 18.0, 'antiga'), ('2B', fk, depf, 18.0, 'nova')): info.append(dict(grava(nome, au, m, a, 12.0), qual=q))
# 3 a 7: snare e clap pela regra do dono
for n, f, s in (('3', 'TOO SWEET [SAMPLE].mp3', 'TOO_SWEET__SAMPLE'), ('4', 'Freaky 1 [Sample].mp3', 'Freaky_1__Sample'), ('5', 'Musicas/New Order - Blue Monday.mp3', 'New_Order___Blue_Monday'),
                ('6', "Musicas/Usher Ft. Lil' Jon & Ludacris - Yeah (Promo Cds).mp3", 'Usher_Ft__Lil__Jon___Ludacris___Yeah__Pr'), ('7', 'Candy Shop [Sample].mp3', 'Candy_Shop__Sample')):
    _, c, _ = CL.ouve(REF + f, EXP + s + CL.SUFIXO, R + '/lab/capa_batida/job_' + s); t = np.array([q[0] for q in c]); dur = librosa.get_duration(path=REF + f)
    a = max(np.arange(0, max(dur - 15, 1), 1.0), key=lambda k: (min(((t >= k) & (t < k + 15)).sum(), 12), -k)); info.append(grava(n, REF + f, t, float(a), 15.0))
json.dump(info, open(SAI + 'respostas.json', 'w'), indent=1)
