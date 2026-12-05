# SNARE1a: GABARITO DE CAIXA v2 (conservador) a partir do stem Drums (nunca entrada do produto). Le o pool do test_drums_snare1_feat.py (lab/snare1/gtpool.json).
# Regra: candidato = pico do fluxo 1,5-8 kHz (fm >= 0,4 do topo); CORPO: subida 150-300 Hz >= 20 dB; ruido de banda larga: tilt (1,5-5 kHz menos 8-16 kHz) >= 0 dB (hat tem tilt negativo);
# SUSTENTO: energia 1,5-8 kHz a +200 ms >= -30 dB do pico (afasta cliques secos); gap 90 ms (gulosa) + supressao por vizinho mais forte (250 ms, 1,25x). Grava gt_snare_<Nome>_v2.json
# (arquivo separado: gt_drums_<Nome>.json v1 e _v2 do kick intactos). Valida no bench solo (verdade exata).
import sys, json
sys.path.insert(0, 'F:/Projetos_2/Visualizer_2027/scripts/audio'); import lab_env
import numpy as np
from eval_onsets import match
def sel(f, fm, body, tilt, sus, kkmax, gap=.09, W=.25, Rr=1.25):
    a = {k: np.array(v) for k, v in f.items()}; ok = (a['fm'] >= fm) & (a['body'] >= body) & (a['tilt'] >= tilt) & (a['sus'] >= sus) & (a['kk'] <= kkmax); idx = np.where(ok)[0]; t = a['t'][idx]; s = a['fm'][idx] + 0.002 * a['body'][idx]
    o = np.argsort(-s); keep = []
    for j in o:
        if all(abs(t[j] - t[q]) >= gap for q in keep): keep.append(j)
    keep = [j for j in keep if not any(q != j and abs(t[q] - t[j]) < W and s[q] >= Rr * s[j] for q in keep)]
    return np.sort(t[keep])
from test_drums_common import ANA
R = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/gtpool.json')); AUD = json.load(open('F:/Projetos_2/Visualizer_2027/lab/snare1/audit_v1.json'))
PAR = (0.4, 20, 0, -60, 1.0); BODY_CLIP = (25, 38)   # corpo: limiar por Otsu da faixa (bimodal: caixa x kick/hat), recortado
tp = fp = fn = 0; err = []
for nm, e in R.items():
    if nm.startswith('B_'):
        t = sel(e['f'], *PAR); pr = match(sorted(e['gt']), list(t), .05); m = len(pr); tp += m; fp += len(t) - m; fn += len(e['gt']) - m; g = sorted(e['gt']); err += [(t[j] - g[i]) * 1000 for i, j in pr]
print('SG bench solo P/R/F1', round(tp / (tp + fp), 3), round(tp / (tp + fn), 3), round(2 * tp / (2 * tp + fp + fn), 3), 'erro mediano ms', round(float(np.median(err)), 1), flush=True)
lat = float(np.median(err)) / 1000
def otsu(v):
    v = np.sort(v); best = (0, 30)
    for c in np.linspace(v.min(), v.max(), 60):
        a, b = v[v < c], v[v >= c]
        if len(a) > 5 and len(b) > 5:
            s = len(a) * len(b) * (a.mean() - b.mean()) ** 2
            if s > best[0]: best = (s, c)
    return float(np.clip(best[1], *BODY_CLIP))
for nm, e in R.items():
    if nm.startswith('B_'): continue
    f_ = e["f"]; q_ = (np.array(f_["fm"]) >= .4) & (np.array(f_["tilt"]) >= 0); bt_ = otsu(np.array(f_["body"])[q_]); par_ = (PAR[0], bt_) + PAR[2:]; t = sel(e["f"], *par_) - lat; print("SG body thr", nm, round(bt_, 1)); v1 = AUD[nm]; bts = np.array(e['beats']); d = np.diff(t); T = v1['batida_s']
    # fracao em 2/4: tempo 1 = o do gabarito v1 (kick v2) -> reaproveita hist_snare do audit nao serve (outro conjunto); recalcula pela grade
    i = np.clip(np.searchsorted(bts, t), 1, len(bts) - 1); i = np.where(np.abs(bts[i - 1] - t) < np.abs(bts[i] - t), i - 1, i); on = np.abs(bts[i] - t) <= .06
    kv = np.array([x['t'] for x in json.load(open(f'{ANA}/gt_drums_{nm}_v2.json'))['eventos']['kick']]); j = np.clip(np.searchsorted(bts, kv), 1, len(bts) - 1); j = np.where(np.abs(bts[j - 1] - kv) < np.abs(bts[j] - kv), j - 1, j)
    jo = np.abs(bts[j] - kv) <= .06; b1 = int(np.argmax(np.bincount(j[jo] % 4, minlength=4))); ph = (i % 4 - b1) % 4
    st = dict(n=len(t), por_s=round(len(t) / e['dur'], 2), int_med_s=round(float(np.median(d)), 3), int_med_em_batidas=round(float(np.median(d)) / T, 2), abaixo_90ms=int((d < .09).sum()), na_batida=round(float(on.mean()), 2),
              hist_por_tempo_rel_kick=[int(((ph == k) & on).sum()) for k in range(4)], frac_tempos_2_4=round(float(np.isin(ph[on], [1, 3]).mean()), 2))
    print('SG', nm, 'v1', {k: v1[k] for k in ('n', 'por_s', 'int_med_em_batidas', 'frac_tempos_2_4')}, 'v2', st, flush=True)
    json.dump(dict(nome=nm, dur_s=round(e['dur'], 2), metodo='test_drums_snare1_gt.py: fluxo 1,5-8 kHz + corpo 150-300 Hz (limiar Otsu por faixa, 25-38 dB) + tilt >= 0 + sustento + gap 90 ms + NMS 250 ms; lat medida no bench',
                   params=dict(fm=PAR[0], body_db=round(bt_, 1), tilt_db=PAR[2], sus_db=PAR[3], gap_ms=90, nms_ms=250, nms_ratio=1.25, lat_s=round(lat, 4)), stats=st, eventos=dict(snare=[dict(t=round(float(x), 4)) for x in t])), open(f'{ANA}/gt_snare_{nm}_v2.json', 'w'), indent=0)
