# GT2 (2026-12-06) - ESCUTAS (formato so1) em 3 kits. Nada e ajustado por elas antes da resposta do usuario. Saida LOCAL: lab/gt2/escuta/.
# Por kit: (1) _kick_verdade: mix -12 dB + bip 2,5 kHz em cada kick da VERDADE (groove, compassos 8-16) -> ok / sobra / falta
#          (2) _rufo_A / _rufo_B: bip 3,5 kHz no rufo do build-up: um = verdade MIDI, outro = snare2 (ordem sorteada; chave em info.json) -> A / B / C (ambos iguais)
#          (3) _so1: bip 2,5 kHz SO no tempo 1 detectado pela exportacao (fim do breakdown -> build-up -> drop) -> ok / adiantado / atrasado / fora
import sys, os, json, zlib
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
import numpy as np
from gt2_common import LAB, ROOT, read_wav, write_wav, save_json

KITS = ['VDX1_134BPM_You_Me_Kit_Dminor_A', '128_C_Palma_De_Malllorca_A', '03_A']
OUT = LAB + 'escuta/'

def bip(sr, f=2500, d=.06): t = np.arange(int(d * sr)) / sr; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))

def render(x, sr, ts, t0, t1, f=2500, db=-12):
    seg = x[int(t0 * sr):int(t1 * sr)] * 10 ** (db / 20); b = bip(sr, f)
    for t in ts:
        if t0 <= t < t1:
            i = int((t - t0) * sr); m = min(len(b), len(seg) - i); seg[i:i + m] += b[:m, None]
    return np.clip(seg / max(1.0, np.abs(seg).max() / .95), -1, 1)

info = {}
for kid in KITS:
    J = json.load(open(ROOT + 'assets/audio/gt2/' + kid + '.json', encoding='utf-8')); X = json.load(open(LAB + 'pred/export/' + kid + '.json'))
    D = json.load(open(LAB + 'pred/det2/' + kid + '.json')); x, sr = read_wav(LAB + 'mix/' + J['arquivo']); bar = 240.0 / J['bpm']; s = kid[:12]
    a, b = 8 * bar, 16 * bar; write_wav(OUT + s + '_kick_verdade.wav', render(x.copy(), sr, J['rotulos'].get('kick', []), a, b), sr)
    a, b = 22 * bar, 33 * bar; roll = J['rotulos'].get('snare_roll', []) + J['rotulos'].get('ghost', [])
    det = [e['t'] for e in D['snare']]; flip = zlib.crc32(kid.encode()) % 2
    A, B = (det, roll) if flip else (roll, det)
    write_wav(OUT + s + '_rufo_A.wav', render(x.copy(), sr, A, a, b, 3500), sr); write_wav(OUT + s + '_rufo_B.wav', render(x.copy(), sr, B, a, b, 3500), sr)
    a, b = 20 * bar, 36 * bar; write_wav(OUT + s + '_so1.wav', render(x.copy(), sr, X['tempo']['downbeats_s'], a, b), sr)
    db = np.array(X['tempo']['downbeats_s']); tr = np.array(J['downbeats_s'])
    erro = [float(db[np.argmin(np.abs(db - t))] - t) for t in tr if a <= t < b] if len(db) else []
    info[s] = dict(id=kid, kit=J['kit'], bpm=J['bpm'], trecho_kick_s=[round(8 * bar, 2), round(16 * bar, 2)], trecho_rufo_s=[round(22 * bar, 2), round(33 * bar, 2)],
                   trecho_so1_s=[round(20 * bar, 2), round(36 * bar, 2)], rufo_A='snare2' if flip else 'verdade_MIDI', rufo_B='verdade_MIDI' if flip else 'snare2',
                   kick_fonte=J['fontes']['kick'], n_kick=len([t for t in J['rotulos'].get('kick', []) if 8 * bar <= t < 16 * bar]),
                   so1_erro_mediano_ms=round(1000 * float(np.median(erro)), 1) if erro else None)
save_json(OUT + 'info.json', info); print(json.dumps(info, ensure_ascii=False))
