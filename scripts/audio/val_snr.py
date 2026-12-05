# VAL: recalcula o SNR (alvo vs resto da mix) das condicoes de val_robust.py sem rodar o analisador (mesma semente/geracao). Uso: -- [dur_s] [n_combos]
import sys, json
sys.path.insert(0, r'F:/Projetos_2/Visualizer_2027/scripts/audio')
src = open(r'F:/Projetos_2/Visualizer_2027/scripts/audio/val_robust.py', encoding='utf8').read().rsplit('\nmain()', 1)[0]
exec(compile(src, 'val_robust', 'exec'))
def snr_main():
    S = find_stems(); names = sorted(S); rng = np.random.default_rng(7); cache = {}
    def get(tr, k):
        if (tr, k) not in cache: cache[(tr, k)] = load(S[tr][k])
        return cache[(tr, k)]
    n = int(DUR * SR); out = []
    for ci in range(NC):
        t = list(rng.permutation(names)); src_ = dict(Drums=t[0], Bass=t[1], Vocals=t[2], Other=t[3])
        gains = dict(Drums=rng.uniform(.8, 1.0), Bass=rng.uniform(.8, 1.2), Vocals=rng.uniform(.7, 1.1), Other=rng.uniform(.5, 1.0))
        pans = dict(Drums=0.0, Bass=0.0, Vocals=float(rng.uniform(-.1, .1)), Other=float(rng.choice([-.4, .4])))
        base = {}; gate = {}
        for k in ('Drums', 'Bass', 'Vocals', 'Other'):
            y = get(src_[k], k)
            if y.shape[1] < n: y = np.tile(y, (1, int(np.ceil(n / y.shape[1]))))
            off = int(rng.uniform(0, y.shape[1] - n)); base[k] = pan(y[:, off:off + n], pans[k]) * gains[k]
            gate[k] = np.ones(n) if k == 'Drums' else blocks(rng, n)
        for cname, gm, rem in CONDS:
            st = {k: base[k] * gate[k] * gm.get(k, 1.0) * (0.0 if k in rem else 1.0) for k in base}; r = {}
            for ch, kk in CH.items():
                if kk in rem: continue
                lo, hi = BANDS[ch]; rest = sum(v for q, v in st.items() if q != kk)
                ps = band_pow(st[kk], lo, hi); po = band_pow(rest, lo, hi); pb = band_pow(st[kk], 20, 10000); pr_ = band_pow(rest, 20, 10000)
                gm_ = np.interp(np.arange(int(n / SR * 100)) / 100.0, np.arange(n) / SR, gate[kk]) > 0.5
                a = rms100(ps, n)[gm_] ** 2; b = rms100(po, n)[gm_] ** 2; ab = rms100(pb, n)[gm_] ** 2; bb = rms100(pr_, n)[gm_] ** 2
                r[ch] = dict(snr_banda=round(float(10 * np.log10(np.median(a) / (np.median(b) + 1e-14) + 1e-12)), 1), snr_larga=round(float(10 * np.log10(ab.mean() / (bb.mean() + 1e-14))), 1))
            out.append(dict(combo=ci, cond=cname, snr=r)); print(ci, cname, r, flush=True)
    json.dump(out, open(ROOT + 'assets/audio/analysis/val_snr.json', 'w'), indent=1)
snr_main()
