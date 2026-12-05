# VAL: agrega val_robust.json + val_snr.json em tabelas (stdout e assets/audio/analysis/val_robust_agg.json)
import json, numpy as np
A = 'F:/Projetos_2/Visualizer_2027/assets/audio/analysis/'
R = json.load(open(A + 'val_robust.json')); S = {(s['combo'], s['cond']): s['snr'] for s in json.load(open(A + 'val_snr.json'))}
CH = dict(voz='Vocals', lead='Other', bass='Bass'); out = {}
rows = []
for r in R:
    for ch, v in r['res'].items():
        s = S[(r['combo'], r['cond'])][ch]; rows.append(dict(combo=r['combo'], cond=r['cond'], ch=ch, corr=v['corr'], auc=v['auc'], snr=s['snr_banda'], snrw=s['snr_larga']))
# combos invalidos para o baixo: baixo > 35 dB abaixo do resto na banda 30-250 em 'full'
bad = {x['combo'] for x in rows if x['cond'] == 'full' and x['ch'] == 'bass' and x['snr'] < -35}; print('combos com baixo ~ausente (excluidos so do baixo):', bad)
rows = [x for x in rows if not (x['ch'] == 'bass' and x['combo'] in bad)]
def m(xs, k): return round(float(np.nanmean([x[k] for x in xs])), 3) if xs else None
for ch in CH:
    print('==', ch)
    ds = {}
    for cond in sorted({x['cond'] for x in rows if x['ch'] == ch}, key=lambda c: (c != 'full', c)):
        xs = [x for x in rows if x['ch'] == ch and x['cond'] == cond]; ds[cond] = dict(n=len(xs), corr=m(xs, 'corr'), auc=m(xs, 'auc'), snr_banda=round(float(np.median([x['snr'] for x in xs])), 1)); print(cond, ds[cond])
    xs = [x for x in rows if x['ch'] == ch]; bins = [(-99, -12), (-12, -6), (-6, 0), (0, 6), (6, 99)]; bd = {}
    for lo, hi in bins:
        b = [x for x in xs if lo <= x['snr'] < hi]
        if b: bd['%s..%s dB' % (lo, hi)] = dict(n=len(b), corr=m(b, 'corr'), auc=m(b, 'auc'))
    print('por SNR de banda (alvo vs resto):', bd); out[ch] = dict(cond=ds, snr_bins=bd)
json.dump(out, open(A + 'val_robust_agg.json', 'w'), indent=1)
