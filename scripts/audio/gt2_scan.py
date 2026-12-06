# GT2 (2026-12-06) - INVENTARIO dos construction kits (Nivel 1 do PACKS_SELECAO). So le cabecalhos de WAV e MIDI no E: (somente leitura).
# Uso: blender -b --factory-startup --python scripts/audio/gt2_scan.py
# Saida: lab/gt2/inventario.json (local) e assets/audio/gt2/inventario_resumo.json (pequeno, no Git; sem audio).
import sys, os, re, glob, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from gt2_common import *

CATS = [('mix', r'complete mix|full mix|^mix\.wav$|_demo\.wav$|^sck_3_\d+_'),
        ('kick', r'kick'), ('clap', r'clap'), ('snare', r'snare'), ('hat', r'hat|hihat|hh'), ('crash', r'crash|cymbal|ride'),
        ('drum_mix', r'drum mix|drums|loop_full|^loop|top loop|perc'), ('fill', r'fill|roll'),
        ('bass', r'bass|sub|moog'), ('vocal', r'vocal|vox|voice'),
        ('fx', r'fx|sweep|riser|uplift|build|noise|impact|reverse|downlift|white'),
        ('lead', r'lead|synth|pluck|arp|piano|chord|string|pizzi|brass|pad|melo|key|organ|bell|guitar|stab|saw|hook')]

def cat_of(name):
    n = os.path.basename(name).lower()
    for c, rx in CATS:
        if re.search(rx, n): return c
    return 'outro'

def main():
    inv = []
    for root in NIVEL1:
        for kd in sorted(glob.glob(root + '/*/')):
            kd = kd.replace('\\', '/').rstrip('/'); name = os.path.basename(kd)
            bpm, key = parse_kit_name(name)
            wavs = sorted(glob.glob(kd + '/**/*.wav', recursive=True)); mids = sorted(glob.glob(kd + '/**/*.mid', recursive=True))
            if not wavs: continue
            m0 = re.match(r"^(\d{3})_([A-G]#?)_", name)
            if m0 and bpm is None: bpm = float(m0.group(1)); key = (KEYS[m0.group(2).lower()], None)
            if bpm is None or key is None:   # Kits 3: nome do mix tem BPM e tom (SCK_3_01_128_G#)
                for w in wavs:
                    m = re.search(r'_(\d{3})_([A-G]#?b?)\.wav$', os.path.basename(w))
                    if m: bpm = bpm or float(m.group(1)); key = key or (KEYS[m.group(2).lower()], None)
            K = {'kit': name, 'pack': os.path.basename(root), 'dir': kd, 'bpm': bpm, 'key': key, 'wav': [], 'mid': []}
            for w in wavs:
                try: sr, ch, bits, tag, n = wav_info(w)
                except Exception as e: K['wav'].append({'f': os.path.relpath(w, kd).replace('\\', '/'), 'erro': str(e)}); continue
                dur = n / sr; bars = dur * bpm / 240 if bpm else None
                K['wav'].append({'f': os.path.relpath(w, kd).replace('\\', '/'), 'cat': cat_of(w), 'sr': sr, 'ch': ch, 'bits': bits, 'dur': round(dur, 3),
                                 'bars': round(bars, 2) if bars else None})
            for m in mids:
                try:
                    nt, has_t, ppq, tmax = midi_notes(m, bpm or 120.0)
                    beats = tmax / ppq
                    K['mid'].append({'f': os.path.relpath(m, kd).replace('\\', '/'), 'cat': cat_of(m), 'n': len(nt), 'tempo_meta': has_t,
                                     'beats': round(beats, 2), 'pitch': [min(x[2] for x in nt), max(x[2] for x in nt)] if nt else None})
                except Exception as e: K['mid'].append({'f': os.path.relpath(m, kd), 'erro': str(e)})
            inv.append(K)
    save_json(LAB + 'inventario.json', inv)
    res = []
    for K in inv:
        mix = [w for w in K['wav'] if w.get('cat') == 'mix']
        cc = {}
        for w in K['wav']: cc[w.get('cat', 'erro')] = cc.get(w.get('cat', 'erro'), 0) + 1
        bars = sorted(set(round(w['bars']) for w in K['wav'] if w.get('bars') and w.get('cat') != 'mix'))
        r = {'kit': K['kit'], 'pack': K['pack'][:22], 'bpm': K['bpm'], 'key': K['key'], 'mix_dur': [w['dur'] for w in mix], 'wav_por_cat': cc,
             'mid': len(K['mid']), 'mid_sem_tempo': sum(1 for m in K['mid'] if not m.get('tempo_meta')), 'compassos_partes': bars,
             'sr': sorted(set(w.get('sr') for w in K['wav'])), 'bits': sorted(set(w.get('bits') for w in K['wav']))}
        res.append(r); print(json.dumps(r, ensure_ascii=False))
    save_json(ROOT + 'assets/audio/gt2/inventario_resumo.json', res)

main()
