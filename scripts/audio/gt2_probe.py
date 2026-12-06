# GT2 (2026-12-06) - DIAGNOSTICO das partes de bateria dos kits: onsets por compasso, centroide, e se Loop_Full - Loop isola o kick.
# Uso: blender -b --factory-startup --python scripts/audio/gt2_probe.py -- [filtro_kit]
import sys, os, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
from gt2_common import *
from gt2_truth import onsets_clean, centroid

inv = json.load(open(LAB + 'inventario.json', encoding='utf-8'))
flt = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else ''
for K in inv:
    if flt and flt not in K['kit']: continue
    print('##', K['kit'], K['bpm'])
    dr = [w for w in K['wav'] if w.get('cat') in ('kick', 'clap', 'snare', 'hat', 'drum_mix', 'outro', 'fill', 'crash') and 'Unlooped' not in w['f']]
    X = {}
    for w in dr:
        x, sr = read_wav(K['dir'] + '/' + w['f']); m = x.mean(1); X[w['f']] = (m, sr)
        on = onsets_clean(m, sr); bars = w['dur'] * K['bpm'] / 240
        print('  %-30s %-5s b%5.2f on%4d %.1f/b c%5.0f' % (os.path.basename(w['f'])[-30:], w['cat'][:5], bars, len(on), len(on) / max(bars, .25), centroid(m, sr)))
    ks = list(X)
    for i in range(len(ks)):
        for j in range(len(ks)):
            a, b = X[ks[i]][0], X[ks[j]][0]
            if i == j or abs(len(a) - len(b)) > 0.3 * len(a): continue
            n = min(len(a), len(b)); a, b = a[:n], b[:n]
            r = a - b; ra = 10 * np.log10((r ** 2).sum() / max((a ** 2).sum(), 1e-12) + 1e-12)
            if ra < -3:
                on = onsets_clean(r, X[ks[i]][1])
                print('   RES %s - %s: %.1f dB, cen %.0f Hz, on %d' % (ks[i][-22:], ks[j][-22:], ra, centroid(r, X[ks[i]][1]), len(on)))
