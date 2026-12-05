# ESC2: pacote de escuta consolidado (LOCAL, lab/escuta2, fora do Git). EXPERIMENT 2026-12-05.
# Uso: blender -b --factory-startup --python test_listen_pack.py
# 1) Kick A (gabarito gt_drums) x B (detector tuned6) em 15 s do MESMO trecho da mix real a -18 dB, bip AGUDO 2,5 kHz alto em cada kick.
# 2) Tempo 1 "inusitado": recorte de 20 s dos arquivos so1 ja gerados (musica -12 dB + bip 2,5 kHz so no tempo 1), centrado no primeiro salto de fase.
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np, soundfile as sf
from test_drums_common import track_paths, load, ANA, SR, ROOT
from analyser import onsets
OUT = ROOT + '/lab/escuta2/'; os.makedirs(OUT, exist_ok=True)
P = json.load(open(ROOT + '/assets/audio/bench/tuned6.json'))
def bip(f=2500, d=.06): t = np.arange(int(d * SR)) / SR; return 0.9 * np.sin(2 * np.pi * f * t) * np.exp(-t / (d / 3))   # usuario 2026-12-05: bip grave indistinguivel -> agudo 2,5 kHz e alto (formato so1)
def render(mix, ts, t0, D):
    seg = mix[int(t0 * SR):int((t0 + D) * SR)] * 10 ** (-18 / 20); y = np.stack([seg, seg], 1).astype(np.float32); b = bip()
    for t in ts[(ts >= t0) & (ts < t0 + D)]:
        i = int((t - t0) * SR); m = min(len(b), len(y) - i); y[i:i + m] += b[:m, None]
    return np.clip(y / max(1.0, np.abs(y).max() / .95), -1, 1)
n = 0; info = {}
for nm, lab in [('Sweet', 'sweet'), ('Love_Missile', 'lovemissile'), ('Mambo', 'mambo')]:
    mixp = track_paths(nm)[0]; xs = load(mixp, stereo=True); xm = xs.mean(1)
    g = json.load(open(f'{ANA}/gt_drums_{nm}.json')); gt = np.array([e['t'] for e in g['eventos']['kick']])
    det = onsets.detect_drums(xm, SR, P, x_lr=xs); det = np.array([e[0] for e in det['kick']])
    D = 15.0; st = np.arange(0, len(xm) / SR - D, 2.5)
    # trecho com mais kicks do gabarito E do detector (os dois ativos) para a comparacao ser informativa
    sc = [min(np.sum((gt >= s) & (gt < s + D)), np.sum((det >= s) & (det < s + D))) for s in st]; t0 = float(st[int(np.argmax(sc))])
    n += 1
    for v, ts in (('A', gt), ('B', det)):
        sf.write(OUT + '%02d_%s_kick_%s.wav' % (n, lab, v), render(xm, ts, t0, D), SR, subtype='PCM_16')
    # ordem fixa A=gabarito, B=detector; n kicks no trecho
    info[lab] = dict(t0=t0, gt=int(np.sum((gt >= t0) & (gt < t0 + D))), det=int(np.sum((det >= t0) & (det < t0 + D))), ambos=int(sum(np.min(np.abs(det - t)) < .05 for t in gt[(gt >= t0) & (gt < t0 + D)]) if len(det) else 0))
    print(lab, info[lab])
n = 3
for nm, lab in [('Outkast___Hey_Ya__Remix', 'heyya'), ('Falco___Rock_Me_Amadeus__12_inch_remix', 'falco'), ('Turn_The_Lights_Off__Sample', 'turnlights'), ('Psycho_Killer___Talking_Heads', 'psycho')]:
    j = json.load(open(f'{ANA}/music_{nm}.json')); pj = j['tempo'].get('phase_jumps') or 0
    db = np.array([e['t'] for e in j['music'].get('events', j).get('downbeat', [])] if 'events' not in j else [e['t'] for e in j['events']['downbeat']]); gp = np.diff(db); med = np.median(gp) if len(gp) else 0
    jj = [float(db[i + 1]) for i in range(len(gp)) if med and abs(gp[i] - med) > 0.2 * med]; t_jump = jj[0] if jj else None   # salto = intervalo entre tempos 1 diferente da mediana (>20%)
    import glob; f = [p for p in glob.glob(ROOT + '/lab/escuta/*_tempo1_so1.wav') if os.path.basename(p).startswith(nm[:30])][0]
    sig, sr = sf.read(f, always_2d=True); dur = len(sig) / sr; s0 = max(0, min(dur - 20, (t_jump if t_jump is not None else 20) - 8))
    n += 1; sf.write(OUT + '%02d_%s_tempo1.wav' % (n, lab), sig[int(s0 * sr):int((s0 + 20) * sr)], sr, subtype='PCM_16')
    info[lab + '_t1'] = dict(origem=os.path.basename(f), recorte_s=[round(s0, 1), round(s0 + 20, 1)], salto_em_s=t_jump, n_saltos=int(pj), saltos_s=[round(v,1) for v in jj[:6]], salto_no_recorte_s=None if t_jump is None else round(t_jump - s0, 1)); print(lab, info[lab + '_t1'])
json.dump(info, open(OUT + 'info.json', 'w'), indent=1)
